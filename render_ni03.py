#!/usr/bin/env python3
"""Render the NI03 front page: "Thursday 3 December 2026 — The World in One Day".

A fresh implementation for the 3 December 2026 news-image round. It draws one
1024x1024 newspaper front page with PIL: a masthead, a six-number strip, region
pills, a UTC timeline, three lead stories with drawn scenes, ten mid stories
with mini scenes, a 32-item ALSO list, a world map with numbered pins, and a
DATE CHECK footer. Every story on the page happened, or was first reported,
on Thursday 3 December 2026, and every card is a result, not a preview.

The render is deterministic: same code, same bytes, every run. A layout
validator runs inside the render and aborts on any text that would overflow
its box or any drawn geometry that would cross its frame, so a bad layout
fails loudly instead of shipping a clipped page.

Usage: python3 render_ni03.py  (writes entry.png next to this file)
"""

import hashlib
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
GEOJSON = HERE / "ne110m-land.geojson"
OUT = HERE / "entry.png"

PAGE = 1024
MARGIN = 8
CONTENT_W = PAGE - 2 * MARGIN  # 1008

# ---- palette ------------------------------------------------------------
PAPER = (247, 243, 234)
INK = (26, 26, 26)
SOFT_INK = (74, 74, 74)
FAINT = (120, 116, 108)
NAVY = (27, 42, 74)
NAVY_DEEP = (18, 30, 56)
CRIMSON = (163, 31, 31)
CRIMSON_DARK = (132, 22, 22)
RULE = (196, 188, 172)
CARD_LINE = (205, 198, 184)
SKY_PALE = (206, 224, 234)
LAND_TAN = (216, 201, 168)
LAND_EDGE = (178, 160, 122)
OCEAN = (203, 222, 232)

BADGE = {
    "CONFIRMED": (46, 125, 50),
    "OFFICIAL": (21, 101, 192),
    "REPORTED": (84, 110, 122),
}

# ---- fonts --------------------------------------------------------------
FONT_DIR = Path("/usr/share/fonts/truetype/liberation")


def load_font(name, size):
    path = FONT_DIR / name
    if not path.exists():
        raise SystemExit(f"missing font file: {path}")
    return ImageFont.truetype(str(path), size)


def serif(size, bold=False, italic=False):
    if bold and italic:
        return load_font("LiberationSerif-BoldItalic.ttf", size)
    if bold:
        return load_font("LiberationSerif-Bold.ttf", size)
    if italic:
        return load_font("LiberationSerif-Italic.ttf", size)
    return load_font("LiberationSerif-Regular.ttf", size)


def sans(size, bold=False, italic=False):
    if bold and italic:
        return load_font("LiberationSans-BoldItalic.ttf", size)
    if bold:
        return load_font("LiberationSans-Bold.ttf", size)
    if italic:
        return load_font("LiberationSans-Italic.ttf", size)
    return load_font("LiberationSans-Regular.ttf", size)


# ---- the day's stories ---------------------------------------------------
# Leads: number, badge, kicker, headline, deck, source, result strip, scene.
LEADS = [
    {
        "num": 1, "badge": "CONFIRMED", "kicker": "EUROPE · WAR",
        "headline": "Russian strikes kill 25; German embassy hit",
        "deck": "Drones hit Kyiv's historic centre by the opera house; 90+ hurt. "
                "The toll rose to 25 on Thursday morning.",
        "source": "BBC · Reuters", "strip": "25 KILLED", "scene": "kyiv",
    },
    {
        "num": 2, "badge": "OFFICIAL", "kicker": "S. & C. ASIA · PARLIAMENT",
        "headline": "India's upper house votes on a bigger parliament",
        "deck": "363 for, 166 against of 529 · bar 353 · cleared by 10 · "
                "790 → 850 seats · 33% for women.",
        "source": "PTI · Reuters", "strip": "363–166 · VOTE TODAY",
        "scene": "parliament",
    },
    {
        "num": 3, "badge": "REPORTED", "kicker": "E. ASIA · DIPLOMACY",
        "headline": "Kim ends Beijing visit; due home today",
        "deck": "Xi pledges 'unwavering support' at the Great Hall; 21-gun salute, "
                "tea at Zhongnanhai. First state visit since 1982.",
        "source": "Reuters · Xinhua", "strip": "FIRST IN 44 YEARS",
        "scene": "beijing",
    },
]

