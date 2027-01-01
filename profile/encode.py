"""Render standalone SVG frames to looping, single-palette profile GIFs."""

import re
from base64 import b64decode
from collections.abc import Iterable
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, sync_playwright

_Patch = tuple[int, int, bytes]
_RASTER = re.compile(r"data:image/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+")


def _renderer(page: Page):
    """Keep the original raster data in Chromium across all frames and sizes."""
    render = page.evaluate_handle(
        """() => {
            const rasters = [];
            const high = document.createElement('canvas');
            const out = document.createElement('canvas');
            const patch = document.createElement('canvas');
            let previous;
            return async ([parts, added, first]) => {
                rasters.push(...added.map(data => new Blob([data])));
                const svg = parts.map(p => typeof p === 'number' ? rasters[p] : p);
                const image = new Image();
                image.src = URL.createObjectURL(new Blob(svg, {type: 'image/svg+xml'}));
                try {
                    await image.decode();
                    const w = image.naturalWidth, h = image.naturalHeight;
                    if (first) {
                        high.width = 2*w; high.height = 2*h;
                        out.width = w; out.height = h;
                    } else if (w !== out.width || h !== out.height) {
                        return null;
                    }
                    const ctx = high.getContext('2d');
                    ctx.clearRect(0, 0, 2*w, 2*h);
                    ctx.drawImage(image, 0, 0, 2*w, 2*h);
                    const scaled = out.getContext('2d', {willReadFrequently: true});
                    scaled.clearRect(0, 0, w, h);
                    scaled.imageSmoothingQuality = 'high';
                    scaled.drawImage(high, 0, 0, w, h);
                    // Only transfer the bounding box of changed pixels back to Python.
                    const pixels = new Uint32Array(scaled.getImageData(0,0,w,h).data.buffer);
                    const last = previous;
                    previous = pixels;
                    if (first) return [0, 0, out.toDataURL().split(',')[1]];
                    let left = w, top = h, right = -1, bottom = -1;
                    for (let y=0; y<h; y++) {
                        const row = y*w;
                        let x=0;
                        while (x<w && last[row+x] === pixels[row+x]) x++;
                        if (x === w) continue;
                        left = Math.min(left,x);
                        top = Math.min(top,y);
                        bottom = y;
                        x=w-1;
                        while (last[row+x] === pixels[row+x]) x--;
                        right = Math.max(right,x);
                    }
                    if (right < 0) return [0, 0, ''];
                    patch.width = right-left+1;
                    patch.height = bottom-top+1;
                    patch.getContext('2d').drawImage(out,-left,-top);
                    return [left, top, patch.toDataURL().split(',')[1]];
                } finally {
                    URL.revokeObjectURL(image.src);
                }
            };
        }"""
    )
    cache: dict[str, int] = {}

    def rasterize(svg: str, first: bool) -> _Patch:
        # Keep markup separate so literal text cannot collide with cache keys.
        parts: list[str | int] = []
        added = []
        start = 0
        for match in _RASTER.finditer(svg):
            data = match[0]
            if data not in cache:
                cache[data] = len(cache)
                added.append(data)
            parts.extend((svg[start : match.start()], cache[data]))
            start = match.end()
        parts.append(svg[start:])
        payload = render.evaluate("(draw, args) => draw(args)", [parts, added, first])
        if payload is None:
            raise ValueError("GIF frame dimensions must remain constant")
        x, y, png = payload
        return x, y, b64decode(png)

    return rasterize


def _frames(patches: list[_Patch]) -> Iterable[Image.Image]:
    """Reuse a full-color canvas for the palette and encoding passes."""
    with Image.open(BytesIO(patches[0][2])) as first:
        canvas = first.convert("RGBA")
    yield canvas
    for x, y, png in patches[1:]:
        if png:
            with Image.open(BytesIO(png)) as image:
                canvas.paste(image, (x, y))
        yield canvas


def _indexed(patches: list[_Patch]) -> list[Image.Image]:
    with Image.open(BytesIO(patches[0][2])) as first:
        w, h = first.size
    size = max(1, w // 5), max(1, h // 5)
    sample = Image.new("RGB", (size[0], size[1] * len(patches)))
    for i, image in enumerate(_frames(patches)):
        sample.paste(image.resize(size, Image.Resampling.NEAREST), (0, i * size[1]))
    palette = sample.quantize(colors=255, method=Image.Quantize.FASTOCTREE)
    # Index 255 holds the fixed transparent corners and unchanged delta pixels.
    colors = palette.getpalette() + [0, 0, 0]
    indexed = []
    for image in _frames(patches):
        frame = image.convert("RGB").quantize(palette=palette, dither=Image.Dither.NONE)
        frame.putpalette(colors)
        frame.paste(255, mask=image.getchannel("A").point([255] * 128 + [0] * 128, "1"))
        indexed.append(frame)
    return indexed


@contextmanager
def gif_encoder():
    """Reuse a single offline Chromium renderer for the whole profile."""
    with sync_playwright() as pw, pw.chromium.launch() as browser:
        page = browser.new_page(offline=True, reduced_motion="reduce")
        rasterize = _renderer(page)

        def encode(
            destination: Path,
            frames: Iterable[tuple[str, int]],
            *,
            still: Path | None = None,
        ) -> None:
            patches, delays = [], []
            for svg, delay in frames:
                if delay <= 0 or delay % 10:
                    raise ValueError(
                        "GIF frame delays must be positive multiples of 10 ms"
                    )
                patches.append(rasterize(svg, not patches))
                delays.append(delay)
            if not patches:
                raise ValueError("GIF needs at least one frame")
            if still is not None:
                with Image.open(BytesIO(patches[0][2])) as first:
                    first.save(still, format="PNG", optimize=True)
            first, *rest = _indexed(patches)
            del patches
            first.save(
                destination,
                format="GIF",
                save_all=True,
                append_images=rest,
                duration=delays,
                loop=0,
                disposal=1,
                optimize=True,
                palette=first.getpalette(),
                transparency=255,
            )

        yield encode
