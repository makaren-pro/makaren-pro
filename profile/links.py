"""Masthead and counterfoil. Both ends of the print are real links."""

from math import cos, pi, sin

from .drawing import (
    ARROW,
    GOLD,
    LINE,
    PAPER,
    border,
    image,
    lettering,
    rosette,
    svg,
    text,
    ticks,
    waves,
)


def masthead(identity, mobile, phase=0):
    w, h = (520, 132) if mobile else (1000, 123)
    name = identity["handle"].upper()
    role = identity["role"]
    place = identity["location"]
    site = identity["site"]
    x = 31 if mobile else 36
    y = 28 if mobile else 35
    length = 268 if mobile else 392
    cap = 38 if mobile else 51
    mark = lettering(name, x, y, cap, width=length, color="#fff")
    sheen = phase * 1.7 - 0.35
    caption = f"{identity['focus']}  ·  {place}"
    if mobile:
        details = text(x + 3, 103, caption, 20, PAPER)
    else:
        details = f"""
        <path d="M462 26V96" stroke="{LINE}" stroke-width="1.5"/>
        {lettering(role.upper(), 497, 34, 21, GOLD, sans=True, tracking=0.05)}
        {text(497, 88, caption, 19.5, PAPER)}
        """
    end = w - (57 if mobile else 72)
    baseline = 56 if mobile else 69
    return svg(
        w,
        h,
        name,
        f"{role} · {caption} · {site}",
        f"""
    <defs>
      <mask id="name">{mark}</mask>
      <linearGradient id="foil" gradientUnits="userSpaceOnUse" x1="{x - 9}" y1="0" x2="{x + length}" y2="65">
        <stop stop-color="#f8eaca"/>
        <stop offset="{max(0, min(1, sheen - 0.19)):.3f}" stop-color="#e6c286"/>
        <stop offset="{max(0, min(1, sheen)):.3f}" stop-color="#ffffff"/>
        <stop offset="{max(0, min(1, sheen + 0.19)):.3f}" stop-color="#f6dbac"/>
        <stop offset="1" stop-color="#f9eac9"/>
      </linearGradient>
      <pattern id="engrave" width="1" height="3" patternUnits="userSpaceOnUse">
        <path d="M0 0H1" stroke="#351f08" stroke-width="1.25"/>
      </pattern>
      <clipPath id="lower"><rect y="{y + cap * 0.52}" width="{w}" height="{cap}"/></clipPath>
    </defs>
    <g opacity=".105">{waves(w, h, GOLD, count=28)}</g>
    {rosette(0, 0, 125, 124, LINE, 38, 0.22)}
    {rosette(w, h, 140, 123, LINE, 38, 0.22)}
    {border(w, h, LINE)}
    <g transform="translate(2 3)">{lettering(name, x, y, cap, "#8c622d", width=length)}</g>
    <g mask="url(#name)"><rect width="{w}" height="{h}" fill="url(#foil)"/>
     <rect width="{w}" height="{h}" fill="url(#engrave)" clip-path="url(#lower)" opacity=".72"/>
    </g>
    {details}
    {text(end, baseline, site, 19 if mobile else 22, PAPER, weight=700, anchor="end")}
    <g transform="translate({end + 21} {baseline - 8}) scale(.83)" color="{GOLD}">{ARROW}</g>
    <path d="M{end - (111 if mobile else 127)} {baseline + 10}H{end + 30}" stroke="{GOLD}" stroke-width="1.4"/>
    """,
    )


def univer(org, mobile, phase=0):
    w, h = (520, 128) if mobile else (1000, 138)
    x, y = (76, 64) if mobile else (105, 69)
    title = org["name"].upper()
    label_x = 150 if mobile else 214
    radius = 44 if mobile else 49
    ink = "#cedcf4"
    a = 2 * pi * phase
    extra = (
        ""
        if mobile
        else f"""
        <path d="M684 25V113" stroke="#8eb2e1" stroke-dasharray="3 5"/>
        {text(720, 77, "GitHub organization", 20, ink)}
    """
    )
    return svg(
        w,
        h,
        title,
        org["description"],
        f"""
    <defs>
      <linearGradient id="blue"><stop stop-color="#111e2c"/><stop offset=".58" stop-color="#0d131b"/><stop offset="1" stop-color="#162230"/></linearGradient>
    </defs>
    <rect width="{w}" height="{h}" fill="url(#blue)"/>
    <g opacity=".105">{waves(w, h, "#9ebee9", count=25)}</g>
    {rosette(w, 0, 190, 170, "#768bb7", 48, 0.26)}
    {border(w, h, "#7888a1")}
    {extra}
    <g transform="translate({x} {y}) rotate({phase * 10:.3f})">{rosette(0, 0, radius * 1.58, radius * 1.58, "#95b3df", 36, 0.69)}</g>
    {ticks(x, y, radius + 4, 48, phase * 15, "#acc4e7")}
    {image("univer", x - radius, y - radius, radius * 2, radius * 2)}
    <circle cx="{x + (radius + 6) * cos(a):.2f}" cy="{y + (radius + 6) * sin(a):.2f}" r="2.8" fill="#ffffff"/>
    {lettering(title, label_x, 36 if mobile else 37, 26 if mobile else 32, PAPER, width=261 if mobile else 385)}
    {text(label_x + 1, 94 if mobile else 101, org["description"], 19 if mobile else 21, ink)}
    <g transform="translate({w - 52} {y}) scale(1.13)" color="{PAPER}">{ARROW}</g>
    """,
    )
