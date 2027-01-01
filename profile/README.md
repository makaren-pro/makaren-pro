# A year in code

The press cycles through seven ways to total a year of GitHub contributions. The selected piece of type, source example, flywheel and printed impression share a single timeline. The number printed on the sheet matches the total on the engraved note below it.

## What the numbers mean

- The input called `days` (or `$days` in PHP) is an array of 365 daily contribution counts. The snippets in [programs.json](programs.json) illustrate the sum. The renderer uses the same calendar to calculate the result in Python.
- The active-day count includes dates with at least one contribution. The chart uses the latest 364 days in 52 equal seven-day periods. The red dot marks the maximum and the red dates show that period.
- The languages come from [config.json](config.json). Every example uses the same input. A language's position in the cycle carries no usage or proficiency claim.
- The checked-in proof uses the [public calendar](https://github.com/users/makaren-pro/contributions) for 2 January 2026 through 1 January 2027, including the partial final day.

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

The generator reads the contribution calendar using `GITHUB_TOKEN`, falling back to `METRICS_TOKEN` on access errors. Save a calendar with `--snapshot path/to/calendar.json`. To render offline, pass `--data-file path/to/calendar.json`. Tests and visual QA run offline after setup. Screenshots go to `qa-artifacts/profile`.

The masthead links to the website and the seal links to UNIVER. The press changes languages automatically. The three GIFs have full-color PNG alternatives for reduced motion and separate mobile layouts at 720 px and below.

## Publishing

The README uses the masthead and seal from `dist/`. The press comes from `profile-activity` so daily updates leave the source branch alone. The main-branch workflow regenerates only the four press files, validates the complete profile, then publishes them. Pull requests validate the committed proof without publishing.

## Artwork

- [press.png](art/press.png) is an original ImageGen illustration created for this profile. [press.py](press.py) draws the moving mechanism, the paper impressions, the type and the chart.
- [univer.png](art/univer.png) is the original [UNIVER-Project organization avatar](https://avatars.githubusercontent.com/u/231749927?v=4). The renderer places it over an animated guilloche surround.
- [Bodoni Moda](https://github.com/google/fonts/tree/main/ofl/bodonimoda) and [Oswald](https://github.com/google/fonts/tree/main/ofl/oswald) are distributed with their SIL Open Font License texts in `profile/fonts/`.
