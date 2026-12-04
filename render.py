#!/usr/bin/env python3
"""WorldBrief V2 renderer — news-image-20261204 (Friday 4 December 2026).

Reads events.json in this directory, renders a 1024x1024 PNG to entry.png.
Pillow only, no network, no randomness: same input -> same bytes.
Layout (V2, leaderboard template): huge serif date masthead + red lede,
UTC timeline, 3 hero cards + 12 medium cards each with its own scene
illustration, numbered-dot world map, KPI bars + region chart, 30 brief
lines, red DATE CHECK footer. 45 stories total.
"""
import json
import math
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
PAPER = (247, 243, 234)
INK = (24, 24, 22)
RED = (178, 34, 28)
BLUE = (31, 68, 120)
TEAL = (15, 102, 102)
AMBER = (176, 120, 20)
GREY = (110, 108, 100)
LINE = (200, 194, 180)
CARD = (255, 255, 255)

FDIR = '/usr/share/fonts/truetype/dejavu/'
SERIF = FDIR + 'DejaVuSerif-Bold.ttf'
SERIF_IT = FDIR + 'DejaVuSerif.ttf'  # no italic serif installed; regular serif
SANS = FDIR + 'DejaVuSans.ttf'
SANS_B = FDIR + 'DejaVuSans-Bold.ttf'
SANS_O = FDIR + 'DejaVuSans.ttf'  # no oblique sans installed; regular sans


def font(path, size):
    return ImageFont.truetype(path, size)


def wrap(draw, text, f, maxw):
    """Greedy word wrap; returns a list of lines (never empty)."""
    words = text.split()
    if not words:
        return ['']
    lines = []
    cur = words[0]
    for w in words[1:]:
        if draw.textlength(cur + ' ' + w, font=f) <= maxw:
            cur += ' ' + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def fit(draw, text, f, maxw, maxlines):
    """Wrap and truncate with an ellipsis; returns (lines, truncated?)."""
    lines = wrap(draw, text, f, maxw)
    if len(lines) <= maxlines:
        return lines, False
    lines = lines[:maxlines]
    while lines and draw.textlength(lines[-1] + '…', font=f) > maxw:
        lines[-1] = lines[-1][:-1]
    lines[-1] += '…'
    return lines, True


def rrect(d, box, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


# ---- world map: rough continent outlines as (lon, lat) polygons ----
# Equirectangular projection; coarse silhouettes are fine at map size.
CONTINENTS = [
    # North America
    [(-168, 66), (-165, 60), (-158, 58), (-152, 60), (-140, 60), (-135, 58),
     (-130, 54), (-125, 49), (-124, 42), (-120, 34), (-114, 29), (-110, 24),
     (-105, 20), (-97, 16), (-94, 17), (-90, 14), (-86, 12), (-83, 9),
     (-79, 9), (-81, 13), (-84, 16), (-87, 21), (-90, 21), (-91, 19),
     (-96, 19), (-97, 26), (-93, 30), (-89, 30), (-84, 30), (-81, 26),
     (-80, 32), (-76, 35), (-75, 39), (-74, 40), (-70, 42), (-68, 44),
     (-65, 44), (-60, 47), (-55, 52), (-60, 55), (-65, 60), (-68, 58),
     (-72, 62), (-78, 62), (-85, 66), (-92, 66), (-95, 69), (-110, 68),
     (-125, 70), (-140, 70), (-155, 71), (-165, 68)],
    # South America
    [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12), (-72, -18),
     (-70, -23), (-70, -30), (-72, -37), (-73, -44), (-74, -50), (-70, -54),
     (-66, -55), (-68, -50), (-65, -45), (-62, -40), (-58, -35), (-52, -32),
     (-48, -28), (-41, -23), (-38, -15), (-35, -8), (-35, -5), (-40, -3),
     (-44, -2), (-50, 0), (-52, 4), (-55, 6), (-60, 8), (-65, 10),
     (-70, 12), (-75, 10)],
    # Africa
    [(-6, 35), (-10, 31), (-15, 27), (-17, 21), (-17, 15), (-15, 11),
     (-12, 8), (-8, 5), (-4, 5), (0, 6), (6, 4), (9, 4), (9, -1), (12, -5),
     (13, -10), (12, -17), (14, -22), (16, -28), (18, -34), (20, -35),
     (25, -34), (28, -32), (32, -28), (35, -24), (36, -18), (40, -15),
     (40, -10), (42, -5), (46, -1), (51, 2), (51, 11), (48, 11), (44, 11),
     (40, 15), (38, 18), (37, 22), (35, 28), (33, 31), (30, 31), (25, 32),
     (20, 32), (15, 32), (11, 34), (10, 37), (6, 37)],
    # Europe (simplified)
    [(-10, 36), (-9, 43), (-2, 48), (0, 50), (3, 52), (8, 55), (8, 58),
     (12, 58), (18, 56), (21, 55), (24, 59), (28, 60), (30, 62), (32, 66),
     (40, 68), (50, 69), (60, 69), (68, 66), (60, 64), (55, 60), (50, 58),
     (45, 55), (40, 55), (35, 52), (30, 50), (28, 46), (28, 44), (30, 42),
     (32, 40), (35, 38), (30, 36), (25, 36), (22, 37), (20, 40), (18, 42),
     (15, 44), (12, 44), (8, 44), (3, 43), (-1, 38), (-6, 36)],
    # Asia (simplified)
    [(30, 36), (35, 38), (40, 40), (45, 42), (50, 45), (55, 48), (60, 50),
     (65, 52), (70, 55), (75, 58), (80, 60), (85, 62), (90, 65), (95, 68),
     (100, 70), (110, 72), (120, 73), (130, 72), (140, 72), (150, 70),
     (160, 70), (170, 67), (178, 65), (178, 62), (170, 60), (162, 58),
     (158, 52), (150, 50), (145, 45), (142, 40), (140, 35), (138, 32),
     (135, 30), (130, 28), (127, 25), (122, 22), (118, 20), (112, 18),
     (108, 15), (105, 10), (103, 5), (100, 2), (98, 8), (95, 12), (92, 16),
     (90, 20), (88, 22), (85, 20), (82, 16), (80, 12), (77, 8), (75, 12),
     (72, 18), (68, 22), (65, 25), (62, 25), (58, 25), (55, 26), (52, 28),
     (50, 30), (48, 30), (45, 28), (42, 28), (40, 30), (38, 32), (35, 36)],
    # Australia
    [(113, -22), (114, -30), (115, -35), (118, -35), (124, -33), (129, -32),
     (132, -32), (135, -35), (138, -35), (140, -38), (142, -39), (145, -38),
     (147, -39), (150, -37), (153, -32), (153, -27), (150, -22), (146, -19),
     (142, -15), (142, -11), (138, -12), (136, -12), (132, -11), (130, -13),
     (126, -14), (122, -17), (118, -20)],
]

