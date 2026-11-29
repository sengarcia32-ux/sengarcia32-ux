# -*- coding: utf-8 -*-
"""
SEN :: PURPLE CYBERPUNK AI HACKER -- animated asset generator
=============================================================

Renders every animated GIF used by the profile README from scratch
(no external art, no stock assets, no AI image services):

    assets/banner.gif     1000x300  hero banner  (city + hacker + robot + code rain + SEN wordmark)
    assets/hacker.gif      560x300  hooded hacker at the terminal, inside the code rain
    assets/ai-robot.gif    320x320  AI robot companion, glowing visor + rotating HUD ring
    assets/terminal.gif    760x300  boot sequence typing out in a neon terminal

Everything is drawn with Pillow primitives and a multi-pass gaussian
"neon bloom" compositor, so the look is reproducible and tweakable.

Usage:
    python -m pip install Pillow
    python tools/generate_assets.py

Author: SEN (github.com/SenGarcia32UX)
License: MIT
"""

import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

# --------------------------------------------------------------------------
# paths
# --------------------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(ASSETS, exist_ok=True)

FONT_DIRS = [
    r"C:\Windows\Fonts",
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/truetype/liberation",
    "/Library/Fonts",
    "/System/Library/Fonts/Supplemental",
]

MONO_CANDIDATES = ["consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf", "Menlo.ttc", "cour.ttf"]
MONOB_CANDIDATES = ["consolab.ttf", "DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf", "courbd.ttf"]
DISPLAY_CANDIDATES = ["ARIALNB.TTF", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "Arial Bold.ttf"]


def _find(candidates):
    for name in candidates:
        for d in FONT_DIRS:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    return None


MONO_PATH = _find(MONO_CANDIDATES)
MONOB_PATH = _find(MONOB_CANDIDATES) or MONO_PATH
DISPLAY_PATH = _find(DISPLAY_CANDIDATES) or MONOB_PATH


def font(path, size):
    if path is None:
        return ImageFont.load_default()
    return ImageFont.truetype(path, size)


def mono(size):
    return font(MONO_PATH, size)


def monob(size):
    return font(MONOB_PATH, size)


def display(size):
    return font(DISPLAY_PATH, size)


# --------------------------------------------------------------------------
# palette  ::  deep black + neon violet / purple / magenta
# --------------------------------------------------------------------------
BG = (4, 2, 9)
INK = (6, 3, 13)            # near-black silhouette fill
DEEP = (14, 7, 26)
CITY_FAR = (20, 11, 38)
CITY_MID = (12, 6, 24)
CITY_NEAR = (6, 3, 12)

VIOLET = (124, 58, 237)     # #7c3aed
PURPLE = (168, 85, 247)     # #a855f7
LILAC = (196, 150, 255)
MAGENTA = (217, 70, 239)    # #d946ef
PALE = (233, 215, 255)
CYAN = (34, 211, 238)       # used sparingly, HUD accents only
DIM_RAIN = (84, 44, 150)

GLYPHS = list("01<>{}[]()/\\|=+-*#$%&!?;:^~@_abcdefABCDEF0123456789xX")


def mix(c1, c2, t):
    return tuple(int(round(c1[i] + (c2[i] - c1[i]) * t)) for i in range(3))


