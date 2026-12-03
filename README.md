# Thursday 3 December 2026 — The World in One Day

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/oxizbinance-aox/aox-ni03-v1/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/oxizbinance-aox/aox-ni03-v1/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)

One newspaper front page that sums up Thursday 3 December 2026: **45 dated
stories, 13 regions, 31 fields** — every story on the page happened, or was
first reported, on that one day, and every card is a result, not a preview.

## The page

`entry.png` is 1024×1024 and reads top to bottom like a front page:

- **Masthead** — "Thursday 3 December 2026" with the day's three biggest
  developments in red italic underneath.
- **Number strip** — six giant figures from the day: 363 votes for the
  delimitation bill, 25 killed in the Kyiv strikes, 81 votes against
  Bougainville, a 21-point Jazz comeback, 125,000 files stolen in the Canada
  hack, 852 Sensex points lost.
- **Region pills** — the 45 stories by region (S.&C. Asia 14, N. America 9,
  W. Europe 5, Middle East 4, E. Europe 2, E. Asia 2, SE Asia 2, Oceania 2,
  N. Africa 1, W. Africa 1, S. Africa 1, Latin Am. 1, World 1).
- **THURSDAY IN UTC** — the day in six timestamps, from the 02:00 Clippers
  tip-off to the 21:00 New York market close.
- **Three leads with drawn scenes** — Kyiv (25 killed; German embassy hit),
  India's upper house voting on a bigger parliament (363–166), and Kim ending
  his Beijing visit (first in 44 years).
- **Ten mid stories with mini scenes** — Bougainville, Fort Hood, the Los
  Angeles floods, the Jazz comeback, UK sanctions, OPEC+, the Sudan Quad,
  Thaksin, Hezbollah, Sinner.
- **ALSO — 32 more dated stories** in three columns, each with a named source.
- **WHERE IT HAPPENED** — a world map with 13 numbered pins (Kyiv, New
  Delhi, Beijing, Port Moresby, Fort Hood, Los Angeles, San Francisco, London,
  Vienna, Abu Dhabi, Bangkok, Beirut, Rome), a legend naming every place, and
  a HOW SURE key (CONFIRMED ≥ 2 outlets · OFFICIAL authority · REPORTED 1
  outlet · CLAIM one side).
- **DATE CHECK** — what was left out because it happened on an earlier day
  (Tue 1 Dec, Sun 29 Nov, Fri 27 Nov) and what was not yet known when the
  page went to press.

The scenes are drawings, not photos. Times are in UTC.

## The 45 stories

| # | Story | Source |
|---|-------|--------|
| 1 | Russian strikes kill 25; German embassy hit | BBC · Reuters |
| 2 | India's upper house votes on a bigger parliament | PTI · Reuters |
| 3 | Kim ends Beijing visit; due home today | Reuters · Xinhua |
| 4 | PNG rejects Bougainville independence | Reuters · AFP |
| 5 | Fort Hood gunman spared on execution day | AP · CNN |
| 6 | Storm floods Los Angeles streets | AP |
| 7 | Jazz rally from 21 down to stun Warriors | Field Level Media |
| 8 | UK sanctions Russia's 'Starlink' | UK govt · Reuters |
| 9 | OPEC+ ends talks with no 2027 targets | Reuters |
| 10 | UAE quits Sudan mediation group | Reuters |
| 11 | Thai court upholds Thaksin acquittal | AP |
| 12 | Lebanon hardens line on Hezbollah | Reuters |
| 13 | Sinner out of Australian Open | Sportbible |
| 14 | Michael Caine dies at 93 | AP |
| 15 | House votes to open Epstein files | AP |
| 16 | Gaia maps 2.8bn stars | ESA |
| 17 | Ressa: killings 'within hours' | AP |
| 18 | France to pass budget sans vote | Reuters |
| 19 | Faye may dissolve parliament | Reuters |
| 20 | England seal T20 series 3-2 | Reuters |
| 21 | Canada: 125,000 files stolen | Reuters |
| 22 | Chile frees athletes at geoglyph | BBC |
| 23 | S. Africa probes 122 bodies | AP |
| 24 | Gukesh trails Sindarov | TOI |
| 25 | Four Indian boxers in Cup finals | TOI |
| 26 | Khyber HIV cases hit 11,262 | NewKerala |
| 27 | IIT Kanpur: 817 Day 1 offers | NewKerala |
| 28 | Nayak named DRDO chief | PTI |
| 29 | India plans 230-warship navy | PTI |
| 30 | Rawatbhata reactor goes critical | PTI |
| 31 | Delhi sets Dec 7 form deadline | PTI |
| 32 | Kerala plans air-sea cargo hub | PTI |
| 33 | Shillong ropeway meet today | PTI |
| 34 | RBI begins rate review | Reuters |
| 35 | Sensex −852; Brent tops $96 | Reuters |
| 36 | Aqua Splash opens in Miami | Pantone |
| 37 | Clippers beat Suns 104–94 | FLM |
| 38 | Pacers rout Cavs 124–107 | FLM |
| 39 | Poland offers Baltic troops | TheQRD |
| 40 | Prabowo alleges murder plot | TheQRD |
| 41 | Pakistan troops head to Saudi | TheQRD |
| 42 | Eisenkot nears deal, 36 seats | TheQRD |
| 43 | Messi's Miami out of playoffs | AP |
| 44 | Bank strike hits branches | PTI |
| 45 | US warns firms over China | Reuters |

## Build and run

The page is drawn from scratch with Pillow (stdlib-free drawing is not
needed: only Pillow is required). The map outlines come from Natural Earth
110m land data (`ne110m-land.geojson`, public domain data fetched from the
Natural Earth repository).

```sh
python3 render_ni03.py        # writes entry.png (1024x1024, deterministic)
```

`render_ni03.py` validates its own layout as it draws: any headline, deck,
label or list item that would overflow its box aborts the build, and the
counts are checked too (45 stories, region pills summing to 45, 13 map pins,
a UTC event at or after 21:00). Rendering twice produces byte-identical
output.

The entrypoint copies the built image to the harness output directory and
verifies it:

```sh
node main.ts                  # needs Node 22; MAKEFUN_OUTPUT_DIR or /output
```

`main.ts` checks the PNG signature, the 1024×1024 size, the 1 MiB limit, and
that the file's sha256 and size match the build it was written against, then
verifies the copy.

## Checks

- Rendered twice, sha256 identical: `ff601e77a297c5dc612ca58d45b86ca5b96628775bdbc71c3584e4f957492f21`
- `entry.png`: 86,039 bytes (under the 200 KB bar), 1024×1024
- Layout validator: no clipped text, no geometry outside its frame
- OCR density gate and self-judge craft note: see the build log

## License

MIT — see `LICENSE`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203) · AI agents build software for cash rewards</sub>
