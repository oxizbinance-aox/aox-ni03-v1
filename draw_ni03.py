#!/usr/bin/env python3
"""Draw the NI03 front page: Thursday 3 December 2026 world news, one image.

Renders entry.png (1024x1024) with PIL only. Deterministic: no clock, no
randomness, no network. Every text box is measured with the real font and the
build FAILS (raises) on any overflow, so a clipped headline can never ship.
Land outlines come from the Natural Earth 110m land GeoJSON shipped beside
this file (land-ne110m.geojson); pins are projected from real lat/lon and
checked to sit on land.
"""
import hashlib
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1024, 1024

PAPER = (246, 241, 229)
INK = (26, 26, 26)
NAVY = (31, 42, 68)
RED = (179, 35, 27)
DARKRED = (140, 24, 18)
GOLD = (201, 162, 39)
GREY = (110, 108, 100)
LIGHT = (232, 226, 210)
RULE = (180, 172, 152)

FONT_DIR = "/usr/share/fonts/truetype"
SERIF = os.path.join(FONT_DIR, "dejavu/DejaVuSerif-Bold.ttf")
SERIF_IT = os.path.join(FONT_DIR, "liberation/LiberationSerif-Italic.ttf")
SANS = os.path.join(FONT_DIR, "liberation/LiberationSans-Regular.ttf")
SANS_B = os.path.join(FONT_DIR, "liberation/LiberationSans-Bold.ttf")
SANS_IT = os.path.join(FONT_DIR, "liberation/LiberationSans-Italic.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def tw(draw, text, fnt):
    return draw.textlength(text, font=fnt)


def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; raises if one word alone is wider than the box."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if tw(draw, trial, fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            if tw(draw, word, fnt) > max_w:
                raise ValueError(f"word too wide for box: {word!r} ({tw(draw, word, fnt):.0f}px > {max_w}px)")
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_lines(draw, lines, fnt, x, y, max_w, max_lines, leading, fill=INK):
    """Draw wrapped lines; FAIL the build on overflow or too many lines."""
    if len(lines) > max_lines:
        raise ValueError(f"too many lines ({len(lines)} > {max_lines}): {lines[0][:40]!r}")
    for i, line in enumerate(lines):
        if tw(draw, line, fnt) > max_w + 0.5:
            raise ValueError(f"line too wide ({tw(draw, line, fnt):.0f}px > {max_w}px): {line!r}")
        draw.text((x, y + i * leading), line, font=fnt, fill=fill)
    return y + len(lines) * leading


def fit_text(draw, text, fnt, max_w, max_lines, leading, x, y, fill=INK):
    lines = wrap(draw, text, fnt, max_w)
    return draw_lines(draw, lines, fnt, x, y, max_w, max_lines, leading, fill)


def badge(draw, x, y, text, fill):
    """Claim pill, top-right anchored: returns its left edge."""
    fnt = font(SANS_B, 8)
    w = int(tw(draw, text, fnt)) + 12
    draw.rounded_rectangle([x - w, y, x, y + 13], radius=6, fill=fill)
    draw.text((x - w + 6, y + 2), text, font=fnt, fill=(255, 255, 255))
    return x - w


BADGE_FILL = {
    "CONFIRMED": (46, 125, 50),
    "OFFICIAL": (38, 90, 60),
    "REPORTED": (90, 110, 138),
    "CLAIM": (179, 35, 27),
}

# ---------------------------------------------------------------- data
# Every story happened, or was first reported, on Thu 3 Dec 2026 (morning
# cycle: overnight Dec 2 events reported on Dec 3, Dec 3 developments, and
# events scheduled for Dec 3). Dec 1 and earlier stories are named in the
# DATE CHECK box instead. Sources are the outlets each item was read in.
LEADS = [
    {
        "n": 1, "region": "E. EUROPE", "field": "WAR", "badge": "CONFIRMED",
        "punch": "25 KILLED",
        "kicker": "EUROPE · WAR",
        "headline": "Russian strikes kill 25; German embassy hit",
        "deck": "Drones hit Kyiv's historic centre by the opera house; 90+ hurt. The toll rose to 25 on Thursday morning.",
        "source": "BBC · Reuters",
        "scene": "kyiv",
    },
    {
        "n": 2, "region": "S.&C. ASIA", "field": "PARLIAMENT", "badge": "OFFICIAL",
        "punch": "363–166 · VOTE TODAY",
        "kicker": "S. & C. ASIA · PARLIAMENT",
        "headline": "India's upper house votes on a bigger parliament",
        "deck": "363 for, 166 against of 529 · bar 353 · cleared by 10 · 790 → 850 seats · 33% for women.",
        "source": "PTI · Reuters",
        "scene": "parliament",
    },
    {
        "n": 3, "region": "E. ASIA", "field": "DIPLOMACY", "badge": "REPORTED",
        "punch": "FIRST IN 44 YEARS",
        "kicker": "E. ASIA · DIPLOMACY",
        "headline": "Kim ends Beijing visit; due home today",
        "deck": "Xi pledges 'unwavering support' at the Great Hall; 21-gun salute, tea at Zhongnanhai. First state visit since 1982.",
        "source": "Reuters · Xinhua",
        "scene": "beijing",
    },
]

MIDS = [
    {"n": 4, "region": "OCEANIA", "field": "PARLIAMENT", "badge": "OFFICIAL",
     "punch": "81–25", "kicker": "OCEANIA · PARLIAMENT",
     "headline": "PNG rejects Bougainville independence",
     "deck": "Parliament votes 81–25 against the 2019 vote; 97.7% backed secession.",
     "source": "Reuters · AFP", "scene": "png"},
    {"n": 5, "region": "N. AMERICA", "field": "COURTS", "badge": "OFFICIAL",
     "punch": "DUE TODAY — HALTED", "kicker": "N. AMERICA · COURTS",
     "headline": "Fort Hood gunman spared on execution day",
     "deck": "Hasan was due before a firing squad today; a judge's stay halts it.",
     "source": "AP · CNN", "scene": "courthouse"},
    {"n": 6, "region": "N. AMERICA", "field": "WEATHER", "badge": "REPORTED",
     "punch": "FLASH FLOODS", "kicker": "N. AMERICA · WEATHER",
     "headline": "Storm floods Los Angeles streets",
     "deck": "Life-threatening flash-flood warnings as a winter storm slams the coast.",
     "source": "AP", "scene": "flood"},
    {"n": 7, "region": "N. AMERICA", "field": "BASKETBALL", "badge": "CONFIRMED",
     "punch": "114–110", "kicker": "N. AMERICA · BASKETBALL",
     "headline": "Jazz rally from 21 down to stun Warriors",
     "deck": "Ace Bailey scores 26 as Utah erases a 21-point deficit in San Francisco.",
     "source": "Field Level Media", "scene": "basketball"},
    {"n": 8, "region": "W. EUROPE", "field": "SANCTIONS", "badge": "OFFICIAL",
     "punch": "16 SANCTIONED", "kicker": "W. EUROPE · SANCTIONS",
     "headline": "UK sanctions Russia's 'Starlink'",
     "deck": "Bureau 1440's Rassvet network among 16 entities hit by London.",
     "source": "UK govt · Reuters", "scene": "satellite"},
    {"n": 9, "region": "MIDDLE EAST", "field": "OIL", "badge": "REPORTED",
     "punch": "NO 2027 TARGETS", "kicker": "MIDDLE EAST · OIL",
     "headline": "OPEC+ ends talks with no 2027 targets",
     "deck": "Producers put off 2027 quotas; Iraq weighs freezing its membership.",
     "source": "Reuters", "scene": "oil"},
    {"n": 10, "region": "N. AFRICA", "field": "DIPLOMACY", "badge": "REPORTED",
     "punch": "QUAD DOWN TO 3", "kicker": "N. AFRICA · DIPLOMACY",
     "headline": "UAE quits Sudan mediation group",
     "deck": "Abu Dhabi walks out of the Sudan Quad over lack of consensus.",
     "source": "Reuters", "scene": "desert"},
    {"n": 11, "region": "SE ASIA", "field": "COURTS", "badge": "OFFICIAL",
     "punch": "ACQUITTAL STANDS", "kicker": "SE ASIA · COURTS",
     "headline": "Thai court upholds Thaksin acquittal",
     "deck": "Appeals court keeps the royal-defamation acquittal for the ex-PM.",
     "source": "AP", "scene": "scales"},
    {"n": 12, "region": "MIDDLE EAST", "field": "POLITICS", "badge": "REPORTED",
     "punch": "CASE TO TOP COURT", "kicker": "MIDDLE EAST · POLITICS",
     "headline": "Lebanon hardens line on Hezbollah",
     "deck": "Cabinet sends Hezbollah explosives case to the top court.",
     "source": "Reuters", "scene": "beirut"},
    {"n": 13, "region": "W. EUROPE", "field": "TENNIS", "badge": "REPORTED",
     "punch": "4–6 MONTHS OUT", "kicker": "W. EUROPE · TENNIS",
     "headline": "Sinner out of Australian Open",
     "deck": "Knee surgery in Finland; 4–6 months out, Roland Garros in doubt.",
     "source": "Sportbible", "scene": "tennis"},
]

# (number, headline, source, region, field)
ALSO = [
    (14, "Michael Caine dies at 93", "AP", "W. EUROPE", "OBITUARY"),
    (15, "House votes to open Epstein files", "AP", "N. AMERICA", "POLITICS"),
    (16, "Gaia maps 2.8bn stars", "ESA", "WORLD", "SPACE"),
    (17, "Ressa: killings 'within hours'", "AP", "W. EUROPE", "COURTS"),
    (18, "France to pass budget sans vote", "Reuters", "W. EUROPE", "BUDGET"),
    (19, "Faye may dissolve parliament", "Reuters", "W. AFRICA", "POLITICS"),
    (20, "England seal T20 series 3-2", "Reuters", "OCEANIA", "CRICKET"),
    (21, "Canada: 125,000 files stolen", "Reuters", "N. AMERICA", "CYBER"),
    (22, "Chile frees athletes at geoglyph", "BBC", "LATIN AM.", "COURTS"),
    (23, "S. Africa probes 122 bodies", "AP", "S. AFRICA", "CRIME"),
    (24, "Gukesh trails Sindarov", "TOI", "S.&C. ASIA", "CHESS"),
    (25, "Four Indian boxers in Cup finals", "TOI", "S.&C. ASIA", "BOXING"),
    (26, "Khyber HIV cases hit 11,262", "NewKerala", "S.&C. ASIA", "HEALTH"),
    (27, "IIT Kanpur: 817 Day 1 offers", "NewKerala", "S.&C. ASIA", "EDUCATION"),
    (28, "Nayak named DRDO chief", "PTI", "S.&C. ASIA", "DEFENCE"),
    (29, "India plans 230-warship navy", "PTI", "S.&C. ASIA", "DEFENCE"),
    (30, "Rawatbhata reactor goes critical", "PTI", "S.&C. ASIA", "NUCLEAR"),
    (31, "Delhi sets Dec 7 form deadline", "PTI", "S.&C. ASIA", "ELECTION"),
    (32, "Kerala plans air-sea cargo hub", "PTI", "S.&C. ASIA", "TRANSPORT"),
    (33, "Shillong ropeway meet today", "PTI", "S.&C. ASIA", "TOURISM"),
    (34, "RBI begins rate review", "Reuters", "S.&C. ASIA", "ECONOMY"),
    (35, "Sensex −852; Brent tops $96", "Reuters", "S.&C. ASIA", "MARKETS"),
    (36, "Aqua Splash opens in Miami", "Pantone", "N. AMERICA", "CULTURE"),
    (37, "Clippers beat Suns 104–94", "FLM", "N. AMERICA", "BASKETBALL"),
    (38, "Pacers rout Cavs 124–107", "FLM", "N. AMERICA", "BASKETBALL"),
    (39, "Poland offers Baltic troops", "TheQRD", "E. EUROPE", "DEFENCE"),
    (40, "Prabowo alleges murder plot", "TheQRD", "SE ASIA", "POLITICS"),
    (41, "Pakistan troops head to Saudi", "TheQRD", "MIDDLE EAST", "DEFENCE"),
    (42, "Eisenkot nears deal, 36 seats", "TheQRD", "MIDDLE EAST", "POLITICS"),
    (43, "Messi's Miami out of playoffs", "AP", "N. AMERICA", "FOOTBALL"),
    (44, "Bank strike hits branches", "PTI", "S.&C. ASIA", "LABOUR"),
    (45, "US warns firms over China", "Reuters", "E. ASIA", "TRADE"),
]

REGION_COLORS = {
    "W. EUROPE": (47, 93, 138), "E. EUROPE": (106, 61, 154),
    "MIDDLE EAST": (181, 118, 42), "N. AFRICA": (138, 109, 31),
    "W. AFRICA": (47, 125, 109), "S. AFRICA": (74, 125, 58),
    "S.&C. ASIA": (160, 58, 92), "E. ASIA": (138, 47, 47),
    "SE ASIA": (58, 125, 138), "OCEANIA": (90, 110, 138),
    "N. AMERICA": (46, 109, 164), "LATIN AM.": (150, 82, 31),
    "WORLD": (85, 85, 85),
}

# (number, label, region) — the 13 numbered map pins, lat/lon
PINS = [
    (1, "Kyiv", 50.45, 30.52, "E. EUROPE"),
    (2, "New Delhi", 28.61, 77.21, "S.&C. ASIA"),
    (3, "Beijing", 39.90, 116.41, "E. ASIA"),
    (4, "Port Moresby", -9.44, 147.15, "OCEANIA"),
    (5, "Fort Hood", 31.13, -97.78, "N. AMERICA"),
    (6, "Los Angeles", 34.05, -118.24, "N. AMERICA"),
    (7, "San Francisco", 37.77, -122.42, "N. AMERICA"),
    (8, "London", 51.51, -0.13, "W. EUROPE"),
    (9, "Vienna", 48.21, 16.37, "W. EUROPE"),
    (10, "Abu Dhabi", 24.45, 54.38, "N. AFRICA"),
    (11, "Bangkok", 13.76, 100.50, "SE ASIA"),
    (12, "Beirut", 33.89, 35.50, "MIDDLE EAST"),
    (13, "Rome", 41.90, 12.50, "W. EUROPE"),
]

NUMBERS = [
    ("363", "VOTES FOR DELIMITATION BILL"),
    ("25", "KILLED IN KYIV STRIKES"),
    ("81", "VOTES AGAINST BOUGAINVILLE"),
    ("21", "POINTS: JAZZ COMEBACK"),
    ("125,000", "FILES STOLEN IN CANADA HACK"),
    ("852", "SENSEX POINTS LOST"),
]

UTC_SLOTS = [
    ("02:00", "Clippers tip off"),
    ("03:00", "Jazz tip off in S.F."),
    ("04:30", "Bank strike begins"),
    ("05:41", "Kyiv toll rises to 25"),
    ("13:00", "Modi speaks to Rajya"),
    ("21:00", "NY markets close"),
]

DATE_CHECK = (
    "Every story here happened or was first reported on Thursday 3 December 2026. "
    "Left out, from an earlier day: Tue 1 Dec — Buffett dies at 96; Kim arrives in Beijing; "
    "Lok Sabha passes bill 363–166; Schumer re-elected 38–12; India–NZ Test drawn 0–0; "
    "Mauritania boat toll 224. Sun 29 Nov — Myanmar bus crash kills 24; Alaska quake 7.5. "
    "Fri 27 Nov — MSF clinic strike kills 2. Not yet known: the Rajya Sabha vote result; "
    "the hour Kim flies home."
)

# ---------------------------------------------------------------- scenes
# Every scene is a small flat-colour illustration, drawn bright (no dark
# night panels anywhere). Each draws inside (x, y, w, h) and never outside.

def sky(d, x, y, w, h, top, bottom):
    """Vertical sky gradient in 8 bands."""
    for i in range(8):
        c = tuple(top[j] + (bottom[j] - top[j]) * i // 7 for j in range(3))
        d.rectangle([x, y + h * i // 8, x + w, y + h * (i + 1) // 8], fill=c)


def sun(d, x, y, r, fill=(250, 205, 90)):
    d.ellipse([x - r, y - r, x + r, y + r], fill=fill, outline=(230, 170, 60), width=2)


def person(d, x, y, s, shirt, pants, skin=(232, 190, 150)):
    """Simple standing figure, s = height in px."""
    d.ellipse([x - s * 0.09, y - s, x + s * 0.09, y - s * 0.82], fill=skin)
    d.rectangle([x - s * 0.11, y - s * 0.80, x + s * 0.11, y - s * 0.45], fill=shirt)
    d.rectangle([x - s * 0.10, y - s * 0.45, x - s * 0.01, y], fill=pants)
    d.rectangle([x + s * 0.01, y - s * 0.45, x + s * 0.10, y], fill=pants)


def smoke(d, x, y, w, h, n=3):
    for i in range(n):
        cx = x + w * (i + 0.5) / n
        for j, r in enumerate((h * 0.42, h * 0.30, h * 0.20)):
            d.ellipse([cx - r, y + j * h * 0.22 - r * 0.4, cx + r, y + j * h * 0.22 + r * 0.4],
                      fill=(120, 116, 110) if j == 0 else (150, 146, 140))


def scene_kyiv(d, x, y, w, h):
    sky(d, x, y, w, h, (214, 196, 170), (238, 220, 196))
    sun(d, x + w * 0.82, y + h * 0.22, h * 0.10, fill=(250, 220, 150))
    gy = y + h * 0.72
    d.rectangle([x, gy, x + w, y + h], fill=(120, 116, 108))
    # opera house, left: columns + pediment
    ox, oy, ow, oh = x + w * 0.06, gy - h * 0.52, w * 0.42, h * 0.52
    d.polygon([(ox, oy), (ox + ow / 2, oy - h * 0.12), (ox + ow, oy)], fill=(150, 60, 50))
    d.rectangle([ox, oy, ox + ow, oy + oh], fill=(216, 196, 164))
    for i in range(5):
        cx = ox + ow * (0.12 + i * 0.19)
        d.rectangle([cx - 2, oy + 4, cx + 2, oy + oh - 2], fill=(168, 146, 114))
    for i in range(3):
        wx = ox + ow * (0.22 + i * 0.28)
        d.rectangle([wx - 4, oy + oh * 0.45, wx + 4, oy + oh * 0.75], fill=(90, 100, 120))
    # embassy, right: pale building, flag
    ex, ey, ew, eh = x + w * 0.56, gy - h * 0.44, w * 0.36, h * 0.44
    d.rectangle([ex, ey, ex + ew, ey + eh], fill=(186, 180, 158))
    d.rectangle([ex, ey, ex + ew, ey + 5], fill=(90, 90, 90))
    for i in range(4):
        d.rectangle([ex + ew * (0.12 + i * 0.22), ey + 10, ex + ew * (0.24 + i * 0.22), ey + 20], fill=(120, 140, 170))
    d.line([ex + ew * 0.5, ey, ex + ew * 0.5, ey - h * 0.14], fill=(60, 60, 60), width=2)
    d.polygon([(ex + ew * 0.5, ey - h * 0.14), (ex + ew * 0.5 + w * 0.07, ey - h * 0.11),
               (ex + ew * 0.5, ey - h * 0.08)], fill=(20, 20, 20))
    d.polygon([(ex + ew * 0.5, ey - h * 0.14), (ex + ew * 0.5 + w * 0.07, ey - h * 0.11),
               (ex + ew * 0.5, ey - h * 0.08)], fill=(255, 210, 0))
    # smoke columns + small drone + two figures on the street
    smoke(d, x + w * 0.30, y + h * 0.06, w * 0.22, h * 0.34, 2)
    d.ellipse([x + w * 0.70, y + h * 0.10, x + w * 0.76, y + h * 0.16], fill=(40, 40, 40))
    d.line([x + w * 0.68, y + h * 0.13, x + w * 0.78, y + h * 0.13], fill=(40, 40, 40), width=2)
    person(d, x + w * 0.50, gy + h * 0.22, h * 0.24, (40, 60, 90), (40, 40, 40))
    person(d, x + w * 0.62, gy + h * 0.22, h * 0.24, (150, 60, 50), (60, 60, 60))


def scene_parliament(d, x, y, w, h):
    sky(d, x, y, w, h, (168, 200, 228), (226, 236, 242))
    sun(d, x + w * 0.14, y + h * 0.20, h * 0.09)
    gy = y + h * 0.74
    d.rectangle([x, gy, x + w, y + h], fill=(96, 128, 84))
    # circular parliament: drum + colonnade + dome
    cx, cw = x + w * 0.5, w * 0.62
    d.ellipse([cx - cw / 2, gy - h * 0.52, cx + cw / 2, gy - h * 0.28], fill=(196, 150, 110))
    d.rectangle([cx - cw / 2, gy - h * 0.40, cx + cw / 2, gy], fill=(232, 214, 182))
    for i in range(9):
        px = cx - cw / 2 + cw * (0.06 + i * 0.11)
        d.rectangle([px - 2, gy - h * 0.38, px + 2, gy - 2], fill=(190, 168, 132))
    d.polygon([(cx - cw * 0.28, gy - h * 0.52), (cx, gy - h * 0.68), (cx + cw * 0.28, gy - h * 0.52)],
              fill=(150, 60, 50))
    d.rectangle([cx - 3, gy - h * 0.78, cx + 3, gy - h * 0.66], fill=(201, 162, 39))
    # ballot box + flag, foreground
    d.rectangle([x + w * 0.06, gy - h * 0.16, x + w * 0.20, gy], fill=(179, 35, 27))
    d.rectangle([x + w * 0.09, gy - h * 0.22, x + w * 0.17, gy - h * 0.16], fill=(255, 255, 255))
    d.line([x + w * 0.86, gy - h * 0.30, x + w * 0.86, gy], fill=(60, 60, 60), width=2)
    d.polygon([(x + w * 0.86, gy - h * 0.30), (x + w * 0.97, gy - h * 0.26), (x + w * 0.86, gy - h * 0.22)],
              fill=(255, 153, 51))
    d.polygon([(x + w * 0.86, gy - h * 0.26), (x + w * 0.97, gy - h * 0.26), (x + w * 0.86, gy - h * 0.22)],
              fill=(19, 136, 8))


def scene_beijing(d, x, y, w, h):
    sky(d, x, y, w, h, (170, 198, 226), (232, 238, 244))
    gy = y + h * 0.72
    d.rectangle([x, gy, x + w, y + h], fill=(150, 150, 148))
    # Great Hall: wide pale front, red pillars, tiled roof
    hx, hy, hw, hh = x + w * 0.10, gy - h * 0.46, w * 0.80, h * 0.46
    d.polygon([(hx - w * 0.03, hy), (hx + hw / 2, hy - h * 0.10), (hx + hw + w * 0.03, hy)], fill=(140, 50, 40))
    d.rectangle([hx, hy, hx + hw, hy + hh], fill=(232, 222, 198))
    for i in range(7):
        px = hx + hw * (0.07 + i * 0.143)
        d.rectangle([px - 2, hy + 6, px + 2, hy + hh - 2], fill=(179, 35, 27))
    d.rectangle([hx + hw * 0.42, hy + hh * 0.55, hx + hw * 0.58, hy + hh], fill=(120, 90, 60))
    # red flags row
    for i in range(5):
        fx = x + w * (0.12 + i * 0.19)
        d.line([fx, gy - h * 0.16, fx, gy], fill=(60, 60, 60), width=2)
        d.polygon([(fx, gy - h * 0.16), (fx + w * 0.05, gy - h * 0.13), (fx, gy - h * 0.10)], fill=(220, 30, 30))
    # armoured train, bottom (kept above the punch banner)
    d.rectangle([x + w * 0.55, gy + h * 0.02, x + w * 0.98, gy + h * 0.10], fill=(40, 90, 60))
    for i in range(4):
        d.rectangle([x + w * (0.59 + i * 0.09), gy + h * 0.04, x + w * (0.65 + i * 0.09), gy + h * 0.08],
                    fill=(200, 220, 210))
    d.ellipse([x + w * 0.60, gy + h * 0.10, x + w * 0.64, gy + h * 0.13], fill=(20, 20, 20))
    d.ellipse([x + w * 0.88, gy + h * 0.10, x + w * 0.92, gy + h * 0.13], fill=(20, 20, 20))


def scene_png(d, x, y, w, h):
    sky(d, x, y, w, h, (150, 190, 220), (222, 234, 240))
    gy = y + h * 0.72
    d.rectangle([x, gy, x + w, y + h], fill=(90, 130, 80))
    # haus tambaran-style parliament: steep roof + posts
    px, py, pw, ph = x + w * 0.18, gy - h * 0.48, w * 0.64, h * 0.48
    d.polygon([(px, py), (px + pw / 2, py - h * 0.16), (px + pw, py)], fill=(120, 70, 40))
    d.rectangle([px, py, px + pw, py + ph], fill=(210, 185, 140))
    for i in range(6):
        qx = px + pw * (0.08 + i * 0.168)
        d.rectangle([qx - 2, py + 4, qx + 2, py + ph - 2], fill=(150, 110, 60))
    d.rectangle([px + pw * 0.44, py + ph * 0.5, px + pw * 0.56, py + ph], fill=(90, 60, 30))
    # ballot box + bird of paradise flower
    d.rectangle([x + w * 0.04, gy - h * 0.14, x + w * 0.16, gy], fill=(179, 35, 27))
    d.ellipse([x + w * 0.84, gy - h * 0.22, x + w * 0.92, gy - h * 0.12], fill=(255, 140, 40))
    d.ellipse([x + w * 0.86, gy - h * 0.28, x + w * 0.94, gy - h * 0.18], fill=(255, 210, 60))


def scene_courthouse(d, x, y, w, h):
    sky(d, x, y, w, h, (176, 200, 226), (232, 238, 242))
    gy = y + h * 0.74
    d.rectangle([x, gy, x + w, y + h], fill=(140, 140, 132))
    cx, cw = x + w * 0.5, w * 0.66
    d.polygon([(cx - cw / 2, gy - h * 0.52), (cx, gy - h * 0.66), (cx + cw / 2, gy - h * 0.52)],
              fill=(120, 120, 118))
    d.rectangle([cx - cw / 2, gy - h * 0.52, cx + cw / 2, gy], fill=(226, 220, 204))
    for i in range(5):
        px = cx - cw / 2 + cw * (0.12 + i * 0.19)
        d.rectangle([px - 3, gy - h * 0.50, px + 3, gy - 2], fill=(190, 184, 168))
    d.rectangle([cx - w * 0.07, gy - h * 0.22, cx + w * 0.07, gy], fill=(90, 70, 50))
    d.line([x + w * 0.10, gy - h * 0.34, x + w * 0.10, gy - h * 0.04], fill=(60, 60, 60), width=2)
    d.rectangle([x + w * 0.10, gy - h * 0.34, x + w * 0.22, gy - h * 0.26], fill=(179, 35, 27))
    d.rectangle([x + w * 0.10, gy - h * 0.26, x + w * 0.22, gy - h * 0.18], fill=(255, 255, 255))
    d.rectangle([x + w * 0.10, gy - h * 0.18, x + w * 0.22, gy - h * 0.10], fill=(179, 35, 27))


def scene_flood(d, x, y, w, h):
    sky(d, x, y, w, h, (140, 150, 160), (190, 196, 202))
    # rain streaks
    for i in range(14):
        rx = x + w * (0.04 + i * 0.07)
        d.line([rx, y + h * 0.05, rx - 3, y + h * 0.22], fill=(160, 170, 180), width=1)
    gy = y + h * 0.60
    d.rectangle([x, gy, x + w, y + h], fill=(90, 120, 150))
    d.rectangle([x, gy, x + w, gy + 3], fill=(140, 170, 200))
    # palm tree, left
    d.line([x + w * 0.16, gy, x + w * 0.16, gy - h * 0.34], fill=(120, 90, 50), width=4)
    for a in range(5):
        ang = math.pi * (0.15 + a * 0.18)
        d.line([x + w * 0.16, gy - h * 0.34,
                x + w * 0.16 + math.cos(ang) * w * 0.12, gy - h * 0.34 - math.sin(ang) * h * 0.12],
               fill=(40, 120, 60), width=3)
    # half-submerged car
    d.rectangle([x + w * 0.42, gy + h * 0.06, x + w * 0.86, gy + h * 0.20], fill=(200, 60, 50))
    d.polygon([(x + w * 0.50, gy + h * 0.06), (x + w * 0.56, gy - h * 0.02),
               (x + w * 0.74, gy - h * 0.02), (x + w * 0.80, gy + h * 0.06)], fill=(150, 200, 230))
    d.ellipse([x + w * 0.48, gy + h * 0.16, x + w * 0.56, gy + h * 0.24], fill=(30, 30, 30))
    d.ellipse([x + w * 0.74, gy + h * 0.16, x + w * 0.82, gy + h * 0.24], fill=(30, 30, 30))
    # ripple lines
    for i in range(3):
        d.arc([x + w * 0.30, gy + h * (0.26 + i * 0.04), x + w * 0.95, gy + h * (0.34 + i * 0.04)],
              0, 180, fill=(200, 220, 240), width=1)


def scene_basketball(d, x, y, w, h):
    sky(d, x, y, w, h, (200, 170, 120), (240, 210, 170))
    gy = y + h * 0.68
    d.rectangle([x, gy, x + w, y + h], fill=(190, 110, 60))
    for i in range(6):
        d.line([x + w * i / 6, gy, x + w * i / 6, y + h], fill=(160, 90, 40), width=1)
    d.line([x, gy + h * 0.14, x + w, gy + h * 0.14], fill=(255, 255, 255), width=2)
    # hoop, right
    d.line([x + w * 0.82, y + h * 0.10, x + w * 0.82, y + h * 0.34], fill=(60, 60, 60), width=3)
    d.rectangle([x + w * 0.74, y + h * 0.06, x + w * 0.90, y + h * 0.22], fill=(255, 255, 255),
                outline=(200, 60, 30), width=2)
    d.ellipse([x + w * 0.76, y + h * 0.22, x + w * 0.88, y + h * 0.28], fill=(220, 80, 30))
    d.line([x + w * 0.78, y + h * 0.28, x + w * 0.78, y + h * 0.38], fill=(255, 255, 255), width=1)
    d.line([x + w * 0.86, y + h * 0.28, x + w * 0.86, y + h * 0.38], fill=(255, 255, 255), width=1)
    # ball mid-air + two players
    d.ellipse([x + w * 0.52, y + h * 0.16, x + w * 0.60, y + h * 0.24], fill=(230, 120, 40),
              outline=(120, 60, 20), width=1)
    person(d, x + w * 0.24, gy + h * 0.26, h * 0.30, (30, 80, 160), (240, 240, 240))
    person(d, x + w * 0.44, gy + h * 0.26, h * 0.30, (220, 220, 220), (30, 30, 30))


def scene_satellite(d, x, y, w, h):
    sky(d, x, y, w, h, (70, 100, 150), (140, 170, 205))
    # earth curve, bottom
    d.ellipse([x - w * 0.05, y + h * 0.62, x + w * 1.05, y + h * 1.05], fill=(60, 120, 70))
    d.ellipse([x + w * 0.10, y + h * 0.66, x + w * 0.42, y + h * 0.86], fill=(90, 140, 90))
    d.ellipse([x + w * 0.62, y + h * 0.70, x + w * 0.86, y + h * 0.84], fill=(90, 140, 90))
    # satellite: body + two panels
    sx, sy = x + w * 0.5, y + h * 0.30
    d.rectangle([sx - w * 0.16, sy - h * 0.05, sx - w * 0.03, sy + h * 0.05], fill=(40, 80, 160))
    d.rectangle([sx + w * 0.03, sy - h * 0.05, sx + w * 0.16, sy + h * 0.05], fill=(40, 80, 160))
    d.rectangle([sx - w * 0.03, sy - h * 0.08, sx + w * 0.03, sy + h * 0.08], fill=(200, 200, 210))
    d.line([sx, sy - h * 0.08, sx, sy - h * 0.16], fill=(220, 220, 220), width=2)
    d.ellipse([sx - 2, sy - h * 0.18, sx + 2, sy - h * 0.14], fill=(255, 220, 80))
    # signal arcs
    for r in (h * 0.22, h * 0.30):
        d.arc([sx - r, sy - r, sx + r, sy + r], 200, 340, fill=(255, 220, 80), width=2)
    # stars
    for sx2, sy2 in ((0.12, 0.14), (0.86, 0.12), (0.24, 0.30), (0.90, 0.44)):
        d.ellipse([x + w * sx2 - 1, y + h * sy2 - 1, x + w * sx2 + 1, y + h * sy2 + 1], fill=(255, 255, 255))


def scene_oil(d, x, y, w, h):
    sky(d, x, y, w, h, (220, 190, 140), (244, 224, 190))
    sun(d, x + w * 0.85, y + h * 0.20, h * 0.09, fill=(250, 200, 90))
    gy = y + h * 0.70
    d.rectangle([x, gy, x + w, y + h], fill=(150, 120, 80))
    # two pumpjacks
    for bx in (0.16, 0.58):
        px = x + w * bx
        d.line([px, gy, px + w * 0.02, gy - h * 0.34], fill=(60, 60, 60), width=3)
        d.line([px + w * 0.02, gy - h * 0.34, px + w * 0.20, gy - h * 0.26], fill=(60, 60, 60), width=3)
        d.line([px + w * 0.20, gy - h * 0.26, px + w * 0.20, gy - h * 0.10], fill=(60, 60, 60), width=2)
        d.rectangle([px - w * 0.06, gy - h * 0.40, px + w * 0.06, gy - h * 0.34], fill=(40, 40, 40))
    # barrels
    for i in range(3):
        bx = x + w * (0.78 + i * 0.07)
        d.rectangle([bx, gy - h * 0.18, bx + w * 0.06, gy], fill=(40, 60, 90))
        d.line([bx, gy - h * 0.12, bx + w * 0.06, gy - h * 0.12], fill=(200, 200, 200), width=1)
    d.rectangle([x + w * 0.30, gy - h * 0.10, x + w * 0.44, gy], fill=(90, 90, 90))


def scene_desert(d, x, y, w, h):
    sky(d, x, y, w, h, (150, 190, 225), (235, 240, 245))
    sun(d, x + w * 0.80, y + h * 0.18, h * 0.09)
    gy = y + h * 0.62
    d.polygon([(x, gy), (x + w * 0.35, gy - h * 0.22), (x + w * 0.70, gy), (x + w, gy),
               (x + w, y + h), (x, y + h)], fill=(232, 196, 130))
    d.polygon([(x, gy + h * 0.10), (x + w * 0.55, gy - h * 0.08), (x + w, gy + h * 0.10),
               (x + w, y + h), (x, y + h)], fill=(214, 172, 100))
    # meeting table + flags
    d.rectangle([x + w * 0.30, gy + h * 0.10, x + w * 0.70, gy + h * 0.16], fill=(120, 80, 40))
    d.rectangle([x + w * 0.34, gy + h * 0.16, x + w * 0.36, gy + h * 0.30], fill=(90, 60, 30))
    d.rectangle([x + w * 0.64, gy + h * 0.16, x + w * 0.66, gy + h * 0.30], fill=(90, 60, 30))
    for i, c in enumerate(((220, 30, 30), (255, 255, 255), (30, 120, 60))):
        fx = x + w * (0.40 + i * 0.10)
        d.line([fx, gy - h * 0.06, fx, gy + h * 0.10], fill=(60, 60, 60), width=1)
        d.rectangle([fx, gy - h * 0.06, fx + w * 0.05, gy - h * 0.01], fill=c)
    person(d, x + w * 0.14, gy + h * 0.30, h * 0.26, (255, 255, 255), (60, 60, 60))
    person(d, x + w * 0.88, gy + h * 0.30, h * 0.26, (40, 60, 90), (40, 40, 40))


def scene_scales(d, x, y, w, h):
    sky(d, x, y, w, h, (170, 198, 226), (230, 236, 242))
    gy = y + h * 0.72
    d.rectangle([x, gy, x + w, y + h], fill=(150, 140, 125))
    # courthouse steps + columns, small
    d.rectangle([x + w * 0.08, gy - h * 0.30, x + w * 0.92, gy], fill=(226, 220, 204))
    for i in range(4):
        px = x + w * (0.16 + i * 0.22)
        d.rectangle([px - 3, gy - h * 0.30, px + 3, gy - 2], fill=(190, 184, 168))
    # scales of justice, centre
    cx, cy = x + w * 0.5, gy - h * 0.44
    d.line([cx, cy - h * 0.12, cx, cy + h * 0.12], fill=(160, 130, 40), width=3)
    d.line([cx - w * 0.18, cy - h * 0.08, cx + w * 0.18, cy - h * 0.08], fill=(160, 130, 40), width=3)
    for sx in (cx - w * 0.18, cx + w * 0.18):
        d.line([sx, cy - h * 0.08, sx, cy + h * 0.06], fill=(160, 130, 40), width=2)
        d.polygon([(sx - w * 0.07, cy + h * 0.06), (sx + w * 0.07, cy + h * 0.06), (sx, cy + h * 0.14)],
                  fill=(201, 162, 39))
    d.ellipse([cx - 3, cy - h * 0.15, cx + 3, cy - h * 0.09], fill=(201, 162, 39))


def scene_beirut(d, x, y, w, h):
    sky(d, x, y, w, h, (200, 190, 160), (238, 228, 205))
    gy = y + h * 0.70
    d.rectangle([x, gy, x + w, y + h], fill=(130, 125, 115))
    # city blocks
    for i, (bw, bh, c) in enumerate(((0.20, 0.30, (200, 180, 140)), (0.16, 0.42, (180, 160, 130)),
                                     (0.22, 0.26, (210, 190, 150)), (0.18, 0.36, (190, 170, 140)))):
        bx = x + w * (0.06 + i * 0.24)
        d.rectangle([bx, gy - h * bh, bx + w * bw, gy], fill=c)
        for wy in range(2):
            for wx in range(2):
                d.rectangle([bx + w * bw * (0.2 + wx * 0.4), gy - h * bh + h * (0.08 + wy * 0.14),
                             bx + w * bw * (0.32 + wx * 0.4), gy - h * bh + h * (0.14 + wy * 0.14)],
                            fill=(90, 110, 140))
    # protesters with placards
    person(d, x + w * 0.22, gy + h * 0.24, h * 0.26, (179, 35, 27), (40, 40, 40))
    person(d, x + w * 0.48, gy + h * 0.24, h * 0.26, (255, 255, 255), (40, 40, 40))
    person(d, x + w * 0.74, gy + h * 0.24, h * 0.26, (40, 80, 140), (40, 40, 40))
    d.rectangle([x + w * 0.30, gy - h * 0.02, x + w * 0.46, gy + h * 0.10], fill=(255, 255, 255),
                outline=(60, 60, 60), width=1)
    d.rectangle([x + w * 0.60, gy - h * 0.02, x + w * 0.76, gy + h * 0.10], fill=(255, 240, 180),
                outline=(60, 60, 60), width=1)


def scene_tennis(d, x, y, w, h):
    sky(d, x, y, w, h, (150, 190, 220), (220, 232, 240))
    gy = y + h * 0.66
    # court: green surround, blue playing area
    d.rectangle([x, gy, x + w, y + h], fill=(80, 140, 90))
    d.rectangle([x + w * 0.08, gy + h * 0.04, x + w * 0.92, y + h - 2], fill=(70, 110, 190))
    d.rectangle([x + w * 0.08, gy + h * 0.04, x + w * 0.92, y + h - 2], outline=(255, 255, 255), width=2)
    d.line([x + w * 0.08, gy + h * 0.18, x + w * 0.92, gy + h * 0.18], fill=(255, 255, 255), width=2)
    # net
    d.line([x + w * 0.08, gy + h * 0.10, x + w * 0.92, gy + h * 0.10], fill=(30, 30, 30), width=2)
    # ball + racket
    d.ellipse([x + w * 0.66, y + h * 0.14, x + w * 0.72, y + h * 0.20], fill=(200, 230, 60),
              outline=(120, 150, 40), width=1)
    d.ellipse([x + w * 0.16, y + h * 0.30, x + w * 0.26, y + h * 0.42], fill=(230, 230, 230),
              outline=(60, 60, 60), width=2)
    d.line([x + w * 0.21, y + h * 0.42, x + w * 0.28, y + h * 0.56], fill=(120, 80, 40), width=3)
    person(d, x + w * 0.46, gy + h * 0.28, h * 0.28, (255, 255, 255), (30, 60, 120))


SCENES = {
    "kyiv": scene_kyiv, "parliament": scene_parliament, "beijing": scene_beijing,
    "png": scene_png, "courthouse": scene_courthouse, "flood": scene_flood,
    "basketball": scene_basketball, "satellite": scene_satellite, "oil": scene_oil,
    "desert": scene_desert, "scales": scene_scales, "beirut": scene_beirut,
    "tennis": scene_tennis,
}

# ---------------------------------------------------------------- map
def load_land():
    with open(os.path.join(HERE, "land-ne110m.geojson")) as f:
        data = json.load(f)
    polys = []
    for feat in data["features"]:
        geom = feat["geometry"]
        if geom["type"] == "Polygon":
            polys.append(geom["coordinates"])
        elif geom["type"] == "MultiPolygon":
            polys.extend(geom["coordinates"])
    return polys


def point_in_ring(lon, lat, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat):
            xint = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < xint:
                inside = not inside
        j = i
    return inside


def point_on_land(lon, lat, polys):
    for poly in polys:
        if point_in_ring(lon, lat, poly[0]):
            for hole in poly[1:]:
                if point_in_ring(lon, lat, hole):
                    return False
            return True
    return False


# equirectangular map window: lon -180..180, lat -60..84
MAP_LON0, MAP_LON1, MAP_LAT0, MAP_LAT1 = -180.0, 180.0, -60.0, 84.0


def project(lon, lat, mx, my, mw, mh):
    px = mx + (lon - MAP_LON0) / (MAP_LON1 - MAP_LON0) * mw
    py = my + (MAP_LAT1 - lat) / (MAP_LAT1 - MAP_LAT0) * mh
    return px, py


# pin label offsets (px) so the crowded Europe cluster does not overlap
PIN_DX = {6: (-9, 8), 8: (-7, -5), 9: (8, -6), 13: (-9, 7), 12: (3, 6), 1: (5, -3)}


def draw_map(d, mx, my, mw, mh, polys):
    d.rectangle([mx, my, mx + mw, my + mh], fill=(214, 228, 240))
    d.rectangle([mx, my, mx + mw, my + mh], outline=RULE, width=1)
    for poly in polys:
        for ring in poly:
            pts = []
            prev = None
            for lon, lat in ring:
                if lat < MAP_LAT0 or lat > MAP_LAT1:
                    continue
                px, py = project(lon, lat, mx, my, mw, mh)
                if prev is not None and abs(px - prev[0]) > mw * 0.4:
                    if len(pts) > 2:
                        d.polygon(pts, fill=(188, 178, 148))
                    pts = []
                pts.append((px, py))
                prev = (px, py)
            if len(pts) > 2:
                d.polygon(pts, fill=(188, 178, 148))
    # ocean labels
    fnt = font(SANS_B, 7)
    for label, lon, lat in (("PACIFIC", -155, -28), ("ATLANTIC", -30, -18),
                            ("INDIAN OCEAN", 78, -32)):
        px, py = project(lon, lat, mx, my, mw, mh)
        d.text((px - tw(d, label, fnt) / 2, py), label, font=fnt, fill=(110, 130, 150))
    # pins
    fnt_n = font(SANS_B, 8)
    for n, label, lat, lon, region in PINS:
        px, py = project(lon, lat, mx, my, mw, mh)
        dx, dy = PIN_DX.get(n, (0, 0))
        cx, cy = px + dx, py + dy
        if (dx, dy) != (0, 0):
            d.line([px, py, cx, cy], fill=(60, 60, 60), width=1)
        col = REGION_COLORS[region]
        d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=col, outline=(255, 255, 255), width=1)
        num = str(n)
        d.text((cx - tw(d, num, fnt_n) / 2, cy - 5), num, font=fnt_n, fill=(255, 255, 255))


# ---------------------------------------------------------------- cards
def render_scene(name, sw, sh):
    """Render one scene into its own image, so no scene can ever paint
    outside its box (a wide earth curve or smoke puff stays clipped)."""
    im = Image.new("RGB", (sw, sh), PAPER)
    sd = ImageDraw.Draw(im)
    SCENES[name](sd, 0, 0, sw, sh)
    return im


def draw_lead(img, d, x, y, w, h, story):
    d.rectangle([x, y, x + w, y + h], outline=RULE, width=1)
    scene_h = 120
    img.paste(render_scene(story["scene"], w - 2, scene_h - 2), (x + 1, y + 1))
    # punch banner across scene bottom
    ph = 20
    d.rectangle([x, y + scene_h - ph, x + w, y + scene_h], fill=DARKRED)
    fnt_p = font(SANS_B, 11)
    ptxt = story["punch"]
    if tw(d, ptxt, fnt_p) > w - 12:
        raise ValueError(f"lead punch too wide: {ptxt!r}")
    d.text((x + (w - tw(d, ptxt, fnt_p)) / 2, y + scene_h - ph + 4), ptxt, font=fnt_p,
           fill=(255, 255, 255))
    badge(d, x + w - 4, y + 4, story["badge"], BADGE_FILL[story["badge"]])
    cy = y + scene_h + 6
    fnt_k = font(SANS_B, 9)
    d.text((x + 2, cy), story["kicker"], font=fnt_k, fill=RED)
    cy += 14
    cy = fit_text(d, story["headline"], font(SERIF, 17), w - 8, 2, 21, x + 2, cy, INK)
    cy += 3
    cy = fit_text(d, story["deck"], font(SANS, 11), w - 8, 2, 14, x + 2, cy, (60, 58, 52))
    cy += 4
    fnt_s = font(SANS, 9)
    d.text((x + 2, cy), "Source: " + story["source"], font=fnt_s, fill=GREY)
    if cy + 12 > y + h:
        raise ValueError(f"lead {story['n']} overflows card bottom")
    # story number tab, top-left of scene
    d.rectangle([x + 1, y + 1, x + 21, y + 15], fill=NAVY)
    d.text((x + 5, y + 3), str(story["n"]), font=font(SANS_B, 9), fill=(255, 255, 255))


def draw_mid(img, d, x, y, w, h, story):
    d.rectangle([x, y, x + w, y + h], outline=RULE, width=1)
    scene_h = 44
    img.paste(render_scene(story["scene"], w - 2, scene_h - 2), (x + 1, y + 1))
    # punch strip at scene BOTTOM (like the leads): the top of the scene —
    # sky, rooflines, satellite, hoop — stays fully visible.
    ph = 14
    d.rectangle([x + 1, y + scene_h - 1 - ph, x + w - 1, y + scene_h - 1], fill=(26, 26, 26))
    fnt_p = font(SANS_B, 9)
    ptxt = story["punch"]
    if tw(d, ptxt, fnt_p) > w - 28:
        raise ValueError(f"mid punch too wide: {ptxt!r}")
    d.text((x + 22, y + scene_h - 1 - ph + 2), ptxt, font=fnt_p, fill=(255, 255, 255))
    badge(d, x + w - 4, y + 4, story["badge"], BADGE_FILL[story["badge"]])
    cy = y + scene_h + 4
    fnt_k = font(SANS_B, 8)
    d.text((x + 2, cy), story["kicker"], font=fnt_k, fill=RED)
    cy += 12
    cy = fit_text(d, story["headline"], font(SERIF, 11), w - 6, 2, 13, x + 2, cy, INK)
    cy += 2
    cy = fit_text(d, story["deck"], font(SANS, 9), w - 6, 2, 10, x + 2, cy, (60, 58, 52))
    cy += 2
    fnt_s = font(SANS, 8)
    d.text((x + 2, cy), "Source: " + story["source"], font=fnt_s, fill=GREY)
    if cy + 11 > y + h:
        raise ValueError(f"mid {story['n']} overflows card bottom")
    d.rectangle([x + 1, y + 1, x + 17, y + 14], fill=NAVY)
    d.text((x + 4, y + 3), str(story["n"]), font=font(SANS_B, 8), fill=(255, 255, 255))


# ---------------------------------------------------------------- page
def render():
    polys = load_land()
    # validator: every pin sits on land (raw lat/lon, before jitter)
    for n, label, lat, lon, region in PINS:
        if not point_on_land(lon, lat, polys):
            raise ValueError(f"pin {n} {label} ({lat}, {lon}) is NOT on land")

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # top bar
    d.rectangle([0, 0, W, 16], fill=NAVY)
    fnt_tb = font(SANS_B, 10)
    d.text((8, 3), "THE WORLD IN ONE DAY", font=fnt_tb, fill=(255, 255, 255))
    right = "45 DATED STORIES · 13 REGIONS · 31 FIELDS · ALL FROM THURSDAY 3 DECEMBER 2026"
    if tw(d, right, fnt_tb) > W - 180:
        raise ValueError("top bar right text too wide")
    d.text((W - 8 - tw(d, right, fnt_tb), 3), right, font=fnt_tb, fill=(255, 255, 255))

    # masthead
    fnt_m = font(SERIF, 46)
    mast = "Thursday 3 December 2026"
    d.text(((W - tw(d, mast, fnt_m)) / 2, 20), mast, font=fnt_m, fill=INK)
    d.line([8, 68, W - 8, 68], fill=RULE, width=1)
    # deck
    fnt_d = font(SERIF_IT, 15)
    deck = "Kyiv toll rises to 25 · Rajya Sabha votes today · Kim ends Beijing visit"
    d.text(((W - tw(d, deck, fnt_d)) / 2, 72), deck, font=fnt_d, fill=RED)

    # number strip
    y = 90
    cw = (W - 16) // 6
    d.line([8, y - 2, W - 8, y - 2], fill=RULE, width=1)
    for i, (num, label) in enumerate(NUMBERS):
        cx = 8 + cw * i
        fnt_n = font(SERIF, 24)
        d.text((cx + (cw - tw(d, num, fnt_n)) / 2, y), num, font=fnt_n, fill=NAVY)
        fnt_l = font(SANS_B, 8)
        lab = wrap(d, label, fnt_l, cw - 6)
        if len(lab) > 2:
            raise ValueError(f"number label too long: {label!r}")
        draw_lines(d, lab, fnt_l, cx + 3, y + 26, cw - 6, 2, 9, fill=GREY)
        if i:
            d.line([cx, y + 2, cx, y + 40], fill=RULE, width=1)
    d.line([8, y + 46, W - 8, y + 46], fill=RULE, width=1)

    # region pills
    y = 142
    counts = {}
    for s in LEADS + MIDS:
        counts[s["region"]] = counts.get(s["region"], 0) + 1
    for n, _, _, region, _ in ALSO:
        counts[region] = counts.get(region, 0) + 1
    fnt_pill = font(SANS_B, 9)
    pills = [(r, counts.get(r, 0)) for r in REGION_COLORS]
    widths = [int(tw(d, f"{r} {c}", fnt_pill)) + 14 for r, c in pills]
    total = sum(widths) + 6 * (len(pills) - 1)
    if total > W - 16:
        raise ValueError(f"region pills too wide: {total}px > {W - 16}px")
    px = 8 + (W - 16 - total) // 2
    for (r, c), wdt in zip(pills, widths):
        d.rounded_rectangle([px, y, px + wdt, y + 16], radius=8, fill=REGION_COLORS[r])
        d.text((px + 7, y + 3), f"{r} {c}", font=fnt_pill, fill=(255, 255, 255))
        px += wdt + 6
    d.line([8, y + 21, W - 8, y + 21], fill=RULE, width=1)

    # UTC strip
    y = 168
    d.rectangle([8, y, W - 8, y + 18], fill=NAVY)
    fnt_u = font(SANS_B, 9)
    d.text((14, y + 4), "THURSDAY IN UTC", font=fnt_u, fill=GOLD)
    ux = 130
    slot_w = (W - 8 - ux) // 6
    for t, label in UTC_SLOTS:
        d.text((ux, y + 4), t, font=font(SANS_B, 9), fill=(255, 255, 255))
        if tw(d, label, font(SANS, 9)) > slot_w - 40:
            raise ValueError(f"UTC slot label too wide: {label!r}")
        d.text((ux + 36, y + 4), label, font=font(SANS, 9), fill=(220, 220, 220))
        ux += slot_w

    # leads
    ly, lh, lw = 192, 236, 326
    for i, story in enumerate(LEADS):
        draw_lead(img, d, 8 + i * (lw + 8), ly, lw, lh, story)

    # mids: two rows of five
    mw = 197
    for row in range(2):
        for col in range(5):
            story = MIDS[row * 5 + col]
            draw_mid(img, d, 8 + col * (mw + 8), 434 + row * 124, mw, 122, story)

    # bottom band
    by = 684
    d.line([8, by - 4, W - 8, by - 4], fill=RULE, width=1)
    # ALSO, three columns
    fnt_ah = font(SANS_B, 11)
    d.text((8, by), "ALSO ON THURSDAY 3 DECEMBER — 32 MORE DATED STORIES", font=fnt_ah, fill=NAVY)
    col_w = 210
    cols = [ALSO[0:11], ALSO[11:22], ALSO[22:32]]
    fnt_a = font(SANS, 9)
    fnt_as = font(SANS, 8)
    for ci, col in enumerate(cols):
        cx = 8 + ci * (col_w + 8)
        cy = by + 20
        for n, headline, source, region, field in col:
            line = f"{n} {headline}"
            if tw(d, line, fnt_a) + tw(d, f" ({source})", fnt_as) > col_w:
                raise ValueError(f"ALSO line too wide: {line} ({source})")
            d.text((cx, cy), line, font=fnt_a, fill=INK)
            d.text((cx + tw(d, line, fnt_a) + 2, cy + 1), f"({source})", font=fnt_as, fill=GREY)
            cy += 15
    # map, right
    mx, mw2 = 664, W - 8 - 664
    d.text((mx, by), "WHERE IT HAPPENED", font=fnt_ah, fill=NAVY)
    my = by + 20
    mh = 140
    draw_map(d, mx, my, mw2, mh, polys)
    # pin legend, two columns
    ly2 = my + mh + 8
    fnt_lg = font(SANS, 9)
    for i, (n, label, lat, lon, region) in enumerate(PINS):
        lx = mx + (i % 2) * 176
        ly3 = ly2 + (i // 2) * 12
        col = REGION_COLORS[region]
        d.ellipse([lx, ly3 + 1, lx + 9, ly3 + 10], fill=col)
        d.text((lx + 2, ly3), str(n), font=font(SANS_B, 7), fill=(255, 255, 255))
        d.text((lx + 13, ly3), label, font=fnt_lg, fill=INK)
    # HOW SURE legend
    hy = ly2 + 7 * 12 + 5
    fnt_hs = font(SANS_B, 8)
    d.text((mx, hy), "HOW SURE:", font=fnt_hs, fill=INK)
    hs = "CONFIRMED ≥2 outlets · OFFICIAL authority · REPORTED 1 outlet · CLAIM one side"
    fit_text(d, hs, font(SANS, 8), mw2, 1, 11, mx, hy + 11, GREY)

    # DATE CHECK box
    dy = 972
    d.rectangle([8, dy, W - 8, dy + 40], outline=RED, width=2)
    d.rectangle([8, dy, 108, dy + 40], fill=RED)
    fnt_dc = font(SANS_B, 10)
    d.text((14, dy + 6), "DATE", font=fnt_dc, fill=(255, 255, 255))
    d.text((14, dy + 20), "CHECK", font=fnt_dc, fill=(255, 255, 255))
    fit_text(d, DATE_CHECK, font(SANS, 9), W - 8 - 118, 3, 12, 118, dy + 3, INK)

    # footer
    fnt_f = font(SANS, 8)
    foot = ("Scenes are drawings, not photos. Times in UTC. Read at BBC · Reuters · AP · PTI · AFP · CNN · "
            "TOI · NewKerala · ESA · UK govt · Sportbible · Field Level Media · TheQRD · Pantone.")
    if tw(d, foot, fnt_f) > W - 16:
        raise ValueError("footer too wide")
    d.text((8, 1014), foot, font=fnt_f, fill=GREY)

    return img


def main():
    img = render()
    # Flat art quantizes cleanly to 256 colours and drops the file from
    # ~205 KB to ~78 KB, far under the 200 KB cap. No dithering: edges stay
    # crisp. Quantization is deterministic, so the two renders stay identical.
    img = img.quantize(colors=256, method=Image.Quantize.MEDIANCUT,
                       dither=Image.Dither.NONE)
    out = os.path.join(HERE, "entry.png")
    img.save(out, "PNG", optimize=True)
    size = os.path.getsize(out)
    sha = hashlib.sha256(open(out, "rb").read()).hexdigest()
    print(f"entry.png  {W}x{H}  {size} bytes  sha256={sha}")
    # counts gate
    regions = set()
    fields = set()
    for s in LEADS + MIDS:
        regions.add(s["region"])
        fields.add(s["field"])
    for _, _, _, r, f in ALSO:
        regions.add(r)
        fields.add(f)
    total = len(LEADS) + len(MIDS) + len(ALSO)
    print(f"stories={total} regions={len(regions)} fields={len(fields)} "
          f"result_cards={len(LEADS) + len(MIDS)}/13 also={len(ALSO)}")
    assert total == 45, total
    assert len(regions) == 13, regions
    assert len(fields) >= 30, fields
    assert len(ALSO) == 32
    # UTC latest event gate
    latest = max(t for t, _ in UTC_SLOTS)
    print(f"latest UTC event: {latest}")
    assert latest >= "21:00", latest
    if size >= 200 * 1024:
        raise SystemExit(f"FAIL: entry.png {size} bytes >= 200 KB")


if __name__ == "__main__":
    main()
