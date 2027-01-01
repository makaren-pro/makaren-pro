"""A single print cycle, from seven equivalent sums to the engraved year."""

import json
import re
from functools import cache
from html import escape
from pathlib import Path

from .drawing import (
    GOLD,
    INK,
    LINE,
    PAPER,
    border,
    image,
    lettering,
    rosette,
    svg,
    text,
    waves,
)

PROGRAMS = json.loads(
    Path(__file__).with_name("programs.json").read_text(encoding="utf-8")
)
TEAL = "#174c41"
DARK = "#122f2a"
FRAMES = 12


# Coordinates in the native 1402 x 1122 engraving. The flywheel is elliptical
# in projection, so rotate the crank in its own plane before projecting it.
@cache
def _drive():
    teeth = "".join(
        f'<path transform="rotate({i * 7.5})" d="M-9-197V-214H9V-197Z"/>'
        for i in range(48)
    )
    return f"""
    <defs>
      <radialGradient id="iron">
        <stop stop-color="#685743"/><stop offset=".48" stop-color="#191611"/>
        <stop offset="1" stop-color="#060706"/>
      </radialGradient>
      <radialGradient id="pin" cx=".28" cy=".2" r=".8">
        <stop stop-color="#fff3c9"/><stop offset=".36" stop-color="#c59a52"/>
        <stop offset=".65" stop-color="#54391a"/><stop offset="1" stop-color="#e7ad61"/>
      </radialGradient>
      <linearGradient id="spoke">
        <stop stop-color="#070605"/><stop offset=".15" stop-color="#544938"/><stop offset=".35" stop-color="#181611"/>
        <stop offset=".79" stop-color="#12100e"/><stop offset=".94" stop-color="#97805b"/><stop offset="1" stop-color="#fff0ca"/>
      </linearGradient>
      <g id="cog">
        <g fill="#c38f4d">{teeth}</g>
        <circle r="192" fill="none" stroke="#674822" stroke-width="22"/>
        <circle r="196" fill="none" stroke="#ffca7e" stroke-width="4"/>
        <circle r="178" fill="none" stroke="#977540" stroke-width="5"/>
        <path d="M-180 0H180M0-180V180" stroke="#856233" stroke-width="26"/>
      </g>
      <g id="arm">
        <path d="M-49-33Q-28-145-33-221Q-33-265-73-295H73Q33-265 33-221Q28-145 49-33Z" fill="url(#spoke)" stroke="#060704" stroke-width="6"/>
        <path d="M-39-55Q-22-145-26-221Q-26-263-66-290M36-85Q30-157 32-226" fill="none" stroke="#bd9b67" stroke-width="2.5"/>
      </g>
    </defs>"""


def _wheel(phase):
    arms = "".join(
        f'<use xlink:href="#arm" transform="rotate({60 * i})"/>' for i in range(6)
    )
    bolts = "".join(
        f'<circle transform="rotate({60 * i})" cy="-265" r="7" fill="url(#pin)"/>'
        for i in range(6)
    )
    return f"""{_drive()}
    <g transform="translate(268 590) scale(.707 1)">
      <circle r="314" fill="url(#iron)" stroke="#302416" stroke-width="5"/>
      <use xlink:href="#cog" transform="translate(35 -25) rotate({-90 * phase:.3f})"/>
      <path d="M-192 0H280" stroke="#050505" stroke-width="38"/>
      <path d="M-192-9H280" stroke="#a38760" stroke-width="5"/>
      <g transform="rotate({phase * 60:.3f})">{arms}{bolts}</g>
      <circle r="311" fill="none" stroke="#1b1915" stroke-width="53"/>
      <circle r="311" fill="none" stroke="url(#hatch)" stroke-width="46"/>
      <circle r="286" fill="none" stroke="url(#gold)" stroke-width="5"/>
      <circle r="294" fill="none" stroke="#917751" stroke-width="2"/>
      <circle r="337" fill="none" stroke="#9e845c" stroke-width="3"/>
      <circle r="109" fill="#14110d" stroke="#776851" stroke-width="5"/>
      <circle r="91" fill="url(#gold)" stroke="#0a0805" stroke-width="4"/>
      <circle cx="-10" r="78" fill="url(#pin)" stroke="#382718" stroke-width="5"/>
      <circle cx="-18" r="58" fill="#6a4724" stroke="#fdd287" stroke-width="3"/>
      <circle cx="-30" r="41" fill="url(#pin)" stroke="#372308" stroke-width="6"/>
    </g>"""


def _impression(language, total):
    return f"""
       <rect x="4" y="4" width="292" height="191" rx="8" fill="none" stroke="#79562a" stroke-width="4"/>
       <rect x="11" y="11" width="278" height="177" fill="none" stroke="#79562a" stroke-width="2"/>
       {rosette(150, 100, 124, 81, TEAL, 30, 0.23)}
       {lettering(language, 150, 33, 40, TEAL, center=True, width=min(214, len(language) * 33 + 36))}
       <path d="M48 95H252" stroke="#805d32" stroke-width="2"/>
       {lettering(total, 150, 112, 47, DARK, width=195, center=True)}
    """


