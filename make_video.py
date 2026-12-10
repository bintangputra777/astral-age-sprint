#!/usr/bin/env python3
"""ASTRAL AGE — Episode One: The Star Seed.

Generates a 60-second vertical (1080x1920) 80s New Age space-magic fantasy
pilot video end to end: every visual is drawn by this program (PIL shapes,
numpy gradients) and every sound is synthesized (numpy). No borrowed art,
music, characters or footage.

Output: video.mp4 (H.264 + AAC) next to this file.
"""
import math
import os
import random
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 24
DUR = 60.0
NFRAMES = int(FPS * DUR)
HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(1986)
np.random.seed(1986)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------- gradients
def vgrad(top, bottom):
    """Vertical gradient image (numpy)."""
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = np.array(top, dtype=np.float32)[None, None, :]
    b = np.array(bottom, dtype=np.float32)[None, None, :]
    arr = (a * (1 - t) + b * t).repeat(W, axis=1)
    return Image.fromarray(arr.astype(np.uint8))


def glow(size, color, power=2.2):
    """Radial glow sprite (RGBA)."""
    y, x = np.mgrid[0:size, 0:size]
    c = size / 2
    d = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c
    a = np.clip(1 - d, 0, 1) ** power
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = color
    rgba[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def paste_glow(img, cx, cy, size, color, alpha=255, power=2.2):
    g = glow(size, color, power)
    if alpha < 255:
        g.putalpha(g.getchannel("A").point(lambda v: v * alpha // 255))
    img.alpha_composite(g, (int(cx - size / 2), int(cy - size / 2)))


def stars_layer(n, seed, ymax=H, bright=255):
    rnd = random.Random(seed)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    pts = []
    for _ in range(n):
        x, y = rnd.uniform(0, W), rnd.uniform(0, ymax)
        r = rnd.choice([1, 1, 1, 2, 2, 3])
        c = rnd.choice([(255, 255, 255), (190, 230, 255), (255, 220, 240),
                        (255, 240, 200)])
        a = rnd.randint(120, bright)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
        pts.append((x, y, r, c))
    return layer, pts


def nebula(img, blobs):
    """Soft airbrushed nebula clouds: blurred translucent ellipses."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for (cx, cy, rx, ry, color, a) in blobs:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=color + (a,))
    layer = layer.filter(ImageFilter.GaussianBlur(90))
    img.alpha_composite(layer)


def planet(img, cx, cy, r, c_top, c_bot, ring=None, bands=True):
    """Airbrushed planet with optional chrome ring."""
    y, x = np.mgrid[0:2 * r, 0:2 * r]
    d = np.sqrt((x - r) ** 2 + (y - r) ** 2)
    t = np.clip((y / (2 * r)) + 0.18 * np.sin(x / r * 3.1), 0, 1)
    a = np.array(c_top, dtype=np.float32)
    b = np.array(c_bot, dtype=np.float32)
    arr = a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]
    shade = np.clip(1.15 - d / r * 0.55, 0.35, 1.15)
    arr = np.clip(arr * shade[..., None], 0, 255)
    alpha = np.where(d <= r, 255, 0).astype(np.uint8)
    p = Image.fromarray(np.dstack([arr.astype(np.uint8), alpha]), "RGBA")
    img.alpha_composite(p, (int(cx - r), int(cy - r)))
    if ring:
        rl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rl)
        rx, ry = int(r * 1.9), int(r * 0.42)
        for i, col in enumerate(ring):
            rd.ellipse([cx - rx + i * 14, cy - ry + i * 3, cx + rx - i * 14,
                        cy + ry - i * 3], outline=col + (200,), width=7)
        # hide the back half of the ring behind the planet
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        md.rectangle([cx - rx - 10, cy, cx + rx + 10, cy + ry + 10], fill=0)
        rl.putalpha(Image.composite(Image.new("L", (W, H), 0),
                                    rl.getchannel("A"), mask))
        img.alpha_composite(rl)


def sigil_sprite(size, color=(140, 240, 255), rings=3, spokes=12):
    """Glowing geometric sigil: concentric rings, spokes, polygon, glyphs."""
    s = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    c = size / 2
    for i in range(rings):
        r = c - 6 - i * (size * 0.09)
        d.ellipse([c - r, c - r, c + r, c + r], outline=color + (230,), width=5)
    r_out = c - 6
    for i in range(spokes):
        a = 2 * math.pi * i / spokes
        d.line([c + math.cos(a) * r_out * 0.62, c + math.sin(a) * r_out * 0.62,
                c + math.cos(a) * r_out, c + math.sin(a) * r_out],
               fill=color + (200,), width=4)
        gx, gy = c + math.cos(a) * r_out * 0.8, c + math.sin(a) * r_out * 0.8
        d.ellipse([gx - 7, gy - 7, gx + 7, gy + 7], fill=(255, 255, 255, 255))
    for k, rr in ((3, 0.55), (6, 0.55)):
        pts = [(c + math.cos(2 * math.pi * i / k - math.pi / 2) * r_out * rr,
                c + math.sin(2 * math.pi * i / k - math.pi / 2) * r_out * rr)
               for i in range(k)]
        d.polygon(pts, outline=color + (220,), width=5)
    d.ellipse([c - 16, c - 16, c + 16, c + 16], fill=(255, 255, 255, 255))
    glowd = s.filter(ImageFilter.GaussianBlur(10))
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.alpha_composite(glowd)
    out.alpha_composite(s)
    return out


def chrome_text(text, size, serif=False):
    """80s chrome-gradient title text with dark outline and glow."""
    f = font(FONT_SERIF if serif else FONT_BOLD, size)
    tmp = Image.new("RGBA", (10, 10))
    bb = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=f, stroke_width=6)
    w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.text((20 - bb[0], 20 - bb[1]), text, font=f, fill=255, stroke_width=6,
            stroke_fill=255)
    y = np.linspace(0, 1, h, dtype=np.float32)
    stops = [(0.0, (255, 255, 255)), (0.38, (170, 235, 255)),
             (0.52, (90, 140, 255)), (0.62, (255, 170, 230)),
             (1.0, (255, 240, 200))]
    grad = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        sel = (y >= p0) & (y <= p1)
        t = ((y[sel] - p0) / max(p1 - p0, 1e-6))[:, None]
        grad[sel] = (np.array(c0) * (1 - t) + np.array(c1) * t)[:, None, :]
    out = Image.fromarray(
        np.dstack([grad.astype(np.uint8), np.array(mask)]), "RGBA")
    outline = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(outline)
    od.text((20 - bb[0], 20 - bb[1]), text, font=f, fill=(10, 8, 40, 255),
            stroke_width=12, stroke_fill=(10, 8, 40, 255))
    glowd = out.filter(ImageFilter.GaussianBlur(12))
    final = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    final.alpha_composite(glowd)
    final.alpha_composite(outline)
    final.alpha_composite(out)
    return final


def plain_text(text, size, color=(235, 245, 255), serif=False, spacing=0):
    f = font(FONT_SERIF if serif else FONT_BOLD, size)
    tmp = Image.new("RGBA", (10, 10))
    bb = ImageDraw.Draw(tmp).textbbox((0, 0), text, font=f)
    w, h = bb[2] - bb[0] + 30, bb[3] - bb[1] + 30
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.text((15 - bb[0], 15 - bb[1]), text, font=f, fill=(8, 6, 30, 255),
           stroke_width=5, stroke_fill=(8, 6, 30, 255))
    d.text((15 - bb[0], 15 - bb[1]), text, font=f, fill=color + (255,))
    return out


def paste_center(img, sprite, cx, cy, alpha=255):
    if alpha < 255:
        sprite = sprite.copy()
        sprite.putalpha(sprite.getchannel("A").point(
            lambda v: v * alpha // 255))
    img.alpha_composite(sprite, (int(cx - sprite.width / 2),
                                 int(cy - sprite.height / 2)))


# ---------------------------------------------------------------- characters
def traveller(height=760, staff_raise=0.0, sway=0.0, hold_seed=False,
              rim=(120, 230, 255)):
    """The hooded traveller: indigo cloak, glowing eyes, crystal staff.

    staff_raise 0..1 lifts the staff; sway shifts the cloak hem (walking /
    gliding). Drawn once per pose, then pasted with a bob each frame.
    """
    w = int(height * 0.62)
    s = Image.new("RGBA", (w, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    cx = w // 2
    head_r = height * 0.105
    head_cy = height * 0.16
    hem_y = height * 0.985
    # rim-light silhouette (offset copy, drawn first)
    def cloak_points(dx, dy, spread=1.0):
        pts = []
        for i in range(21):
            t = i / 20
            y = head_cy + head_r * 0.4 + t * (hem_y - head_cy - head_r * 0.4)
            half = (head_r * 0.85 + (w * 0.30 - head_r * 0.85) * t ** 1.25) * spread
            wave = math.sin(t * 5.2 + sway * 6.0) * 10 * t + sway * 26 * t
            pts.append((cx - half + wave + dx, y + dy))
        for i in range(20, -1, -1):
            t = i / 20
            y = head_cy + head_r * 0.4 + t * (hem_y - head_cy - head_r * 0.4)
            half = (head_r * 0.85 + (w * 0.30 - head_r * 0.85) * t ** 1.25) * spread
            wave = math.sin(t * 5.2 + sway * 6.0) * 10 * t + sway * 26 * t
            pts.append((cx + half + wave + dx, y + dy))
        return pts

    d.polygon(cloak_points(-7, -4, 1.03), fill=rim + (255,))
    d.ellipse([cx - head_r - 8, head_cy - head_r - 8, cx + head_r - 4,
               head_cy + head_r - 2], fill=rim + (255,))
    # cloak body with vertical shading
    body = Image.new("RGBA", (w, height), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.polygon(cloak_points(0, 0), fill=(38, 30, 92, 255))
    bd.polygon([(cx - w * 0.10, head_cy + head_r), (cx + w * 0.02, head_cy + head_r),
                (cx + w * 0.06, hem_y), (cx - w * 0.16, hem_y)],
               fill=(62, 48, 140, 255))
    bd.polygon([(cx + w * 0.10, head_cy + head_r * 1.2), (cx + w * 0.20, hem_y),
                (cx + w * 0.05, hem_y)], fill=(24, 18, 64, 255))
    # sash + star emblem
    bd.polygon([(cx - w * 0.17, height * 0.52), (cx + w * 0.16, height * 0.46),
                (cx + w * 0.17, height * 0.52), (cx - w * 0.16, height * 0.58)],
               fill=(214, 64, 160, 255))
    ex, ey, er = cx, height * 0.38, height * 0.035
    star = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = er if i % 2 == 0 else er * 0.45
        star.append((ex + math.cos(a) * rr, ey + math.sin(a) * rr))
    bd.polygon(star, fill=(255, 230, 150, 255))
    s.alpha_composite(body)
    # hood + shadowed face + glowing eyes
    d = ImageDraw.Draw(s)
    d.ellipse([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
              fill=(30, 24, 78, 255))
    d.ellipse([cx - head_r * 0.68, head_cy - head_r * 0.55,
               cx + head_r * 0.68, head_cy + head_r * 0.85],
              fill=(8, 6, 26, 255))
    ey = head_cy + head_r * 0.12
    for exx in (-head_r * 0.32, head_r * 0.32):
        d.ellipse([cx + exx - 7, ey - 5, cx + exx + 7, ey + 5],
                  fill=(150, 240, 255, 255))
    d.arc([cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
          start=200, end=340, fill=(255, 210, 120, 255), width=6)
    # staff (angle from vertical, lifted by staff_raise)
    ang = math.radians(14 - 52 * staff_raise)
    sx0, sy0 = cx + w * 0.20, height * 0.66
    slen = height * 0.52
    sx1, sy1 = sx0 + math.sin(ang) * slen, sy0 - math.cos(ang) * slen
    d.line([sx0, sy0, sx1, sy1], fill=(200, 210, 230, 255), width=10)
    d.line([sx0, sy0, sx1, sy1], fill=(120, 130, 170, 255), width=4)
    cr = height * 0.045
    d.polygon([(sx1, sy1 - cr * 1.7), (sx1 + cr, sy1), (sx1, sy1 + cr * 1.7),
               (sx1 - cr, sy1)], fill=(140, 240, 255, 255))
    d.polygon([(sx1, sy1 - cr * 1.7), (sx1 + cr, sy1), (sx1, sy1)],
              fill=(255, 255, 255, 255))
    if hold_seed:
        hx, hy = cx - w * 0.22, height * 0.50
        d.ellipse([hx - 26, hy - 26, hx + 26, hy + 26], fill=(255, 240, 180, 255))
        d.ellipse([hx - 52, hy - 14, hx + 52, hy + 14],
                  outline=(255, 210, 120, 255), width=5)
    return s


def star_manta(width=980):
    """Original cosmic creature: a manta whose wings carry constellations."""
    h = int(width * 0.46)
    s = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    cx, cy = width // 2, h // 2
    pts = []
    for i in range(41):
        t = i / 40
        x = t * width
        y = cy - math.sin(t * math.pi) * h * 0.42 - abs(t - 0.5) * h * 0.16
        pts.append((x, y))
    for i in range(40, -1, -1):
        t = i / 40
        x = t * width
        y = cy + math.sin(t * math.pi) * h * 0.30 + abs(t - 0.5) * h * 0.10
        pts.append((x, y))
    d.polygon([(x + 6, y - 6) for x, y in pts], fill=(120, 230, 255, 255))
    d.polygon(pts, fill=(26, 34, 96, 255))
    # wing underside shading + raised head dome
    d.polygon([(cx - width * 0.30, cy + h * 0.02), (cx + width * 0.30, cy + h * 0.02),
               (cx + width * 0.12, cy + h * 0.26), (cx - width * 0.12, cy + h * 0.26)],
              fill=(16, 22, 66, 255))
    d.ellipse([cx - width * 0.09, cy - h * 0.34, cx + width * 0.09, cy - h * 0.02],
              fill=(48, 58, 150, 255))
    d.polygon([(cx - width * 0.10, cy - h * 0.18), (cx + width * 0.10, cy - h * 0.18),
               (cx + width * 0.06, cy + h * 0.10), (cx - width * 0.06, cy + h * 0.10)],
              fill=(48, 58, 150, 255))
    rnd = random.Random(7)
    spots = []
    for _ in range(46):
        t = rnd.uniform(0.06, 0.94)
        x = t * width
        spread = math.sin(t * math.pi)
        y = cy + rnd.uniform(-0.22, 0.10) * h * spread
        r = rnd.uniform(3, 8)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 240, 190, 255))
        spots.append((x, y))
    for i in range(len(spots) - 1):
        if i % 3 == 0:
            d.line([spots[i], spots[i + 1]], fill=(140, 240, 255, 150), width=2)
    for exx in (-width * 0.055, width * 0.055):
        d.ellipse([cx + exx - 8, cy - h * 0.06 - 6, cx + exx + 8, cy - h * 0.06 + 6],
                  fill=(150, 240, 255, 255))
    # ribbon tail
    tail = [(cx + math.sin(k / 9 * 2.4) * 26, cy + h * 0.10 + k * h * 0.045)
            for k in range(10)]
    d.line(tail, fill=(120, 230, 255, 255), width=7)
    return s


def crystal(d, cx, base_y, hgt, wdt, color, lean=0.0):
    tip = (cx + lean * hgt, base_y - hgt)
    d.polygon([(cx - wdt, base_y), (cx - wdt * 0.35, base_y - hgt * 0.72), tip,
               (cx + wdt * 0.35, base_y - hgt * 0.72), (cx + wdt, base_y)],
              fill=color + (255,))
    d.polygon([(cx - wdt * 0.35, base_y - hgt * 0.72), tip,
               (cx + wdt * 0.35, base_y - hgt * 0.72), (cx, base_y - hgt * 0.30)],
              fill=tuple(min(255, c + 70) for c in color) + (255,))
    d.line([(cx - wdt * 0.35, base_y - hgt * 0.72), (cx, base_y - hgt * 0.30)],
           fill=(255, 255, 255, 200), width=3)


def chrome_pyramid(d, cx, base_y, wdt, hgt):
    d.polygon([(cx - wdt, base_y), (cx, base_y - hgt), (cx, base_y)],
              fill=(150, 165, 200, 255))
    d.polygon([(cx, base_y - hgt), (cx + wdt, base_y), (cx, base_y)],
              fill=(90, 105, 150, 255))
    d.line([(cx, base_y - hgt), (cx - wdt * 0.3, base_y - hgt * 0.25)],
           fill=(255, 255, 255, 220), width=4)
    d.line([(cx - wdt, base_y), (cx, base_y - hgt), (cx + wdt, base_y)],
           fill=(220, 240, 255, 255), width=4)


def cliff(d, base_y, color=(16, 14, 48)):
    pts = [(0, base_y + 120), (180, base_y - 40), (420, base_y - 90),
           (700, base_y - 30), (900, base_y - 110), (1080, base_y - 60),
           (1080, H), (0, H)]
    d.polygon(pts, fill=color + (255,))
    d.line(pts[:6], fill=(150, 200, 255, 255), width=5)


# ---------------------------------------------------------------- shots
SIGIL_BIG = sigil_sprite(880)
SIGIL_MED = sigil_sprite(560, color=(255, 190, 230))
TRAV = traveller(760)
TRAV_RAISE = traveller(760, staff_raise=1.0)
TRAV_SEED = traveller(760, staff_raise=0.55, hold_seed=True)
TRAV_GLIDE = traveller(780, staff_raise=0.25, sway=1.0)
MANTA = star_manta(1020)
TITLE = chrome_text("ASTRAL AGE", 118, serif=True)
SUB1 = plain_text("EPISODE ONE · THE STAR SEED", 52)
SUB8 = plain_text("TO BE CONTINUED", 64)


def bg_shot1(dawn=False):
    img = vgrad((10, 8, 44) if not dawn else (30, 16, 64),
                (58, 20, 96) if not dawn else (150, 60, 110)).convert("RGBA")
    nebula(img, [(300, 420, 520, 300, (110, 60, 200), 90),
                 (820, 300, 460, 260, (40, 140, 220), 80),
                 (560, 760, 620, 300, (220, 80, 170), 55),
                 (150, 900, 380, 240, (60, 200, 220), 50)])
    layer, _ = stars_layer(260, 11 if not dawn else 12)
    img.alpha_composite(layer)
    planet(img, 540, 640, 300, (190, 230, 255), (70, 60, 190),
           ring=[(255, 220, 160), (150, 230, 255), (255, 170, 220)])
    paste_glow(img, 540, 640, 900, (140, 200, 255), alpha=110)
    d = ImageDraw.Draw(img)
    cliff(d, 1560)
    crystal(d, 150, 1620, 260, 46, (90, 200, 255), lean=0.12)
    crystal(d, 950, 1600, 200, 38, (220, 120, 255), lean=-0.1)
    return img


def bg_shot2():
    img = vgrad((8, 10, 52), (44, 16, 88)).convert("RGBA")
    nebula(img, [(540, 500, 700, 420, (90, 60, 210), 80),
                 (200, 1000, 420, 280, (30, 160, 220), 55)])
    layer, pts = stars_layer(200, 21)
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    cliff(d, 1700)
    return img, pts


def bg_shot3():
    img = vgrad((12, 10, 56), (70, 24, 110)).convert("RGBA")
    nebula(img, [(540, 900, 760, 520, (120, 70, 220), 75),
                 (540, 400, 500, 260, (40, 180, 230), 60)])
    layer, _ = stars_layer(220, 31)
    img.alpha_composite(layer)
    paste_glow(img, 540, 920, 1000, (160, 220, 255), alpha=120)
    d = ImageDraw.Draw(img)
    cliff(d, 1760)
    return img


def bg_shot4():
    img = vgrad((14, 8, 60), (96, 30, 130)).convert("RGBA")
    nebula(img, [(200, 500, 480, 300, (220, 90, 190), 70),
                 (880, 700, 460, 320, (50, 170, 240), 70),
                 (540, 1100, 640, 320, (130, 80, 230), 60)])
    layer, _ = stars_layer(240, 41)
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    # neon horizon grid
    hy = 1500
    for i in range(9):
        y = hy + int((i / 8) ** 1.6 * 400)
        d.line([(0, y), (W, y)], fill=(255, 110, 210, 160), width=3)
    for i in range(-8, 9):
        d.line([(540 + i * 40, hy), (540 + i * 220, H)],
               fill=(255, 110, 210, 130), width=3)
    d.line([(0, hy), (W, hy)], fill=(255, 200, 240, 255), width=5)
    chrome_pyramid(d, 170, 1500, 210, 330)
    chrome_pyramid(d, 920, 1500, 250, 400)
    chrome_pyramid(d, 560, 1500, 120, 190)
    planet(img, 850, 330, 120, (255, 220, 190), (200, 90, 150))
    return img


def bg_shot5():
    img = vgrad((10, 14, 54), (52, 30, 110)).convert("RGBA")
    nebula(img, [(540, 420, 660, 360, (70, 190, 230), 60),
                 (200, 900, 420, 300, (150, 90, 230), 65)])
    layer, _ = stars_layer(180, 51)
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 1620, W, H], fill=(14, 16, 52, 255))
    d.line([(0, 1620), (W, 1620)], fill=(150, 230, 255, 255), width=5)
    for (cx, hh, ww, col, lean) in [
            (120, 620, 80, (80, 210, 255), 0.08), (300, 420, 60, (200, 130, 255), -0.06),
            (880, 700, 90, (120, 240, 220), -0.09), (1010, 460, 62, (255, 160, 220), 0.05),
            (560, 300, 48, (150, 200, 255), 0.0)]:
        crystal(d, cx, 1640, hh, ww, col, lean)
    return img


def bg_shot6():
    img = vgrad((8, 10, 48), (66, 26, 104)).convert("RGBA")
    nebula(img, [(540, 620, 760, 460, (100, 70, 220), 85),
                 (150, 300, 400, 240, (50, 190, 230), 55),
                 (920, 1050, 420, 280, (230, 100, 190), 50)])
    layer, _ = stars_layer(300, 61)
    img.alpha_composite(layer)
    planet(img, 180, 300, 95, (200, 240, 255), (90, 90, 210))
    d = ImageDraw.Draw(img)
    crystal(d, 540, 1900, 520, 74, (90, 200, 255), lean=0.0)
    return img


def bg_shot7():
    img = vgrad((12, 8, 52), (80, 30, 120)).convert("RGBA")
    nebula(img, [(540, 700, 780, 500, (140, 80, 230), 80),
                 (540, 300, 520, 260, (255, 170, 120), 45)])
    layer, _ = stars_layer(260, 71)
    img.alpha_composite(layer)
    # aligned planets
    for (cx, cy, r, ct, cb) in [(150, 420, 62, (255, 230, 200), (210, 130, 90)),
                                (360, 360, 84, (200, 240, 255), (90, 120, 220)),
                                (720, 360, 84, (255, 210, 240), (170, 90, 200)),
                                (930, 420, 62, (210, 255, 230), (80, 180, 160))]:
        planet(img, cx, cy, r, ct, cb)
    d = ImageDraw.Draw(img)
    cliff(d, 1740)
    return img


BG1 = bg_shot1()
BG2, S2PTS = bg_shot2()
BG3 = bg_shot3()
BG4 = bg_shot4()
BG5 = bg_shot5()
BG6 = bg_shot6()
BG7 = bg_shot7()
BG8 = bg_shot1(dawn=True)

SHOT_LEN = DUR / 8


def rot(sprite, deg):
    return sprite.rotate(deg, resample=Image.BICUBIC, expand=False)


def frame(t):
    """Render frame at time t (seconds)."""
    shot = min(int(t // SHOT_LEN), 7)
    lt = t - shot * SHOT_LEN
    p = lt / SHOT_LEN
    bob = math.sin(t * 2.2) * 8
    if shot == 0:
        img = BG1.copy()
        paste_center(img, rot(SIGIL_BIG, t * 6), 540, 640, alpha=150)
        paste_center(img, TRAV, 700, 1330 + bob)
        a = int(255 * min(max((lt - 1.2) / 1.2, 0), 1))
        if a:
            paste_center(img, TITLE, 540, 240, alpha=a)
            paste_center(img, SUB1, 540, 350, alpha=a)
    elif shot == 1:
        img = BG2.copy()
        # constellation ignites star by star into a great sigil
        d = ImageDraw.Draw(img)
        cx, cy, R = 540, 760, 430
        ring_pts = [(cx + math.cos(2 * math.pi * i / 12 - math.pi / 2) * R,
                     cy + math.sin(2 * math.pi * i / 12 - math.pi / 2) * R)
                    for i in range(12)]
        lit = int(p * 26)
        for i in range(min(lit, 12)):
            a, b = ring_pts[i], ring_pts[(i + 1) % 12]
            d.line([a, b], fill=(150, 240, 255, 255), width=5)
            d.ellipse([a[0] - 12, a[1] - 12, a[0] + 12, a[1] + 12],
                      fill=(255, 255, 255, 255))
            if lit >= 12:
                d.line([(cx, cy), a], fill=(150, 240, 255, 120), width=3)
        if lit >= 12:
            d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14],
                      fill=(255, 255, 255, 255))
        if p > 0.55:
            paste_center(img, rot(SIGIL_MED, t * 10), cx, cy,
                         alpha=int(220 * (p - 0.55) / 0.45))
        sprite = TRAV_RAISE if p > 0.25 else TRAV
        paste_center(img, sprite, 540, 1420 + bob)
        paste_glow(img, 760, 900, 420, (140, 240, 255),
                   alpha=int(200 * min(p * 2, 1)))
    elif shot == 2:
        img = BG3.copy()
        paste_center(img, rot(SIGIL_BIG, -t * 9), 540, 920, alpha=230)
        paste_center(img, rot(SIGIL_MED, t * 14), 540, 920, alpha=200)
        paste_glow(img, 540, 920, 640, (255, 240, 200), alpha=150)
        scale = 0.85 + 0.25 * p
        sp = TRAV.resize((int(TRAV.width * scale), int(TRAV.height * scale)),
                         Image.LANCZOS)
        paste_center(img, sp, 540, 1500 - int(120 * p) + bob)
    elif shot == 3:
        img = BG4.copy()
        x = 200 + 680 * p
        y = 900 - math.sin(p * math.pi) * 260 + bob
        paste_glow(img, x, y, 380, (255, 170, 230), alpha=110)
        paste_center(img, TRAV_GLIDE, x, y)
        d = ImageDraw.Draw(img)
        for i in range(5):
            tx = x - 90 - i * 70
            ty = y + 120 + math.sin(t * 6 + i) * 16
            d.ellipse([tx - 6, ty - 6, tx + 6, ty + 6],
                      fill=(255, 230, 170, 200 - i * 30))
    elif shot == 4:
        img = BG5.copy()
        seed_y = 1050 + math.sin(t * 1.8) * 24
        paste_glow(img, 540, seed_y, 560, (255, 235, 170), alpha=200)
        paste_center(img, rot(SIGIL_MED, t * 8), 540, seed_y, alpha=170)
        d = ImageDraw.Draw(img)
        d.ellipse([540 - 34, seed_y - 34, 540 + 34, seed_y + 34],
                  fill=(255, 246, 200, 255))
        d.ellipse([540 - 86, seed_y - 22, 540 + 86, seed_y + 22],
                  outline=(255, 215, 130, 255), width=7)
        paste_center(img, TRAV_RAISE, 330, 1330 + bob)
        for i in range(6):
            ox = 540 + math.cos(t * 1.4 + i * 1.05) * 300
            oy = seed_y + math.sin(t * 1.4 + i * 1.05) * 130
            paste_glow(img, ox, oy, 130, (160, 240, 255), alpha=170)
    elif shot == 5:
        img = BG6.copy()
        mx = 540 + math.sin(t * 0.7) * 30
        my = 780 + math.sin(t * 1.1) * 26
        paste_glow(img, mx, my, 900, (140, 200, 255), alpha=90)
        paste_center(img, MANTA, mx, my)
        small = TRAV.resize((int(TRAV.width * 0.42), int(TRAV.height * 0.42)),
                            Image.LANCZOS)
        paste_center(img, small, 540, 1500 + bob * 0.5)
    elif shot == 6:
        img = BG7.copy()
        paste_center(img, rot(SIGIL_BIG, t * 7), 540, 820, alpha=235)
        paste_glow(img, 540, 820, 700, (255, 240, 200), alpha=170)
        d = ImageDraw.Draw(img)
        bw = int(30 + 12 * math.sin(t * 3))
        d.polygon([(540 - bw, 820), (540 + bw, 820), (540 + 10, 1420),
                   (540 - 10, 1420)], fill=(255, 246, 200, 150))
        d.polygon([(540 - bw // 2, 820), (540 + bw // 2, 820), (540 + 5, 1420),
                   (540 - 5, 1420)], fill=(255, 255, 240, 220))
        paste_glow(img, 540, 830, 320, (255, 250, 220), alpha=230)
        paste_center(img, TRAV_SEED, 540, 1460 + bob)
    else:
        img = BG8.copy()
        paste_center(img, rot(SIGIL_BIG, t * 5), 540, 640, alpha=120)
        far = MANTA.resize((int(MANTA.width * 0.4), int(MANTA.height * 0.4)),
                           Image.LANCZOS)
        paste_center(img, far, 300, 430)
        paste_center(img, TRAV_SEED, 700, 1330 + bob)
        a = int(255 * min(max((lt - 0.8) / 1.0, 0), 1))
        if a:
            paste_center(img, TITLE, 540, 240, alpha=a)
            paste_center(img, SUB8, 540, 350, alpha=a)
    # 0.5 s crossfade into the next shot
    if lt > SHOT_LEN - 0.5 and shot < 7:
        nxt = frame_shot_only(shot + 1, 0.0, t)
        img = Image.blend(img.convert("RGB"), nxt, (lt - (SHOT_LEN - 0.5)) / 0.5)
    return img.convert("RGB")


def frame_shot_only(shot, lt, t):
    """First frame of a shot, for crossfades (no recursion)."""
    keep = t
    globals_t = keep
    p = 0.0
    bob = math.sin(t * 2.2) * 8
    if shot == 1:
        img = BG2.copy()
        paste_center(img, TRAV, 540, 1420 + bob)
    elif shot == 2:
        img = BG3.copy()
        paste_center(img, rot(SIGIL_BIG, -t * 9), 540, 920, alpha=230)
        paste_center(img, rot(SIGIL_MED, t * 14), 540, 920, alpha=200)
        sp = TRAV.resize((int(TRAV.width * 0.85), int(TRAV.height * 0.85)),
                         Image.LANCZOS)
        paste_center(img, sp, 540, 1500 + bob)
    elif shot == 3:
        img = BG4.copy()
        paste_center(img, TRAV_GLIDE, 200, 900 + bob)
    elif shot == 4:
        img = BG5.copy()
        paste_glow(img, 540, 1050, 560, (255, 235, 170), alpha=200)
        paste_center(img, TRAV_RAISE, 330, 1330 + bob)
    elif shot == 5:
        img = BG6.copy()
        paste_center(img, MANTA, 540, 780)
        small = TRAV.resize((int(TRAV.width * 0.42), int(TRAV.height * 0.42)),
                            Image.LANCZOS)
        paste_center(img, small, 540, 1500)
    elif shot == 6:
        img = BG7.copy()
        paste_center(img, rot(SIGIL_BIG, t * 7), 540, 820, alpha=235)
        paste_center(img, TRAV_SEED, 540, 1460 + bob)
    else:
        img = BG8.copy()
        paste_center(img, TRAV_SEED, 700, 1330 + bob)
    return img.convert("RGB")


# ---------------------------------------------------------------- audio
def synth_audio(path):
    """Original New Age synth score: slow pads, root drone, sparse bells."""
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    out = np.zeros((n, 2), dtype=np.float32)

    def note_freq(midi):
        return 440.0 * 2 ** ((midi - 69) / 12)

    # Am9 - Fmaj7 - Cmaj9 - G6, two shots each (15 s per chord)
    chords = [[57, 60, 64, 71], [53, 57, 60, 64], [48, 55, 59, 62],
              [55, 59, 62, 64]]
    chord_len = DUR / len(chords)
    for ci, chord in enumerate(chords):
        start = int(ci * chord_len * sr)
        seg_n = int((chord_len + 2.5) * sr)
        seg_n = min(seg_n, n - start)
        st = np.arange(seg_n) / sr
        env = np.minimum(st / 3.0, 1.0) * np.exp(-st / (chord_len * 0.9))
        env *= 1 - np.clip((st - chord_len) / 2.5, 0, 1)
        seg = np.zeros(seg_n, dtype=np.float32)
        for m in chord:
            f = note_freq(m)
            for det, amp in ((1.0, 0.16), (1.003, 0.10), (0.997, 0.10)):
                seg += amp * np.sin(2 * np.pi * f * det * st)
                seg += amp * 0.35 * np.sin(2 * np.pi * f * 2 * det * st)
        seg *= env
        out[start:start + seg_n, 0] += seg
        out[start:start + seg_n, 1] += seg * 0.92
    # low root drone
    for ci, chord in enumerate(chords):
        f = note_freq(chord[0] - 12)
        start = int(ci * chord_len * sr)
        seg_n = min(int(chord_len * sr), n - start)
        st = np.arange(seg_n) / sr
        env = np.minimum(st / 2.0, 1.0) * (1 - np.clip((st - chord_len + 1.5) / 1.5, 0, 1))
        seg = 0.22 * np.sin(2 * np.pi * f * st) * env
        out[start:start + seg_n, 0] += seg
        out[start:start + seg_n, 1] += seg
    # sparse pentatonic bells
    rnd = random.Random(99)
    scale = [69, 72, 74, 76, 79, 81, 84]
    bt = 2.0
    while bt < DUR - 2:
        f = note_freq(rnd.choice(scale))
        start = int(bt * sr)
        seg_n = min(int(2.8 * sr), n - start)
        st = np.arange(seg_n) / sr
        env = np.exp(-st * 2.2)
        seg = (0.14 * np.sin(2 * np.pi * f * st) +
               0.05 * np.sin(2 * np.pi * f * 2.76 * st)) * env
        pan = rnd.uniform(0.3, 0.7)
        out[start:start + seg_n, 0] += seg * pan
        out[start:start + seg_n, 1] += seg * (1 - pan)
        bt += rnd.uniform(1.6, 3.4)
    # master fade + normalize
    fade = np.ones(n, dtype=np.float32)
    fade[:sr] = np.linspace(0, 1, sr)
    fade[-2 * sr:] = np.linspace(1, 0, 2 * sr)
    out *= fade[:, None]
    peak = np.max(np.abs(out)) or 1.0
    out = (out / peak * 0.82 * 32767).astype(np.int16)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(out.tobytes())


# ---------------------------------------------------------------- main
def main():
    wav = os.path.join(HERE, "score.wav")
    synth_audio(wav)
    out = os.path.join(HERE, "video.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p", "-r", str(FPS),
           "-c:a", "aac", "-b:a", "128k", "-shortest", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(NFRAMES):
        img = frame(i / FPS)
        proc.stdin.write(img.tobytes())
        if i % 240 == 0:
            print(f"frame {i}/{NFRAMES}", flush=True)
    proc.stdin.close()
    proc.wait()
    os.remove(wav)
    print(out)


if __name__ == "__main__":
    main()
