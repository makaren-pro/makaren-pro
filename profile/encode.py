"""Render standalone SVG frames to looping, single-palette profile GIFs."""

from base64 import b64decode
from collections.abc import Iterable
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, sync_playwright


def _render(page: Page, svg: str) -> Image.Image:
    # Downsample in Chromium to antialias the lettering before palette reduction.
    png = page.evaluate(
        """async svg => {
        const image = new Image();
        image.src = URL.createObjectURL(new Blob([svg], {type: 'image/svg+xml'}));
        try {
            await image.decode();
            const canvas = document.createElement('canvas');
            canvas.width = image.naturalWidth * 2;
            canvas.height = image.naturalHeight * 2;
            canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
            const scaled = document.createElement('canvas');
            scaled.width = image.naturalWidth;
            scaled.height = image.naturalHeight;
            const ctx = scaled.getContext('2d');
            ctx.imageSmoothingQuality = 'high';
            ctx.drawImage(canvas, 0, 0, scaled.width, scaled.height);
            return scaled.toDataURL().split(',')[1];
        } finally {
            URL.revokeObjectURL(image.src);
        }
    }""",
        svg,
    )
    with Image.open(BytesIO(b64decode(png))) as image:
        return image.convert("RGBA")


def _indexed(images: list[Image.Image]) -> list[Image.Image]:
    # Sample throughout the loop so that infrequent colors survive quantization.
    w, h = images[0].size
    size = max(1, w // 5), max(1, h // 5)
    sample = Image.new("RGB", (size[0], size[1] * len(images)))
    for i, image in enumerate(images):
        if image.size != (w, h):
            raise ValueError("GIF frame dimensions must remain constant")
        sample.paste(image.resize(size, Image.Resampling.NEAREST), (0, i * size[1]))
    palette = sample.quantize(colors=255, method=Image.Quantize.FASTOCTREE)
    # The panels have fixed rounded corners. Reserve index 255 for those
    # transparent pixels and the unchanged areas in Pillow's delta frames.
    colors = palette.getpalette() + [0, 0, 0]
    indexed = []
    for image in images:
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

        def encode(destination: Path, frames: Iterable[tuple[str, int]]) -> None:
            images, delays = [], []
            for svg, delay in frames:
                if delay <= 0 or delay % 10:
                    raise ValueError(
                        "GIF frame delays must be positive multiples of 10 ms"
                    )
                images.append(_render(page, svg))
                delays.append(delay)
            if not images:
                raise ValueError("GIF needs at least one frame")
            first, *rest = _indexed(images)
            del images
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