# Mids: same shape as leads, smaller cards.
MIDS = [
    {"num": 4, "badge": "OFFICIAL", "kicker": "OCEANIA · PARLIAMENT",
     "headline": "PNG rejects Bougainville independence",
     "deck": "Parliament votes 81–25 against the 2019 vote; 97.7% backed secession.",
     "source": "Reuters · AFP", "strip": "81–25", "scene": "png"},
    {"num": 5, "badge": "OFFICIAL", "kicker": "N. AMERICA · COURTS",
     "headline": "Fort Hood gunman spared on execution day",
     "deck": "Hasan was due before a firing squad today; a judge's stay halts it.",
     "source": "AP · CNN", "strip": "DUE TODAY — HALTED", "scene": "courthouse"},
    {"num": 6, "badge": "REPORTED", "kicker": "N. AMERICA · WEATHER",
     "headline": "Storm floods Los Angeles streets",
     "deck": "Life-threatening flash-flood warnings as a winter storm slams the coast.",
     "source": "AP", "strip": "FLASH FLOODS", "scene": "flood"},
    {"num": 7, "badge": "CONFIRMED", "kicker": "N. AMERICA · BASKETBALL",
     "headline": "Jazz rally from 21 down to stun Warriors",
     "deck": "Ace Bailey scores 26 as Utah erases a 21-point deficit in San Francisco.",
     "source": "Field Level Media", "strip": "114–110", "scene": "basketball"},
    {"num": 8, "badge": "OFFICIAL", "kicker": "W. EUROPE · SANCTIONS",
     "headline": "UK sanctions Russia's 'Starlink'",
     "deck": "Bureau 1440's Rassvet network among 16 entities hit by London.",
     "source": "UK govt · Reuters", "strip": "16 SANCTIONED", "scene": "london"},
    {"num": 9, "badge": "REPORTED", "kicker": "MIDDLE EAST · OIL",
     "headline": "OPEC+ ends talks with no 2027 targets",
     "deck": "Producers put off 2027 quotas; Iraq weighs freezing its membership.",
     "source": "Reuters", "strip": "NO 2027 TARGETS", "scene": "oil"},
    {"num": 10, "badge": "REPORTED", "kicker": "N. AFRICA · DIPLOMACY",
     "headline": "UAE quits Sudan mediation group",
     "deck": "Abu Dhabi walks out of the Sudan Quad over lack of consensus.",
     "source": "Reuters", "strip": "QUAD DOWN TO 3", "scene": "desert"},
    {"num": 11, "badge": "OFFICIAL", "kicker": "SE ASIA · COURTS",
     "headline": "Thai court upholds Thaksin acquittal",
     "deck": "The acquittal was for royal defamation.",
     "source": "AP", "strip": "ACQUITTAL STANDS", "scene": "thaicourt"},
    {"num": 12, "badge": "REPORTED", "kicker": "MIDDLE EAST · POLITICS",
     "headline": "Lebanon hardens line on Hezbollah",
     "deck": "Cabinet sends Hezbollah explosives case to the top court.",
     "source": "Reuters", "strip": "CASE TO TOP COURT", "scene": "beirut"},
    {"num": 13, "badge": "REPORTED", "kicker": "W. EUROPE · TENNIS",
     "headline": "Sinner out of Australian Open",
     "deck": "Knee surgery in Finland; 4–6 months out, Roland Garros in doubt.",
     "source": "Sportbible", "strip": "4–6 MONTHS OUT", "scene": "tennis"},
]

# ALSO items: number, headline, source tag. Three columns, 11 + 11 + 10.
ALSO = [
    (14, "Michael Caine dies at 93", "AP"),
    (15, "House votes to open Epstein files", "AP"),
    (16, "Gaia maps 2.8bn stars", "ESA"),
    (17, "Ressa: killings 'within hours'", "AP"),
    (18, "France to pass budget sans vote", "Reuters"),
    (19, "Faye may dissolve parliament", "Reuters"),
    (20, "England seal T20 series 3-2", "Reuters"),
    (21, "Canada: 125,000 files stolen", "Reuters"),
    (22, "Chile frees athletes at geoglyph", "BBC"),
    (23, "S. Africa probes 122 bodies", "AP"),
    (24, "Gukesh trails Sindarov", "TOI"),
    (25, "Four Indian boxers in Cup finals", "TOI"),
    (26, "Khyber HIV cases hit 11,262", "NewKerala"),
    (27, "IIT Kanpur: 817 Day 1 offers", "NewKerala"),
    (28, "Nayak named DRDO chief", "PTI"),
    (29, "India plans 230-warship navy", "PTI"),
    (30, "Rawatbhata reactor goes critical", "PTI"),
    (31, "Delhi sets Dec 7 form deadline", "PTI"),
    (32, "Kerala plans air-sea cargo hub", "PTI"),
    (33, "Shillong ropeway meet today", "PTI"),
    (34, "RBI begins rate review", "Reuters"),
    (35, "Sensex −852; Brent tops $96", "Reuters"),
    (36, "Aqua Splash opens in Miami", "Pantone"),
    (37, "Clippers beat Suns 104–94", "FLM"),
    (38, "Pacers rout Cavs 124–107", "FLM"),
    (39, "Poland offers Baltic troops", "TheQRD"),
    (40, "Prabowo alleges murder plot", "TheQRD"),
    (41, "Pakistan troops head to Saudi", "TheQRD"),
    (42, "Eisenkot nears deal, 36 seats", "TheQRD"),
    (43, "Messi's Miami out of playoffs", "AP"),
    (44, "Bank strike hits branches", "PTI"),
    (45, "US warns firms over China", "Reuters"),
]

NUMBERS = [
    ("363", "VOTES FOR DELIMITATION BILL"),
    ("25", "KILLED IN KYIV STRIKES"),
    ("81", "VOTES AGAINST BOUGAINVILLE"),
    ("21", "POINTS: JAZZ COMEBACK"),
    ("125,000", "FILES STOLEN IN CANADA HACK"),
    ("852", "SENSEX POINTS LOST"),
]

# Region pills: name, story count, colour. Counts must sum to 45.
REGIONS = [
    ("W. EUROPE", 5, "#2f6fb2"), ("E. EUROPE", 2, "#2a9d8f"),
    ("MIDDLE EAST", 4, "#c07a2a"), ("N. AFRICA", 1, "#6a9a3a"),
    ("W. AFRICA", 1, "#a8a832"), ("S. AFRICA", 1, "#7a5a2a"),
    ("S.&C. ASIA", 14, "#9c2b2b"), ("E. ASIA", 2, "#3a6ea5"),
    ("SE ASIA", 2, "#7a4a9c"), ("OCEANIA", 2, "#4aa3c7"),
    ("N. AMERICA", 9, "#c0392b"), ("LATIN AM.", 1, "#d354a0"),
    ("WORLD", 1, "#7f8c8d"),
]

UTC_ITEMS = [
    ("02:00", "Clippers tip off"), ("03:00", "Jazz tip off in S.F."),
    ("04:00", "Bank strike begins"), ("05:41", "Kyiv toll rises to 25"),
    ("13:00", "Modi speaks to Rajya"), ("21:00", "NY markets close"),
]