def machine(x, y, width, language, next_language, total, phase):
    # The paper runs through a fixed window on the platen. The trailing edge
    # of one impression and the leading edge of the next are on the same roll.
    feed = round(236 * phase, 2)
    return f"""
    <g transform="translate({x} {y}) scale({width / 1402:.6f})">
      <defs><clipPath id="feed"><path d="M0-7H300V209H0Z"/></clipPath></defs>
      {image("press", 0, 0, 1402, 1122)}
      {_wheel(phase)}
      <g transform="matrix(1 -.102 .785 1.06 805 683)" clip-path="url(#feed)">
        <g transform="translate(0 {feed})">{_impression(language, total)}</g>
        <g transform="translate(0 {feed - 236})">{_impression(next_language, total)}</g>
      </g>
    </g>"""


def _code(language, x, y):
    # Display only the relevant fragment. The collection is the GitHub
    # calendar's 365 integer counts, passed as days ($days for PHP).
    lines = PROGRAMS[language].splitlines()
    result = []
    for i, line in enumerate(lines):
        tokens = re.split(r"(\$?\w+)", line)
        highlighted = []
        for token in tokens:
            color = PAPER
            if token in {
                "for",
                "let",
                "int",
                "const",
                "end",
                "do",
                "local",
                "range",
                "in",
                "u32",
            }:
                color = GOLD
            elif token in {"days", "$days"}:
                color = "#93d5c6"
            elif token in {"Sum", "sum", "array_sum", "reduce", "ipairs", "iter"}:
                color = "#ffc891"
            highlighted.append(f'<tspan fill="{color}">{escape(token)}</tspan>')
        result.append(
            f'<text class="mono" x="{x}" y="{y + i * 26}" xml:space="preserve" font-size="21">{"".join(highlighted)}</text>'
        )
    return '<g data-language="' + language + '">' + "".join(result) + "</g>"


def typecase(languages, index, phase, mobile):
    """Two lines of movable metal type, set in a common composing stick."""
    x = 39
    y = 133 if not mobile else 127
    length = 428 if not mobile else 442
    parts = []
    for row, group in enumerate((languages[:4], languages[4:])):
        total = sum(len(label) + 4 for label in group)
        offset = x
        for label in group:
            w = length * (len(label) + 4) / total
            selected = label == languages[index]
            dy = round(4 * abs(2 * phase - 1)) if selected else 0
            keyfill = "url(#gold)" if selected else "url(#metal)"
            edge = "#fdd389" if selected else "#665741"
            fg = INK if selected else PAPER
            width = w - 5
            parts.append(f"""<g transform="translate({offset:.2f} {y + row * 49 + dy})">
            <rect y="{6 - dy}" width="{width:.2f}" height="38" rx="3" fill="#070908" stroke="#4f4534"/>
            <rect width="{width:.2f}" height="38" rx="3" fill="{keyfill}" stroke="{edge}" stroke-width="1.4"/>
            <path d="M4 3H{width - 4:.2f}" stroke="{fg}" opacity=".24"/>
            {text(round(width / 2), 26, label, 20, fg, weight=700, anchor="middle")}
            </g>""")
            offset += w
    return "".join(parts)


def source(languages, index, phase, mobile):
    x = 39
    y = 49
    program = languages[index]
    caption = "365 DAYS   /   7 LANGUAGES"
    return f"""
    <defs>
      <linearGradient id="metal" x2="0" y2="1">
        <stop stop-color="#403e34"/><stop offset=".4" stop-color="#2a2a23"/><stop offset="1" stop-color="#191b17"/>
      </linearGradient>
    </defs>
    {text(x + 1, y, caption, 16, GOLD, mono=True, space=1.6)}
    {lettering("A year in code", x - 1, 65, 41, PAPER, width=376)}
    {typecase(languages, index, phase, mobile)}
    <path d="M{x + 1} 252V350" stroke="{LINE}" stroke-width="2"/>
    {_code(program, x + 18, 270 + (4 - len(PROGRAMS[program].splitlines())) * 12)}
    """


def _graph(weeks, peak, x, y, w, h):
    """Plot all 52 seven-day sums. Keep a linear scale and mark the true peak."""
    parts = []
    for i in range(3):
        parts.append(
            f'<path d="M{x} {y + h * i / 2:.2f}h{w}" stroke="{TEAL}" stroke-opacity=".4" stroke-dasharray="3 4"/>'
        )
    step = w / (len(weeks) - 1)
    points = []
    for i, week in enumerate(weeks):
        xi = x + i * step
        yi = y + h - h * week.total_contributions / max(1, peak.total_contributions)
        points.append(f"{xi:.2f},{yi:.2f}")
        parts.append(
            f'<path data-count="{week.total_contributions}" d="M{xi:.2f} {y + h}V{yi:.2f}" stroke="{TEAL}" stroke-opacity=".46" stroke-width="{step * 0.48:.2f}"/>'
        )
    parts.append(
        f'<polyline points="{" ".join(points)}" fill="none" stroke="{DARK}" stroke-width="2.6" stroke-linejoin="round"/>'
    )
    if peak.total_contributions:
        parts.append(
            f'<circle cx="{x + weeks.index(peak) * step:.2f}" cy="{y}" r="5" fill="#a54327" stroke="{PAPER}" stroke-width="2"/>'
        )
    return "".join(parts)


