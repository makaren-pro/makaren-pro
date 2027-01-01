"""Small SVG primitives shared by the independent README images."""

from functools import cache
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

INK = "#10100f"
PAPER = "#f3f0e5"
GOLD = "#edc07b"
FONTS = Path(__file__).with_name("fonts")
ARROW = '<path d="M-8 8 8-8M-6-8H8V6" fill="none" stroke="currentColor" stroke-width="2.8"/>'


def svg(width, height, title, description, body):
    body = "\n".join(line.rstrip() for line in body.splitlines() if line.strip())
    style = """
      text { font-family: Arial, Helvetica, sans-serif }
      .mono { font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', monospace }
    """
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">
<title id="title">{escape(title)}</title>
<desc id="description">{escape(description)}</desc>
<style>{style}</style>
{body}
</svg>
"""


def text(x, y, label, size, color, *, weight=400, mono=False, space=0, anchor="start"):
    style = ' class="mono"' if mono else ""
    return (
        f'<text{style} x="{x}" y="{y}" fill="{color}" font-size="{size}" '
        f'font-weight="{weight}" letter-spacing="{space}" text-anchor="{anchor}">'
        f"{escape(str(label))}</text>"
    )


@cache
def _typeface(name):
    font = TTFont(FONTS / f"{name}.ttf")
    location = {"wght": 610} if name == "Oswald" else None
    return (
        font.getGlyphSet(location=location),
        font.getBestCmap(),
        font["OS/2"].sCapHeight,
    )


@cache
def _glyph(name, char):
    glyphs, cmap, _ = _typeface(name)
    glyph = glyphs[cmap[ord(char)]]
    pen = SVGPathPen(glyphs, ntos=lambda n: str(round(n)))
    glyph.draw(pen)
    return pen.getCommands(), glyph.width


def lettering(label, x, y, height, color, *, brand=False, max_width=None):
    """Outline only the display lettering so it works in a standalone SVG image."""
    name = "Anton" if brand else "Oswald"
    cap = _typeface(name)[2]
    scale = height / cap
    cursor = 0
    parts = []
    for char in label.upper():
        path, advance = _glyph(name, char)
        if path:
            parts.append(f'<path transform="translate({round(cursor)})" d="{path}"/>')
        cursor += advance + cap * (0.008 if brand else 0.045)
    sx = min(scale, max_width / cursor) if max_width else scale
    slant = " skewX(-10)" if brand else ""
    return (
        f'<g fill="{color}" transform="translate({x} {y + height}){slant} scale({sx:.6f} {-scale:.6f})">'
        + "".join(parts)
        + "</g>"
    )


def ornament(width, height, color, count=15):
    """Interlacing engraved curves on a banknote."""
    return (
        f'<g fill="none" stroke="{color}" stroke-width="1">'
        + "".join(
            f'<path d="M-20 {height * (i + 4) // count} C{width // 4} {-height + i * 9} '
            f'{width * 2 // 3} {height * 2 - i * 7} {width + 25} {height * i // count - height // 2}"/>'
            for i in range(count)
        )
        + "</g>"
    )


def repeat(shape, count):
    step = 360 / count
    return "".join(
        f'<g transform="rotate({i * step:g})">{shape}</g>' for i in range(count)
    )