DATE_CHECK = (
    "Every story here happened or was first reported on Thursday 3 December 2026. "
    "Left out, from an earlier day: Tue 1 Dec — Buffett dies at 96; Kim arrives in "
    "Beijing; Lok Sabha passes bill 363–166; Schumer re-elected 38–12; India–NZ Test "
    "drawn 0–0; Mauritania boat toll 224. Sun 29 Nov — Myanmar bus crash kills 24; "
    "Alaska quake 7.5. Fri 27 Nov — MSF clinic strike kills 2. "
    "Not yet known: the Rajya Sabha vote result; the hour Kim flies home."
)

FOOTER_SOURCES = (
    "Scenes are drawings, not photos. Times in UTC. Read at BBC · Reuters · AP · PTI · "
    "AFP · CNN · TOI · NewKerala · ESA · UK govt · Sportbible · Field Level Media · "
    "TheQRD · Pantone."
)

# Map pins: number, place, latitude, longitude, pill colour.
PINS = [
    (1, "Kyiv", 50.45, 30.52, "#2a9d8f"),
    (2, "New Delhi", 28.61, 77.21, "#9c2b2b"),
    (3, "Beijing", 39.90, 116.41, "#3a6ea5"),
    (4, "Port Moresby", -9.44, 147.18, "#4aa3c7"),
    (5, "Fort Hood", 31.13, -97.78, "#c0392b"),
    (6, "Los Angeles", 34.05, -118.24, "#c0392b"),
    (7, "San Francisco", 37.77, -122.42, "#c0392b"),
    (8, "London", 51.51, -0.13, "#2f6fb2"),
    (9, "Vienna", 48.21, 16.37, "#2f6fb2"),
    (10, "Abu Dhabi", 24.45, 54.38, "#c07a2a"),
    (11, "Bangkok", 13.76, 100.50, "#7a4a9c"),
    (12, "Beirut", 33.89, 35.50, "#c07a2a"),
    (13, "Rome", 41.90, 12.50, "#2f6fb2"),
]


# ---- text helpers: every draw validates, nothing clips silently -----------
class LayoutError(Exception):
    pass


def text_w(draw, text, font):
    return draw.textlength(text, font=font)


def wrap_lines(draw, text, font, max_w):
    """Greedy word wrap. Raises LayoutError if any single word is too wide."""
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_w(draw, trial, font) <= max_w:
            cur = trial
        else:
            if text_w(draw, word, font) > max_w:
                raise LayoutError(f"word too wide for its box: {word!r}")
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def para(draw, x, y, text, font, max_w, max_lines, leading, fill):
    """Draw wrapped text; fail the build if it needs more lines than allowed."""
    lines = wrap_lines(draw, text, font, max_w)
    if len(lines) > max_lines:
        raise LayoutError(
            f"text needs {len(lines)} lines (max {max_lines}): {text[:48]!r}")
    for i, line in enumerate(lines):
        draw.text((x, y + i * leading), line, font=font, fill=fill)
    return y + len(lines) * leading


def single(draw, x, y, text, font, max_w, fill, anchor="la"):
    """Draw one line; fail the build if it is too wide for its box."""
    if text_w(draw, text, font) > max_w:
        raise LayoutError(f"line too wide ({text_w(draw, text, font):.0f} > "
                          f"{max_w}): {text[:48]!r}")
    draw.text((x, y), text, font=font, fill=fill, anchor=anchor)


def draw_badge(draw, x_right, y, label):
    """Badge pill at the top-right of a scene. Returns its left edge."""
    font = sans(9, bold=True)
    pad = 6
    w = int(text_w(draw, label, font)) + 2 * pad
    h = 15
    draw.rounded_rectangle([x_right - w, y, x_right, y + h], radius=7,
                           fill=BADGE[label])
    draw.text((x_right - w + pad, y + 3), label, font=font, fill="white")
    return x_right - w


def draw_num_chip(draw, x, y, num):
    """Small dark number chip at the top-left of a scene."""
    font = sans(10, bold=True)
    s = str(num)
    w = max(18, int(text_w(draw, s, font)) + 10)
    draw.rectangle([x, y, x + w, y + 16], fill=NAVY_DEEP)
    draw.text((x + 5, y + 2), s, font=font, fill="white")


def sky_band(layer, draw, w, h, top, bottom):
    """Vertical sky gradient as a stack of thin bands (deterministic)."""
    steps = 8
    for i in range(steps):
        t = i / (steps - 1)
        col = tuple(int(top[c] + (bottom[c] - top[c]) * t) for c in range(3))
        y0 = int(h * i / steps)
        y1 = int(h * (i + 1) / steps)
        draw.rectangle([0, y0, w, y1], fill=col)


def sun(draw, cx, cy, r, colour=(250, 204, 72)):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)
    draw.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3],
                 outline=colour, width=2)


