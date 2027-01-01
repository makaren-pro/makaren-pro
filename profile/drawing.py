"""Artwork primitives for the engraved profile and its print run."""

from base64 import b64encode
from functools import cache
from html import escape
from math import cos, pi, sin
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).parent
INK = "#101514"
PAPER = "#fff1d2"
GOLD = "#edbc74"
LINE = "#a78250"
ARROW = '<path d="M-9 9 9-9M-6-9H9V6" fill="none" stroke="currentColor" stroke-width="2.6"/>'


def svg(width, height, title, description, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<title>{escape(title)}</title>
<desc>{escape(description)}</desc>
<style>
text {{font-family:Arial,Helvetica,sans-serif}}
.mono {{font-family:Consolas,'Liberation Mono',monospace}}
</style>
<defs>
 <clipPath id="crop"><rect width="{width}" height="{height}" rx="7"/></clipPath>
 <linearGradient id="gold" x2=".28" y2="1">
 <stop stop-color="#ae7d41"/><stop offset=".32" stop-color="#ffe4ae"/>
 <stop offset=".68" stop-color="#d8a057"/><stop offset="1" stop-color="#ffdea1"/>
 </linearGradient>
 <linearGradient id="ground" x2=".85" y2=".75">
  <stop stop-color="#151b19"/><stop offset=".52" stop-color="#0b100f"/><stop offset="1" stop-color="#22241e"/>
 </linearGradient>
 <pattern id="hatch" width="4" height="4" patternUnits="userSpaceOnUse" patternTransform="rotate(32)">
 <path d="M0 0V4" stroke="#766747" stroke-width="1"/>
 </pattern>
</defs>
<g clip-path="url(#crop)"><rect width="{width}" height="{height}" fill="url(#ground)"/>{body}</g>
</svg>"""


def text(x, y, label, size, color, *, weight=400, mono=False, space=0, anchor="start"):
    style = ' class="mono"' if mono else ""
    return (
        f'<text{style} x="{x}" y="{y}" fill="{color}" font-size="{size}" '
        f'font-weight="{weight}" letter-spacing="{space}" text-anchor="{anchor}">'
        f"{escape(str(label))}</text>"
    )


@cache
def _typeface(name):
    font = TTFont(HERE / "fonts" / f"{name}.ttf")
    loc = {"wght": 785, "opsz": 7} if name == "BodoniModa" else {"wght": 570}
    return font.getGlyphSet(location=loc), font.getBestCmap(), font["OS/2"].sCapHeight


@cache
def _glyph(name, char):
    glyphs, cmap, _ = _typeface(name)
    glyph = glyphs[cmap[ord(char)]]
    pen = SVGPathPen(glyphs, ntos=lambda n: str(round(n)))
    glyph.draw(pen)
    return pen.getCommands(), glyph.width


@cache
def lettering(
    label,
    x,
    y,
    height,
    color=PAPER,
    *,
    sans=False,
    width=None,
    center=False,
    tracking=0,
):
    """Use cap-height coordinates and real outlines, independent of local fonts."""
    name = "Oswald" if sans else "BodoniModa"
    cap = _typeface(name)[2]
    scale = height / cap
    cursor = 0
    parts = []
    for char in label:
        path, advance = _glyph(name, char)
        if path:
            parts.append(f'<path transform="translate({round(cursor)})" d="{path}"/>')
        cursor += advance + cap * tracking
    cursor -= cap * tracking
    sx = width / cursor if width else scale
    origin = x - sx * cursor / 2 if center else x
    return (
        f'<g aria-label="{escape(label)}" fill="{color}" stroke="{color}" stroke-width="{0 if sans else 9}" transform="translate({origin:.2f} {y + height}) scale({sx:.6f} {-scale:.6f})">'
        + "".join(parts)
        + "</g>"
    )


@cache
def asset(name):
    return "data:image/png;base64," + b64encode(
        (HERE / "art" / f"{name}.png").read_bytes()
    ).decode("ascii")


def image(name, x, y, width, height):
    return f'<image x="{x}" y="{y}" width="{width}" height="{height}" xlink:href="{asset(name)}"/>'


@cache
def rosette(x, y, rx, ry, color, petals=32, opacity=0.4):
    """Overlapping loops form guilloche work around a focal point."""
    loop = '<ellipse cy="-58" rx="26" ry="42"/>'
    paths = "".join(
        f'<g transform="rotate({360 * i / petals:.2f})">{loop}</g>'
        for i in range(petals)
    )
    return f'<g transform="translate({x} {y}) scale({rx / 100} {ry / 100})" fill="none" stroke="{color}" stroke-width=".76" opacity="{opacity}">{paths}</g>'


@cache
def waves(w, h, color, offset=0, count=16):
    paths = []
    for i in range(count):
        y = h * (i + 0.5) / count
        paths.append(
            f"M0 {y:.1f}C{w * 0.32:.0f} {h - y * 1.6:.0f} {w * 0.63:.0f} {2 * y - h / 2:.0f} {w} {h - y:.1f}"
        )
    return f'<path transform="translate(0 {offset})" stroke="{color}" stroke-width=".9" fill="none" d="{"".join(paths)}"/>'


def border(w, h, color, margin=10):
    length = w - 2 * margin
    height = h - 2 * margin
    corner = 14
    path = (
        f"M{corner} 0H{length - corner}q0 {corner} {corner} {corner}"
        f"V{height - corner}q-{corner} 0 -{corner} {corner}"
        f"H{corner}q0 -{corner} -{corner} -{corner}V{corner}Q{corner} {corner} {corner} 0Z"
    )
    return f"""<rect x="{margin - 5}" y="{margin - 5}" width="{length + 10}" height="{height + 10}" rx="3" stroke="{color}" stroke-width="1.6" fill="none"/>
    <path d="{path}" transform="translate({margin} {margin})" stroke="{color}" fill="none"/>"""


def ticks(x, y, r, count, angle, color):
    points = []
    for i in range(count):
        a = (i / count + angle / 360) * 2 * pi
        c, s = cos(a), sin(a)
        points.append(f"M{x + c * r:.2f} {y + s * r:.2f}l{4 * c:.2f} {4 * s:.2f}")
    return f'<path d="{"".join(points)}" stroke="{color}" stroke-width="1.5"/>'
