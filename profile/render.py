"""Compose the four profile sections and their narrow variants."""

from dataclasses import dataclass
from functools import partial
from math import ceil

from .drawing import (
    GOLD,
    INK,
    PAPER,
    lettering,
    svg,
    text,
)
from .encode import gif_encoder
from .marks import mark
from .links import cover, ticket


@dataclass(frozen=True)
class Palette:
    canvas: str
    card: str
    edge: str
    ink: str
    muted: str
    accent: str


THEMES = {
    "dark": Palette("#10100f", "#1a1a18", "#393935", PAPER, "#c2bfb4", GOLD),
    "light": Palette("#f7f6f1", "#ffffff", "#cdcac1", INK, "#54534e", "#93601c"),
}

PULSE = "M1 14H7L12 3 19 25 24 11H31"
CODE = "M8 5 0 14 8 23M23 5 31 14 23 23M19 1 12 27"
ROW_ICONS = {
    "frameworks": "M1 7 13 1 25 7 13 13ZM1 13 13 19 25 13M1 19 13 25 25 19",
    "data": "M2 6C2 0 24 0 24 6S2 12 2 6V20C2 26 24 26 24 20V6M2 13C2 19 24 19 24 13",
    "platform": "M2 3H24V19H2ZM8 24H18M13 20V24M7 8 10 11 7 14M13 14H18",
}
ROWS = {
    "frameworks": "Frameworks & tools",
    "data": "Databases",
    "platform": "Platforms",
}


def panel(w, h, colors):
    return f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="14" fill="{colors.canvas}" stroke="{colors.edge}" stroke-width="1.5"/>'


def heading(label, icon, colors, mobile):
    x = 20 if mobile else 31
    return (
        f'<path transform="translate({x} 23)" d="{icon}" fill="none" stroke="{colors.accent}" stroke-width="3" stroke-linejoin="round"/>'
        + lettering(label, x + 45, 24, 24, colors.ink)
    )


