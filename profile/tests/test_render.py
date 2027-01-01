from __future__ import annotations

import hashlib
import re
import tempfile
import unittest
from base64 import b64decode
from datetime import date
from pathlib import Path
from profile.encode import gif_encoder
from profile.generate import (
    DEFAULT_CONFIG,
    README,
    load_config,
    render_readme,
    sync_readme,
)
from profile.github_data import aggregate_weeks, compute_metrics, normalize_days
from profile.links import masthead, univer
from profile.marks import MARKS
from profile.overview import TOOLS, overview
from profile.render import scenes, timeline
from profile.skyline import by_month, longest_streak
from xml.etree import ElementTree as ET

from PIL import Image


def calendar(count=0):
    end = date(2026, 12, 31)
    days = normalize_days([{"date": end, "contributionCount": count}], end)
    weeks = aggregate_weeks(days)
    return days, compute_metrics(days, weeks)


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(DEFAULT_CONFIG)
        self.days, self.metrics = calendar(1539)

    def test_profile_links_and_variants(self):
        markup = render_readme(self.config)
        self.assertEqual(README.read_text(encoding="utf-8"), markup)
        self.assertEqual(3, markup.count("<picture>"))
        self.assertEqual(
            ["https://github.com/UNIVER-Project"],
            re.findall(r'<a href="([^"]+)"', markup),
        )
        self.assertNotIn("connected_systems", self.config)
        self.assertNotIn("site_url", self.config["identity"])
        self.assertNotIn("site", self.config["identity"])
        self.assertNotRegex(markup.lower(), r"godear|crawlforge|agentkeep")
        for language in MARKS:
            self.assertIn(language, markup)
        names = {
            url.split("/")[-1]
            for url in re.findall(r'(?:srcset|src)="([^"]+)"', markup)
        }
        expected = {
            name + "." + ext
            for name, _ in scenes(self.config, self.days, self.metrics)
            for ext in ("gif", "png")
        }
        self.assertEqual(names, expected)
        self.assertEqual(
            {p.name for p in (README.parent / "dist").iterdir() if p.is_file()},
            expected,
        )

    def test_calendar_refresh_only_renders_the_overview(self):
        self.assertEqual(
            [name for name, _ in scenes(self.config, self.days, self.metrics, True)],
            ["overview", "overview-mobile"],
        )

    def test_header_has_no_link_or_site_caption(self):
        for mobile in (False, True):
            root = ET.fromstring(masthead(self.config["identity"], mobile))
            self.assertIsNone(root.find(".//{*}a"))
            mark = root.find(".//{*}image")
            uri = mark.attrib["{http://www.w3.org/1999/xlink}href"]
            self.assertEqual(
                b64decode(uri.split(",")[1]),
                (README.parent / "profile/art/hood.png").read_bytes(),
            )
            labels = [n.attrib["aria-label"] for n in root.findall(".//*[@aria-label]")]
            self.assertEqual(len(labels), 2 if mobile else 3)
            self.assertIn("MAKAREN", labels)

    def test_original_univer_crest_embedded_intact(self):
        for mobile in (True, False):
            doc = ET.fromstring(univer(self.config["organization"], mobile))
            image = doc.find(".//{*}image")
            href = image.attrib["{http://www.w3.org/1999/xlink}href"]
            self.assertTrue(href.startswith("data:image/png;base64,"))
            original = b64decode(href.split(",")[1])
            self.assertEqual(
                hashlib.sha256(original).hexdigest(),
                "27d902a9dc444549807407a25abd6acad7a28c94a6025f34d865912eabbaa3da",
            )

    def test_windows_match_every_date_even_during_a_crossfade(self):
        for end in (date(2024, 3, 1), date(2025, 12, 31), date(2027, 1, 1)):
            raw = [d.to_json() for d in normalize_days([], end)]
            for i, day in enumerate(raw):
                day["contributionCount"] = i % 3
            days = normalize_days(raw, end)
            metrics = compute_metrics(days, aggregate_weeks(days))
            expected = [
                (d.date.isoformat(), int(d.contribution_count > 0)) for d in days
            ]
            for mobile in (False, True):
                for fade in (0, 1):
                    root = ET.fromstring(
                        overview(
                            self.config["capabilities"],
                            days,
                            metrics,
                            mobile,
                            fade=fade,
                        )
                    )
                    windows = root.findall(".//*[@data-date]")
                    actual = [
                        (n.get("data-date"), int(n.get("data-lit"))) for n in windows
                    ]
                    self.assertEqual(expected, actual)
                    self.assertEqual(
                        len([n for n in windows if n.get("fill") != "#262624"]),
                        metrics.active_days,
                    )

    def test_calendar_grouping_keeps_the_two_partial_januaries_separate(self):
        days = normalize_days([], date(2027, 1, 1))
        months = by_month(days)
        self.assertEqual(len(months), 13)
        self.assertEqual([len(months[0]), len(months[-1])], [30, 1])
        self.assertEqual([d for month in months for d in month], days)

    def test_longest_streak_can_cross_year_boundaries(self):
        end = date(2027, 1, 2)
        days = normalize_days(
            [
                {"date": date, "contributionCount": 3}
                for date in (
                    "2026-10-24",
                    "2026-12-30",
                    "2026-12-31",
                    "2027-01-01",
                    "2027-01-02",
                )
            ],
            end,
        )
        self.assertEqual(longest_streak(days), 4)
        self.assertEqual(longest_streak(normalize_days([], end)), 0)

    def test_independent_animation_cycles_cover_all_data(self):
        skills = self.config["capabilities"]
        for end in (date(2027, 1, 1), date(2026, 12, 31)):
            groups = by_month(normalize_days([], end))
            steps = list(timeline(groups, skills["languages"]))
            for name, count in (
                ("language", 7),
                ("month", len(groups)),
                ("tools", len(TOOLS)),
            ):
                self.assertEqual({state[name] for state, _ in steps}, set(range(count)))
            self.assertTrue(all(delay > 0 and delay % 10 == 0 for _, delay in steps))
            self.assertEqual(sum(delay for _, delay in steps), 2400 * len(groups))
            self.assertEqual(skills["languages"][steps[0][0]["language"]], "Go")

    def test_every_language_is_legible_in_every_state(self):
        skills = self.config["capabilities"]
        for i, language in enumerate(skills["languages"]):
            root = ET.fromstring(
                overview(skills, self.days, self.metrics, False, language=i)
            )
            panel = root.find(".//*[@data-language]")
            self.assertEqual(panel.get("data-language"), language)
            labels = {n.get("aria-label") for n in panel.iter()}
            self.assertTrue(set(MARKS).issubset(labels))
            self.assertIn("1,539", {n.get("aria-label") for n in root.iter()})

    def test_sync_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "README.md"
            path.write_text("", encoding="utf-8")
            self.assertFalse(sync_readme(readme_path=path, check=True))
            sync_readme(readme_path=path)
            self.assertTrue(sync_readme(readme_path=path, check=True))

    def test_encoder_keeps_still_and_applies_incremental_changes(self):
        def frame(color):
            return f'<svg xmlns="http://www.w3.org/2000/svg" width="50" height="50"><rect x="10" y="10" width="30" height="30" fill="{color}"/></svg>'

        with tempfile.TemporaryDirectory() as directory, gif_encoder() as encode:
            gif_path = Path(directory) / "proof.gif"
            still = gif_path.with_suffix(".png")
            encode(
                gif_path,
                [(frame("red"), 300), (frame("red"), 100), (frame("blue"), 500)],
                still=still,
            )
            with Image.open(still) as png:
                self.assertEqual(png.getpixel((25, 25)), (255, 0, 0, 255))
            with Image.open(gif_path) as gif:
                self.assertEqual((gif.n_frames, gif.info["loop"]), (2, 0))
                for i, expected in enumerate(((255, 0, 0, 255), (0, 0, 255, 255))):
                    gif.seek(i)
                    self.assertEqual(gif.info["duration"], 400 + i * 100)
                    rgba = gif.convert("RGBA")
                    self.assertEqual(rgba.getpixel((25, 25)), expected)
                    self.assertEqual(rgba.getpixel((0, 0))[3], 0)
