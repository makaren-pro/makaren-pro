"""The activity skyline and its neighboring rooftop language sign."""

from .drawing import (
    BLACK,
    CARD,
    LINE,
    MUTED,
    PAPER,
    TEXT,
    card,
    mono,
    rect,
    svg,
    text,
    title,
)
from .marks import mark
from .skyline import by_month, horizon, legend, longest_streak, skyline

PULSE = "M1 14H7L12 3 19 25 24 11H31"
CODE = "M8 5 0 14 8 23M23 5 31 14 23 23M19 1 12 27"
LAYERS = "M1 7 13 1 25 7 13 13ZM1 13 13 19 25 13M1 19 13 25 25 19"
STRIPES = '<path d="M0 0h4l4-8H4ZM7 0h4l4-8h-4ZM14 0h4l4-8h-4Z"/>'


def _heading(x, y, w, label, icon):
    return f"""
    <path d="{icon}" transform="translate({x} {y - 22}) scale(.83)" fill="none" stroke="{TEXT}" stroke-width="2.6" stroke-linejoin="round"/>
    {title(x + 38, y, label, 24)}
    {rect(x, y + 17, w - 2 * x, 1, LINE)}
    """


def activity(days, metrics, w, h, index, fade, mobile):
    groups = by_month(days)
    active = index % len(groups)
    selected = groups[active]
    streak = longest_streak(days)
    stamp = (
        f"{metrics.start:%d %b %y} – {metrics.end:%d %b %y}"
        if mobile
        else f"{metrics.start:%d %b %Y} – {metrics.end:%d %b %Y}"
    ).upper()
    stats = (
        ("Contributions", f"{metrics.total_contributions:,}"),
        ("Active days", str(metrics.active_days)),
        ("Best streak", f"{streak} day" if streak == 1 else f"{streak} days"),
    )
    pieces = [
        card(w, h),
        _heading(23, 42, w, "GitHub activity", PULSE),
        mono(w - 23, 40, stamp, 14 if mobile else 15, anchor="end"),
    ]
    for pos, (label, value) in zip((0.0, 0.37, 0.71), stats):
        x = 24 + round((w - 48) * pos)
        pieces.append(text(x, 96, label, 17 if mobile else 18, MUTED))
        pieces.append(
            text(x - 1, 135, value, 34 if mobile else 37, weight=695, limit=w - x - 17)
        )
    pieces.append(skyline(groups, w, h - 78, active, fade))
    pieces.append(legend(selected, w, h - 78))
    pieces.append(rect(0.5, 0.5, w - 1, h - 1, "none", 9, LINE))
    return f'<g clip-path="url(#activity)">{"".join(pieces)}</g>'


def _billboard(w, language, opacity, mobile):
    # The sign is mounted on the roof. Its face switches with the highlighted row.
    x = w - (245 if mobile else 186)
    y = 105
    width = 201 if mobile else 164
    height = 133 if mobile else 117
    center = width / 2
    sign = mark(language, center, height / 2, 1.3 if mobile else 1.15, TEXT, "#101010")
    braces = []
    for post in (22, width - 22):
        braces.append(rect(post - 3, height, 6, 104, "#0b0b0b"))
        braces.append(rect(post + 1, height, 1, 104, "#474743"))
    return f"""
    <g transform="translate({x} {y})">
      <path d="M22 {height}L{width - 22} {height + 63}M22 {height + 63}L{width - 22} {height}" stroke="#0a0a09" stroke-width="4"/>
      <path d="M0 {height + 37}H{width}M0 {height + 67}H{width}" stroke="#080808" stroke-width="4"/>
      {"".join(braces)}
      {rect(-4, -3, width + 8, height + 8, "#10100f", 3, "#454542")}
      {rect(1, 1, width - 2, height - 2, "#101010", 2, "#7f7e76")}
      <path d="M-8 {height + 9}H{width + 8}" stroke="#080808" stroke-width="6"/>
      <g fill="#4a4a46">
        <path d="M26 0V-15H48V-12H29V0ZM{width - 26} 0V-15H{width - 48}V-12H{width - 29}V0Z"/>
        <path d="M37-15H56L59-9H34ZM{width - 37}-15H{width - 56}L{width - 59}-9H{width - 34}Z"/>
      </g>
      <g opacity="{opacity:.2f}">
        <path d="M36-9H57M{width - 36}-9H{width - 57}" stroke="{PAPER}" stroke-width="2"/>
        <path d="M36-9H57L87 50H3ZM{width - 36}-9H{width - 57}L{width - 87} 50H{width - 3}Z" fill="url(#beam)"/>
        {sign}
      </g>
    </g>
    """