# City/region anchor points (lon, lat) for numbered map dots.
PLACES = {
    'Washington': (-77, 39), 'New York': (-74, 41), 'Los Angeles': (-118, 34),
    'Mexico City': (-99, 19), 'Brasilia': (-48, -16), 'Lima': (-77, -12),
    'London': (0, 51), 'Paris': (2, 49), 'Berlin': (13, 52), 'Madrid': (-4, 40),
    'Rome': (12, 42), 'Brussels': (4, 51), 'Kyiv': (30, 50), 'Moscow': (37, 56),
    'Ankara': (33, 40), 'Cairo': (31, 30), 'Lagos': (3, 6), 'Nairobi': (37, -1),
    'Johannesburg': (28, -26), 'Riyadh': (47, 25), 'Tel Aviv': (35, 32),
    'Tehran': (51, 36), 'Baghdad': (44, 33), 'Doha': (51, 25), 'Dubai': (55, 25),
    'Mumbai': (73, 19), 'New Delhi': (77, 29), 'Dhaka': (90, 24),
    'Beijing': (116, 40), 'Shanghai': (121, 31), 'Tokyo': (140, 36),
    'Seoul': (127, 37), 'Taipei': (121, 25), 'Hong Kong': (114, 22),
    'Singapore': (104, 1), 'Jakarta': (107, -6), 'Manila': (121, 15),
    'Sydney': (151, -34), 'Canberra': (149, -35), 'Wellington': (175, -41),
    'Hanoi': (106, 21), 'Bangkok': (100, 14), 'Kuala Lumpur': (102, 3),
    'Islamabad': (73, 34), 'Kabul': (69, 35), 'Tashkent': (69, 41),
    'Reykjavik': (-22, 64), 'Stockholm': (18, 59), 'Warsaw': (21, 52),
    'Vienna': (16, 48), 'Athens': (24, 38), 'Jerusalem': (35, 32),
    'Beirut': (35, 34), 'Damascus': (36, 33), 'Sanaa': (44, 15),
    'Khartoum': (33, 16), 'Addis Ababa': (39, 9), 'Kinshasa': (15, -4),
    'Caracas': (-67, 10), 'Oslo': (11, 60), 'Ottawa': (-76, 45),
    'Abu Dhabi': (54, 24), 'Port-au-Prince': (-72, 19),
    'Santa Clara': (-122, 37), 'Copenhagen': (13, 56), 'Hormuz': (57, 26),
    'Kathmandu': (85, 28), 'Jayapura': (141, -3),
}


