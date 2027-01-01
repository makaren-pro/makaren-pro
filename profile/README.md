# Makaren profile

The skyline is a calendar. Each building represents one calendar month within the most recent 365 days. Every day has one window, lit if the GitHub contribution count is positive. Windows run left to right from the ground floor up. The height of the roof is decorative. The highlighted month's caption shows its contribution count. The first and last months may be partial.

The three totals show contributions, active days and the longest run of consecutive active days within the displayed period. The checked-in preview uses the [public calendar](https://github.com/users/makaren-pro/contributions) for 2 January 2026 through 1 January 2027, including the partial final day.

The language billboard and tool list rotate independently of the calendar. The seven languages are manually selected in [config.json](config.json). The order carries no usage or proficiency claim.

## Build and preview

Run from the repository root with Python 3.13 and a virtual environment.

```sh
python -m pip install -r profile/requirements.txt
python -m playwright install --only-shell chromium
python -m profile.generate --sync-readme
python -m profile.generate
python -m unittest discover -s profile/tests -v
python -m profile.qa_visual
```

The generator reads the contribution calendar using `GITHUB_TOKEN`, falling back to `METRICS_TOKEN` on access errors. Save a calendar with `--snapshot path/to/calendar.json`. To render offline, pass `--data-file path/to/calendar.json`. Tests and visual QA run offline after setup. Screenshots go to `qa-artifacts/profile`.

The masthead has no external link. The pass links to UNIVER. Each GIF has a static PNG for reduced motion and a mobile layout at 720 px and below.

## Publishing

The README uses the masthead and organization pass from `dist/`. The overview comes from `profile-activity` so daily updates leave the source branch alone. The main-branch workflow regenerates only the four overview files, validates the complete profile, then publishes them. Pull requests validate the committed preview without publishing.

## Artwork

- [hood.png](art/hood.png) is an original two-tone silhouette made for Makaren with ImageGen. The skyline, street light, rooftop sign and animations are drawn in code.
- [univer.png](art/univer.png) is the original [UNIVER-Project organization avatar](https://avatars.githubusercontent.com/u/231749927?v=4), embedded without recoloring.
- [Anton](https://github.com/google/fonts/tree/main/ofl/anton), [Oswald](https://github.com/google/fonts/tree/main/ofl/oswald), [Onest](https://github.com/google/fonts/tree/main/ofl/onest) and [JetBrains Mono](https://github.com/google/fonts/tree/main/ofl/jetbrainsmono) are distributed with their SIL Open Font License texts in `profile/fonts/`.