def languages(items, w, h, active, opacity, mobile):
    inset = 23
    row_width = 177 if mobile else 142
    y0 = 75
    step = 41
    base = h - 42
    sign_x = 217 if mobile else 168
    pieces = [
        card(w, h),
        _heading(inset, 42, w, "Languages", CODE),
        rect(w - 56, 20, 33, 27, "#2b2b29", 5),
        mono(w - 39, 39, str(len(items)), 16, TEXT, anchor="middle"),
    ]
    pieces.append(f"""
    <defs>
      <linearGradient id="beam" x2="0" y2="1"><stop stop-color="#f8f6dd" stop-opacity=".16"/><stop offset="1" stop-color="#f8f6dd" stop-opacity="0"/></linearGradient>
      <linearGradient id="dim"><stop stop-color="{CARD}"/><stop offset="1" stop-color="{CARD}" stop-opacity="0"/></linearGradient>
    </defs>
    <g transform="translate({sign_x} 0)">
        {horizon(w - sign_x, h)}
        <path d="M0 {base + 22}H40V{base + 11}H82V{base - 36}H{w - sign_x}V{h}H0Z" fill="#101010"/>
    </g>
    {_billboard(w, items[active], opacity, mobile)}
    <path d="M{sign_x} {h}L{sign_x + 25} {base - 37}H{w + 3}V{h}Z" fill="#0c0c0c"/>
    <path d="M{sign_x + 26} {base - 36}H{w}" stroke="#44443f" stroke-width="2.5"/>
    <g transform="translate({w - 57} {base - 28})" stroke="#212120" fill="none">
      <path d="M0 0H44V24H0Z M4 5H40M4 10H40M4 15H40M4 20H40"/>
      <path d="M-21 -12v90M-31 -12v90M-31 -7h10M-31 2h10M-31 11h10M-31 20h10M-31 29h10M-31 38h10M-31 47h10M-31 56h10M-31 65h10" stroke-width="2"/>
    </g>
    <rect x="{sign_x - 1}" y="66" width="56" height="{h - 66}" fill="url(#dim)"/>
    """)
    for i, name in enumerate(items):
        y = y0 + step * i
        selected = i == active
        if selected:
            pieces.append(rect(inset - 5, y, row_width, 36, "#f2f0e9", 5))
            pieces.append(
                f'<g transform="translate({inset + row_width - 38} {y + 22})" fill="#6b6b66">{STRIPES}</g>'
            )
        pieces.append(
            text(
                inset + 7,
                y + 25,
                name,
                19 if mobile else 18,
                BLACK if selected else "#d2d1ca",
                weight=640 if selected else 500,
                limit=row_width - 48,
            )
        )
    pieces.append(rect(0.5, 0.5, w - 1, h - 1, "none", 9, LINE))
    return f'<g data-language="{items[active]}" clip-path="url(#languages)">{"".join(pieces)}</g>'


TOOLS = (
    ("App stack", "frameworks"),
    ("Databases", "data"),
    ("Tools & OS", "platform"),
)


def toolkit(skills, w, index, mobile):
    name, key = TOOLS[index % len(TOOLS)]
    tool_list = "   ·   ".join(skills[key])
    position = "".join(
        f'<path d="M{w - 58 + 10 * i} 28l4-9h5l-4 9Z" fill="{TEXT if i == index % len(TOOLS) else "#4b4b47"}"/>'
        for i in range(3)
    )
    return (
        f"""
      {rect(0, 0, w, 48, BLACK, 7)}
      <path transform="translate(21 13) scale(.8)" d="{LAYERS}" fill="none" stroke="{MUTED}" stroke-width="2.3" stroke-linejoin="round"/>
      {position}
      {mono(57, 30, name.upper(), 14, MUTED, space=1)}
      {text(200, 30, tool_list, 17, TEXT, limit=w - 222)}
    """
        if not mobile
        else f"""
      {rect(0, 0, w, 80, BLACK, 7)}
      <path transform="translate(21 12) scale(.7)" d="{LAYERS}" fill="none" stroke="{MUTED}" stroke-width="2.3" stroke-linejoin="round"/>
      {position}
      {mono(51, 27, name.upper(), 15, MUTED, space=1)}
      {text(20, 61, "  ·  ".join(skills[key]), 19, TEXT, limit=w - 40)}
    """
    )


def overview(
    skills, days, metrics, mobile, month=0, language=0, tools=0, fade=0, light=1
):
    w = 500 if mobile else 1000
    h = 374
    left = 500 if mobile else 620
    gap = 14
    right = 500 if mobile else w - left - gap
    x, y = (0, h + gap) if mobile else (left + gap, 0)
    bottom = h + y + 10
    return svg(
        w,
        bottom + (80 if mobile else 48),
        "GitHub activity and languages",
        f"""
    <defs>
      <clipPath id="activity">{rect(0, 0, left, h, "white", 9)}</clipPath>
      <clipPath id="languages">{rect(0, 0, right, h, "white", 9)}</clipPath>
    </defs>
    {activity(days, metrics, left, h, month, fade, mobile)}
    <g transform="translate({x} {y})">
    {languages(skills["languages"], right, h, language, light, mobile)}
    </g>
    <g transform="translate(0 {bottom})">{toolkit(skills, w, tools, mobile)}</g>
    """,
    )