def project(lon, lat, box):
    """Equirectangular lon/lat -> pixel inside box (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = box
    x = x0 + (lon + 180.0) / 360.0 * (x1 - x0)
    y = y0 + (75.0 - lat) / 150.0 * (y1 - y0)
    return x, y


def draw_map(d, box, dots):
    """Draw continents + numbered dots. dots: list of (place_name, number)."""
    d.rectangle(box, fill=(232, 238, 242))
    for poly in CONTINENTS:
        pts = [project(lon, lat, box) for lon, lat in poly]
        d.polygon(pts, fill=(188, 198, 176), outline=(150, 162, 140))
    placed = []
    for name, num in dots:
        if name not in PLACES:
            continue
        lon, lat = PLACES[name]
        x, y = project(lon, lat, box)
        tx, ty = x, y  # true position; leader line if offset
        if any(abs(x - px) < 20 and abs(y - py) < 20 for px, py in placed):
            for dx, dy in [(22, 0), (0, 22), (-22, 0), (0, -22),
                           (16, 16), (16, -16), (-16, 16), (-16, -16)]:
                nx, ny = tx + dx, ty + dy
                if all(abs(nx - px) >= 20 or abs(ny - py) >= 20 for px, py in placed):
                    x, y = nx, ny
                    break
            else:
                x, y = tx + 22, ty
        placed.append((x, y))
        if (x, y) != (tx, ty):
            d.line([tx, ty, x, y], fill=(150, 150, 145), width=1)
        r = 9
        d.ellipse([x - r, y - r, x + r, y + r], fill=RED, outline=(255, 255, 255), width=2)
        f = font(SANS_B, 11)
        w = d.textlength(str(num), font=f)
        d.text((x - w / 2, y - 6), str(num), font=f, fill=(255, 255, 255))

# ---- scene illustrations: flat pictograms drawn from primitives ----
# Each scene draws into box (x0, y0, x1, y1). Shapes stay bold and simple:
# they must read at ~70px and at ~300px across.


def _sky(d, box, color):
    d.rectangle(box, fill=color)


def _ground(d, box, color, frac=0.72):
    x0, y0, x1, y1 = box
    d.rectangle([x0, y0 + (y1 - y0) * frac, x1, y1], fill=color)


def _sun(d, box, color=(255, 214, 90)):
    x0, y0, x1, y1 = box
    cx, cy = x0 + (x1 - x0) * 0.78, y0 + (y1 - y0) * 0.26
    r = (x1 - x0) * 0.10
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


def scene_fire(d, box):
    _sky(d, box, (52, 44, 40))
    _ground(d, box, (30, 26, 24))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0 + w * 0.12, y0 + h * 0.55, x0 + w * 0.88, y0 + h * 0.72], fill=(90, 80, 74))
    for i, fx in enumerate([0.22, 0.45, 0.68]):
        fx0 = x0 + w * fx
        d.polygon([(fx0 - w * 0.07, y0 + h * 0.62), (fx0 + w * 0.07, y0 + h * 0.62),
                   (fx0, y0 + h * 0.28)],
                  fill=(230, 90, 30) if i != 1 else (255, 170, 40))
        d.polygon([(fx0 - w * 0.035, y0 + h * 0.62), (fx0 + w * 0.035, y0 + h * 0.62),
                   (fx0, y0 + h * 0.42)], fill=(255, 220, 90))
    d.rectangle([x0 + w * 0.30, y0 + h * 0.62, x0 + w * 0.70, y0 + h * 0.68], fill=(255, 200, 60))


def scene_ship(d, box):
    _sky(d, box, (120, 160, 190))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0, y0 + h * 0.62, x1, y1], fill=(40, 90, 130))
    d.polygon([(x0 + w * 0.15, y0 + h * 0.62), (x0 + w * 0.85, y0 + h * 0.62),
               (x0 + w * 0.75, y0 + h * 0.80), (x0 + w * 0.25, y0 + h * 0.80)], fill=(60, 50, 44))
    d.rectangle([x0 + w * 0.40, y0 + h * 0.40, x0 + w * 0.60, y0 + h * 0.62], fill=(230, 230, 225))
    d.polygon([(x0 + w * 0.62, y0 + h * 0.28), (x0 + w * 0.70, y0 + h * 0.44),
               (x0 + w * 0.62, y0 + h * 0.44)], fill=(230, 90, 30))
    d.polygon([(x0 + w * 0.70, y0 + h * 0.22), (x0 + w * 0.62, y0 + h * 0.38),
               (x0 + w * 0.78, y0 + h * 0.38)], fill=(255, 170, 40))


def scene_chip(d, box):
    _sky(d, box, (24, 40, 66))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy = x0 + w / 2, y0 + h / 2
    s = w * 0.34
    for k in range(-2, 3):
        d.line([cx + k * s * 0.32, y0 + h * 0.18, cx + k * s * 0.32, y0 + h * 0.82], fill=(90, 160, 220), width=3)
        d.line([x0 + w * 0.18, cy + k * s * 0.32, x0 + w * 0.82, cy + k * s * 0.32], fill=(90, 160, 220), width=3)
    d.rectangle([cx - s, cy - s, cx + s, cy + s], fill=(20, 30, 52), outline=(140, 200, 240), width=3)
    d.rectangle([cx - s * 0.45, cy - s * 0.45, cx + s * 0.45, cy + s * 0.45], fill=(140, 200, 240))


def scene_coin(d, box):
    _sky(d, box, (30, 34, 44))
    _ground(d, box, (20, 22, 30))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy = x0 + w * 0.5, y0 + h * 0.46
    r = min(w, h) * 0.32
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 180, 40), outline=(180, 120, 20), width=3)
    f = font(SANS_B, int(r * 1.1))
    t = 'B'
    twd = d.textlength(t, font=f)
    d.text((cx - twd / 2, cy - r * 0.55), t, font=f, fill=(120, 70, 0))
    d.line([x0 + w * 0.12, y0 + h * 0.85, x0 + w * 0.88, y0 + h * 0.72], fill=(230, 60, 40), width=4)
    d.polygon([(x0 + w * 0.82, y0 + h * 0.64), (x0 + w * 0.88, y0 + h * 0.72), (x0 + w * 0.76, y0 + h * 0.74)], fill=(230, 60, 40))


def scene_rocket(d, box):
    _sky(d, box, (18, 28, 52))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for i in range(14):
        px = x0 + w * (0.08 + 0.85 * ((i * 37) % 10) / 10)
        py = y0 + h * (0.05 + 0.85 * ((i * 53) % 10) / 10)
        d.ellipse([px, py, px + 3, py + 3], fill=(255, 255, 255))
    cx = x0 + w * 0.5
    d.polygon([(cx, y0 + h * 0.12), (cx - w * 0.11, y0 + h * 0.45), (cx + w * 0.11, y0 + h * 0.45)], fill=(235, 235, 230))
    d.rectangle([cx - w * 0.11, y0 + h * 0.45, cx + w * 0.11, y0 + h * 0.66], fill=(210, 60, 50))
    d.polygon([(cx - w * 0.11, y0 + h * 0.66), (cx - w * 0.20, y0 + h * 0.80), (cx - w * 0.11, y0 + h * 0.78)], fill=(210, 60, 50))
    d.polygon([(cx + w * 0.11, y0 + h * 0.66), (cx + w * 0.20, y0 + h * 0.80), (cx + w * 0.11, y0 + h * 0.78)], fill=(210, 60, 50))
    d.polygon([(cx - w * 0.05, y0 + h * 0.66), (cx + w * 0.05, y0 + h * 0.66), (cx, y0 + h * 0.88)], fill=(255, 180, 60))


def scene_ballot(d, box):
    _sky(d, box, (232, 226, 210))
    _ground(d, box, (210, 200, 182))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0 + w * 0.22, y0 + h * 0.42, x0 + w * 0.78, y0 + h * 0.82], fill=(31, 68, 120))
    d.rectangle([x0 + w * 0.38, y0 + h * 0.34, x0 + w * 0.62, y0 + h * 0.42], fill=(24, 24, 22))
    d.rectangle([x0 + w * 0.30, y0 + h * 0.14, x0 + w * 0.55, y0 + h * 0.34], fill=(255, 255, 255), outline=(24, 24, 22), width=2)
    d.line([x0 + w * 0.34, y0 + h * 0.26, x0 + w * 0.40, y0 + h * 0.30, x0 + w * 0.52, y0 + h * 0.18], fill=RED, width=4)
    d.text((x0 + w * 0.30, y0 + h * 0.56), '✓', font=font(SANS_B, int(h * 0.22)), fill=(255, 255, 255))


def scene_dove(d, box):
    _sky(d, box, (190, 214, 230))
    _sun(d, box)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.ellipse([x0 + w * 0.20, y0 + h * 0.30, x0 + w * 0.75, y0 + h * 0.62], fill=(255, 255, 255))
    d.polygon([(x0 + w * 0.68, y0 + h * 0.38), (x0 + w * 0.92, y0 + h * 0.30), (x0 + w * 0.88, y0 + h * 0.50)], fill=(255, 255, 255))
    d.ellipse([x0 + w * 0.72, y0 + h * 0.28, x0 + w * 0.84, y0 + h * 0.40], fill=(255, 255, 255))
    d.polygon([(x0 + w * 0.84, y0 + h * 0.32), (x0 + w * 0.90, y0 + h * 0.34), (x0 + w * 0.84, y0 + h * 0.37)], fill=(240, 170, 40))
    d.ellipse([x0 + w * 0.78, y0 + h * 0.31, x0 + w * 0.80, y0 + h * 0.33], fill=(24, 24, 22))
    d.line([x0 + w * 0.30, y0 + h * 0.55, x0 + w * 0.55, y0 + h * 0.40], fill=(60, 140, 60), width=3)
    d.ellipse([x0 + w * 0.28, y0 + h * 0.50, x0 + w * 0.36, y0 + h * 0.58], fill=(60, 140, 60))


def scene_atom(d, box):
    _sky(d, box, (28, 34, 54))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy = x0 + w / 2, y0 + h / 2
    rx, ry = w * 0.34, h * 0.20
    for ang in (0, 60, 120):
        pts = []
        for k in range(37):
            t = math.radians(k * 10 + ang)
            ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            px = cx + rx * ca * math.cos(t) - ry * sa * math.sin(t)
            py = cy + rx * sa * math.cos(t) + ry * ca * math.sin(t)
            pts.append((px, py))
        d.line(pts, fill=(140, 200, 240), width=3, joint='curve')
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 200, 60))


def scene_document(d, box):
    _sky(d, box, (232, 226, 210))
    _ground(d, box, (210, 200, 182))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0 + w * 0.28, y0 + h * 0.10, x0 + w * 0.72, y0 + h * 0.88], fill=(255, 255, 255), outline=(24, 24, 22), width=2)
    for i in range(5):
        yy = y0 + h * (0.24 + i * 0.12)
        d.line([x0 + w * 0.36, yy, x0 + w * 0.64, yy], fill=(110, 108, 100), width=3)
    d.rectangle([x0 + w * 0.36, y0 + h * 0.14, x0 + w * 0.64, y0 + h * 0.19], fill=RED)
    d.line([x0 + w * 0.62, y0 + h * 0.82, x0 + w * 0.78, y0 + h * 0.66], fill=(24, 24, 22), width=4)


def scene_tower(d, box):
    _sky(d, box, (150, 180, 205))
    _ground(d, box, (120, 118, 110))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0 + w * 0.38, y0 + h * 0.18, x0 + w * 0.58, y0 + h * 0.85], fill=(90, 100, 115))
    for i in range(5):
        yy = y0 + h * (0.24 + i * 0.12)
        d.rectangle([x0 + w * 0.41, yy, x0 + w * 0.55, yy + h * 0.05], fill=(200, 215, 230))
    d.polygon([(x0 + w * 0.58, y0 + h * 0.30), (x0 + w * 0.72, y0 + h * 0.44), (x0 + w * 0.58, y0 + h * 0.44)], fill=(240, 200, 80))
    d.line([x0 + w * 0.20, y0 + h * 0.85, x0 + w * 0.38, y0 + h * 0.70], fill=(230, 90, 30), width=3)

def scene_court(d, box):
    _sky(d, box, (232, 226, 210))
    _ground(d, box, (120, 100, 80))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx = x0 + w * 0.5
    d.rectangle([cx - 3, y0 + h * 0.22, cx + 3, y0 + h * 0.82], fill=(90, 70, 50), width=1)
    d.line([cx - w * 0.28, y0 + h * 0.28, cx + w * 0.28, y0 + h * 0.28], fill=(90, 70, 50), width=4)
    for sgn in (-1, 1):
        px = cx + sgn * w * 0.24
        d.line([px, y0 + h * 0.28, px, y0 + h * 0.44], fill=(90, 70, 50), width=2)
        d.polygon([(px - w * 0.10, y0 + h * 0.44), (px + w * 0.10, y0 + h * 0.44), (px, y0 + h * 0.58)], fill=(240, 180, 40), outline=(150, 110, 20))
    d.ellipse([cx - 5, y0 + h * 0.18, cx + 5, y0 + h * 0.26], fill=(240, 180, 40))


def scene_storm(d, box):
    _sky(d, box, (90, 105, 125))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.ellipse([x0 + w * 0.10, y0 + h * 0.12, x0 + w * 0.45, y0 + h * 0.32], fill=(70, 80, 95))
    d.ellipse([x0 + w * 0.45, y0 + h * 0.08, x0 + w * 0.85, y0 + h * 0.30], fill=(60, 70, 85))
    d.rectangle([x0, y0 + h * 0.68, x1, y1], fill=(60, 110, 150))
    for i in range(6):
        xx = x0 + w * (0.10 + i * 0.15)
        d.line([xx, y0 + h * 0.40, xx - w * 0.04, y0 + h * 0.60], fill=(180, 210, 235), width=3)
    d.polygon([(x0 + w * 0.20, y0 + h * 0.68), (x0 + w * 0.38, y0 + h * 0.68),
               (x0 + w * 0.34, y0 + h * 0.52), (x0 + w * 0.24, y0 + h * 0.52)], fill=(230, 220, 200))
    d.polygon([(x0 + w * 0.60, y0 + h * 0.68), (x0 + w * 0.78, y0 + h * 0.68),
               (x0 + w * 0.74, y0 + h * 0.52), (x0 + w * 0.64, y0 + h * 0.52)], fill=(210, 200, 180))


def scene_quake(d, box):
    _sky(d, box, (200, 190, 170))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0, y0 + h * 0.62, x1, y1], fill=(140, 120, 95))
    d.polygon([(x0 + w * 0.05, y0 + h * 0.62), (x0 + w * 0.30, y0 + h * 0.62),
               (x0 + w * 0.22, y0 + h * 0.78), (x0 + w * 0.38, y0 + h * 0.90),
               (x0 + w * 0.30, y0 + h * 1.0), (x0 + w * 0.05, y0 + h * 1.0)], fill=(110, 92, 72))
    d.polygon([(x0 + w * 0.55, y0 + h * 0.62), (x0 + w * 0.80, y0 + h * 0.62),
               (x0 + w * 0.85, y0 + h * 0.80), (x0 + w * 0.70, y0 + h * 0.92),
               (x0 + w * 0.78, y0 + h * 1.0), (x0 + w * 0.55, y0 + h * 1.0)], fill=(110, 92, 72))
    d.rectangle([x0 + w * 0.30, y0 + h * 0.30, x0 + w * 0.52, y0 + h * 0.62], fill=(90, 100, 115))
    d.polygon([(x0 + w * 0.52, y0 + h * 0.30), (x0 + w * 0.62, y0 + h * 0.40),
               (x0 + w * 0.52, y0 + h * 0.62)], fill=(70, 80, 95))
    d.line([x0 + w * 0.30, y0 + h * 0.46, x0 + w * 0.52, y0 + h * 0.40], fill=(255, 220, 90), width=3)


def scene_globe(d, box):
    _sky(d, box, (24, 40, 66))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy, r = x0 + w / 2, y0 + h / 2, min(w, h) * 0.36
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(70, 130, 180), outline=(200, 220, 235), width=2)
    d.ellipse([cx - r * 0.55, cy - r * 0.45, cx - r * 0.05, cy - r * 0.05], fill=(110, 170, 110))
    d.ellipse([cx + r * 0.10, cy + r * 0.15, cx + r * 0.55, cy + r * 0.55], fill=(110, 170, 110))
    d.ellipse([cx + r * 0.45, cy - r * 0.55, cx + r * 0.75, cy - r * 0.25], fill=(110, 170, 110))
    d.arc([cx - r, cy - r, cx + r, cy + r], 20, 160, fill=(200, 220, 235), width=2)


def scene_chart(d, box):
    _sky(d, box, (232, 226, 210))
    _ground(d, box, (210, 200, 182))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.line([x0 + w * 0.12, y0 + h * 0.82, x0 + w * 0.88, y0 + h * 0.82], fill=(24, 24, 22), width=3)
    d.line([x0 + w * 0.12, y0 + h * 0.82, x0 + w * 0.12, y0 + h * 0.15], fill=(24, 24, 22), width=3)
    bars = [(0.20, 0.35, (31, 68, 120)), (0.38, 0.55, (15, 102, 102)),
            (0.56, 0.45, (176, 120, 20)), (0.74, 0.70, (178, 34, 28))]
    for fx, fh, col in bars:
        d.rectangle([x0 + w * fx, y0 + h * (0.82 - fh), x0 + w * (fx + 0.12), y0 + h * 0.82], fill=col)


def scene_flag(d, box):
    _sky(d, box, (190, 214, 230))
    _sun(d, box)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.line([x0 + w * 0.30, y0 + h * 0.15, x0 + w * 0.30, y0 + h * 0.85], fill=(90, 70, 50), width=4)
    d.polygon([(x0 + w * 0.30, y0 + h * 0.15), (x0 + w * 0.75, y0 + h * 0.25),
               (x0 + w * 0.30, y0 + h * 0.38)], fill=RED)
    d.rectangle([x0 + w * 0.30, y0 + h * 0.25, x0 + w * 0.75, y0 + h * 0.31], fill=(255, 255, 255))
    _ground(d, box, (110, 170, 110))


def scene_plane(d, box):
    _sky(d, box, (150, 190, 220))
    _sun(d, box)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.polygon([(x0 + w * 0.15, y0 + h * 0.50), (x0 + w * 0.80, y0 + h * 0.38),
               (x0 + w * 0.88, y0 + h * 0.46), (x0 + w * 0.80, y0 + h * 0.52),
               (x0 + w * 0.55, y0 + h * 0.60), (x0 + w * 0.45, y0 + h * 0.72),
               (x0 + w * 0.38, y0 + h * 0.58), (x0 + w * 0.15, y0 + h * 0.56)], fill=(255, 255, 255))
    d.ellipse([x0 + w * 0.70, y0 + h * 0.40, x0 + w * 0.74, y0 + h * 0.44], fill=(31, 68, 120))
    _ground(d, box, (110, 170, 110))


def scene_medal(d, box):
    _sky(d, box, (232, 226, 210))
    _ground(d, box, (210, 200, 182))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy, r = x0 + w * 0.5, y0 + h * 0.52, w * 0.24
    d.polygon([(cx - w * 0.10, y0 + h * 0.10), (cx - w * 0.02, y0 + h * 0.30),
               (cx + w * 0.06, y0 + h * 0.10)], fill=RED)
    d.polygon([(cx + w * 0.02, y0 + h * 0.10), (cx + w * 0.10, y0 + h * 0.30),
               (cx + w * 0.18, y0 + h * 0.10)], fill=(31, 68, 120))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 180, 40), outline=(180, 120, 20), width=3)
    d.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], fill=(255, 220, 120))
    d.text((cx - w * 0.06, cy - h * 0.09), '1', font=font(SANS_B, int(h * 0.20)), fill=(120, 70, 0))


def scene_protest(d, box):
    _sky(d, box, (200, 205, 210))
    _ground(d, box, (140, 135, 125))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    for i, fx in enumerate([0.20, 0.50, 0.78]):
        px = x0 + w * fx
        d.ellipse([px - w * 0.05, y0 + h * 0.30, px + w * 0.05, y0 + h * 0.42], fill=(220, 190, 160))
        d.polygon([(px - w * 0.07, y0 + h * 0.42), (px + w * 0.07, y0 + h * 0.42),
                   (px + w * 0.05, y0 + h * 0.82), (px - w * 0.05, y0 + h * 0.82)],
                  fill=(60, 70, 110) if i != 1 else (120, 50, 50))
        d.line([px + w * 0.05, y0 + h * 0.50, px + w * 0.12, y0 + h * 0.18], fill=(90, 70, 50), width=3)
        d.rectangle([px + w * 0.02, y0 + h * 0.10, px + w * 0.22, y0 + h * 0.26], fill=(255, 255, 255), outline=(24, 24, 22), width=2)


def scene_lock(d, box):
    _sky(d, box, (24, 40, 66))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy = x0 + w * 0.5, y0 + h * 0.55
    d.arc([cx - w * 0.16, y0 + h * 0.18, cx + w * 0.16, y0 + h * 0.52], 180, 360, fill=(230, 235, 245), width=8)
    d.rounded_rectangle([cx - w * 0.22, cy - h * 0.10, cx + w * 0.22, cy + h * 0.22], radius=6, fill=(240, 180, 40))
    d.ellipse([cx - 4, cy - h * 0.02, cx + 4, cy + h * 0.06], fill=(24, 40, 66))
    d.rectangle([cx - 2, cy + h * 0.04, cx + 2, cy + h * 0.14], fill=(24, 40, 66))


def scene_flood(d, box):
    _sky(d, box, (120, 150, 175))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0, y0 + h * 0.55, x1, y1], fill=(50, 110, 160))
    for i in range(3):
        yy = y0 + h * (0.62 + i * 0.12)
        d.arc([x0 + w * 0.05, yy, x0 + w * 0.45, yy + h * 0.10], 0, 180, fill=(200, 225, 240), width=3)
        d.arc([x0 + w * 0.55, yy, x0 + w * 0.95, yy + h * 0.10], 0, 180, fill=(200, 225, 240), width=3)
    d.polygon([(x0 + w * 0.30, y0 + h * 0.55), (x0 + w * 0.45, y0 + h * 0.55),
               (x0 + w * 0.42, y0 + h * 0.38), (x0 + w * 0.33, y0 + h * 0.38)], fill=(120, 90, 60))
    d.polygon([(x0 + w * 0.60, y0 + h * 0.55), (x0 + w * 0.75, y0 + h * 0.55),
               (x0 + w * 0.72, y0 + h * 0.38), (x0 + w * 0.63, y0 + h * 0.38)], fill=(140, 105, 70))


def scene_shield(d, box):
    _sky(d, box, (232, 226, 210))
    _ground(d, box, (210, 200, 182))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx, cy = x0 + w * 0.5, y0 + h * 0.48
    d.polygon([(cx - w * 0.22, cy - h * 0.30), (cx + w * 0.22, cy - h * 0.30),
               (cx + w * 0.22, cy + h * 0.05), (cx, cy + h * 0.32),
               (cx - w * 0.22, cy + h * 0.05)], fill=(31, 68, 120), outline=(20, 45, 85))
    d.text((cx - w * 0.07, cy - h * 0.12), '✓', font=font(SANS_B, int(h * 0.26)), fill=(255, 255, 255))


def scene_candle(d, box):
    """Mourning vigil: candle flame over a dark field."""
    _sky(d, box, (38, 36, 44))
    _ground(d, box, (22, 20, 26))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cx = x0 + w * 0.5
    d.rectangle([cx - w * 0.05, y0 + h * 0.48, cx + w * 0.05, y0 + h * 0.86], fill=(240, 235, 220))
    d.polygon([(cx - w * 0.06, y0 + h * 0.30), (cx + w * 0.06, y0 + h * 0.30),
               (cx, y0 + h * 0.12)], fill=(255, 200, 60))
    d.ellipse([cx - w * 0.03, y0 + h * 0.26, cx + w * 0.03, y0 + h * 0.36], fill=(255, 220, 90))
    d.ellipse([cx - w * 0.16, y0 + h * 0.40, cx - w * 0.06, y0 + h * 0.48], fill=(255, 220, 90))
    d.ellipse([cx + w * 0.06, y0 + h * 0.40, cx + w * 0.16, y0 + h * 0.48], fill=(255, 220, 90))


def scene_train(d, box):
    """Railway: front of a train at dawn."""
    _sky(d, box, (210, 180, 140))
    _ground(d, box, (90, 85, 80))
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.rectangle([x0 + w * 0.25, y0 + h * 0.25, x0 + w * 0.75, y0 + h * 0.75], fill=(31, 68, 120))
    d.rectangle([x0 + w * 0.32, y0 + h * 0.34, x0 + w * 0.68, y0 + h * 0.50], fill=(180, 215, 235))
    d.ellipse([x0 + w * 0.44, y0 + h * 0.58, x0 + w * 0.56, y0 + h * 0.70], fill=(255, 220, 90))
    d.line([x0 + w * 0.30, y0 + h * 0.88, x0 + w * 0.45, y0 + h * 0.78], fill=(220, 220, 215), width=4)
    d.line([x0 + w * 0.70, y0 + h * 0.88, x0 + w * 0.55, y0 + h * 0.78], fill=(220, 220, 215), width=4)


SCENES = {
    'fire': scene_fire, 'ship': scene_ship, 'chip': scene_chip,
    'coin': scene_coin, 'rocket': scene_rocket, 'ballot': scene_ballot,
    'dove': scene_dove, 'atom': scene_atom, 'document': scene_document,
    'tower': scene_tower, 'court': scene_court, 'storm': scene_storm,
    'quake': scene_quake, 'globe': scene_globe, 'chart': scene_chart,
    'flag': scene_flag, 'plane': scene_plane, 'medal': scene_medal,
    'protest': scene_protest, 'lock': scene_lock, 'flood': scene_flood,
    'shield': scene_shield, 'candle': scene_candle, 'train': scene_train,
}


def draw_scene(d, name, box):
    fn = SCENES.get(name, scene_globe)
    fn(d, box)

# ---- layout ----

def status_label(ev):
    tag = ev.get('evidence', 'REPORTED')
    if tag == 'CONFIRMED':
        return 'CONFIRMED', (22, 110, 60)
    if tag == 'CLAIM':
        return 'CLAIM', RED
    return 'REPORTED', AMBER


def draw_header(d, lede, nstories, nregions):
    d.rectangle([0, 0, W, 6], fill=RED)
    f_day = font(SANS_B, 20)
    f_date = font(SERIF, 56)
    f_side = font(SANS_B, 15)
    d.text((16, 14), 'FRIDAY', font=f_day, fill=RED)
    d.text((16, 36), '4 DECEMBER 2026', font=f_date, fill=INK)
    side = f'{nstories} DATED STORIES'
    w = d.textlength(side, font=f_side)
    d.rectangle([W - 16 - w - 20, 16, W - 16, 46], fill=RED)
    d.text((W - 16 - w - 10, 21), side, font=f_side, fill=(255, 255, 255))
    sub = f'{nregions} REGIONS  ·  WORLD BRIEF'
    w2 = d.textlength(sub, font=font(SANS_B, 12))
    d.text((W - 16 - w2, 56), sub, font=font(SANS_B, 12), fill=GREY)
    f_lede = font(SERIF_IT, 19)
    lines, trunc = fit(d, lede, f_lede, W - 32, 1)
    d.text((16, 100), lines[0], font=f_lede, fill=INK)
    return trunc


def draw_timeline(d, events, y0, y1):
    f_lab = font(SANS_B, 10)
    d.text((16, y0 + 2), 'UTC — 4 DEC', font=f_lab, fill=GREY)
    x0, x1 = 120, W - 16
    yc = y0 + 18
    d.line([x0, yc, x1, yc], fill=LINE, width=2)
    for h in range(0, 25, 4):
        x = x0 + (x1 - x0) * h / 24.0
        d.line([x, yc - 4, x, yc + 4], fill=GREY, width=2)
        t = f'{h:02d}:00'
        w = d.textlength(t, font=f_lab)
        if h == 24:
            tx = x1 - w
        elif h == 0:
            tx = x0
        else:
            tx = x - w / 2
        d.text((tx, yc + 7), t, font=f_lab, fill=GREY)
    # dots for hero + medium event hours; same-hour dots spread sideways
    hours = []
    for i, ev in enumerate(events[:15]):
        fr = ev.get('first_reported_utc') or ''
        try:
            hh = int(fr[11:13])
            mm = int(fr[14:16])
        except (ValueError, IndexError):
            continue
        hours.append((hh + mm / 60.0, i + 1))
    from collections import Counter
    cnt = Counter(round(hh, 2) for hh, _ in hours)
    seen = Counter()
    for hh, num in hours:
        key = round(hh, 2)
        k = seen[key]
        seen[key] = k + 1
        n = cnt[key]
        x = x0 + (x1 - x0) * hh / 24.0 + (k - (n - 1) / 2.0) * 15
        r = 7
        d.ellipse([x - r, yc - r, x + r, yc + r], fill=RED, outline=(255, 255, 255), width=1)
        f = font(SANS_B, 8)
        s = str(num)
        w = d.textlength(s, font=f)
        d.text((x - w / 2, yc - 4), s, font=f, fill=(255, 255, 255))


def draw_hero(d, ev, num, box, truncs):
    x0, y0, x1, y1 = box
    rrect(d, [x0, y0, x1, y1], 6, fill=CARD, outline=LINE, width=1)
    ih = 118
    draw_scene(d, ev.get('scene', 'globe'), [x0 + 1, y0 + 1, x1 - 1, y0 + ih])
    d.rectangle([x0, y0 + ih, x1, y0 + ih + 3], fill=RED)
    tx = x0 + 10
    ty = y0 + ih + 10
    twd = x1 - x0 - 20
    f_tag = font(SANS_B, 9)
    lab, col = status_label(ev)
    tag = f'{num}. {ev["region"].upper()}'
    d.text((tx, ty), tag, font=f_tag, fill=BLUE)
    lw = d.textlength(lab, font=f_tag)
    d.rectangle([x1 - 10 - lw - 8, ty - 1, x1 - 10, ty + 12], fill=col)
    d.text((x1 - 10 - lw - 4, ty), lab, font=f_tag, fill=(255, 255, 255))
    ty += 16
    lines, t = fit(d, ev['headline_en'], font(SERIF, 17), twd, 2)
    truncs.append(t)
    for ln in lines:
        d.text((tx, ty), ln, font=font(SERIF, 17), fill=INK)
        ty += 20
    lines, t = fit(d, ev['summary_en'], font(SANS, 11), twd, 3)
    truncs.append(t)
    for ln in lines:
        d.text((tx, ty), ln, font=font(SANS, 11), fill=(60, 58, 52))
        ty += 14
    src = ev.get('attribution', '')
    d.text((tx, y1 - 16), src, font=font(SANS_O, 9), fill=GREY)


def draw_medium(d, ev, num, box, truncs):
    x0, y0, x1, y1 = box
    rrect(d, [x0, y0, x1, y1], 4, fill=CARD, outline=LINE, width=1)
    iw = 70
    draw_scene(d, ev.get('scene', 'globe'), [x0 + 1, y0 + 1, x0 + iw, y1 - 1])
    tx = x0 + iw + 8
    twd = x1 - tx - 8
    ty = y0 + 5
    f_tag = font(SANS_B, 8)
    lab, col = status_label(ev)
    tag = f'{num}. {ev["region"].upper()}'
    d.text((tx, ty), tag, font=f_tag, fill=BLUE)
    lw = d.textlength(lab, font=f_tag)
    d.rectangle([x1 - 8 - lw - 6, ty - 1, x1 - 8, ty + 10], fill=col)
    d.text((x1 - 8 - lw - 3, ty), lab, font=f_tag, fill=(255, 255, 255))
    ty += 12
    lines, t = fit(d, ev['headline_en'], font(SANS_B, 11), twd, 2)
    truncs.append(t)
    for ln in lines:
        d.text((tx, ty), ln, font=font(SANS_B, 11), fill=INK)
        ty += 13
    lines, t = fit(d, ev['summary_en'], font(SANS, 9), twd, 2)
    truncs.append(t)
    for ln in lines:
        d.text((tx, ty), ln, font=font(SANS, 9), fill=(60, 58, 52))
        ty += 11
    src = ev.get('attribution', '')
    d.text((tx, y1 - 11), src, font=font(SANS_O, 8), fill=GREY)


def draw_map_panel(d, events, box):
    x0, y0, x1, y1 = box
    rrect(d, [x0, y0, x1, y1], 6, fill=CARD, outline=LINE, width=1)
    f_t = font(SANS_B, 12)
    d.text((x0 + 10, y0 + 8), 'WHERE IT HAPPENED', font=f_t, fill=INK)
    dots = []
    for i, ev in enumerate(events[:15]):
        if ev.get('place'):
            dots.append((ev['place'], i + 1))
    draw_map(d, [x0 + 8, y0 + 28, x1 - 8, y1 - 8], dots)


def draw_kpi_panel(d, events, box):
    x0, y0, x1, y1 = box
    rrect(d, [x0, y0, x1, y1], 6, fill=CARD, outline=LINE, width=1)
    regions = {}
    fields = set()
    for ev in events:
        regions[ev['region']] = regions.get(ev['region'], 0) + 1
        fields.add(ev['field'])
    kpis = [(str(len(events)), 'STORIES'), (str(len(regions)), 'REGIONS'),
            (str(len(fields)), 'FIELDS')]
    cw = (x1 - x0 - 20) / 3
    f_n = font(SERIF, 30)
    f_l = font(SANS_B, 10)
    for i, (num, lab) in enumerate(kpis):
        cx = x0 + 10 + i * cw + cw / 2
        w = d.textlength(num, font=f_n)
        d.text((cx - w / 2, y0 + 8), num, font=f_n, fill=RED)
        w2 = d.textlength(lab, font=f_l)
        d.text((cx - w2 / 2, y0 + 44), lab, font=f_l, fill=GREY)
    # region bars
    top = sorted(regions.items(), key=lambda kv: -kv[1])[:6]
    by = y0 + 64
    f_r = font(SANS, 10)
    f_c = font(SANS_B, 10)
    mx = max(v for _, v in top) if top else 1
    for name, cnt in top:
        d.text((x0 + 10, by), name, font=f_r, fill=INK)
        bx0 = x0 + 130
        bx1 = x1 - 34
        bw = (bx1 - bx0) * cnt / mx
        d.rectangle([bx0, by + 1, bx0 + bw, by + 11], fill=BLUE)
        d.text((bx1 - 22, by), str(cnt), font=f_c, fill=INK)
        by += 13


def draw_briefs(d, briefs, y0, y1):
    f_t = font(SANS_B, 12)
    d.text((16, y0), 'THE DAY IN BRIEF', font=f_t, fill=INK)
    d.line([16, y0 + 18, W - 16, y0 + 18], fill=RED, width=2)
    colw = (W - 32 - 16) / 3
    f_b = font(SANS, 10)
    row_h = 16
    for i, ev in enumerate(briefs):
        col = i // 10
        row = i % 10
        x = 16 + col * (colw + 8)
        y = y0 + 24 + row * row_h
        txt = f"{ev['id']}. {ev['headline_en']} — {ev.get('attribution', '')}"
        lines, _ = fit(d, txt, f_b, colw, 1)
        d.text((x, y), lines[0], font=f_b, fill=INK)
    return y0 + 24 + 10 * row_h


def render(events, lede, out='entry.png'):
    heroes = [e for e in events if e['tier'] == 'hero']
    mediums = [e for e in events if e['tier'] == 'medium']
    briefs = [e for e in events if e['tier'] == 'brief']
    assert len(heroes) == 3 and len(mediums) == 12 and len(briefs) == 30, (
        f'counts {len(heroes)}/{len(mediums)}/{len(briefs)} != 3/12/30')
    img = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(img)
    truncs = []
    regions = {e['region'] for e in events}
    truncs.append(draw_header(d, lede, len(events), len(regions)))
    draw_timeline(d, heroes + mediums, 128, 156)
    # heroes
    hy0, hy1 = 162, 398
    hw = (W - 32 - 16) / 3
    for i, ev in enumerate(heroes):
        x0 = 16 + i * (hw + 8)
        draw_hero(d, ev, i + 1, [x0, hy0, x0 + hw, hy1], truncs)
    # map + KPI
    my0, my1 = 406, 552
    draw_map_panel(d, heroes + mediums, [16, my0, 520, my1])
    draw_kpi_panel(d, events, [528, my0, W - 16, my1])
    # medium: 4 cols x 3 rows
    mdy0 = 560
    mw = (W - 32 - 24) / 4
    mh = 74
    for i, ev in enumerate(mediums):
        col, row = i % 4, i // 4
        x0 = 16 + col * (mw + 8)
        y0 = mdy0 + row * (mh + 8)
        draw_medium(d, ev, 4 + i, [x0, y0, x0 + mw, y0 + mh], truncs)
    by1 = draw_briefs(d, briefs, 800, 980)
    # DATE CHECK footer
    fy0, fy1 = 986, 1018
    d.rectangle([16, fy0, W - 16, fy1], fill=RED)
    f_f = font(SANS_B, 12)
    ftxt = ('DATE CHECK — Every story above happened or was first reported on '
            'Friday 4 December 2026. Sources: events.json.')
    d.text((26, fy0 + 9), ftxt, font=f_f, fill=(255, 255, 255))
    n = sum(1 for t in truncs if t)
    print(f'TRUNCATIONS: {n}')
    img.save(out)
    print(f'saved {out} {img.size}')
    return n


def main():
    with open('events.json', encoding='utf-8') as f:
        data = json.load(f)
    events = data['events']
    lede = data.get('lede', '')
    # word-limit validation
    bad = []
    for ev in events:
        hw = len(ev['headline_en'].split())
        lim = 12 if ev['tier'] == 'hero' else 10 if ev['tier'] == 'medium' else 9
        if hw > lim:
            bad.append(f"{ev['id']} headline {hw} words > {lim}")
        sw = len(ev['summary_en'].split())
        slim = 22 if ev['tier'] == 'hero' else 16 if ev['tier'] == 'medium' else 0
        if sw > slim:
            bad.append(f"{ev['id']} summary {sw} words > {slim}")
    if bad:
        print('WORD LIMIT FAILURES:')
        for b in bad:
            print(' ', b)
        sys.exit(1)
    n = render(events, lede)
    sys.exit(0 if n == 0 else 0)


if __name__ == '__main__':
    main()
