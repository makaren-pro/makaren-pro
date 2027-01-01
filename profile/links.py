"""The personal mark and linked organization pass."""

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


def _street(w, h, mobile, phase):
    # The same skyline continues into the masthead. The light from the
    # hanging street lamp moves with the fixture, above the static rooftops.
    scale = 0.62 if mobile else 1
    offset = w - 335 * scale
    angle = 3.8 * sin(phase * 2 * pi)
    return f"""
    <defs>
      <linearGradient id="distance">
        <stop stop-color="#0b0b0b"/><stop offset="1" stop-color="#0b0b0b" stop-opacity="0"/>
      </linearGradient>
      <linearGradient id="cone" x2="0" y2="1">
        <stop stop-color="#eee9d9" stop-opacity=".24"/>
        <stop offset="1" stop-color="#eee9d9" stop-opacity="0"/>
      </linearGradient>
    </defs>
    <g transform="translate({offset:.2f} {h - 122 * scale:.2f}) scale({scale})">
        <path d="M-25 122V116H17V99H33V91H47V96H56V87H78V99H99V68H133V87H157V62H169V49H181V62H190V91H203V82H246V61H261V73H277V50H294V32H311V48H345V122Z" fill="#222221"/>
        <path d="M-10 122V113H80V109H101V96H156V81H163V75H181V81H200V89H232V77H278V84H299V51H345V122Z" fill="#141413"/>
        <path d="M106 78h5m5 0h5m-15 9h5m54 2h6m-6 10h6m6 0h6m-6 10h6m58-22h5m4 0h5m4 0h5m-14 8h5m56-34h6m6 0h6m-18 9h6m-6 18h6" stroke="#484842" stroke-width="4"/>
        <g fill="none" stroke="#444441" stroke-width="1.25">
          <path d="M-105-50Q52 44 216 22Q302 58 436 4M-85-60Q52 29 216 22Q287 46 441-6"/>
          <path d="M-94-48Q23 70 245 24Q314 47 442 23"/>
        </g>
        <path d="M223 9H230L247 122H236ZM202 21L257 16V21L203 26Z" fill="#393937"/>
        <path d="M210 16v9M239 14v8M248 14v8" stroke="#474743" stroke-width="4"/>
        <g transform="translate(106 38) rotate({angle:.2f})">
          <path d="M0 0V12" stroke="#777770" stroke-width="2"/>
          <path d="M-10 17H10L52 90H-52Z" fill="url(#cone)"/>
          <path d="M-13 18 -6 11H6L13 18Z" fill="#8a8980"/>
          <path d="M-9 18H9Q0 24-9 18" fill="#edeadf"/>
        </g>
        <rect x="-104" y="-75" width="157" height="210" fill="url(#distance)"/>
    </g>"""


def masthead(identity, mobile, phase=0):
    w, h = (500, 128) if mobile else (1000, 122)
    name = identity["handle"].upper()
    role = identity["focus"]
    place = identity["location"]
    label_x = 98 if mobile else 134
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
    <g clip-path="url(#frame)">{_street(w, h, mobile, phase)}</g>
    {image("hood", 16 if mobile else 21, 8 if mobile else 9, 74 if mobile else 104)}
    {text(label_x, 64 if mobile else 84, name, 43 if mobile else 55, "#ffffff", family="Anton", space=0.7, limit=204 if mobile else 239)}
    {subtitle}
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
