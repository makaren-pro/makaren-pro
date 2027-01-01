"""Two clickable ends of the profile: the personal mark and organization pass."""

from math import cos, pi, sin

from .drawing import (
    ARROW,
    BLACK,
    MUTED,
    PAPER,
    TEXT,
    card,
    image,
    mono,
    rect,
    svg,
    text,
    title,
)


def _ticket(mobile):
    """The cut and perforation echo the organization pass below the skyline."""
    x, y, scale = (24, 31, 0.77) if mobile else (32, 40, 1.04)
    return f"""
    <g id="code-pass" transform="translate({x} {y}) scale({scale}) rotate(-12 39 22)">
      <path fill="{TEXT}" d="M4 0H54a4 4 0 0 0 8 0H74Q78 0 78 4V17a6 6 0 0 0 0 12V42Q78 46 74 46H62a4 4 0 0 0-8 0H4Q0 46 0 42V29a6 6 0 0 0 0-12V4Q0 0 4 0Z"/>
      <path d="M58 7V39" stroke="{BLACK}" stroke-width="2.4" stroke-dasharray="4.6 4.6"/>
      <path d="M21.5 13.5 11 23 21.5 32.5M40.5 13.5 51 23 40.5 32.5M37 9 25 37" fill="none" stroke="{BLACK}" stroke-width="4.8" stroke-linejoin="miter"/>
    </g>"""


def _wires(w, h):
    return f"""
    <g transform="translate({w - 270} 0)">
      <g fill="none" stroke="#363635" stroke-width="1.25">
        <path d="M-218 -50Q-9 96 120 18T480 27M-225-48Q-12 72 120 18Q242 76 380 20"/>
        <path d="M-228-50Q-17 86 143 21Q209 59 361-4"/>
      </g>
      <path d="M133 10H140L159 {h}H149ZM110 19L163 13V18L111 25Z" fill="#30302d"/>
      <path d="M119 14v10M152 12v8M128 13v10" stroke="#393936" stroke-width="4"/>
      <path d="M3 {h}v-14h28v-11h14v11h10V91h43v-7h34v11h22V79h50V53h20V41h17v24h30V{h}Z" fill="#1e1e1d"/>
    </g>"""


def masthead(identity, mobile, phase=0):
    w, h = (500, 128) if mobile else (1000, 122)
    site = identity["site"]
    name = identity["handle"].upper()
    role = identity["focus"]
    place = identity["location"]
    label_x = 98 if mobile else 134
    site_x = w - (174 if mobile else 206)
    site_y = 46 if mobile else 61
    nudge = 3 * max(0, sin(phase * 2 * pi)) ** 3
    subtitle = (
        text(24, 105, f"{role}  ·  {place}", 19, "#cccac3")
        if mobile
        else f"""
          <path d="M396 34V88" stroke="#353532"/>
          {text(426, 58, role, 23, TEXT, weight=600)}
          {mono(427, 85, place.upper(), 15, MUTED, space=1.5)}
        """
    )
    return svg(
        w,
        h,
        name,
        f"""
    <defs><clipPath id="frame">{rect(1, 1, w - 2, h - 2, "white", 9)}</clipPath></defs>
    {card(w, h, "#0b0b0b")}
    <g clip-path="url(#frame)">{_wires(w, h) if not mobile else ""}</g>
    {_ticket(mobile)}
    {text(label_x, 64 if mobile else 84, name, 43 if mobile else 55, "#ffffff", family="Anton", space=0.7, limit=204 if mobile else 239)}
    {subtitle}
    <g transform="translate({site_x} {site_y})">
       {rect(0, -22, 151 if mobile else 176, 44, BLACK, 5, "#5e5e59")}
       {text(15, 6, site, 16 if mobile else 18, TEXT, weight=560)}
       <g transform="translate({(129 if mobile else 151) + nudge:.2f} {-nudge:.2f}) scale(.8)" color="{TEXT}">{ARROW}</g>
    </g>
    """,
    )


def _watermark(width, height):
    return (
        '<g fill="none" stroke="#22221e" stroke-width="1.1" opacity=".095">'
        + "".join(
            f'<path d="M-15 {height * 0.72 + i * 3:.1f} C{width * 0.27:.1f} {-height * 0.65 + i * 4:.1f} {width * 0.51:.1f} {height * 2 - i * 9:.1f} {width + 15} {height * 0.22 + i * 3:.1f}"/>'
            for i in range(16)
        )
        + "</g>"
    )


def univer(org, mobile, phase=0):
    w, h = (500, 107) if mobile else (1000, 104)
    cut = w - (82 if mobile else 168)
    label_x = 104 if mobile else 122
    outline = f"M10 0H{cut - 7}a7 7 0 0 0 14 0H{w - 10}q10 0 10 10V{h - 10}q0 10-10 10H{cut + 7}a7 7 0 0 0-14 0H10Q0 {h} 0 {h - 10}V10Q0 0 10 0Z"
    offset = 4 * (1 - cos(2 * pi * phase))
    return svg(
        w,
        h,
        org["name"],
        f"""
    <defs><clipPath id="pass"><path d="{outline}"/></clipPath></defs>
    <g clip-path="url(#pass)">
      <path d="{outline}" fill="{PAPER}"/>
      {_watermark(w, h)}
      <path d="M{cut} 12V{h - 12}" stroke="#85847c" stroke-dasharray="5 5" stroke-width="1.3"/>
    </g>
    {image("univer", 19 if mobile else 26, 20 if mobile else 16, 68 if mobile else 72)}
    {title(label_x, 51 if mobile else 50, org["name"], 27 if mobile else 30, BLACK)}
    {text(label_x, 80 if mobile else 78, org["description"], 17 if mobile else 18, "#42423d")}
    {"" if mobile else mono(cut - 34, 58, "GITHUB ORGANIZATION", 15, "#393935", anchor="end", space=1.2)}
    <g transform="translate({(cut + w) / 2} {h / 2})">
       {rect(-25 if mobile else -56, -23, 50 if mobile else 112, 46, "#171715", 5)}
       {"" if mobile else text(-36, 6, "Open", 18, TEXT, weight=560)}
       <g transform="translate({(0 if mobile else 28) + offset * 0.42} {-offset * 0.42}) scale(.85)" color="{TEXT}">{ARROW}</g>
    </g>
    """,
    )
