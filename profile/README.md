# Profile widgets

Edit `profile/config.json` for identity, technology lists and linked project descriptions. The profile uses looping GIFs, with standalone SVG versions for reduced motion. The mobile layout applies up to 720 px. All artwork is rendered locally.

## Build and preview

Run from the repository root with Python 3.13 and a virtual environment.

```sh
python -m pip install -r profile/requirements.txt
python -m playwright install --only-shell chromium
python -m profile.generate --sync-readme
python -m profile.generate
python -m profile.qa_visual
python -m unittest discover -s profile/tests -v
```

The full build reads the GitHub contribution calendar using `GITHUB_TOKEN`, falling back to `METRICS_TOKEN` for access errors. Use `--snapshot path/to/calendar.json` to save a local copy. To render offline, pass `--data-file path/to/calendar.json`. Visual QA and tests work offline after installing the dependencies. QA stores screenshots under `qa-artifacts/profile`.

## Data and publishing

- Totals cover 365 calendar days. The chart and peak use 52 consecutive seven-day periods ending on the last day of the snapshot. Its animation selects the peak and shows results for the latest eight weeks. The active-days ring uses 365 as the denominator.
- The language list is curated. The highlighted filenames illustrate extensions for the selected language. Selection order and duration do not represent usage or proficiency.
- The checked-in calendar preview uses the public GitHub contribution calendar for makaren-pro from 2 January 2026 through 1 January 2027. The live README reads the eight calendar variants from the `profile-activity` branch. All other images come from `dist/` in this repository.
- Pull requests validate local assets without publishing. On the main branch the scheduled build, pushes and manual runs regenerate only the calendar, validate all images, and publish the calendar files. The previous calendar stays visible if rendering or QA fails.

## Typography

The generator outlines display lettering from [Anton](https://github.com/google/fonts/tree/main/ofl/anton) and [Oswald](https://github.com/google/fonts/tree/main/ofl/oswald). The two original font files and their SIL Open Font License texts are in `profile/fonts/`. Other text uses system fonts.