def _paper(w, h):
    return f"""
    <defs>
      <linearGradient id="paper" x2="1" y2=".6">
        <stop stop-color="#d4c29d"/><stop offset=".17" stop-color="#f8eecc"/>
        <stop offset=".63" stop-color="#f1e7c7"/><stop offset="1" stop-color="#c4cfb2"/>
      </linearGradient>
      <clipPath id="note"><rect width="{w}" height="{h}"/></clipPath>
    </defs>
    <g clip-path="url(#note)">
     <rect width="{w}" height="{h}" fill="url(#paper)"/>
     <g opacity=".17">{waves(w, h, TEAL, count=44)}</g>
     {rosette(w, h, 196, 190, TEAL, 54, 0.24)}
     {rosette(0, 0, 192, 180, TEAL, 56, 0.19)}
     {border(w, h, TEAL, 14)}
     <rect x="19" y="19" width="{w - 38}" height="{h - 38}" fill="none" stroke="{TEAL}" stroke-dasharray="1 3" stroke-width="2"/>
    </g>"""


def note(weeks, metrics, mobile):
    w, h = (520, 410) if mobile else (1000, 253)
    amount = f"{metrics.total_contributions:,}"
    cx = 260 if mobile else 211
    seal_y = 107 if mobile else 126
    top = 68 if mobile else 88
    label = "GITHUB CONTRIBUTIONS"
    period = f"{metrics.start:%d %b %Y} – {metrics.end:%d %b %Y}".upper()
    peak = metrics.peak_week
    px = 42 if mobile else 430
    pw = w - px - 42
    gy = 234 if mobile else 86
    gh = 79 if mobile else 78
    stats_y = h - 42
    return f"""
    {_paper(w, h)}
    {rosette(cx, seal_y, 170, 99, TEAL, 60, 0.27)}
    {rosette(cx, seal_y, 154, 85, "#9f6b2d", 43, 0.24)}
    {text(cx, top - 12, label, 16, DARK, mono=True, weight=700, space=1.5, anchor="middle")}
    {lettering(amount, cx + 2, top + 3, 72, "#c39553", width=270, center=True)}
    {lettering(amount, cx, top, 72, DARK, width=270, center=True)}
    {text(cx, top + 109, period, 16, DARK, mono=True, weight=700, anchor="middle")}
    {text(px, gy - 25, "WEEKLY ACTIVITY", 17, DARK, mono=True, weight=700, space=1.6)}
    {text(px + pw, gy - 25, f"{peak.start:%d %b} – {peak.end:%d %b}".upper() if peak.total_contributions else "52 WEEKS", 16, "#863a21", mono=True, weight=700, anchor="end")}
    {_graph(weeks, peak, px, gy, pw, gh)}
    {text(px, stats_y, f"{metrics.active_days} active days", 19, DARK, weight=700)}
    {text(px + pw, stats_y, f"Peak week   {peak.total_contributions:,}", 19, DARK, weight=700, anchor="end")}
    """


def stock(skills, w, mobile):
    """The remaining tools are printed as the colophon of the sheet."""
    x = 34 if mobile else 40
    labels = [
        ("Runtime & UI", "frameworks"),
        ("Databases", "data"),
        ("Tools & OS", "platform"),
    ]
    pieces = []
    for i, (label, key) in enumerate(labels):
        y = 33 + i * (60 if mobile else 32)
        pieces.append(text(x, y, label.upper(), 16, GOLD, mono=True, space=1.6))
        pieces.append(
            text(
                x if mobile else 248,
                y + 25 if mobile else y,
                "  ·  ".join(skills[key]),
                19 if mobile else 20,
                PAPER,
            )
        )
    return "".join(pieces)


def press(skills, weeks, metrics, mobile, index=1, phase=0):
    languages = skills["languages"]
    w, h = (520, 1300) if mobile else (1000, 765)
    note_y = 682 if mobile else 391
    footer_y = note_y + (410 if mobile else 253)
    x, y, width = (81, 368, 362) if mobile else (484, 21, 478)
    program = languages[index]
    following = languages[(index + 1) % len(languages)]
    amount = f"{metrics.total_contributions:,}"
    return svg(
        w,
        h,
        "A year in code",
        f"{program} · {amount} GitHub contributions in 365 days",
        f"""
    <rect width="{w}" height="{h}" fill="url(#hatch)" opacity=".14"/>
    {rosette(x + width / 2, y + width * 0.38, width * 0.63, width * 0.55, LINE, 66, 0.22)}
    {border(w, h, LINE)}
    {source(languages, (index + int(phase >= 0.5)) % len(languages), phase, mobile)}
    {machine(x, y, width, program, following, amount, phase)}
    <g transform="translate(0 {note_y})">{note(weeks, metrics, mobile)}</g>
    <g transform="translate(0 {footer_y})">{stock(skills, w, mobile)}</g>
    """,
    )
