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
from .render import render_all

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = Path(__file__).with_name("config.json")
README = ROOT / "README.md"
SAFE_SYSTEM_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_config(path: Path) -> dict[str, object]:
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ContributionDataError(f"Unable to read profile config: {exc}") from exc

    if not isinstance(config, dict):
        raise ContributionDataError("Profile config must be a JSON object")
    identity = config.get("identity")
    capabilities = config.get("capabilities")
    systems = config.get("connected_systems")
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
    if not isinstance(systems, list):
        raise ContributionDataError("connected_systems must be a list")
    ids: set[str] = set()
    for system in systems:
        if (
            not isinstance(system, dict)
            or not {"id", "kind", "name", "url", "description"}.issubset(system)
            or set(system) - {"id", "kind", "name", "url", "description", "status"}
        ):
            raise ContributionDataError(
                "Every connected system needs id, kind, name, url, and description"
            )
        for field in ("id", "kind", "name", "url", "description"):
            if not isinstance(system[field], str) or not system[field]:
                raise ContributionDataError(
                    f"Connected system {field} must be a non-empty string"
                )
        if "status" in system and (
            not isinstance(system["status"], str) or not system["status"]
        ):
            raise ContributionDataError(
                "Connected system status must be a non-empty string when provided"
            )
        system_id = str(system["id"])
        if not SAFE_SYSTEM_ID.fullmatch(system_id):
            raise ContributionDataError(
                "Connected system id must be a lowercase kebab-case slug"
            )
        if system_id in ids:
            raise ContributionDataError("Connected system ids must be unique")
        ids.add(system_id)
        _validate_https_url(str(system["url"]), "Connected system")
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


def _picture(stem, alt, *, theme=False, link=None):
    """Match reduced motion before choosing the animated fallback."""
    lines = ["<picture>"]
    for ext in ("svg", "gif"):
        for mobile in (True, False):
            for dark in (True, False) if theme else (False,):
                conditions = []
                if ext == "svg":
                    conditions.append("(prefers-reduced-motion: reduce)")
                if mobile:
                    conditions.append("(max-width: 720px)")
                if dark:
                    conditions.append("(prefers-color-scheme: dark)")
                variant = ("-dark" if dark else "-light") if theme else ""
                url = stem + variant + ("-mobile" if mobile else "") + "." + ext
                if conditions:
                    media = " and ".join(conditions)
                    lines.append(f'  <source media="{media}" srcset="{url}" />')
                else:
                    lines.append(
                        f'  <img src="{url}" width="100%" alt="{escape(alt)}" />'
                    )
    lines.append("</picture>")
    if link:
        lines.insert(0, f'<a href="{escape(link)}">')
        lines.append("</a>")
    return "\n".join(lines)


def render_readme(config):
    identity = config["identity"]
    skills = config["capabilities"]
    description = " · ".join(
        identity[key] for key in ("handle", "role", "focus", "location", "site")
    )
    technologies = ". ".join(", ".join(items) for items in skills.values())
    blocks = [
        _picture("dist/cover", description, link=identity["site_url"]),
        _picture(
            profile_asset_base(config) + "activity",
            "GitHub activity over 365 days and weekly contributions for the last 52 weeks",
            theme=True,
        ),
        _picture("dist/stack", "Tech stack — " + technologies, theme=True),
    ]
    for system in config["connected_systems"]:
        blocks.append(
            _picture(
                "dist/ticket-" + system["id"],
                system["name"] + " · " + system["description"],
                link=system["url"],
            )
        )
    return "\n\n".join(blocks) + "\n"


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
        description="Generate animated GIF and reduced-motion SVG profile assets"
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
