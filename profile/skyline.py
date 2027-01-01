"""A calendar where each facade is one month and each window one day."""

from collections.abc import Sequence
from itertools import groupby
from math import ceil

from .drawing import MUTED, TEXT, mono, rect, text
from .github_data import ContributionDay

# Window columns change the roofline without changing the amount of data.
COLUMNS = (4, 3, 5, 4, 5, 3, 4, 5, 4, 3, 5, 4)


def by_month(days: Sequence[ContributionDay]):
    return [
        list(values)
        for _, values in groupby(days, key=lambda d: (d.date.year, d.date.month))
    ]


def longest_streak(days):
    return max(
        (
            len(list(group))
            for active, group in groupby(days, key=lambda d: d.contribution_count > 0)
            if active
        ),
        default=0,
    )


def horizon(w, baseline):
    """Low-contrast, unlit rooftops behind the calendar and the sign."""
    parts = []
    for layer, color in enumerate(("#393937", "#2b2b29")):
        x = -12
        i = 0
        while x < w:
            width = 14 + (i * 29 + layer * 7) % 27
            height = 16 + (i * 47 + layer * 31) % (96 - layer * 42)
            y = baseline - height
            parts.append(rect(x, y, width, height, color))
            parts.append(rect(x + width * 0.27, y - 5, width * 0.44, 6, color))
            if i % 4 == 0:
                parts.append(rect(x + width * 0.64, y - 18, 1.4, 18, color))
            x += width - 1
            i += 1
    return "".join(parts)


def rooftop(kind, x, y, width):
    """Rooftop shapes stay outside the window grid."""
    tower = """<path d="M-9-5V-20L0-25 9-20V-5ZM-7-7V0H-5V-7M5-7V0H7V-7"/>
      <path d="M-8-16H8M-8-9H8" stroke="#363635" stroke-width="1"/>"""
    antenna = '<path d="M0-24V0M-8-17H8M-5-21H5M-11-12H11" stroke="#0a0a09" stroke-width="1.7"/>'
    vents = '<path d="M-11 0V-7H-4V0M2 0V-4H12V0"/>'
    smokestack = '<path d="M-8 0V-14H-2V0M4 0V-6H13V0"/>'
    shape = (
        vents,
        antenna,
        smokestack,
        tower,
        "",
        vents,
        smokestack,
        antenna,
        tower,
        vents,
        antenna,
        smokestack,
    )[kind % 12]
    return (
        f'<g transform="translate({x + width / 2:.2f} {y})" fill="#0b0b0b">{shape}</g>'
    )


def _building(days, x, width, base, brightness):
    month = days[0].date.month - 1
    cols = COLUMNS[month]
    pitch = (width - 8) / cols
    rise = (10, 10, 10, 12, 11, 10, 12, 9, 10, 10, 10, 12)[month]
    top = base - 11 - ceil(len(days) / cols) * rise
    facade = "#0c0c0b" if month % 2 else "#10100f"
    parts = [
        rect(x, top, width, base - top, facade),
        rect(x - 1, top - 3, width + 2, 4, "#090909"),
        rect(x + 1, top + 3, width - 2, 1.3, "#2c2c2a"),
        rooftop(month, x, top - 3, width),
    ]
    for i, day in enumerate(days):
        row, col = divmod(i, cols)
        cx = x + 4 + pitch * (col + 0.5)
        cy = base - 10 - row * rise
        lit = day.contribution_count > 0
        # The highlight travels over the real lights. It never turns an
        # inactive day into a lit one, even for the short months at each end.
        fill = ("#b9b8ad", "#e2dfd3", "#fffef4")[brightness] if lit else "#262624"
        ww = min(5.1, pitch * 0.56)
        parts.append(
            f'<rect data-date="{day.date}" data-lit="{int(lit)}" x="{cx - ww / 2:.2f}" y="{cy - 6}" width="{ww:.2f}" height="6" rx=".45" fill="{fill}"/>'
        )
    return "".join(parts)


def skyline(groups, w, base, active, fade):
    buildings = []
    labels = []
    step = (w - 9) / len(groups)
    for i, month in enumerate(groups):
        x = 6 + i * step
        strength = (
            2 - fade if active == i else fade if (active + 1) % len(groups) == i else 0
        )
        buildings.append(_building(month, x, step - 3, base, strength))
        if i == active:
            labels.append(rect(x + 1, base, step - 5, 2, TEXT))
        label = month[0].date.strftime("%b").upper()
        labels.append(
            mono(
                round(x + (step - 3) / 2),
                base + 21,
                label,
                13 if w > 550 else 12,
                TEXT if strength else "#969690",
                anchor="middle",
            )
        )
    return f"""
    <defs>
      <linearGradient id="sky" x2="0" y2="1">
        <stop stop-color="#191918"/><stop offset="1" stop-color="#4a4945"/>
      </linearGradient>
    </defs>
    {rect(1, base - 147, w - 2, 147, "url(#sky)")}
    <g opacity=".7">{horizon(w, base)}</g>
    {"".join(buildings)}
    {rect(0, base, w, 29, "#0d0d0c")}
    {"".join(labels)}
    """


def legend(month, w, base):
    count = sum(d.contribution_count for d in month)
    label = month[0].date.strftime("%b %Y").upper()
    unit = "contribution" if count == 1 else "contributions"
    return (
        rect(22, base + 49, 7, 9, TEXT, 1)
        + text(
            40,
            base + 60,
            "1 lit window = 1 active day" if w > 550 else "1 active day",
            16,
            MUTED,
        )
        + mono(
            w - 22,
            base + 59,
            f"{label}  /  {count:,} {unit}",
            15,
            TEXT,
            anchor="end",
            limit=w - 285 if w > 550 else w - 192,
        )
    )
