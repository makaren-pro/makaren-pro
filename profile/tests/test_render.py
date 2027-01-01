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
from profile.links import univer
from profile.press import FRAMES, PROGRAMS, note, press
from profile.render import scenes
from xml.etree import ElementTree as ET

from PIL import Image


def calendar(count=0):
    end = date(2026, 12, 31)
    days = normalize_days([{"date": end, "contributionCount": count}], end)
    weeks = aggregate_weeks(days)
    return weeks, compute_metrics(days, weeks)


class PrintTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(DEFAULT_CONFIG)
        self.weeks, self.metrics = calendar(1539)

    def test_profile_links_and_variants(self):
        markup = render_readme(self.config)
        self.assertEqual(README.read_text(encoding="utf-8"), markup)
        self.assertEqual(3, markup.count("<picture>"))
        self.assertEqual(
            ["https://makaren.pro", "https://github.com/UNIVER-Project"],
            re.findall(r'<a href="([^"]+)"', markup),
        )
        self.assertNotIn("connected_systems", self.config)
        self.assertNotRegex(markup.lower(), r"godear|crawlforge|agentkeep")
        for program in PROGRAMS:
            self.assertIn(program, markup)
        names = {
            url.split("/")[-1]
            for url in re.findall(r'(?:srcset|src)="([^"]+)"', markup)
        }
        expected = {
            name + "." + ext
            for name, _ in scenes(self.config, self.weeks, self.metrics)
            for ext in ("gif", "png")
        }
        self.assertEqual(names, expected)
        self.assertEqual(
            {p.name for p in (README.parent / "dist").iterdir() if p.is_file()},
            expected,
        )

    def test_calendar_refresh_only_renders_the_press(self):
        self.assertEqual(
            [name for name, _ in scenes(self.config, self.weeks, self.metrics, True)],
            ["press", "press-mobile"],
        )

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

    def test_all_seven_impressions_pair_code_and_paper(self):
        skills = self.config["capabilities"]
        for i, language in enumerate(skills["languages"]):
            with self.subTest(language=language):
                frame = press(skills, self.weeks, self.metrics, False, i)
                doc = ET.fromstring(frame)
                lines = doc.find(f'.//*[@data-language="{language}"]')
                code = "\n".join("".join(line.itertext()) for line in lines)
                self.assertEqual(PROGRAMS[language], code)
                feed = doc.find('.//*[@clip-path="url(#feed)"]')
                label, total = [
                    node.get("aria-label")
                    for node in feed[0].findall(".//*[@aria-label]")
                ]
                self.assertEqual((label, total), (language, "1,539"))
                self.assertIn('aria-label="1,539"', frame)

    def test_print_cycle_and_hold_time(self):
        name, frames = next(scenes(self.config, self.weeks, self.metrics, True))
        self.assertEqual("press", name)
        first, hold = next(frames)
        self.assertIn('data-language="Go"', first)
        self.assertGreaterEqual(hold, 2000)
        for _ in range(FRAMES - 1):
            moving, delay = next(frames)
            self.assertLess(delay, hold)
            self.assertNotEqual(first, moving)
        second, delay = next(frames)
        self.assertIn('data-language="Rust"', second)
        self.assertEqual(hold, delay)

    def test_note_encodes_52_real_weekly_values_without_fabricated_peak(self):
        for count in (0, 1, 1539):
            weeks, metrics = calendar(count)
            for mobile in (True, False):
                artwork = note(weeks, metrics, mobile)
                self.assertEqual(
                    [int(n) for n in re.findall('data-count="([0-9]+)"', artwork)],
                    [0] * 51 + [count],
                )
                self.assertEqual('fill="#a54327"' in artwork, bool(count))
                self.assertIn(f'aria-label="{count:,}"', artwork)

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
