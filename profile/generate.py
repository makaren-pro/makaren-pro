"""Command-line entry point for profile asset generation."""

from __future__ import annotations

import argparse
import json
import os
import re
import tempfile
from datetime import date
from html import escape
from pathlib import Path
from typing import Mapping
from urllib.parse import urlparse

from .github_data import (
    ContributionDataError,
    aggregate_weeks,
    compute_metrics,
    dump_contributions,
    fetch_contributions,
    load_contributions,
)
from .press import PROGRAMS
from .render import render_all

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = Path(__file__).with_name("config.json")
README = ROOT / "README.md"


def load_config(path: Path) -> dict[str, object]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContributionDataError(f"Unable to read profile config: {exc}") from exc

    if not isinstance(config, dict):
        raise ContributionDataError("Profile config must be a JSON object")
    identity = config.get("identity")
    capabilities = config.get("capabilities")
    org = config.get("organization")
    required_identity = {
        "handle",
        "github_username",
        "role",
        "focus",
        "location",
        "site",
        "site_url",
    }
    if not isinstance(identity, dict) or not required_identity.issubset(identity):
        raise ContributionDataError("Profile identity is incomplete")
    if not isinstance(capabilities, dict) or list(capabilities) != [
        "languages",
        "frameworks",
        "data",
        "platform",
    ]:
        raise ContributionDataError(
            "Capabilities must define languages, frameworks, data, and platform in order"
        )
    if not all(
        isinstance(items, list)
        and items
        and all(isinstance(item, str) and item.strip() for item in items)
        and len(items) == len(set(items))
        for items in capabilities.values()
    ):
        raise ContributionDataError(
            "Each category must list unique, non-empty technology names"
        )
    if not all(
        isinstance(identity[field], str) and identity[field]
        for field in required_identity
    ):
        raise ContributionDataError("Profile identity fields must be non-empty strings")
    _validate_https_url(str(identity["site_url"]), "Site")
    if not re.fullmatch(r"[a-zA-Z0-9-]+", identity["github_username"]):
        raise ContributionDataError("Invalid GitHub username")
    if set(capabilities["languages"]) != set(PROGRAMS):
        raise ContributionDataError("Languages must match the seven print programs")
    if not isinstance(org, dict) or not all(
        isinstance(org.get(field), str) and org[field].strip()
        for field in ("name", "description", "url")
    ):
        raise ContributionDataError("Organization details are incomplete")
    _validate_https_url(org["url"], "Organization")
    return config


def _validate_https_url(value: str, label: str) -> None:
    parsed = urlparse(value)
    if (
        parsed.scheme != "https"
        or not parsed.netloc
        or parsed.username
        or parsed.password
    ):
        raise ContributionDataError(f"{label} URLs must use HTTPS")


def profile_asset_base(config: Mapping[str, object]) -> str:
    username = str(config["identity"]["github_username"])
    return f"https://raw.githubusercontent.com/{username}/{username}/profile-activity/"


def _picture(stem, alt, link=None):
    """Use one continuous palette, including when GitHub changes its theme."""
    mobile = "(max-width: 720px)"
    reduced = "(prefers-reduced-motion: reduce)"
    lines = [
        "<picture>",
        f'  <source media="{reduced} and {mobile}" srcset="{stem}-mobile.png" />',
        f'  <source media="{reduced}" srcset="{stem}.png" />',
        f'  <source media="{mobile}" srcset="{stem}-mobile.gif" />',
        f'  <img src="{stem}.gif" width="100%" alt="{escape(alt)}" />',
        "</picture>",
    ]
    if link:
        lines.insert(0, f'<a href="{escape(link)}">')
        lines.append("</a>")
    return "\n".join(lines)


def render_readme(config):
    identity = config["identity"]
    skills = config["capabilities"]
    org = config["organization"]
    profile = " · ".join(
        identity[key] for key in ("handle", "role", "focus", "location", "site")
    )
    languages = ", ".join(skills["languages"])
    tools = ", ".join(
        item for k, items in skills.items() if k != "languages" for item in items
    )
    description = (
        f"A year in code. Seven ways to add up 365 days of GitHub contributions using {languages}. "
        f"The printed note shows the total, active days and the peak of 52 weeks. Tools include {tools}."
    )
    return (
        "\n\n".join(
            [
                _picture("dist/masthead", profile, identity["site_url"]),
                _picture(profile_asset_base(config) + "press", description),
                _picture(
                    "dist/univer",
                    org["name"] + " · " + org["description"] + " · GitHub organization",
                    org["url"],
                ),
            ]
        )
        + "\n"
    )


def sync_readme(
    config_path: Path = DEFAULT_CONFIG, readme_path: Path = README, check: bool = False
) -> bool:
    updated = render_readme(load_config(config_path))
    current = readme_path.read_text(encoding="utf-8")
    if check:
        return current == updated
    if current != updated:
        readme_path.write_text(updated, encoding="utf-8", newline="\n")
    return True


def generate(
    config_path: Path,
    output_dir: Path,
    data_file: Path | None = None,
    end_date: date | None = None,
    snapshot_path: Path | None = None,
    environ: Mapping[str, str] | None = None,
    activity_only: bool = False,
) -> dict[str, object]:
    config = load_config(config_path)
    username = str(config["identity"]["github_username"])
    days = (
        load_contributions(str(data_file), end_date)
        if data_file
        else fetch_contributions(username, end_date, environ)
    )
    weeks = aggregate_weeks(days)
    metrics = compute_metrics(days, weeks)

    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_dir) as temporary:
        staged = render_all(Path(temporary), config, weeks, metrics, activity_only)
        for source in staged:
            os.replace(source, output_dir / source.name)

    if snapshot_path:
        snapshot_path.parent.mkdir(parents=True, exist_ok=True)
        snapshot_path.write_text(dump_contributions(days), encoding="utf-8")

    return {
        "days": len(days),
        "weeks": len(weeks),
        "total_contributions": metrics.total_contributions,
        "active_days": metrics.active_days,
        "peak_week": metrics.peak_week.total_contributions,
        "date_range": f"{metrics.start.isoformat()}..{metrics.end.isoformat()}",
        "assets": len(staged),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate animated GIF and reduced-motion PNG profile assets"
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--data-file", type=Path)
    parser.add_argument("--today", type=date.fromisoformat)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--sync-readme", action="store_true")
    parser.add_argument("--activity-only", action="store_true")
    parser.add_argument("--check-readme", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        if args.sync_readme or args.check_readme:
            synced = sync_readme(args.config, check=args.check_readme)
            if args.check_readme and not synced:
                print(
                    "error: README is out of sync; run python -m profile.generate --sync-readme",
                    file=os.sys.stderr,
                )
                return 1
            if args.sync_readme:
                print(json.dumps({"readme": "synchronized"}))
            return 0
        summary = generate(
            args.config,
            args.output_dir,
            args.data_file,
            args.today,
            args.snapshot,
            activity_only=args.activity_only,
        )
    except ContributionDataError as exc:
        print(f"error: {exc}", file=os.sys.stderr)
        return 1
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
