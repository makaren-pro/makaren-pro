"""Validate the animated profile and its static PNG alternatives in Chromium."""

from __future__ import annotations

import argparse
import json
from itertools import product
from pathlib import Path

from PIL import Image, ImageSequence
from playwright.sync_api import Page, Route, sync_playwright

from .generate import DEFAULT_CONFIG, load_config, profile_asset_base

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://profile.test"
TYPES = {".png": "image/png", ".gif": "image/gif"}
PIECES = ("code-pass", "overview", "univer")


def _readme_html(base_url: str, theme: str) -> str:
    background = "#0d1117" if theme == "dark" else "#ffffff"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    output = profile_asset_base(load_config(DEFAULT_CONFIG))
    readme = readme.replace(output, "dist/")
    if "https://raw.githubusercontent.com/" in readme:
        raise RuntimeError("README contains an unexpected remote asset")
    return f"""<!doctype html><meta charset="utf-8"><base href="{base_url}/">
    <style>
      body {{ margin: 0; background: {background} }}
      main {{ display: grid; grid-template-columns: minmax(0, 1fr); gap: 5px; max-width: 1000px; margin: auto; padding: 12px }}
      main > p {{ display: contents }}
      picture, img {{ display: block; width: 100%; height: auto }}
    </style><main>{readme}</main>"""


def _serve_asset(route: Route) -> None:
    # Keep the entire check offline, including <picture> source selection.
    url = route.request.url.split("?")[0]
    asset = ROOT / "dist" / url.rsplit("/", 1)[-1]
    if (
        url == f"{ORIGIN}/dist/{asset.name}"
        and asset.suffix in TYPES
        and asset.is_file()
    ):
        route.fulfill(path=asset, content_type=TYPES[asset.suffix])
    else:
        route.abort()


def _inspect_pair(name: str) -> dict[str, int]:
    path = ROOT / "dist" / name
    still = path.with_suffix(".png")
    with Image.open(still) as image:
        if image.format != "PNG" or image.n_frames != 1 or image.is_animated:
            raise RuntimeError(f"{still.name} must be a static, single-frame PNG")
        image.load()
        size = image.size
    with Image.open(path) as image:
        if image.format != "GIF" or image.size != size:
            raise RuntimeError(
                f"{name} must be a {size} GIF, got {image.format} {image.size}"
            )
        if image.n_frames < 2 or image.info.get("loop") != 0:
            raise RuntimeError(f"{name} must have multiple frames and loop forever")
        # Compare decoded frames, since identical palette indices can mean different colors.
        first = image.convert("RGBA").tobytes()
        changed = False
        for frame in ImageSequence.Iterator(image):
            frame.load()
            if not changed and frame.convert("RGBA").tobytes() != first:
                changed = True
        if not changed:
            raise RuntimeError(f"{name} has no visible frame changes")
        return {"width": image.width, "height": image.height, "frames": image.n_frames}


def _check_layout(page: Page, width: int, motion: str) -> None:
    suffix = ("-mobile" if width <= 720 else "") + (
        ".png" if motion == "reduce" else ".gif"
    )
    expected = [piece + suffix for piece in PIECES]
    images = page.locator("main picture img").evaluate_all("""async images => {
        await Promise.all(images.map(img => img.decode()))
        return images.map(img => {
            const box = img.getBoundingClientRect()
            return {
                name: new URL(img.currentSrc).pathname.split("/").pop(),
                link: img.closest("a")?.href ?? "",
                width: box.width, top: box.top, bottom: box.bottom
            }
        })
    }""")
    loaded = [img["name"] for img in images]
    if loaded != expected:
        raise RuntimeError(f"{width}px {motion} loaded {loaded}, expected {expected}")
    if (
        images[0]["link"].rstrip("/") != "https://makaren.pro"
        or images[-1]["link"].rstrip("/") != "https://github.com/UNIVER-Project"
    ):
        raise RuntimeError("The masthead or organization links are incorrect")
    if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
        raise RuntimeError(f"README overflows horizontally at {width}px")
    for image in images:
        if image["width"] != width - 24 or image["top"] >= image["bottom"]:
            raise RuntimeError(f"{image['name']} does not fill the page column")
    for before, after in zip(images, images[1:]):
        if abs(after["top"] - before["bottom"] - 5) > 0.5:
            raise RuntimeError(f"Unexpected gap before {after['name']}")


def run(output_dir: Path) -> dict[str, object]:
    output_dir.mkdir(parents=True, exist_ok=True)
    captures = []
    gifs = {}
    for piece, suffix in product(PIECES, (".gif", "-mobile.gif")):
        name = piece + suffix
        gifs[name] = _inspect_pair(name)
    with sync_playwright() as playwright, playwright.chromium.launch() as browser:
        for theme, width, motion in product(
            ("dark", "light"), (1000, 390, 320), ("no-preference", "reduce")
        ):
            page = browser.new_page(
                viewport={"width": width, "height": 900},
                color_scheme=theme,
                reduced_motion=motion,
            )
            page.route("**/*", _serve_asset)
            page.set_content(_readme_html(ORIGIN, theme))
            _check_layout(page, width, motion)
            path = output_dir / f"{theme}-{width}-{motion}.png"
            page.locator("main").screenshot(path=path)
            captures.append(path.name)
            page.close()

    summary = {"screenshots": len(captures), "files": captures, "gifs": gifs}
    (output_dir / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Check profile images in Chromium")
    parser.add_argument(
        "--output-dir", type=Path, default=ROOT / "qa-artifacts" / "profile"
    )
    args = parser.parse_args()
    print(json.dumps(run(args.output_dir), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
