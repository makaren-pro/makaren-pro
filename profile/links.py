"""Clickable identity and project rows, each rendered as its own README image."""

from math import cos, pi, sin

from .drawing import ARROW, GOLD, INK, PAPER, lettering, ornament, svg, text


def _globe(phase):
    meridians = "".join(
        f'<ellipse rx="{max(0.15, abs(cos(phase + i * pi / 4) * 16)):.2f}" ry="16"/>'
        for i in range(4)
    )
    return f"""<g stroke="currentColor" fill="none" stroke-width="1.45">
        <circle r="16"/>{meridians}
        <path d="M-16 0H16M-13-9Q0-6 13-9M-13 9Q0 6 13 9"/>
    </g>"""


def cover(identity, mobile, frame=0):
    w, h = (480, 142) if mobile else (1000, 136)
    name = identity["handle"]
    role = identity["role"]
    focus = identity["focus"]
    place = identity["location"]
    site = identity["site"]
    x, y = (278, 45) if mobile else (741, 68)
    details = (
        text(21, 113, f"{focus}  ·  {place}", 21, PAPER)
        if mobile
        else (
            '<path d="M335 31V105" stroke="#514d43" stroke-width="1.5"/>'
            + lettering(role, 370, 37, 25, PAPER)
            + text(370, 98, f"{focus}  ·  {place}", 21, "#ccc9be")
        )
    )
    return svg(
        w,
        h,
        name,
        f"{role} · {focus} · {place} · {site}",
        f"""
<defs>
 <clipPath id="crop"><rect width="{w}" height="{h}" rx="14"/></clipPath>
 <linearGradient id="wash" x1="0" x2="1"><stop stop-color="#0d0d0c"/><stop offset="1" stop-color="#1b1a16"/></linearGradient>
</defs>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="14" fill="url(#wash)" stroke="#4a483f" stroke-width="1.5"/>
<g clip-path="url(#crop)" opacity=".095">{ornament(w, h, GOLD, 21)}</g>
{lettering(name, 18 if mobile else 31, 23 if mobile else 39, 46 if mobile else 58, PAPER, brand=True, max_width=222 if mobile else 259)}
{details}
<g transform="translate({x} {y}) scale({0.8 if mobile else 1})">
  <rect y="-27" width="226" height="54" rx="7" fill="{PAPER}"/>
  <g transform="translate(30) rotate(-17)" color="{INK}">{_globe(frame * pi / 48)}</g>
  {text(55, 7, site, 20, INK, weight=700)}
  <g transform="translate(201)" color="{INK}">{ARROW}</g>
</g>
""",
    )


def _illustration(key, phase):
    if key == "godear":
        waves = []
        for i in range(13):
            height = 3 + 18 * sin(i * pi / 12) ** 2 * (
                0.64 + 0.36 * sin(phase + i * 1.67)
            )
            waves.append(f"M{i * 4.5 - 27} {-height:.2f}V{height:.2f}")
        return f'<path d="{"".join(waves)}" stroke-width="3"/>'
    if key == "agentkeep":
        # A wake indicator traces the power symbol inside the laptop.
        return f"""
        <rect x="-24" y="-18" width="48" height="33" rx="4"/>
        <path d="M-29 17H29L25 21H-25ZM0-11V-2"/>
        <path d="M-5-8A9 9 0 1 0 5-8" opacity=".34"/>
        <path d="M-5-8A9 9 0 1 0 5-8" pathLength="100" stroke-dasharray="72 28" stroke-dashoffset="{-phase * 50 / pi:.2f}"/>
        """
    if key == "crawlforge":
        return f"""
        <rect x="-20" y="-22" width="32" height="42" rx="3"/>
        <path d="M-13-13H5M-13-6H5M-13 1H-6M-13 8H-8"/>
        <g transform="translate({9 + cos(phase) * 5:.2f} {6 + sin(phase) * 5:.2f})">
          <circle r="10" fill="{INK}"/><path d="M7 7 15 15" stroke-width="4"/>
        </g>"""
    # Three members of the GitHub organization, connected by a moving highlight.
    return f"""
    <path d="M-19 9 0-13 19 9" opacity=".45"/>
    <path d="M-19 9 0-13 19 9" pathLength="100" stroke-dasharray="32 68" stroke-dashoffset="{-phase * 50 / pi:.2f}"/>
    <g fill="#e9e7da"><circle cx="-19" cy="10" r="7"/><circle cy="-13" r="7"/><circle cx="19" cy="10" r="7"/></g>
    """


def ticket(system, mobile, frame=0):
    org = system["kind"] == "organization"
    title = system["name"]
    description = system["description"]
    w, h = (480, 112) if mobile else (1000, 94)
    ink, base, edge, accent = (
        (INK, "#e9e7da", "#aaa895", "#33332b") if org else (PAPER, INK, "#3d3c36", GOLD)
    )
    x, y = (54, 36) if mobile else (63, 47)
    texture = (
        f'<g opacity=".11" clip-path="url(#clip)">{ornament(w, h, INK)}</g>'
        if org
        else ""
    )
    if mobile:
        caption = text(21, 89, description, 18.5, ink)
        label = "ORG" if org else "REPO"
        caption += text(w - 77, 43, label, 15, accent, mono=True, space=1, anchor="end")
    else:
        caption = text(365, 54, description, 21, ink)
        if org:
            caption += text(
                w - 97, 53, "GITHUB ORG", 16, ink, mono=True, space=1, anchor="end"
            )
    return svg(
        w,
        h,
        title,
        description,
        f"""
<defs><clipPath id="clip"><rect width="{w}" height="{h}" rx="12"/></clipPath></defs>
<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="12" fill="{base}" stroke="{edge}" stroke-width="1.5"/>
{texture}
<g transform="translate({x} {y}) scale({0.8 if mobile else 1})" stroke="{accent}" fill="none" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
 {_illustration(system["id"], frame * pi / 12)}
</g>
{lettering(title, 99 if mobile else 125, y - 12, 24, ink, max_width=219)}
{caption}
<path d="M{w - 64} 18V{55 if mobile else 76}" stroke="{edge}" stroke-width="1.5" stroke-dasharray="4 4"/>
<g transform="translate({w - 33} {y})" color="{ink}">{ARROW}</g>
""",
    )
