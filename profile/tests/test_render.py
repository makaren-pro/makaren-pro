from __future__ import annotations

import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from profile.generate import (
    DEFAULT_CONFIG,
    README,
    load_config,
    render_readme,
    sync_readme,
)
from profile.github_data import aggregate_weeks, compute_metrics, normalize_days
from profile.marks import MARKS
from profile.render import THEMES, history, scenes
from xml.etree import ElementTree as ET


def calendar(count=0):
    end = date(2026, 12, 31)
    days = normalize_days([{"date": end, "contributionCount": count}], end)
    weeks = aggregate_weeks(days)
    return weeks, compute_metrics(days, weeks)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(DEFAULT_CONFIG)
        self.weeks, self.metrics = calendar(15)

    def test_all_variants_match_readme(self):
        markup = render_readme(self.config)
        self.assertEqual(markup, README.read_text(encoding="utf-8"))
        self.assertEqual(7, markup.count("<picture>"))
        self.assertEqual(7, len(re.findall(r'<img src="[^"]+\.gif"', markup)))
        sources = re.findall(r'(?:srcset|src)="([^"]+)"', markup)
        self.assertEqual(36, len(sources))
        for name, rest, frames in scenes(self.config, self.weeks, self.metrics):
            for ext in (".gif", ".svg"):
                self.assertIn(name + ext, [src.split("/")[-1] for src in sources])
            first, timeout = next(frames)
            self.assertEqual(first, rest)
            self.assertGreater(timeout, 0)
            self.assertNotEqual(first, next(frames)[0])
            self.assertNotIn("animation:", rest)
            root = ET.fromstring(rest)
            self.assertTrue(root.findtext("{*}title"))
            self.assertTrue(root.findtext("{*}desc"))
            ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
            self.assertEqual(len(ids), len(set(ids)))
            for node in root.iter():
                self.assertNotIn(
                    node.tag.split("}")[-1], {"script", "image", "foreignObject"}
                )
                for key, value in node.attrib.items():
                    if key.endswith("href"):
                        self.assertTrue(value.startswith("#"))
                        self.assertIn(value[1:], ids)

    def test_all_languages_are_visible_with_custom_marks(self):
        languages = self.config["capabilities"]["languages"]
        self.assertEqual(set(languages), set(MARKS))
        self.assertTrue(
            {"Go", "Rust", "Python", "C#", "JavaScript", "Lua", "PHP"} <= set(languages)
        )
        for name, rest, _ in scenes(self.config, self.weeks, self.metrics):
            if name.startswith("stack"):
                labels = [
                    node.text for node in ET.fromstring(rest).iterfind(".//{*}text")
                ]
                for language in languages:
                    self.assertIn(language, labels)

    def test_activity_only_generates_four_layouts_and_matches_weekly_data(self):
        items = list(scenes(self.config, self.weeks, self.metrics, activity_only=True))
        self.assertEqual(4, len(items))
        for name, rest, _ in items:
            self.assertTrue(name.startswith("activity-"))
            bars = ET.fromstring(rest).findall('.//*[@class="bar"]')
            self.assertEqual(52, len(bars))
            self.assertEqual(
                [0] * 51 + [15], [int(bar.get("data-count")) for bar in bars]
            )
            self.assertEqual(0, float(bars[0].get("height")))
            self.assertGreater(float(bars[-1].get("height")), 0)

    def test_empty_calendar_keeps_zero_height_bars(self):
        weeks, metrics = calendar()
        chart = history(weeks, metrics, THEMES["dark"], True)
        bars = ET.fromstring(chart).findall('.//*[@class="bar"]')
        self.assertEqual({0.0}, {float(bar.get("height")) for bar in bars})

    def test_each_chart_highlight_reports_the_selected_week(self):
        for name, _, frames in scenes(
            self.config, self.weeks, self.metrics, activity_only=True
        ):
            for source, delay in frames:
                self.assertGreaterEqual(delay, 1500)
                root = ET.fromstring(source)
                marks = root.findall('.//*[@class="bar"]')
                selected = [
                    i
                    for i, bar in enumerate(marks)
                    if bar.get("fill") in {t.accent for t in THEMES.values()}
                ]
                self.assertEqual(len(selected), 1)
                week = self.weeks[selected[0]]
                self.assertIn(f"{week.start:%d %b} – {week.end:%d %b}".upper(), source)
                self.assertIn(f"/  {week.total_contributions} contributions", source)

    def test_small_gif_round_trip(self):
        from profile.encode import gif_encoder
        from PIL import Image

        def frame(color):
            return f'<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50"><rect x="10" y="10" width="30" height="30" fill="{color}"/></svg>'

        with tempfile.TemporaryDirectory() as directory, gif_encoder() as encode:
            path = Path(directory) / "icon.gif"
            encode(path, [(frame("red"), 300), (frame("blue"), 400)])
            with Image.open(path) as gif:
                self.assertEqual((gif.n_frames, gif.info["loop"]), (2, 0))
                for i, expected in enumerate(((255, 0, 0, 255), (0, 0, 255, 255))):
                    gif.seek(i)
                    self.assertEqual(gif.info["duration"], 300 + i * 100)
                    rgba = gif.convert("RGBA")
                    self.assertEqual(rgba.getpixel((25, 25)), expected)
                    self.assertEqual(rgba.getpixel((0, 0))[3], 0)

    def test_links_and_idempotent_readme_sync(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "profile.json"
            readme = Path(directory) / "README.md"
            readme.write_text("", encoding="utf-8")
            self.config["connected_systems"].append(
                {
                    "name": "A & B",
                    "kind": "project",
                    "url": "https://example.org",
                    "description": "Example",
                    "id": "example",
                }
            )
            config.write_text(json.dumps(self.config), encoding="utf-8")
            self.assertFalse(sync_readme(config, readme, check=True))
            sync_readme(config, readme)
            self.assertTrue(sync_readme(config, readme, check=True))
            html = readme.read_text(encoding="utf-8")
            self.assertIn('href="https://makaren.pro"', html)
            self.assertIn('href="https://github.com/UNIVER-Project"', html)
            self.assertIn('href="https://example.org"', html)
            self.assertIn("A &amp; B", html)
            self.assertIn("ticket-example-mobile.gif", html)

    def test_committed_stills_match_static_sections(self):
        for name, rest, _ in scenes(self.config, self.weeks, self.metrics):
            if not name.startswith("activity"):
                path = README.parent / "dist" / (name + ".svg")
                self.assertEqual(rest, path.read_text(encoding="utf-8"))
