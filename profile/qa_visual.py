"""Exercise the profile as images in Chromium, then verify the GIFs and static SVGs."""

from __future__ import annotations

import argparse
import json
from itertools import product
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageSequence
from playwright.sync_api import Page, Route, sync_playwright

from .generate import DEFAULT_CONFIG, load_config, profile_asset_base

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://profile.test"
TYPES = {".svg": "image/svg+xml", ".gif": "image/gif"}


def _readme_html(base_url: str, theme: str) -> str:
    background = "#0d1117" if theme == "dark" else "#ffffff"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    output = profile_asset_base(load_config(DEFAULT_CONFIG))
    static = output.removesuffix("profile-activity/") + "main/dist/"
    readme = readme.replace(output, "dist/").replace(static, "dist/")
    if "https://raw.githubusercontent.com/" in readme:
        raise RuntimeError("README contains an unexpected remote asset")
    return f"""<!doctype html><meta charset="utf-8"><base href="{base_url}/">
    <style>
      body {{ margin: 0; background: {background} }}
      main {{ display: grid; grid-template-columns: minmax(0, 1fr); gap: 16px; max-width: 1000px; margin: auto; padding: 12px }}
      p {{ margin: 0 }}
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


def _inspect_gif(name: str) -> dict[str, int]:
    path = ROOT / "dist" / name
    svg = ElementTree.parse(path.with_suffix(".svg")).getroot()
    size = int(svg.attrib["width"]), int(svg.attrib["height"])
    with Image.open(path) as image:
        if image.format != "GIF" or image.size != size:
            raise RuntimeError(
                f"{name} must be a {size} GIF, got {image.format} {image.size}"
            )
        if image.n_frames < 2 or image.info.get("loop") != 0:
            raise RuntimeError(f"{name} must have multiple frames and loop forever")
        # Compare decoded frames, since identical palette indices can mean different colors.
        first = image.convert("RGBA").tobytes()
        if not any(
            frame.convert("RGBA").tobytes() != first
            for frame in ImageSequence.Iterator(image)
        ):
            raise RuntimeError(f"{name} has no visible frame changes")
        return {"width": image.width, "height": image.height, "frames": image.n_frames}


def _inspect_svg(page: Page, name: str) -> None:
    page.goto(f"{ORIGIN}/dist/{name}")
    overflow = page.evaluate("""() => {
        const {left, right} = document.documentElement.getBoundingClientRect()
        return [...document.querySelectorAll("text")].filter(node => {
            const box = node.getBoundingClientRect()
            return box.width && (box.left < left - 1 || box.right > right + 1)
        }).map(node => node.textContent)
    }""")
    if overflow:
        raise RuntimeError(f"{name} clips text: {overflow}")

    if page.evaluate("""() => document.getAnimations().length > 0 ||
        !!document.querySelector("animate, animateMotion, animateTransform, set")"""):
        raise RuntimeError(f"{name} animates with reduced motion enabled")


def run(output_dir: Path) -> dict[str, object]:
    output_dir.mkdir(parents=True, exist_ok=True)
    systems = load_config(DEFAULT_CONFIG)["connected_systems"]
    captures = []
    gifs = {}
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
            suffix = ("-mobile" if width <= 720 else "") + (
                ".svg" if motion == "reduce" else ".gif"
            )
            expected = [
                "cover" + suffix,
                f"activity-{theme}{suffix}",
                f"stack-{theme}{suffix}",
                *(f"ticket-{system['id']}{suffix}" for system in systems),
            ]
            loaded = page.locator("img").evaluate_all("""images => images.map(img =>
                img.naturalWidth && img.naturalHeight
                    ? new URL(img.currentSrc).pathname.split("/").pop() : null)""")
            if loaded != expected:
                raise RuntimeError(
                    f"{theme} at {width}px loaded {loaded}, expected {expected}"
                )
            if page.evaluate("document.documentElement.scrollWidth > innerWidth"):
                raise RuntimeError(f"README overflows horizontally at {width}px")
            path = output_dir / f"{theme}-{width}-{motion}.png"
            page.locator("main").screenshot(path=path)
            captures.append(path.name)
            for name in expected:
                if motion == "reduce":
                    _inspect_svg(page, name)
                elif name not in gifs:
                    gifs[name] = _inspect_gif(name)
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
