"""Monochrome language marks drawn on a 64-unit grid."""

from html import escape

from .drawing import repeat


def _rust():
    teeth = repeat('<path d="M-3-26 0-32 3-26Z"/>', 32)
    bolts = repeat('<circle cy="-23" r="2" fill="var(--cut)"/>', 5)
    return f"""
    {teeth}
    <circle r="28"/><circle r="20" fill="var(--cut)"/>{bolts}
    <path fill-rule="evenodd" d="M-19-13H5Q16-13 16-6Q16 0 9 1Q14 2 14 7H20V13H11Q6 13 6 8V7Q6 4 2 4H-5V8H0V13H-19V8H-13V-8H-19ZM-5-8V-1H3Q8-1 8-5Q8-8 3-8Z"/>"""


def _python():
    snake = """
    <path d="M-15-17V-21Q-15-29 0-29Q14-29 14-21V-9Q14-1 6-1H-7Q-17-1-17 10V14H-21Q-29 14-29 0Q-29-14-20-14H0V-17Z"/>
    <circle cx="-8" cy="-23" r="2.4" fill="var(--cut)"/>"""
    return snake + f'<g transform="rotate(180)">{snake}</g>'


MARKS = {
    "C#": """
    <path d="M0-31 27-16V16L0 31-27 16V-16Z"/>
    <g fill="none" stroke="var(--cut)">
      <path d="M6-9A12.6 12.6 0 1 0 6 9" stroke-width="6.4"/>
      <path d="M12-7 10 7M18-7 16 7M7-3H22M6 3H21" stroke-width="2.4"/>
    </g>""",
    "Go": """
    <g transform="skewX(-11)" stroke="currentColor">
      <path d="M-26-10H-16M-32-5H-21M-28 0H-23" stroke-width="2.2"/>
      <path d="M5-6A12 12 0 1 0 5 1H-5" fill="none" stroke-width="6.5"/>
      <circle cx="20" r="12" stroke-width="6.5" fill="none"/>
    </g>""",
    "Rust": _rust(),
    "Python": _python(),
    "JavaScript": """
    <rect x="-26" y="-26" width="52" height="52" rx="3"/>
    <g stroke="var(--cut)" stroke-width="4.3" fill="none">
      <path d="M-5-2V14C-5 21-14 21-16 16M19 3C15-4 2 0 7 6C10 10 20 9 19 15C18 21 7 21 4 15"/>
    </g>""",
    "PHP": """
    <ellipse rx="31" ry="17" stroke="currentColor" stroke-width="2" fill="none"/>
    <g transform="skewX(-12)" fill-rule="evenodd">
      <path id="p" d="M-23-6H-15C-6-6-7 6-15 6H-19V11H-23ZM-19-3V3H-16C-12 3-12-3-16-3Z"/>
      <use xlink:href="#p" x="30"/>
      <path d="M-7-11H-3V-6H1Q6-6 6-2V6H2V-1Q2-3 0-3H-3V6H-7Z"/>
    </g>""",
    "Lua": """
    <circle r="26" fill="none" stroke="currentColor" stroke-dasharray="4 3" stroke-width="1.5"/>
    <circle r="21"/><circle cx="9" cy="-9" r="6.8" fill="var(--cut)"/>
    <circle cx="21" cy="-21" r="6.8" stroke="var(--cut)" stroke-width="2"/>""",
}


def mark(name, x, y, scale, color, background):
    # A configured language without a dedicated mark still gets its label.
    shape = MARKS.get(name)
    if shape is None:
        shape = f'<text y="10" text-anchor="middle" font-size="32" font-weight="700">{escape(name[:2])}</text>'
    return (
        f'<g transform="translate({x} {y}) scale({scale})" '
        f'style="--cut:{background};color:{color}" fill="currentColor">{shape}</g>'
    )