def scale(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


# --------------------------------------------------------------------------
# neon bloom compositor
# --------------------------------------------------------------------------
def bloom(base, emissive, radii=(2, 6, 15), gains=(0.62, 0.34, 0.18)):
    """Screen several blurred copies of the emissive layer onto base, then the crisp core."""
    out = base
    for r, g in zip(radii, gains):
        layer = emissive.filter(ImageFilter.GaussianBlur(r))
        if g != 1.0:
            layer = ImageEnhance.Brightness(layer).enhance(g)
        out = ImageChops.screen(out, layer)
    return ImageChops.screen(out, emissive)


def vignette(size, strength=0.72, power=1.5):
    """Cached radial darkening mask (L mode, white centre)."""
    w, h = size
    key = (w, h, strength, power)
    if key in vignette._cache:
        return vignette._cache[key]
    img = Image.new("L", (w, h))
    px = img.load()
    cx, cy = w / 2.0, h / 2.0
    maxd = math.hypot(cx, cy)
    for y in range(h):
        for x in range(w):
            d = math.hypot(x - cx, y - cy) / maxd
            v = 1.0 - strength * (d ** power)
            px[x, y] = max(0, min(255, int(v * 255)))
    vignette._cache[key] = img
    return img


vignette._cache = {}


def scanlines(size, period=3, dark=0.80):
    key = (size, period, dark)
    if key in scanlines._cache:
        return scanlines._cache[key]
    w, h = size
    img = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(img)
    for y in range(0, h, period):
        d.line([(0, y), (w, y)], fill=int(255 * dark))
    scanlines._cache[key] = img
    return img


scanlines._cache = {}


def post(frame, vig=0.70, scan=True, scan_dark=0.82):
    """Shared grade: scanlines + vignette + a touch of contrast."""
    if scan:
        frame = ImageChops.multiply(frame, Image.merge("RGB", [scanlines(frame.size, 3, scan_dark)] * 3))
    frame = ImageChops.multiply(frame, Image.merge("RGB", [vignette(frame.size, vig)] * 3))
    return frame


def center_dim(img, cx, cy, rx, ry, amount=0.62, steps=12, blur=22):
    """Multiply a soft dark ellipse into the frame so foreground type stays readable."""
    mask = Image.new("L", img.size, 255)
    d = ImageDraw.Draw(mask)
    for i in range(steps, 0, -1):
        t = i / float(steps)
        val = int(255 * (1.0 - amount * (1.0 - t) ** 1.2))
        d.ellipse([cx - rx * t, cy - ry * t, cx + rx * t, cy + ry * t], fill=val)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    return ImageChops.multiply(img, Image.merge("RGB", [mask] * 3))


def edge_weight_mask(size, center_keep=0.16, power=1.7):
    """Horizontal mask: dark in the middle, bright at both edges (cached)."""
    key = (size, center_keep, power)
    if key in edge_weight_mask._cache:
        return edge_weight_mask._cache[key]
    w, h = size
    row = Image.new("L", (w, 1))
    px = row.load()
    for x in range(w):
        t = abs(x - (w - 1) / 2.0) / ((w - 1) / 2.0)
        px[x, 0] = int(255 * (center_keep + (1.0 - center_keep) * (t ** power)))
    out = row.resize((w, h))
    edge_weight_mask._cache[key] = out
    return out


edge_weight_mask._cache = {}


def radial_glow(size, center, radius, color, gain=1.0):
    """Soft circular light pool as its own RGB image (to be screened)."""
    w, h = size
    img = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = center
    steps = 14
    for i in range(steps, 0, -1):
        t = i / steps
        r = radius * t
        k = (1.0 - t) ** 2 * gain
        d.ellipse([cx - r, cy - r * 0.78, cx + r, cy + r * 0.78], fill=scale(color, k * 0.55))
    return img.filter(ImageFilter.GaussianBlur(radius * 0.18))


def text_tracked(draw, xy, text, fnt, fill, tracking=0, anchor_center=False):
    """Draw text with manual letter-spacing. Returns total width."""
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    x, y = xy
    if anchor_center:
        x -= total / 2.0
    for ch, wch in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += wch + tracking
    return total


# --------------------------------------------------------------------------
# code rain
# --------------------------------------------------------------------------
def rain_columns(w, h, seed=7, cell=15, col_w=13, trail=14):
    rnd = random.Random(seed)
    cols = []
    for x in range(-2, w + col_w, col_w):
        cols.append(
            {
                "x": x + rnd.randint(-2, 2),
                "k": rnd.choice([1, 1, 1, 2, 2, 3]),          # integer speed -> seamless loop
                "phase": rnd.random(),
                "cycle": h + cell * trail,
                "seed": rnd.randint(0, 9999),
                "bright": rnd.random() < 0.22,
            }
        )
    return cols


def draw_rain(base, emissive, cols, t, nframes, h, fnt, cell=15, trail=14, strength=1.0):
    db = ImageDraw.Draw(base)
    de = ImageDraw.Draw(emissive)
    mut = (t // 5) % 6
    for ci, c in enumerate(cols):
        headf = ((c["phase"] + c["k"] * t / float(nframes)) % 1.0) * c["cycle"] - cell * trail
        head_cell = int(math.floor(headf / cell))
        for i in range(trail):
            y = headf - i * cell
            if y < -cell or y > h:
                continue
            j = head_cell - i
            gi = (j * 31 + c["seed"]) % len(GLYPHS)
            if ((j * 7 + ci * 3 + mut) % 9) == 0:
                gi = (gi + 17 + mut) % len(GLYPHS)
            ch = GLYPHS[gi]
            f = (1.0 - i / float(trail)) ** 1.7
            if i == 0:
                de.text((c["x"], y), ch, font=fnt, fill=scale(PALE, 0.95 * strength))
            elif i <= 2:
                de.text((c["x"], y), ch, font=fnt, fill=scale(LILAC, (0.60 - 0.18 * i) * strength))
            else:
                col = mix(DIM_RAIN, VIOLET, 0.35 if c["bright"] else 0.0)
                db.text((c["x"], y), ch, font=fnt, fill=scale(col, f * (1.15 if c["bright"] else 0.85) * strength))


# --------------------------------------------------------------------------
# scenery
# --------------------------------------------------------------------------
def skyline(base, emissive, x0, x1, ground, seed, fill, win_color, max_h, min_h,
            win_density=0.30, emissive_windows=False, aerial=False,
            top_edge=None, edge_gain=0.35):
    rnd = random.Random(seed)
    db = ImageDraw.Draw(base)
    de = ImageDraw.Draw(emissive)
    x = x0
    while x < x1:
        bw = rnd.randint(26, 54)
        bh = rnd.randint(min_h, max_h)
        top = ground - bh
        db.rectangle([x, top, x + bw, ground], fill=fill)
        if top_edge is not None:
            de.line([(x, top), (x + bw, top)], fill=scale(top_edge, edge_gain * rnd.uniform(0.6, 1.0)))
        # roof detail
        if rnd.random() < 0.45:
            db.rectangle([x + bw * 0.35, top - rnd.randint(5, 16), x + bw * 0.5, top], fill=fill)
        if aerial and rnd.random() < 0.4:
            de.line([(x + bw * 0.42, top - 18), (x + bw * 0.42, top)], fill=scale(MAGENTA, 0.5))
        # windows
        for wy in range(int(top) + 7, int(ground) - 4, 9):
            for wx in range(int(x) + 5, int(x + bw) - 4, 8):
                if rnd.random() < win_density:
                    box = [wx, wy, wx + 2, wy + 3]
                    if emissive_windows and rnd.random() < 0.3:
                        de.rectangle(box, fill=scale(win_color, 0.85))
                    else:
                        db.rectangle(box, fill=win_color)
        x += bw + rnd.randint(3, 11)


def hooded_hacker(size, scale_h, flip=False):
    """Silhouette mask (L) of a hooded figure seen from behind, anchored bottom-centre."""
    w, h = size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    s = scale_h / 200.0
    cx, by = w / 2.0, h

    def P(pts):
        return [(cx + px * s, by + py * s) for px, py in pts]

    # shoulders / torso
    d.polygon(
        P([(-96, 0), (-88, -46), (-70, -74), (-44, -92), (-22, -100),
           (22, -100), (44, -92), (70, -74), (88, -46), (96, 0)]),
        fill=255,
    )
    # hood body
    d.polygon(
        P([(-52, -92), (-58, -124), (-52, -156), (-32, -182), (0, -192),
           (32, -182), (52, -156), (58, -124), (52, -92)]),
        fill=255,
    )
    # hood crown, rounded rather than spiked
    d.ellipse(P([(-36, -196), (36, -152)]), fill=255)
    # hood shoulder drape
    d.polygon(P([(-58, -118), (-80, -78), (-62, -66), (-46, -96)]), fill=255)
    d.polygon(P([(58, -118), (80, -78), (62, -66), (46, -96)]), fill=255)
    if flip:
        m = m.transpose(Image.FLIP_LEFT_RIGHT)
    return m


def rim_light(mask, color, width=3, blur=1.4, gain=1.0, side=None):
    """Inner edge band of a mask, colourised -> emissive rim."""
    shrunk = mask.filter(ImageFilter.MinFilter(max(3, width * 2 + 1)))
    edge = ImageChops.subtract(mask, shrunk)
    if side in ("left", "right"):
        w, h = mask.size
        grad = Image.new("L", (w, h))
        gp = grad.load()
        for x in range(w):
            t = x / float(w - 1)
            if side == "left":
                t = 1.0 - t
            gp[x, 0] = int(255 * (t ** 1.4))
        grad = grad.resize((w, 1)).resize((w, h))
        edge = ImageChops.multiply(edge, grad)
    edge = edge.filter(ImageFilter.GaussianBlur(blur))
    layer = Image.new("RGB", mask.size, (0, 0, 0))
    layer.paste(Image.new("RGB", mask.size, scale(color, gain)), (0, 0), edge)
    return layer


def robot_head(size, cx, cy, s, t, nframes, base, emissive, ring=True):
    """Angular AI robot head with a glowing visor, drawn into base/emissive."""
    db = ImageDraw.Draw(base)
    de = ImageDraw.Draw(emissive)
    bob = math.sin(2 * math.pi * t / nframes) * 2.2 * s
    cy = cy + bob

    def P(pts):
        return [(cx + px * s, cy + py * s) for px, py in pts]

    plate = (26, 16, 46)

    # neck + chest hint
    db.polygon(P([(-10, 34), (10, 34), (16, 52), (-16, 52)]), fill=plate)
    db.polygon(P([(-40, 50), (40, 50), (52, 72), (-52, 72)]), fill=(15, 9, 28))
    de.line(P([(-52, 72), (-40, 50), (40, 50), (52, 72)]), fill=scale(VIOLET, 0.40),
            width=max(1, int(s * 1.0)))
    de.line(P([(-30, 60), (30, 60)]), fill=scale(VIOLET, 0.55), width=max(1, int(s * 1.2)))

    # helmet
    helmet = P([(-34, -36), (-22, -48), (22, -48), (34, -36),
                (38, -6), (32, 20), (16, 34), (-16, 34), (-32, 20), (-38, -6)])
    db.polygon(helmet, fill=plate)
    de.line(helmet + [helmet[0]], fill=scale(PURPLE, 0.62), width=max(1, int(s * 1.1)))
    # cheek panel seams
    de.line(P([(-30, -2), (-20, -2)]), fill=scale(VIOLET, 0.45), width=max(1, int(s * 0.8)))
    de.line(P([(30, -2), (20, -2)]), fill=scale(VIOLET, 0.45), width=max(1, int(s * 0.8)))

    # crest
    db.polygon(P([(-4, -48), (4, -48), (6, -62), (-6, -62)]), fill=plate)
    de.line(P([(0, -62), (0, -70)]), fill=scale(MAGENTA, 0.8), width=max(1, int(s * 1.0)))
    de.ellipse(P([(-3, -75), (3, -69)]), fill=scale(MAGENTA, 0.95))

    # side pods
    db.polygon(P([(-38, -10), (-50, -4), (-50, 12), (-38, 16)]), fill=(13, 8, 24))
    db.polygon(P([(38, -10), (50, -4), (50, 12), (38, 16)]), fill=(13, 8, 24))
    de.line(P([(-46, 0), (-46, 10)]), fill=scale(PURPLE, 0.6), width=max(1, int(s * 1.0)))
    de.line(P([(46, 0), (46, 10)]), fill=scale(PURPLE, 0.6), width=max(1, int(s * 1.0)))

    # visor recess
    db.polygon(P([(-30, -22), (30, -22), (26, 4), (-26, 4)]), fill=(3, 1, 7))

    # glowing eyes (slow pulse + rare blink)
    ph = t / float(nframes)
    pulse = 0.72 + 0.28 * math.sin(2 * math.pi * ph * 2)
    blink = 1.0
    if 0.46 < ph < 0.50:
        blink = 0.15
    k = pulse * blink
    de.polygon(P([(-25, -17), (-6, -14.5), (-7, -4), (-24, -6)]), fill=scale(MAGENTA, 0.85 * k))
    de.polygon(P([(25, -17), (6, -14.5), (7, -4), (24, -6)]), fill=scale(MAGENTA, 0.85 * k))
    de.polygon(P([(-23, -15), (-8, -13), (-9, -6), (-22, -7.5)]), fill=scale(PALE, 1.0 * k))
    de.polygon(P([(23, -15), (8, -13), (9, -6), (22, -7.5)]), fill=scale(PALE, 1.0 * k))

    # visor scan line travelling down the recess
    sy = -22 + ((t / float(nframes) * 1.0) % 1.0) * 26
    de.line(P([(-28, sy), (28, sy)]), fill=scale(CYAN, 0.30), width=max(1, int(s * 0.8)))

    # mouth grille
    for i in range(4):
        de.line(P([(-12 + i * 8, 12), (-12 + i * 8, 22)]), fill=scale(VIOLET, 0.45), width=max(1, int(s * 0.7)))

    # rotating HUD ring
    if ring:
        rr = 62 * s
        ang0 = 2 * math.pi * t / float(nframes)
        for seg, (a0, a1) in enumerate([(0, 58), (90, 128), (180, 236), (290, 322)]):
            a0r = math.degrees(ang0) + a0
            a1r = math.degrees(ang0) + a1
            de.arc([cx - rr, cy - rr, cx + rr, cy + rr], a0r, a1r,
                   fill=scale(PURPLE, 0.70 if seg % 2 else 0.48), width=max(1, int(s * 1.3)))
        rr2 = 74 * s
        de.arc([cx - rr2, cy - rr2, cx + rr2, cy + rr2],
               math.degrees(-ang0 * 0.7) + 20, math.degrees(-ang0 * 0.7) + 92,
               fill=scale(MAGENTA, 0.45), width=max(1, int(s * 1.0)))


def hud_corners(de, box, color, size=14, gain=0.55, width=2):
    x0, y0, x1, y1 = box
    c = scale(color, gain)
    for (cx, cy, dx, dy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        de.line([(cx, cy), (cx + dx * size, cy)], fill=c, width=width)
        de.line([(cx, cy), (cx, cy + dy * size)], fill=c, width=width)


# ==========================================================================
# 1 :: BANNER
# ==========================================================================
def build_banner(nframes=30):
    W, H = 1000, 300
    cols = rain_columns(W, H, seed=11, cell=15, col_w=15, trail=12)
    f_rain = mono(13)
    f_title = display(104)
    f_sub = monob(13)
    f_micro = mono(11)
    ground = 236

    hacker_m = hooded_hacker((340, 300), 226)
    rain_mask = edge_weight_mask((W, H), center_keep=0.10, power=2.0)
    frames = []
    for t in range(nframes):
        ph = t / float(nframes)

        # ---- environment plate (city + rain), dimmed through the middle -----
        base = Image.new("RGB", (W, H), BG)
        em = Image.new("RGB", (W, H), (0, 0, 0))

        base = ImageChops.screen(base, radial_glow((W, H), (W * 0.5, H + 30), 560, VIOLET, 0.22))
        base = ImageChops.screen(base, radial_glow((W, H), (W * 0.14, H * 0.80), 240, MAGENTA, 0.12))

        # rain lives on its own pair of layers so it can be masked away from the centre
        rb = Image.new("RGB", (W, H), (0, 0, 0))
        re = Image.new("RGB", (W, H), (0, 0, 0))
        draw_rain(rb, re, cols, t, nframes, H, f_rain, cell=15, trail=12, strength=0.80)
        m3 = Image.merge("RGB", [rain_mask] * 3)
        base = ImageChops.screen(base, ImageChops.multiply(rb, m3))
        em = ImageChops.screen(em, ImageChops.multiply(re, m3))

        # city: far -> near
        skyline(base, em, -10, W + 10, ground - 30, 101, CITY_FAR, (58, 34, 102), 120, 46, 0.20)
        skyline(base, em, -10, W + 10, ground, 202, CITY_MID, (112, 60, 190), 148, 56, 0.24,
                emissive_windows=True, top_edge=VIOLET, edge_gain=0.22)
        skyline(base, em, -10, W + 10, ground + 36, 303, CITY_NEAR, (150, 86, 230), 100, 32, 0.16,
                emissive_windows=True, aerial=True, top_edge=PURPLE, edge_gain=0.34)

        de = ImageDraw.Draw(em)
        de.line([(0, ground + 35), (W, ground + 35)], fill=scale(PURPLE, 0.45), width=1)
        for i in range(1, 8):
            y = ground + 38 + i * i * 1.4
            if y < H:
                de.line([(0, y), (W, y)], fill=scale(VIOLET, 0.09), width=1)

        # hold the middle back so the wordmark has somewhere dark to sit
        base = center_dim(base, W * 0.5, 128, 330, 130, amount=0.72)
        em = center_dim(em, W * 0.5, 128, 330, 130, amount=0.80)

        db = ImageDraw.Draw(base)
        de = ImageDraw.Draw(em)
        flick = 0.80 + 0.20 * math.sin(2 * math.pi * ph * 3 + 1.1)

        # ---- hooded hacker, foreground left, lit by his rig ------------------
        # Back-light first: a pool of violet BEHIND the figure is what makes a
        # near-black silhouette legible on a near-black background.
        base = ImageChops.screen(base, radial_glow((W, H), (126, 118), 215, VIOLET, 0.50 * flick))
        base = ImageChops.screen(base, radial_glow((W, H), (126, 118), 110, PURPLE, 0.30 * flick))
        hx, hy = -44, 0
        base.paste(Image.new("RGB", (340, 300), (2, 1, 5)), (hx, hy), hacker_m)
        edge_mask = ImageChops.subtract(hacker_m, hacker_m.filter(ImageFilter.MinFilter(5)))
        em.paste(rim_light(hacker_m, LILAC, width=2, blur=1.1, gain=1.0 * flick), (hx, hy), edge_mask)
        db = ImageDraw.Draw(base)
        de = ImageDraw.Draw(em)

        # his monitor, angled in front of him
        mx, my = 182, 150
        db.rectangle([mx, my, mx + 78, my + 52], fill=(9, 5, 18))
        de.rectangle([mx + 3, my + 3, mx + 75, my + 49], fill=scale(VIOLET, 0.28 * flick))
        de.rectangle([mx, my, mx + 78, my + 52], outline=scale(PURPLE, 0.55), width=1)
        for i in range(6):
            lw = 10 + ((t * 3 + i * 13) % 46)
            de.line([(mx + 8, my + 9 + i * 7), (mx + 8 + lw, my + 9 + i * 7)],
                    fill=scale(LILAC if i % 3 else MAGENTA, (0.62 if i % 2 else 0.38) * flick))
        db.polygon([(mx + 30, my + 52), (mx + 48, my + 52), (mx + 54, my + 68), (mx + 24, my + 68)],
                   fill=(7, 3, 14))
        base = ImageChops.screen(base, radial_glow((W, H), (mx + 39, my + 26), 140, PURPLE, 0.30 * flick))
        db = ImageDraw.Draw(base)
        de = ImageDraw.Draw(em)

        # ---- AI robot companion, foreground right ----------------------------
        base = ImageChops.screen(base, radial_glow((W, H), (846, 150), 190, VIOLET, 0.24))
        robot_head((W, H), 846, 136, 1.32, t, nframes, base, em)
        de = ImageDraw.Draw(em)

        # ---- SEN wordmark ----------------------------------------------------
        tx, ty = 500, 62
        glow_k = 0.88 + 0.12 * math.sin(2 * math.pi * ph * 2)
        if t % 17 == 3:          # neon tube flicker
            glow_k *= 0.60
        # violet pass first -> the bloom halo picks up colour instead of going white
        text_tracked(de, (tx, ty), "SEN", f_title, scale(PURPLE, 0.75 * glow_k),
                     tracking=20, anchor_center=True)
        tw = text_tracked(de, (tx, ty), "SEN", f_title, scale(PALE, 0.90 * glow_k),
                          tracking=20, anchor_center=True)
        de.line([(tx - tw / 2 - 8, ty + 120), (tx + tw / 2 + 8, ty + 120)],
                fill=scale(PURPLE, 0.60), width=2)
        hud_corners(de, (tx - tw / 2 - 30, ty + 2, tx + tw / 2 + 30, ty + 112), PURPLE, 18, 0.50, 2)

        sub = "FULL-STACK : REVERSE ENGINEERING : AI ENGINEERING"
        text_tracked(de, (tx, ty + 134), sub, f_sub, scale(LILAC, 0.72), tracking=1.6, anchor_center=True)

        # ---- HUD telemetry ---------------------------------------------------
        de.text((22, 18), "> cyberdeck/sen", font=f_micro, fill=scale(PURPLE, 0.55))
        de.text((22, 32), "> status: ONLINE", font=f_micro, fill=scale(PURPLE, 0.42))
        rt = "NODE 0x%03X" % (int(ph * 255) + 16)
        de.text((W - 22 - de.textlength(rt, font=f_micro), 18), rt, font=f_micro, fill=scale(MAGENTA, 0.50))
        de.text((W - 22 - de.textlength("AI CORE: ACTIVE", font=f_micro), 32), "AI CORE: ACTIVE",
                font=f_micro, fill=scale(MAGENTA, 0.38))
        if (t // 5) % 2 == 0:
            de.ellipse([W - 30, 48, W - 24, 54], fill=scale(MAGENTA, 0.9))

        sweep = ph * (H + 120) - 60
        de.line([(0, sweep), (W, sweep)], fill=scale(LILAC, 0.12), width=2)

        frame = bloom(base, em)
        frame = post(frame, vig=0.70, scan_dark=0.90)
        frames.append(frame)
    return frames, 70


# ==========================================================================
# 2 :: HACKER / CODE RAIN
# ==========================================================================
def build_hacker(nframes=30):
    W, H = 560, 300
    cols = rain_columns(W, H, seed=23, cell=14, col_w=12, trail=15)
    f_rain = mono(12)
    f_micro = mono(10)
    hacker_m = hooded_hacker((360, 300), 214)
    frames = []
    for t in range(nframes):
        ph = t / float(nframes)
        base = Image.new("RGB", (W, H), BG)
        em = Image.new("RGB", (W, H), (0, 0, 0))

        base = ImageChops.screen(base, radial_glow((W, H), (W * 0.5, H * 0.55), 430, VIOLET, 0.34))
        draw_rain(base, em, cols, t, nframes, H, f_rain, cell=14, trail=15, strength=1.0)

        db = ImageDraw.Draw(base)
        de = ImageDraw.Draw(em)

        # desk
        db.rectangle([0, 268, W, H], fill=(7, 4, 14))
        de.line([(0, 268), (W, 268)], fill=scale(VIOLET, 0.30), width=1)

        # triple monitor rig behind the figure
        flick = 0.80 + 0.20 * math.sin(2 * math.pi * ph * 3)
        for i, (mx, mw) in enumerate([(54, 120), (218, 124), (396, 120)]):
            my, mh = 120 + (6 if i == 1 else 0), 96
            db.rectangle([mx, my, mx + mw, my + mh], fill=(8, 4, 16))
            de.rectangle([mx + 3, my + 3, mx + mw - 3, my + mh - 3], fill=scale(VIOLET, 0.22 * flick))
            for r in range(9):
                lw = 10 + ((t * 4 + i * 23 + r * 17) % (mw - 26))
                de.line([(mx + 8, my + 8 + r * 9), (mx + 8 + lw, my + 8 + r * 9)],
                        fill=scale(LILAC if r % 3 else MAGENTA, (0.46 if r % 2 else 0.28) * flick))
            base = ImageChops.screen(base, radial_glow((W, H), (mx + mw / 2, my + mh / 2), 210, PURPLE, 0.30 * flick))
            db = ImageDraw.Draw(base)
            de = ImageDraw.Draw(em)

        # the figure (in front, backlit)
        hx, hy = int(W / 2 - 180), 0
        base.paste(Image.new("RGB", (360, 300), (3, 1, 7)), (hx, hy), hacker_m)
        edge_mask = ImageChops.subtract(hacker_m, hacker_m.filter(ImageFilter.MinFilter(5)))
        em.paste(rim_light(hacker_m, LILAC, width=2, blur=1.3, gain=0.70 * flick), (hx, hy), edge_mask)

        # HUD frame + labels
        hud_corners(de, (10, 10, W - 10, H - 10), PURPLE, 16, 0.40, 2)
        de.text((18, 16), "sen@cyberdeck", font=f_micro, fill=scale(PURPLE, 0.45))
        lbl = "DECRYPTING STREAM"
        de.text((W - 18 - de.textlength(lbl, font=f_micro), 16), lbl, font=f_micro, fill=scale(MAGENTA, 0.40))
        barw = int(160 * (0.35 + 0.65 * abs(math.sin(math.pi * ph))))
        de.rectangle([W - 178, 30, W - 178 + barw, 34], fill=scale(MAGENTA, 0.5))
        de.rectangle([W - 178, 30, W - 18, 34], outline=scale(MAGENTA, 0.25))

        frame = bloom(base, em, radii=(2, 6, 14, 28), gains=(0.95, 0.68, 0.42, 0.22))
        frame = post(frame, vig=0.72, scan_dark=0.82)
        frames.append(frame)
    return frames, 70


# ==========================================================================
# 3 :: AI ROBOT
# ==========================================================================
def build_robot(nframes=36):
    W, H = 320, 320
    f_micro = mono(10)
    cols = rain_columns(W, H, seed=41, cell=14, col_w=16, trail=10)
    f_rain = mono(11)
    frames = []
    for t in range(nframes):
        ph = t / float(nframes)
        base = Image.new("RGB", (W, H), BG)
        em = Image.new("RGB", (W, H), (0, 0, 0))
        base = ImageChops.screen(base, radial_glow((W, H), (W / 2, H * 0.46), 300, VIOLET, 0.40))
        draw_rain(base, em, cols, t, nframes, H, f_rain, cell=14, trail=10, strength=0.40)

        # back-light + floor pool so the dark chassis separates from the night
        base = ImageChops.screen(base, radial_glow((W, H), (W / 2, 132), 190, VIOLET, 0.55))
        base = ImageChops.screen(base, radial_glow((W, H), (W / 2, H - 26), 230, PURPLE, 0.30))

        robot_head((W, H), W / 2, 140, 1.55, t, nframes, base, em)

        de = ImageDraw.Draw(em)
        hud_corners(de, (10, 10, W - 10, H - 10), PURPLE, 14, 0.38, 2)
        de.text((16, 14), "AI.CORE", font=f_micro, fill=scale(PURPLE, 0.48))
        st = "SYNC %02d%%" % int(88 + 11 * abs(math.sin(math.pi * ph)))
        de.text((W - 16 - de.textlength(st, font=f_micro), 14), st, font=f_micro, fill=scale(MAGENTA, 0.42))
        for i in range(3):
            w2 = 26 + int(26 * abs(math.sin(math.pi * (ph * (1 + i * 0.4) + i * 0.2))))
            de.rectangle([16, H - 30 + i * 6, 16 + w2, H - 28 + i * 6], fill=scale(VIOLET, 0.42))

        frame = bloom(base, em)
        frame = post(frame, vig=0.74, scan_dark=0.86)
        frames.append(frame)
    return frames, 65


# ==========================================================================
# 4 :: TERMINAL
# ==========================================================================
TERM_LINES = [
    ("$ initializing_system...", "dim"),
    ("$ loading_ai_modules...", "dim"),
    ("$ analyzing_software...", "dim"),
    ("$ reverse_engineering: ACTIVE", "ok"),
    ("$ full_stack_development: ACTIVE", "ok"),
    ("$ ai_engineering: ACTIVE", "ok"),
    ("$ system_status: ONLINE", "online"),
]


def build_terminal(cps=3):
    W, H = 760, 300
    f = mono(17)
    f_ui = monob(12)
    f_micro = mono(10)
    pad_x, top = 26, 70
    line_h = 27

    COL = {"dim": (150, 112, 220), "ok": (205, 170, 255), "online": (236, 220, 255)}

    # static chrome drawn once, reused per frame
    def chrome():
        base = Image.new("RGB", (W, H), (3, 1, 7))
        em = Image.new("RGB", (W, H), (0, 0, 0))
        db, de = ImageDraw.Draw(base), ImageDraw.Draw(em)
        db.rounded_rectangle([6, 6, W - 6, H - 6], 10, fill=(7, 4, 15))
        de.rounded_rectangle([6, 6, W - 6, H - 6], 10, outline=scale(VIOLET, 0.42), width=2)
        db.rounded_rectangle([7, 7, W - 7, 44], 9, fill=(12, 7, 22))
        de.line([(8, 44), (W - 8, 44)], fill=scale(VIOLET, 0.38), width=1)
        for i, c in enumerate([MAGENTA, PURPLE, VIOLET]):
            de.ellipse([24 + i * 18, 19, 32 + i * 18, 27], fill=scale(c, 0.75))
            db.ellipse([24 + i * 18, 19, 32 + i * 18, 27], fill=scale(c, 0.28))
        title = "sen@cyberdeck : ~/ai-core"
        de.text((W / 2 - de.textlength(title, font=f_ui) / 2, 17), title, font=f_ui, fill=scale(LILAC, 0.55))
        de.text((W - 118, 18), "bash -- 80x24", font=f_micro, fill=scale(PURPLE, 0.30))
        base = ImageChops.screen(base, radial_glow((W, H), (W / 2, H * 0.6), 420, VIOLET, 0.22))
        return base, em

    chrome_base, chrome_em = chrome()

    total_chars = sum(len(s) for s, _ in TERM_LINES)
    steps = math.ceil(total_chars / float(cps))
    frames, durations = [], []

    def render(typed, cursor_on, hold_glow=1.0, done=False):
        base = chrome_base.copy()
        em = chrome_em.copy()
        de = ImageDraw.Draw(em)
        remaining = typed
        y = top
        cursor_xy = (pad_x, top)
        for text, kind in TERM_LINES:
            if remaining <= 0:
                break
            show = text[: int(remaining)]
            remaining -= len(text)
            col = COL[kind]
            x = pad_x
            if show.startswith("$ "):
                de.text((x, y), "$", font=f, fill=scale(MAGENTA, 0.85))
                x += de.textlength("$ ", font=f)
                body = show[2:]
            else:
                body = show
            # the trailing ACTIVE / ONLINE token gets its own colour
            full_body = text[2:] if text.startswith("$ ") else text
            tag = next((s for s in ("ACTIVE", "ONLINE") if full_body.endswith(s)), None)
            if tag:
                split = len(full_body) - len(tag)
                head, tail = body[:split], body[split:]
                de.text((x, y), head, font=f, fill=scale(col, 0.88 * hold_glow))
                if tail:
                    hot = CYAN if tag == "ONLINE" else (238, 216, 255)
                    de.text((x + de.textlength(head, font=f), y), tail,
                            font=f, fill=scale(hot, 0.95 * hold_glow))
            else:
                de.text((x, y), body, font=f, fill=scale(col, 0.92 * hold_glow))
            # status pill once a completed ACTIVE/ONLINE line is fully typed
            if len(show) == len(text) and (":" in text):
                tag = text.split(": ")[-1]
                if tag in ("ACTIVE", "ONLINE"):
                    px = x + de.textlength(body, font=f) + 14
                    pc = CYAN if tag == "ONLINE" else PURPLE
                    de.rounded_rectangle([px, y + 3, px + 10, y + 13], 5, fill=scale(pc, 0.8))
            cursor_xy = (x + de.textlength(body, font=f) + 3, y)
            y += line_h
        if cursor_on:
            de.rectangle([cursor_xy[0] + 2, cursor_xy[1] + 2, cursor_xy[0] + 4, cursor_xy[1] + 19],
                         fill=scale(PALE, 0.85))
        if done:
            msg = "// all systems nominal"
            de.text((pad_x, y + 6), msg, font=mono(13), fill=scale(VIOLET, 0.50))
        frame = bloom(base, em, radii=(2, 5, 13, 26), gains=(0.9, 0.6, 0.36, 0.20))
        return post(frame, vig=0.60, scan_dark=0.88)

    for i in range(steps + 1):
        typed = min(total_chars, i * cps)
        frames.append(render(typed, cursor_on=(i % 4 < 2)))
        durations.append(55)
    # finished: blink the cursor a few times, then hold
    for k in range(6):
        frames.append(render(total_chars, cursor_on=(k % 2 == 0), done=True))
        durations.append(260)
    durations[-1] = 1700
    return frames, durations


# ==========================================================================
# save helpers
# ==========================================================================
def save_gif(name, frames, duration, colors=255, dither=Image.NONE, samples=8):
    path = os.path.join(ASSETS, name)
    # One shared palette for the whole animation: keeps inter-frame deltas small
    # and stops the colours from crawling frame to frame. It is built from a
    # vertical strip of sample frames so every state of the animation is
    # represented -- a palette taken from frame 0 alone starves the bright
    # neon highlights and visibly chews up glyph edges.
    w, h = frames[0].size
    step = max(1, len(frames) // samples)
    picks = [frames[i] for i in range(0, len(frames), step)]
    strip = Image.new("RGB", (w, h * len(picks)))
    for i, fr in enumerate(picks):
        strip.paste(fr, (0, i * h))
    pal = strip.quantize(colors=colors, method=Image.FASTOCTREE)
    quantized = [f.convert("RGB").quantize(palette=pal, dither=dither) for f in frames]
    quantized[0].save(
        path,
        save_all=True,
        append_images=quantized[1:],
        duration=duration,
        loop=0,
        optimize=True,
        disposal=1,
    )
    kb = os.path.getsize(path) / 1024.0
    print("  %-18s %4d frames  %7.1f KB  %dx%d" % (name, len(frames), kb, frames[0].width, frames[0].height))
    return path


def main():
    print("SEN :: generating neon assets")
    print("  fonts: mono=%s display=%s" % (os.path.basename(MONO_PATH or "default"),
                                            os.path.basename(DISPLAY_PATH or "default")))
    f, d = build_banner()
    save_gif("banner.gif", f, d)
    f, d = build_hacker()
    save_gif("hacker.gif", f, d)
    f, d = build_robot()
    save_gif("ai-robot.gif", f, d)
    f, d = build_terminal()
    save_gif("terminal.gif", f, d)
    print("done -> %s" % ASSETS)


if __name__ == "__main__":
    main()