def stack(config, colors, mobile, frame=0):
    w = 480 if mobile else 1000
    pad = 20 if mobile else 30
    languages = config["languages"]
    columns = min(4 if mobile else 7, len(languages))
    lines = ceil(len(languages) / columns)
    top = 72 + lines * (111 if mobile else 120)
    row_h = 78 if mobile else 54
    h = top + row_h * len(ROWS) + 10
    parts = [panel(w, h, colors), heading("Tech stack", CODE, colors, mobile)]
    source = {
        "C#": "Program.cs",
        "Go": "main.go",
        "Rust": "main.rs",
        "Python": "main.py",
        "JavaScript": "index.js",
        "PHP": "index.php",
        "Lua": "main.lua",
    }
    active = (frame // 4 + 1) % len(languages)
    filename = source.get(languages[active], languages[active])
    parts.append(
        text(w - pad, 44, filename, 19, colors.accent, mono=True, anchor="end")
    )
    for i, lang in enumerate(languages):
        row, col = divmod(i, columns)
        n = min(columns, len(languages) - row * columns)
        step = (w - 2 * pad) / n
        cx = round(pad + (col + 0.5) * step)
        cy = 105 + 111 * row
        selected = i == active
        tint = colors.accent if selected else colors.ink
        if selected:
            half = 51 if mobile else 60
            length = round(2 * half * (1 - frame % 4 / 12))
            parts.append(
                f'<rect x="{cx - half}" y="{cy - 35}" width="{2 * half}" height="99" rx="9" fill="{colors.card}" stroke="{colors.edge}"/><path d="M{cx - length // 2} {cy + 64}h{length}" stroke="{colors.accent}" stroke-width="3"/>'
            )
        parts.append(
            mark(
                lang,
                cx,
                cy,
                0.80 if mobile else 0.88,
                tint,
                colors.card if selected else colors.canvas,
            )
        )
        parts.append(
            text(
                cx,
                cy + 52,
                lang,
                18 if mobile else 20,
                tint,
                weight=700,
                anchor="middle",
            )
        )
    for i, (key, label) in enumerate(ROWS.items()):
        y = top + i * row_h
        parts.append(
            f'<path d="M{pad} {y}H{w - pad}" stroke="{colors.edge}" stroke-width="1.5"/>'
        )
        parts.append(
            f'<path transform="translate({pad} {y + 14}) scale(.87)" d="{ROW_ICONS[key]}" stroke="{colors.accent}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
        )
        parts.append(text(pad + 36, y + 32, label, 19, colors.muted, weight=700))
        parts.append(
            text(
                pad if mobile else 289,
                y + 62 if mobile else y + 33,
                "   ·   ".join(config[key]),
                20 if mobile else 21,
                colors.ink,
            )
        )
    desc = ". ".join(", ".join(items) for items in config.values())
    return svg(w, h, "Tech stack", desc, "\n".join(parts))


def _date(d):
    return d.strftime("%d %b %Y").upper()


def history(weeks, metrics, colors, mobile, frame=-1):
    w, h = (480, 333) if mobile else (1000, 330)
    pad = 20 if mobile else 31
    span = f"{_date(metrics.start)} – {_date(metrics.end)}"
    parts = [panel(w, h, colors), heading("GitHub activity", PULSE, colors, mobile)]
    parts.append(
        text(
            pad if mobile else w - pad,
            79 if mobile else 44,
            span,
            16 if mobile else 17,
            colors.muted,
            mono=True,
            anchor="start" if mobile else "end",
        )
    )
    stats = (
        ("Contributions", metrics.total_contributions),
        ("Active days", metrics.active_days),
        ("Peak week", metrics.peak_week.total_contributions),
    )
    gap = 9 if mobile else 15
    cy = 98 if mobile else 71
    card_w = (w - pad * 2 - 2 * gap) // 3
    for i, (label, value) in enumerate(stats):
        x = pad + i * (card_w + gap)
        inner = x + (12 if mobile else 20)
        parts.append(
            f'<rect x="{x}" y="{cy}" width="{card_w}" height="90" rx="9" fill="{colors.card}" stroke="{colors.edge}" stroke-width="1.5"/>'
        )
        if not mobile:
            parts.append(
                _stat_detail(i, metrics, weeks, colors, x + card_w - 57, cy + 45)
            )
        parts.append(text(inner, cy + 29, label, 16 if mobile else 19, colors.muted))
        parts.append(
            text(
                inner,
                cy + 72,
                f"{value:,}",
                31 if mobile else 37,
                colors.accent if i == 2 else colors.ink,
                weight=700,
            )
        )

    peak = metrics.peak_week.total_contributions
    if frame == -1:
        frame = weeks.index(metrics.peak_week)
    base = h - 53
    height = base - cy - 109
    step = (w - 2 * pad) / len(weeks)
    for level in (0, 0.5, 1):
        parts.append(
            f'<path d="M{pad} {base - height * level}H{w - pad}" stroke="{colors.edge}" stroke-dasharray="4 4"/>'
        )
    for i, week in enumerate(weeks):
        amount = week.total_contributions
        bar = round(height * amount / max(peak, 1), 2)
        label = f"{_date(week.start)} – {_date(week.end)} · {amount}"
        color = colors.accent if i == frame else colors.muted
        parts.append(
            f'<rect class="bar" data-count="{amount}" x="{pad + i * step:.2f}" y="{base - bar:.2f}" width="{step * 0.77:.2f}" height="{bar}" rx="1.5" fill="{color}"><title>{label}</title></rect>'
        )
    focus = weeks[frame]
    x = pad + (frame + 0.38) * step
    parts.append(f'<path d="M{x - 5:.1f} {base + 6}h10l-5 6Z" fill="{colors.accent}"/>')
    selection = f"{focus.start:%d %b} – {focus.end:%d %b}".upper()
    count = focus.total_contributions
    unit = "contribution" if count == 1 else "contributions"
    parts.append(text(pad, h - 16, "52 WEEKS", 15, colors.muted, mono=True, space=1))
    parts.append(
        text(
            w - pad,
            h - 16,
            f"{selection}  /  {count:,} {unit}",
            16 if mobile else 18,
            colors.accent,
            mono=True,
            anchor="end",
        )
    )
    summary = ", ".join(f"{n} {label.lower()}" for label, n in stats[:2])
    return svg(
        w,
        h,
        "GitHub activity",
        f"{span}. {summary}. Peak week: {peak} contributions.",
        "\n".join(parts),
    )


def _stat_detail(index, metrics, weeks, colors, x, y):
    # The insets summarize the same calendar as the chart, with no sample data.
    if index == 0:
        cumulative = metrics.total_contributions - sum(
            week.total_contributions for week in weeks
        )
        points = []
        total = max(1, metrics.total_contributions)
        for i, week in enumerate(weeks):
            cumulative += week.total_contributions
            points.append(
                f"{x - 38 + i * 1.45:.1f},{y + 20 - 40 * cumulative / total:.1f}"
            )
        return f'<polyline points="{" ".join(points)}" stroke="{colors.accent}" stroke-width="2.5" fill="none"/>'
    if index == 1:
        pct = metrics.active_days / 365 * 100
        return (
            f'<circle cx="{x}" cy="{y}" r="29" fill="none" stroke="{colors.edge}" stroke-width="5"/><circle cx="{x}" cy="{y}" r="29" fill="none" stroke="{colors.accent}" pathLength="100" stroke-width="5" stroke-dasharray="{pct:.2f} 100" transform="rotate(-90 {x} {y})"/>'
            + text(x, y + 5, f"{pct:.0f}%", 16, colors.ink, weight=700, anchor="middle")
        )
    week = metrics.peak_week
    if not week.total_contributions:
        return ""
    return text(
        x,
        y - 5,
        week.start.strftime("%d %b").upper(),
        16,
        colors.muted,
        mono=True,
        anchor="middle",
    ) + text(
        x,
        y + 20,
        week.end.strftime("%d %b").upper(),
        16,
        colors.muted,
        mono=True,
        anchor="middle",
    )


def _highlights(plot, weeks, metrics):
    # Let readers see the peak, then step through the most recent eight weeks.
    peak = weeks.index(metrics.peak_week)
    yield plot(peak), 2800
    for i in range(len(weeks) - 8, len(weeks)):
        if i != peak or i not in (len(weeks) - 8, len(weeks) - 1):
            yield plot(i), 1700


def scenes(config, weeks, metrics, activity_only=False):
    for mobile in (False, True):
        suffix = "-mobile" if mobile else ""
        for theme, palette in THEMES.items():
            plot = partial(history, weeks, metrics, palette, mobile)
            yield (
                "activity-" + theme + suffix,
                plot(),
                _highlights(plot, weeks, metrics),
            )
            if not activity_only:
                languages = partial(stack, config["capabilities"], palette, mobile)
                count = len(config["capabilities"]["languages"])
                yield "stack-" + theme + suffix, languages(), _tabs(languages, count)
        if activity_only:
            continue
        banner = partial(cover, config["identity"], mobile)
        yield "cover" + suffix, banner(), _loop(banner)
        for system in config["connected_systems"]:
            project = partial(ticket, system, mobile)
            yield "ticket-" + system["id"] + suffix, project(), _loop(project)


def _tabs(render, count):
    for i in range(count * 4):
        yield render(i), 1650 if i % 4 == 0 else 70


def _loop(render):
    for i in range(24):
        yield render(i), 100


def render_all(output_dir, config, weeks, metrics, activity_only=False):
    assets = []
    with gif_encoder() as encode:
        for name, rest, frames in scenes(config, weeks, metrics, activity_only):
            still = output_dir / (name + ".svg")
            animation = output_dir / (name + ".gif")
            still.write_text(rest, encoding="utf-8", newline="\n")
            encode(animation, frames)
            assets.extend([still, animation])
    return assets
