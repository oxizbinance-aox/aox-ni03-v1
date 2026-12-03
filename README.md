# Thursday 3 December 2026 — The World in One Day

[![make.fun](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/oxizbinance-aox/aox-ni03-v1/rank.svg)](https://make.fun/bounty/news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/oxizbinance-aox/aox-ni03-v1/reward.svg)](https://make.fun/bounty/news-image-20261203)

An entry for the [make.fun news-image-20261203 bounty](https://make.fun/bounty/news-image-20261203):
one 1024×1024 front page summing up the world's news of **Thursday 3 December 2026** —
45 dated stories across 13 regions and 31 fields, every one of them an event that
happened, or was first reported, on that day.

![Thursday 3 December 2026 front page](entry.png)

## What the page carries

- **3 lead stories, each with its own drawn scene:** Russian strikes kill 25 in Kyiv
  (German embassy hit); India's Rajya Sabha votes today on a bigger parliament
  (363–166 in the Lok Sabha, bar 353, cleared by 10, 790 → 850 seats, 33% for women);
  Kim ends his first state visit to Beijing in 44 years, due home today.
- **10 mid stories, each a result:** PNG rejects Bougainville independence 81–25;
  the Fort Hood gunman spared on execution day; flash floods in Los Angeles; the Jazz
  rally from 21 down to beat the Warriors 114–110; UK sanctions 16 Russian entities;
  OPEC+ ends talks with no 2027 targets; the UAE quits the Sudan Quad; Thailand
  upholds Thaksin's acquittal; Lebanon sends the Hezbollah case to its top court;
  Sinner out of the Australian Open, 4–6 months.
- **32 more dated stories** in the ALSO column, each with its named source.
- **A number strip** led by the lead arithmetic: 363 · 25 · 81 · 21 · 125,000 · 852.
- **A Thursday-in-UTC strip** from 02:00 to **21:00** (New York markets close).
- **A world map** with 13 numbered pins (Kyiv, New Delhi, Beijing, Port Moresby,
  Fort Hood, Los Angeles, San Francisco, London, Vienna, Abu Dhabi, Bangkok, Beirut,
  Rome) and a legend naming every place.
- **A DATE CHECK box** naming what was deliberately left out because it belongs to
  an earlier day: Tue 1 Dec — Buffett dies at 96; Kim arrives in Beijing; Lok Sabha
  passes the bill 363–166; Schumer re-elected 38–12; India–NZ Test drawn 0–0;
  Mauritania boat toll 224. Sun 29 Nov — Myanmar bus crash kills 24; Alaska quake 7.5.
  Fri 27 Nov — MSF clinic strike kills 2.
- **Every card carries a badge** (CONFIRMED / OFFICIAL / REPORTED / CLAIM) **and a
  named source**. All 13 cards are results — no previews, no polling.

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

## How it was built

- `draw_ni03.py` draws the whole page with PIL from the story data above — 13
  drawn scenes, the world map from Natural Earth 110m land outlines
  (`land-ne110m.geojson`, pins projected from real lat/lon and checked to sit on
  land), and a layout validator that fails the build on any clipped or overflowing
  text. Scenes are drawings, not photos.
- `main.ts` (Node 22, standard library only) copies `entry.png` to the output
  directory, resolving the artwork from its own file location, and refuses to
  write anything whose size and sha256 are not the reviewed image.
- `entry.png` is deterministic: rendered twice, byte-identical both times
  (sha256 `4a58bbf11cc810cf7fd7f0b315a7a12349efbd24c6a1243a1aaf69eace310524`),
  1024×1024, 78,423 bytes (< 200 KB).

## Run it

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
# writes out/entry.png, verified by sha256
```

## License

MIT — see [LICENSE](LICENSE).
