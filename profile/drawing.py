"""Shared palette, font outlines and small SVG primitives."""

from base64 import b64encode
from functools import cache
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
BLACK = "#0e0e0e"
CARD = "#191918"
LINE = "#333330"
TEXT = "#f6f5f0"
MUTED = "#b2b2ad"
PAPER = "#e9e7dd"
ARROW = '<path d="M-8 8 8-8M-5-8H8V5" fill="none" stroke="currentColor" stroke-width="2.8"/>'


def svg(w, h, title, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
    <title>{escape(title)}</title>
    {body}
    </svg>"""


def rect(x, y, w, h, fill, corner=0, stroke="none"):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{corner}" fill="{fill}" stroke="{stroke}"/>'


def card(w, h, fill=CARD):
    return rect(0.5, 0.5, w - 1, h - 1, fill, 9, LINE)


@cache
def _font(family, weight):
    font = TTFont(HERE / "fonts" / f"{family}.ttf")
    loc = {"wght": weight} if "fvar" in font else None
    return font.getGlyphSet(location=loc), font.getBestCmap(), font["head"].unitsPerEm


@cache
def _glyph(family, weight, char):
    glyphs, cmap, _ = _font(family, weight)
    glyph = glyphs[cmap[ord(char)]]
    pen = SVGPathPen(glyphs, ntos=lambda n: str(round(n)))
    glyph.draw(pen)
    return pen.getCommands(), glyph.width


@cache
def text(
    x,
    y,
    label,
    size,
    color=TEXT,
    *,
    weight=500,
    family="Onest",
    anchor="start",
    space=0,
    limit=None,
):
    """Use a baseline and pixel font size, including on machines without the fonts."""
    label = str(label)
    scale = size / _font(family, weight)[2]
    cursor = 0
    parts = []
    for char in label:
        path, advance = _glyph(family, weight, char)
        if path:
            parts.append(f'<path transform="translate({round(cursor)})" d="{path}"/>')
        cursor += advance + space / scale
    cursor -= space / scale
    sx = min(scale, limit / cursor) if limit and cursor else scale
    origin = x - {"start": 0, "middle": 0.5, "end": 1}[anchor] * sx * cursor
    skew = " skewX(-10)" if family == "Anton" else ""
    return (
        f'<g aria-label="{escape(label)}" fill="{color}" transform="translate({origin:.2f} {y}){skew} scale({sx:.6f} {-scale:.6f})">'
        + "".join(parts)
        + "</g>"
    )


def mono(x, y, label, size=15, color=MUTED, **kwargs):
    return text(x, y, label, size, color, weight=520, family="JetBrainsMono", **kwargs)


def title(x, y, label, size=25, color=TEXT, **kwargs):
    return text(
        x,
        y,
        label.upper(),
        size,
        color,
        weight=610,
        family="Oswald",
        space=0.35,
        **kwargs,
    )


@cache
def asset(name):
    return "data:image/png;base64," + b64encode(
        (HERE / "art" / f"{name}.png").read_bytes()
    ).decode("ascii")


def image(name, x, y, width):
    return f'<image x="{x}" y="{y}" width="{width}" height="{width}" xlink:href="{asset(name)}"/>'


def repeat(shape, count):
    return "".join(
        f'<g transform="rotate({360 * i / count:g})">{shape}</g>' for i in range(count)
    )