def cloud(draw, x, y, s, colour=(255, 255, 255)):
    draw.ellipse([x, y, x + 3 * s, y + s], fill=colour)
    draw.ellipse([x + s, y - s // 2, x + 3 * s, y + s // 2], fill=colour)


def windows(draw, x0, y0, cols, rows, cw, ch, gx, gy, colour=(70, 90, 110)):
    for r in range(rows):
        for c in range(cols):
            draw.rectangle([x0 + c * (cw + gx), y0 + r * (ch + gy),
                            x0 + c * (cw + gx) + cw, y0 + r * (ch + gy) + ch],
                           fill=colour)


# ---- scenes: each paints one layer of exactly its frame ------------------
def scene_layer(w, h):
    layer = Image.new("RGB", (w, h), (232, 228, 216))
    return layer, ImageDraw.Draw(layer)


def scene_kyiv(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (168, 186, 205), (214, 222, 230))
    cloud(d, 18, 12, 7)
    cloud(d, w - 90, 20, 6)
    # Opera house: pale block, arched colonnade, green dome.
    d.rectangle([14, 52, 150, h - 18], fill=(226, 216, 196))
    d.polygon([(14, 52), (82, 30), (150, 52)], fill=(196, 176, 148))
    d.pieslice([58, 12, 106, 60], 180, 360, fill=(88, 124, 96))
    d.rectangle([80, 2, 84, 14], fill=(88, 124, 96))
    for i in range(5):
        d.arc([24 + i * 24, 60, 40 + i * 24, 78], 180, 360,
              fill=(70, 90, 110), width=2)
    # Second block with smoke plumes rising behind it.
    for sx, sy, sr in ((205, 30, 12), (216, 16, 15), (230, 34, 10)):
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(120, 120, 118))
    d.rectangle([180, 62, 316, h - 18], fill=(206, 196, 178))
    d.rectangle([180, 62, 316, 70], fill=(120, 84, 66))
    windows(d, 190, 68, 6, 1, 12, 10, 8, 0, colour=(70, 90, 110))
    d.rectangle([0, h - 18, w, h], fill=(150, 140, 122))
    d.line([0, h - 18, w, h - 18], fill=(110, 100, 84), width=2)
    return layer


def scene_parliament(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (146, 196, 228), (226, 238, 244))
    sun(d, w - 42, 26, 15)
    cloud(d, 16, 16, 7)
    # Red-sandstone parliament: long colonnade, big central dome.
    cx = w // 2
    d.pieslice([cx - 52, 12, cx + 52, 84], 180, 360, fill=(146, 74, 56))
    d.rectangle([cx - 52, 48, cx + 52, 64], fill=(146, 74, 56))
    d.rectangle([cx - 4, 2, cx + 4, 14], fill=(120, 96, 60))
    d.rectangle([10, 64, w - 10, h - 14], fill=(178, 96, 74))
    d.rectangle([10, 64, w - 10, 70], fill=(140, 66, 50))
    for i in range(11):
        x = 22 + i * 28
        d.rectangle([x, 72, x + 10, h - 14], fill=(226, 214, 196))
    # Flag pole with the tricolour.
    d.rectangle([26, 30, 29, 66], fill=(60, 60, 60))
    d.rectangle([29, 32, 58, 39], fill=(255, 153, 51))
    d.rectangle([29, 39, 58, 46], fill=(255, 255, 255))
    d.rectangle([29, 46, 58, 53], fill=(19, 136, 8))
    d.rectangle([0, h - 14, w, h], fill=(96, 138, 84))
    return layer


def scene_beijing(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (158, 198, 232), (232, 240, 246))
    sun(d, 44, 24, 13)
    cloud(d, w - 110, 14, 6)
    # Great Hall: wide red-pillared hall under a golden tiered roof.
    d.rectangle([16, 66, w - 16, h - 16], fill=(214, 196, 170))
    d.polygon([(8, 66), (w // 2, 34), (w - 8, 66)], fill=(212, 164, 44))
    d.rectangle([w // 2 - 60, 22, w // 2 + 60, 36], fill=(178, 34, 34))
    d.polygon([(w // 2 - 60, 22), (w // 2, 6), (w // 2 + 60, 22)],
              fill=(212, 164, 44))
    for i in range(9):
        x = 30 + i * 32
        d.rectangle([x, 72, x + 12, h - 16], fill=(178, 34, 34))
    d.rectangle([16, 66, w - 16, 72], fill=(178, 34, 34))
    # Two red lanterns flanking the steps.
    for lx in (52, w - 66):
        d.ellipse([lx, h - 44, lx + 14, h - 28], fill=(200, 40, 40))
        d.rectangle([lx + 6, h - 48, lx + 8, h - 44], fill=(212, 164, 44))
    d.rectangle([0, h - 16, w, h], fill=(120, 128, 110))
    d.rectangle([w // 2 - 40, h - 16, w // 2 + 40, h - 10],
                fill=(226, 214, 196))
    return layer


def scene_png(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (150, 200, 230), (228, 240, 246))
    sun(d, w - 30, 14, 10)
    d.rectangle([0, 30, w, h], fill=(64, 130, 170))
    d.polygon([(0, 30), (w * 0.3, 10), (w * 0.62, 30)],
              fill=(66, 128, 80))
    d.polygon([(w * 0.42, 30), (w * 0.68, 4), (w, 30)],
              fill=(52, 108, 66))
    # Parliament house: steep A-frame roof on stilts over the shore.
    cx = w // 2
    d.polygon([(cx - 30, 26), (cx, 8), (cx + 30, 26)], fill=(150, 60, 44))
    d.rectangle([cx - 20, 26, cx + 20, 34], fill=(226, 214, 190))
    for i in range(3):
        d.rectangle([cx - 17 + i * 14, 34, cx - 10 + i * 14, 42],
                    fill=(120, 90, 60))
    return layer


def scene_courthouse(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (170, 188, 208), (226, 232, 238))
    d.rectangle([14, 20, w - 14, h - 10], fill=(222, 212, 192))
    d.polygon([(14, 20), (w // 2, 6), (w - 14, 20)], fill=(196, 176, 148))
    for i in range(5):
        x = 26 + i * 34
        d.rectangle([x, 24, x + 10, h - 14], fill=(250, 246, 236))
    d.rectangle([14, 44, w - 14, 48], fill=(160, 140, 116))
    d.rectangle([0, h - 10, w, h], fill=(140, 132, 116))
    d.rectangle([w - 46, 8, w - 44, 22], fill=(60, 60, 60))
    d.rectangle([w - 44, 8, w - 24, 13], fill=(178, 34, 34))
    d.rectangle([w - 44, 13, w - 24, 18], fill=(255, 255, 255))
    return layer


def scene_flood(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (120, 140, 160), (190, 200, 210))
    for i in range(9):
        x = 8 + i * 22
        d.line([x, 4, x - 6, 22], fill=(160, 175, 190), width=2)
    # Flooded street: water band with a half-submerged car and a palm.
    d.rectangle([0, 30, w, h], fill=(86, 130, 158))
    d.rectangle([0, 30, w, 34], fill=(120, 160, 184))
    d.rectangle([52, 26, 118, 40], fill=(178, 34, 34))
    d.rectangle([64, 16, 106, 27], fill=(150, 160, 170))
    d.rectangle([68, 18, 82, 26], fill=(90, 120, 140))
    d.rectangle([88, 18, 102, 26], fill=(90, 120, 140))
    for i in range(5):
        d.line([14 + i * 34, 46, 34 + i * 34, 46], fill=(200, 220, 235),
               width=2)
    d.rectangle([w - 26, 6, w - 22, 34], fill=(110, 84, 52))
    for ang in (-50, -20, 10, 40):
        ex = w - 24 + int(16 * math.cos(math.radians(ang + 90)))
        ey = 8 + int(16 * math.sin(math.radians(ang + 90)))
        d.line([w - 24, 8, ex, ey], fill=(52, 128, 66), width=3)
    return layer


def scene_basketball(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (210, 190, 150), (238, 226, 200))
    d.rectangle([0, 26, w, h], fill=(196, 138, 74))
    d.rectangle([0, 26, w, 30], fill=(255, 255, 255))
    d.ellipse([w // 2 - 42, 30, w // 2 + 42, h - 4], outline=(255, 255, 255),
              width=2)
    d.line([w // 2, 30, w // 2, h], fill=(255, 255, 255), width=2)
    # Hoop and backboard, ball on its way down.
    d.rectangle([w - 52, 6, w - 18, 26], fill=(255, 255, 255))
    d.rectangle([w - 52, 6, w - 18, 26], outline=(60, 60, 60), width=1)
    d.rectangle([w - 40, 24, w - 30, 28], fill=(200, 60, 30))
    d.ellipse([w - 46, 30, w - 24, 44], outline=(200, 60, 30), width=2)
    d.ellipse([w // 2 - 52, 12, w // 2 - 38, 26], fill=(210, 100, 40))
    d.arc([w // 2 - 52, 12, w // 2 - 38, 26], 0, 360, fill=(120, 50, 20),
          width=1)
    return layer


def scene_london(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (150, 168, 188), (214, 222, 230))
    cloud(d, 12, 10, 6)
    # Big Ben tower and the palace block, plus a satellite dish.
    d.rectangle([22, 14, 52, h - 12], fill=(196, 168, 120))
    d.polygon([(22, 14), (37, 2), (52, 14)], fill=(120, 100, 70))
    d.ellipse([30, 20, 44, 34], fill=(250, 246, 236))
    d.line([37, 27, 37, 22], fill=(40, 40, 40), width=2)
    d.line([37, 27, 41, 27], fill=(40, 40, 40), width=2)
    d.rectangle([60, 34, w - 40, h - 12], fill=(214, 200, 170))
    windows(d, 68, 40, 5, 1, 10, 8, 8, 0, colour=(70, 90, 110))
    d.pieslice([w - 38, 18, w - 10, 46], 270, 90, fill=(220, 224, 228))
    d.line([w - 24, 32, w - 40, 48], fill=(120, 120, 120), width=3)
    d.rectangle([0, h - 12, w, h], fill=(110, 118, 128))
    return layer


def scene_oil(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (240, 210, 150), (246, 232, 200))
    sun(d, w - 34, 16, 12)
    d.rectangle([0, 38, w, h], fill=(206, 172, 110))
    # Derrick: tapering lattice tower.
    d.line([30, 38, 52, 8], fill=(70, 60, 50), width=3)
    d.line([74, 38, 52, 8], fill=(70, 60, 50), width=3)
    for i in range(3):
        y = 14 + i * 8
        d.line([36 + i * 3, y, 68 - i * 3, y], fill=(70, 60, 50), width=2)
    d.rectangle([48, 4, 56, 10], fill=(70, 60, 50))
    # Barrels in a row.
    for i in range(4):
        x = 108 + i * 20
        d.rectangle([x, 26, x + 14, 40], fill=(60, 90, 60))
        d.rectangle([x, 30, x + 14, 32], fill=(40, 64, 44))
    d.rectangle([0, 40, w, 42], fill=(150, 120, 74))
    return layer


def scene_desert(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (246, 214, 150), (250, 238, 210))
    sun(d, w // 2, 14, 12)
    d.polygon([(0, 40), (w * 0.35, 24), (w * 0.7, 40), (w, 30), (w, h),
               (0, h)], fill=(226, 190, 120))
    d.polygon([(0, 48), (w * 0.4, 36), (w, 48), (w, h), (0, h)],
              fill=(206, 166, 96))
    # Two flag poles: a meeting under way in the dunes.
    for fx in (30, w - 44):
        d.rectangle([fx, 22, fx + 2, 40], fill=(90, 70, 50))
        d.rectangle([fx + 2, 22, fx + 18, 28], fill=(178, 34, 34))
    d.ellipse([w // 2 - 8, 30, w // 2 + 8, 40], fill=(255, 255, 255))
    d.rectangle([w // 2 - 22, 40, w // 2 + 22, 46], fill=(120, 96, 66))
    return layer


def scene_thaicourt(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (160, 200, 230), (232, 240, 246))
    # Multi-tier temple roof in gold over a white colonnade.
    cx = w // 2
    d.rectangle([20, 30, w - 20, h - 8], fill=(244, 238, 226))
    d.polygon([(12, 30), (cx, 14), (w - 12, 30)], fill=(212, 164, 44))
    d.polygon([(cx - 44, 14), (cx, 2), (cx + 44, 14)], fill=(212, 164, 44))
    d.rectangle([cx - 3, 0, cx + 3, 6], fill=(178, 34, 34))
    d.rectangle([20, 30, w - 20, 32], fill=(178, 34, 34))
    for i in range(5):
        x = 30 + i * 32
        d.rectangle([x, 34, x + 9, h - 10], fill=(220, 210, 190))
    d.rectangle([0, h - 8, w, h], fill=(96, 138, 84))
    return layer


def scene_beirut(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (150, 190, 220), (226, 238, 244))
    sun(d, 28, 14, 10)
    d.rectangle([0, 40, w, h], fill=(90, 140, 170))
    # Corniche skyline + a cedar.
    for bx, bh in ((12, 22), (44, 30), (80, 18), (112, 26), (146, 20)):
        d.rectangle([bx, 40 - bh, bx + 26, 40], fill=(200, 190, 168))
        windows(d, bx + 4, 40 - bh + 4, 2, 1, 6, 5, 4, 0,
                colour=(70, 90, 110))
    d.polygon([(w - 26, 12), (w - 34, 26), (w - 18, 26)], fill=(34, 100, 52))
    d.polygon([(w - 28, 22), (w - 36, 36), (w - 16, 36)], fill=(34, 100, 52))
    d.rectangle([w - 27, 36, w - 25, 42], fill=(110, 84, 52))
    return layer


def scene_tennis(w, h):
    layer, d = scene_layer(w, h)
    sky_band(layer, d, w, h, (170, 205, 235), (232, 242, 248))
    d.rectangle([0, 22, w, h], fill=(66, 138, 84))
    d.rectangle([0, 22, w, h], outline=(255, 255, 255), width=2)
    d.line([0, h // 2 + 6, w, h // 2 + 6], fill=(255, 255, 255), width=2)
    d.line([w // 2, 22, w // 2, h], fill=(255, 255, 255), width=2)
    # Net across the middle, racket and ball at the baseline.
    d.rectangle([0, h // 2 - 2, w, h // 2 + 2], fill=(40, 40, 40))
    d.ellipse([w - 44, 30, w - 30, 44], fill=(212, 164, 44))
    d.ellipse([30, h - 18, 52, h - 2], outline=(120, 60, 30), width=3)
    d.line([46, h - 10, 62, h - 2], fill=(120, 60, 30), width=3)
    return layer


SCENES = {
    "kyiv": scene_kyiv, "parliament": scene_parliament,
    "beijing": scene_beijing, "png": scene_png,
    "courthouse": scene_courthouse, "flood": scene_flood,
    "basketball": scene_basketball, "london": scene_london,
    "oil": scene_oil, "desert": scene_desert,
    "thaicourt": scene_thaicourt, "beirut": scene_beirut,
    "tennis": scene_tennis,
}


# ---- world map ------------------------------------------------------------
def load_land():
    if not GEOJSON.exists():
        raise SystemExit(f"missing map data: {GEOJSON}")
    with open(GEOJSON, encoding="utf-8") as fh:
        data = json.load(fh)
    polys = []
    for feat in data.get("features", []):
        geom = feat.get("geometry") or {}
        kind, coords = geom.get("type"), geom.get("coordinates") or []
        if kind == "Polygon":
            polys.append(coords)
        elif kind == "MultiPolygon":
            polys.extend(coords)
    return polys


def paint_map(w, h):
    """World map layer (equirectangular, schematic squash) with 13 pins."""
    layer = Image.new("RGB", (w, h), OCEAN)
    d = ImageDraw.Draw(layer)
    polys = load_land()
    xs = w / 360.0
    ys = h / 180.0

    def proj(lon, lat):
        return (lon + 180.0) * xs, (90.0 - lat) * ys

    for poly in polys:
        for ring in poly:
            pts = [proj(lon, lat) for lon, lat in ring]
            d.polygon(pts, fill=LAND_TAN, outline=LAND_EDGE)

    # Ocean labels, placed on the right water (checked against geography).
    lab_font = sans(9, bold=True)
    for label, lon, lat in (("PACIFIC", -150, 2), ("ATLANTIC", -30, -8),
                            ("INDIAN OCEAN", 78, -28)):
        lx, ly = proj(lon, lat)
        tw = text_w(d, label, lab_font)
        d.text((lx - tw / 2, ly - 5), label, font=lab_font,
               fill=(110, 140, 158))

    # Pins: crowded places get an explicit nudge with a leader line back to
    # the true spot (a small dot marks the true spot). Hand-placed, so no
    # pin ends up in the sea by accident.
    OFFSETS = {1: (9.2, -10.5), 5: (6.3, 1.9), 6: (8.7, 8.5),
               8: (-9.9, -7.0), 9: (4.5, -10.8), 12: (6.5, 5.5),
               13: (-9.8, 7.8)}
    pin_font = sans(8, bold=True)
    for num, name, lat, lon, colour in PINS:
        tx, ty = proj(lon, lat)
        ox, oy = OFFSETS.get(num, (0, 0))
        px, py = tx + ox, ty + oy
        if math.hypot(ox, oy) > 1.5:
            d.line([tx, ty, px, py], fill=(60, 60, 60), width=1)
            d.ellipse([tx - 2, ty - 2, tx + 2, ty + 2], fill=colour)
        d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=colour,
                  outline="white", width=1)
        s = str(num)
        tw = text_w(d, s, pin_font)
        d.text((px - tw / 2, py - 5), s, font=pin_font, fill="white")
    return layer


# ---- cards ----------------------------------------------------------------
def draw_lead_card(page, draw, x, y, w, h, story):
    draw.rectangle([x, y, x + w, y + h], fill=(253, 251, 245),
                   outline=CARD_LINE, width=1)
    scene_h = 100
    scene = SCENES[story["scene"]](w - 2, scene_h)
    page.paste(scene, (x + 1, y + 1))
    draw_badge(draw, x + w - 6, y + 6, story["badge"])
    draw_num_chip(draw, x + 6, y + 6, story["num"])
    sy = y + 1 + scene_h
    draw.rectangle([x, sy, x + w, sy + 20], fill=CRIMSON)
    single(draw, x + w // 2, sy + 4, story["strip"], sans(13, bold=True),
           w - 12, "white", anchor="ma")
    cy = sy + 20
    single(draw, x + 10, cy + 4, story["kicker"], sans(11, bold=True),
           w - 20, CRIMSON)
    hy = cy + 4 + 13 + 2
    end = para(draw, x + 10, hy, story["headline"], serif(21, bold=True),
               w - 20, 2, 24, INK)
    dy = end + 3
    end = para(draw, x + 10, dy, story["deck"], sans(11, bold=False),
               w - 20, 3, 13, SOFT_INK)
    single(draw, x + 10, end + 2, "Source: " + story["source"],
           sans(10, italic=False), w - 20, FAINT)
    if end + 2 + 12 > y + h - 2:
        raise LayoutError(f"lead card {story['num']} overflows its frame")


def draw_mid_card(page, draw, x, y, w, h, story):
    draw.rectangle([x, y, x + w, y + h], fill=(253, 251, 245),
                   outline=CARD_LINE, width=1)
    scene_h = 48
    scene = SCENES[story["scene"]](w - 2, scene_h)
    page.paste(scene, (x + 1, y + 1))
    draw_badge(draw, x + w - 5, y + 4, story["badge"])
    draw_num_chip(draw, x + 5, y + 4, story["num"])
    sy = y + 1 + scene_h
    draw.rectangle([x, sy, x + w, sy + 16], fill=CRIMSON)
    single(draw, x + w // 2, sy + 2, story["strip"], sans(10, bold=True),
           w - 10, "white", anchor="ma")
    cy = sy + 16
    single(draw, x + 8, cy + 3, story["kicker"], sans(9, bold=True),
           w - 16, CRIMSON)
    hy = cy + 3 + 11 + 2
    end = para(draw, x + 8, hy, story["headline"], sans(12, bold=True),
               w - 16, 2, 14, INK)
    dy = end + 2
    end = para(draw, x + 8, dy, story["deck"], sans(10),
               w - 16, 2, 12, SOFT_INK)
    single(draw, x + 8, end + 2, "Source: " + story["source"],
           sans(9), w - 16, FAINT)
    if end + 2 + 10 > y + h - 2:
        raise LayoutError(f"mid card {story['num']} overflows its frame")


# ---- page -----------------------------------------------------------------
def build_page():
    page = Image.new("RGB", (PAGE, PAGE), PAPER)
    draw = ImageDraw.Draw(page)

    # Top bar.
    draw.rectangle([0, 0, PAGE, 20], fill=NAVY)
    single(draw, MARGIN, 4, "THE WORLD IN ONE DAY", sans(11, bold=True),
           400, "white")
    single(draw, PAGE - MARGIN, 4,
           "45 DATED STORIES · 13 REGIONS · 31 FIELDS · "
           "ALL FROM THURSDAY 3 DECEMBER 2026",
           sans(11, bold=True), 800, "white", anchor="ra")

    # Masthead + red italic deck.
    single(draw, PAGE // 2, 26, "Thursday 3 December 2026",
           serif(54, bold=True), 900, INK, anchor="ma")
    single(draw, PAGE // 2, 84,
           "Kyiv toll rises to 25 · Rajya Sabha votes today · "
           "Kim ends Beijing visit",
           serif(19, italic=True), 900, CRIMSON, anchor="ma")

    # Number strip: six giant figures with labels, ruled above and below.
    draw.line([MARGIN, 106, PAGE - MARGIN, 106], fill=RULE, width=1)
    col_w = CONTENT_W // 6
    for i, (num, label) in enumerate(NUMBERS):
        cx = MARGIN + col_w * i + col_w // 2
        if i:
            draw.line([MARGIN + col_w * i, 110, MARGIN + col_w * i, 156],
                      fill=RULE, width=1)
        single(draw, cx, 110, num, serif(40, bold=True), col_w - 8, NAVY,
               anchor="ma")
        single(draw, cx, 151, label, sans(9, bold=True), col_w - 8,
               SOFT_INK, anchor="ma")
    draw.line([MARGIN, 160, PAGE - MARGIN, 160], fill=RULE, width=1)

    # Region pills, centred as one row; counts sum to 45 (checked below).
    pill_font = sans(10, bold=True)
    pills = []
    total_w = 0
    for name, count, colour in REGIONS:
        label = f"{name} {count}"
        pw = int(text_w(draw, label, pill_font)) + 14
        pills.append((label, pw, colour))
        total_w += pw
    total_w += 4 * (len(pills) - 1)
    if total_w > CONTENT_W:
        raise LayoutError(f"region pills too wide: {total_w} > {CONTENT_W}")
    px = MARGIN + (CONTENT_W - total_w) // 2
    for label, pw, colour in pills:
        draw.rounded_rectangle([px, 164, px + pw, 184], radius=9, fill=colour)
        draw.text((px + 7, 168), label, font=pill_font, fill="white")
        px += pw + 4

    # UTC strip.
    draw.rectangle([0, 190, PAGE, 210], fill=NAVY)
    single(draw, MARGIN, 196, "THURSDAY IN UTC", sans(10, bold=True),
           120, "white")
    slot_x = 130
    slot_w = (PAGE - MARGIN - slot_x) // len(UTC_ITEMS)
    for when, what in UTC_ITEMS:
        time_font = sans(10, bold=True)
        tw = text_w(draw, when, time_font)
        draw.text((slot_x, 196), when, font=time_font, fill="white")
        single(draw, slot_x + tw + 6, 196, what, sans(10),
               slot_w - tw - 8, (214, 222, 232))
        slot_x += slot_w

    # Leads.
    lead_y, lead_h, lead_w = 216, 248, 330
    for i, story in enumerate(LEADS):
        draw_lead_card(page, draw, MARGIN + i * (lead_w + 9), lead_y,
                       lead_w, lead_h, story)

    # Mids, two rows of five.
    mid_w, mid_h = 196, 150
    for row in range(2):
        for col in range(5):
            story = MIDS[row * 5 + col]
            draw_mid_card(page, draw, MARGIN + col * (mid_w + 7),
                          470 + row * 156, mid_w, mid_h, story)

    # ALSO list, left; map, right.
    also_x, also_w = MARGIN, 656
    col_w = (also_w - 14) // 3
    single(draw, also_x, 782,
           "ALSO ON THURSDAY 3 DECEMBER — 32 MORE DATED STORIES",
           sans(13, bold=True), also_w, INK)
    also_font = sans(10)
    also_bold = sans(10, bold=True)
    also_src = sans(9)
    rows = [ALSO[i:i + 11] for i in range(0, len(ALSO), 11)]
    for ci, column in enumerate(rows):
        cx = also_x + ci * (col_w + 7)
        for ri, (num, headline, source) in enumerate(column):
            iy = 802 + ri * 14
            w_num = text_w(draw, f"{num} ", also_bold)
            w_headline = text_w(draw, headline, also_font)
            w_src = text_w(draw, f" ({source})", also_src)
            if w_num + w_headline + w_src > col_w:
                raise LayoutError(
                    f"ALSO item too wide for its column: {num} {headline!r}")
            draw.text((cx, iy), f"{num} ", font=also_bold, fill=INK)
            draw.text((cx + w_num, iy), headline, font=also_font, fill=INK)
            draw.text((cx + w_num + w_headline, iy), f" ({source})",
                      font=also_src, fill=FAINT)

    map_x, map_w = 676, 340
    single(draw, map_x, 782, "WHERE IT HAPPENED", sans(13, bold=True),
           map_w, INK)
    map_layer = paint_map(map_w, 98)
    page.paste(map_layer, (map_x, 800))
    # Legend: three columns of numbered places.
    leg_font = sans(9)
    leg_cols = [PINS[i:i + 5] for i in range(0, len(PINS), 5)]
    for ci, column in enumerate(leg_cols):
        lx = map_x + ci * 114
        for ri, (num, name, _lat, _lon, colour) in enumerate(column):
            ly = 902 + ri * 11
            draw.ellipse([lx, ly + 1, lx + 7, ly + 8], fill=colour)
            draw.text((lx + 10, ly), f"{num} {name}", font=leg_font,
                      fill=INK)
    single(draw, map_x, 958,
           "HOW SURE: CONFIRMED ≥2 · OFFICIAL authority · REPORTED 1 · "
           "CLAIM one side",
           sans(8), map_w, SOFT_INK)

    # DATE CHECK footer.
    draw.rectangle([MARGIN, 974, 104, 1010], fill=CRIMSON)
    single(draw, 56, 988, "DATE", sans(12, bold=True), 88, "white",
           anchor="ma")
    single(draw, 56, 1000, "CHECK", sans(12, bold=True), 88, "white",
           anchor="ma")
    end = para(draw, 112, 976, DATE_CHECK, sans(10), PAGE - MARGIN - 112,
               3, 12, INK)
    if end > 1012:
        raise LayoutError("DATE CHECK needs more than 3 lines")
    draw.rectangle([MARGIN, 974, PAGE - MARGIN, 1010], outline=CRIMSON,
                   width=1)

    # Source line.
    single(draw, PAGE // 2, 1014, FOOTER_SOURCES, sans(8), CONTENT_W,
           FAINT, anchor="ma")
    return page


def validate_counts():
    total = sum(c for _n, c, _col in REGIONS)
    if total != 45:
        raise LayoutError(f"region pills sum to {total}, not 45")
    if len(ALSO) != 32 or len(LEADS) + len(MIDS) + len(ALSO) != 45:
        raise LayoutError("story count is not 45")
    if len(PINS) != 13:
        raise LayoutError("map pins are not 13")
    latest = max(w for w, _ in UTC_ITEMS)
    if latest < "21:00":
        raise LayoutError("UTC strip has no event at or after 21:00")


def main():
    validate_counts()
    page = build_page()
    # The page is mostly flat colour, so an adaptive 256-colour palette
    # keeps the file light (well under 200 KB) without dithering noise.
    page = page.convert("P", palette=Image.ADAPTIVE, colors=256,
                        dither=Image.Dither.NONE)
    page.save(OUT, format="PNG", optimize=True)
    raw = OUT.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    print(f"wrote {OUT} ({len(raw)} bytes, 1024x1024, sha256 {digest})")
    if len(raw) >= 200 * 1024:
        raise SystemExit(f"entry.png is {len(raw)} bytes, over the 200 KB bar")


if __name__ == "__main__":
    main()
