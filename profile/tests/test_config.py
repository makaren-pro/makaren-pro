from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from profile.generate import DEFAULT_CONFIG, load_config, profile_asset_base
from profile.github_data import ContributionDataError
from profile.press import PROGRAMS


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.config = load_config(DEFAULT_CONFIG)

    def test_profile(self):
        self.assertEqual(
            self.config["organization"]["url"], "https://github.com/UNIVER-Project"
        )
        self.assertEqual(
            profile_asset_base(self.config),
            "https://raw.githubusercontent.com/makaren-pro/makaren-pro/profile-activity/",
        )
        self.assertEqual(set(self.config["capabilities"]["languages"]), set(PROGRAMS))
        self.assertEqual(
            set(PROGRAMS), {"Python", "C#", "Go", "Rust", "JavaScript", "Lua", "PHP"}
        )

    def assert_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profile.json"
            path.write_text(json.dumps(self.config), encoding="utf-8")
            with self.assertRaises(ContributionDataError):
                load_config(path)

    def test_missing_organization(self):
        del self.config["organization"]
        self.assert_rejected()

    def test_reject_unsafe_links(self):
        for section, key in (("organization", "url"), ("identity", "site_url")):
            for value in (
                "http://example.org",
                "https://user:pass@example.org",
                "javascript:alert(1)",
            ):
                with self.subTest(section=section, value=value):
                    self.config = load_config(DEFAULT_CONFIG)
                    self.config[section][key] = value
                    self.assert_rejected()

    def test_reject_missing_duplicate_or_unknown_program(self):
        for languages in (
            ["Go"],
            list(PROGRAMS) + ["C#"],
            list(PROGRAMS) + ["Unknown"],
        ):
            self.config["capabilities"]["languages"] = languages
            self.assert_rejected()
