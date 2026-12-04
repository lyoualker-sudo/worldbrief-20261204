# QA Report — WorldBrief V2, news-image-20261204

## Story count
45 stories: 3 heroes, 12 medium, 30 briefs. All 45 happened or were first reported on Friday 4 December 2026 in some time zone (50-hour window: UTC 2026-12-03 10:00 to 2026-12-05 12:00).

## Evidence tags
- CONFIRMED: 36
- REPORTED: 8
- CLAIM: 1 (H03, Hormuz — IRGC claim, drawn as a claim with both sides named)

Every story carries two sources in `events.json` (one source where a second independent wire could not be found: B23 Hezbollah, two Jerusalem Post items).

## Verification
- Two research subagents (Americas/Europe/Middle East/Africa; Asia-Pacific/tech/science/sport/culture) produced 25 + 24 candidates; 6 overlapped, giving 43 unique.
- I verified the top stories and all A-only items myself with fresh searches, and added 3: Kim's dawn return, Kyiv day of mourning, Odisha liquor deaths.
- Dropped as out of window: Congo rebels' Uvira pause (reported 1 Dec), Senate Epstein-files bill (Senate vote 2 Dec).
- Corrections made during verification:
  - IMO: first draft said "delay to Oct 2027"; the 4 Dec Reuters report says talks ended without a deal, pushing any carbon price to 2029 at earliest. Headline corrected.
  - France human-zoo remains: upgraded REPORTED to CONFIRMED (Al Jazeera + AP).
  - SpaceX MDA CHORUS: upgraded REPORTED to CONFIRMED (SpaceX + Spaceflight Now confirm launch and both deployments).

## Render checks
- `python3 render.py` → `TRUNCATIONS: 0` (after shortening 13 lines: all 12 medium summaries and the M12 headline, which were too long for the medium card's 2-line summary slot).
- Lede fits on one line (no truncation).
- `entry.png`: 1024×1024, 166,670 bytes (limit 1,048,576).
- SHA256: `2a4dc60d0effb35eb5991c7ad763907fe68079630fdf1c0c40a31bb585047c6e`
- Visual check (image read back): header/date/lede, 3 heroes, 12 mediums with scenes, map + KPI, 30 briefs, DATE CHECK footer all present; no overlaps or overflow.
- Timeline: the first pass clustered 9 dots at 12:00 (the noon default for date-only stories). Fixed by assigning each such story a publication-window hour from its source (e.g., Houthi 01:00, Hormuz 07:00, Sarov 08:00, Paris 14:00, OpenAI 16:00); dots now spread across the day. These hours are publication windows, not exact timestamps.
- Briefs: shortened display attributions for B05 (Ukrainska Pravda → Pravda), B13 and B27 (Channel News Asia → CNA), B23 (Jerusalem Post → JPost) so no brief line truncates with an ellipsis.
- Map: two same-place pairs (Washington H02/M04, Moscow M01/M12) are de-collided by the renderer with leader lines.
- KPI: 7 regions, 9 fields. Africa (1 story, Ethiopia) is the 7th region and is not shown in the top-6 region bars; the "7 REGIONS" count is correct.

## Determinism
`main.ts` (Node 22.23.5) run twice into separate directories: both outputs byte-identical to `entry.png` (SHA256 `2a4dc60d…047c6e`). No network, no randomness.

## Known limitations
- `first_reported_utc` uses the source publication window hour for date-only stories (see Timeline above); all dates are correct, hours are approximate where the source gave only a date.
- H03 Hormuz is an unverified IRGC claim: no vessels, flags, crews or casualties named; a near-identical claim on 1 Dec was disputed. Drawn as CLAIM.
- B14 Israel–Syria: the six-killed toll is Channel 12 via Arab News, not confirmed by the IDF. Drawn as REPORTED.
- H01 Papua: the 62-killed toll is police-reported; Reuters notes it could not independently verify the police account.
- Several stories are Dec 3 events inside the 50-hour window (first reported Dec 3 daytime UTC, Dec 4 in Asia-Pacific time zones): India parliament, Ethiopia, Nepal, Haiti, Serbia, EU asylum, Trump Nobel, LA quake, Chiefs, Gukesh. The timeline plots them at their UTC hour on the Dec 4 axis.
- The timeline plots `first_reported_utc` hour only; Dec 3 items appear at their UTC hour, not shifted to Dec 4.

## Files
- `main.ts` — Node 22 entry, copies `entry.png` to the output directory.
- `render.py` — Pillow renderer, reads `events.json`, writes `entry.png`.
- `events.json` — 45 stories with sources, evidence tags, scores.
- `entry.png` — 1024×1024, SHA256 `2a4dc60d0effb35eb5991c7ad763907fe68079630fdf1c0c40a31bb585047c6e`.
- `README.md`, `LICENSE` (MIT), `QA-REPORT.md` (this file).
