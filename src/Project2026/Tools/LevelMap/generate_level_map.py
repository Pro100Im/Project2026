"""Terrain of the level map, drawn by hand like the sprites of the game (Tools/Repaint).

Reads the node layout from LevelCatalogDefaults.cs. The layout of the land is worked out at half the map size: wasteland
on the left, grassland, water and sand away from the levels and roads, with scattered trees and hills. Then it is drawn
at the full size of the map: flat tones with wandering borders, navy outlines, short strokes.

    python Tools/LevelMap/generate_level_map.py
"""
import os
import re
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DEFAULTS = os.path.join(ROOT, 'Assets', 'Code', 'Game', 'StaticData', 'Configs', 'LevelCatalogDefaults.cs')
OUT = os.path.join(ROOT, 'Assets', 'Sources', 'My', 'UI', 'LevelMap', 'LevelMapTerrain.png')
SCALE = 2          # pixels of the map per cell of the layout
FINE = 2           # pictures are drawn so many times larger and averaged down
SEED = 2026

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, 'Tools', 'Repaint'))
import drawn as D                                                                       # noqa: E402

INK = (28, 35, 56)
WASTE = [(184, 116, 62), (199, 132, 72), (213, 149, 86)]
GRASS = [(119, 152, 48), (136, 172, 52), (153, 187, 60)]
SAND = [(222, 187, 118), (236, 206, 142)]
WATER = [(62, 112, 156), (79, 134, 173), (98, 155, 190)]
FOAM = (226, 238, 240)
EDGE = {'waste': (120, 70, 42), 'grass': (74, 110, 42), 'sand': (164, 118, 66)}         # drawn border of a kind of ground
TREE = [(38, 78, 50), (58, 108, 52), (94, 142, 58)]
TRUNK = (92, 56, 34)
ROCK = [(104, 80, 74), (146, 116, 96), (184, 152, 120)]
SNOW = [(188, 204, 216), (250, 246, 236)]


def read_layout():
    text = open(DEFAULTS, encoding='utf-8').read()
    size = re.search(r'MapSize = new\((\d+)f, (\d+)f\)', text)
    nodes = {}
    links = []
    for m in re.finditer(r'Node\(level, ([\d, ]+)\)', text):
        v = [int(x) for x in m.group(1).split(',')]
        nodes[v[0]] = (v[1], v[2])
        links += [(r, v[0]) for r in v[3:]]
    return (int(size.group(1)), int(size.group(2))), nodes, links


def noise(rng, w, h, cell):
    """Smooth value noise in 0..1."""
    gw, gh = w // cell + 2, h // cell + 2
    grid = Image.fromarray((rng.random((gh, gw)) * 255).astype(np.uint8), 'L')
    big = grid.resize((gw * cell, gh * cell), Image.BICUBIC)
    return np.asarray(big, dtype=np.float32)[:h, :w] / 255.0


def fbm(rng, w, h, cell):
    return (noise(rng, w, h, cell) * 0.6 + noise(rng, w, h, cell // 2) * 0.28 + noise(rng, w, h, cell // 4) * 0.12)


def large(field):
    """A field of the layout at the size of the map."""
    h, w = field.shape
    return np.asarray(Image.fromarray(field.astype(np.float32)).resize((w * SCALE, h * SCALE), Image.BICUBIC))


def soft_mask(mask, blur=2.2, specks=9):
    """Smooth 0..1 field around the border of a mask, without its pixel stairs and specks."""
    small = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(specks))
    return large(np.asarray(small.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255)


def tones(palette, value):
    pal = np.array(palette, np.float32)
    return pal[np.clip((value * len(palette)).astype(int), 0, len(palette) - 1)]


def band(field, level, width, press):
    """Line of the given width in pixels along field == level."""
    gy, gx = np.gradient(field)
    far = np.abs(field - level) / np.maximum(np.hypot(gx, gy), 1e-3)
    return np.clip(width * press / 2 - far + 0.5, 0, 1)[..., None]


def uneven(rnd, points, by):
    return [(x + rnd.uniform(-by, by), y + rnd.uniform(-by, by)) for x, y in points]


def hill(rnd, s):
    """Sign of a mountain; the middle of its foot is (0, 0). Returns [(kind, points, colour or width)]."""
    s *= 2.1
    top = (rnd.uniform(-0.12, 0.12) * s, -s * rnd.uniform(1.05, 1.2))
    left, right = (-s * 1.12, 2), (s * 1.12, 2)
    lside = uneven(rnd, [(-s * 0.72, -s * 0.36), (-s * 0.34, -s * 0.72)], s * 0.05)
    rside = uneven(rnd, [(s * 0.32, -s * 0.78), (s * 0.7, -s * 0.34)], s * 0.05)
    ridge = uneven(rnd, [(s * 0.02, -s * 0.72), (-s * 0.16, -s * 0.4), (s * 0.02, -s * 0.15)], s * 0.04)
    outline = [left, *lside, top, *rside, right]
    parts = [('fill', outline, ROCK[1]), ('fill', [left, *lside, top, *ridge, (-s * 0.1, 2)], ROCK[0]),
             ('fill', [rside[0], rside[1], right, (s * 0.62, 2), (s * 0.4, -s * 0.4)], ROCK[2])]
    if s > 25:
        zig = [(s * 0.2, -s * 0.62), (s * 0.06, -s * 0.76), (-s * 0.06, -s * 0.6), (-s * 0.2, -s * 0.72)]
        parts += [('fill', [lside[1], top, rside[0], *zig], SNOW[1]), ('fill', [lside[1], top, zig[2], zig[3]], SNOW[0])]
    parts += [('line', [(s * 0.3, -s * 0.3), (s * 0.42, -s * 0.12)], 1.6), ('line', [(-s * 0.45, -s * 0.3), (-s * 0.55, -s * 0.12)], 1.6)]
    return parts + [('line', outline + [left], 3.4)]


def tree(rnd, s):
    """Sign of a fir with two or three floors."""
    s *= 2.15
    floors = 3 if s > 11 else 2
    tall = s * 2.25
    left, right = [], []
    for i in range(floors):                                                              # from the top down
        low, wide = -tall + (tall - s * 0.35) * (i + 1) / floors, s * (0.55 + 0.45 * i / (floors - 1))
        left += [(-wide, low), (-wide * 0.45, low - s * 0.1)]
        right += [(wide, low), (wide * 0.45, low - s * 0.1)]
    left, right = uneven(rnd, left[:-1], s * 0.07), uneven(rnd, right[:-1], s * 0.07)
    top, foot = (rnd.uniform(-0.1, 0.1) * s, -tall), (0, -s * 0.18)
    outline = [top, *right, foot, *left[::-1]]
    light = [top] + [(x * 0.72, y - s * 0.16) for x, y in right] + [(s * 0.12, -s * 0.5), (s * 0.16, -s * 1.2)]
    return [('fill', [(-s * 0.17, -s * 0.3), (s * 0.17, -s * 0.3), (s * 0.15, 2), (-s * 0.15, 2)], TRUNK),
            ('line', [(-s * 0.17, -s * 0.3), (-s * 0.15, 2), (s * 0.15, 2), (s * 0.17, -s * 0.3)], 2.2),
            ('fill', outline, TREE[1]), ('fill', [top, foot, *left[::-1]], TREE[0]), ('fill', light, TREE[2]),
            ('line', outline + [top], 2.6)]


def stamp(img, x, y, parts, s):
    """Draws a sign enlarged and averages it down onto the map."""
    r, k = int(s * 5.5) + 4, FINE * 2
    im = Image.new('RGBA', (2 * r * k, 2 * r * k), INK + (0,))
    d = ImageDraw.Draw(im)
    for kind, points, how in parts:
        p = [((px + r) * k, (py + r * 1.5) * k) for px, py in points]
        if kind == 'fill':
            d.polygon(p, fill=how)
        else:
            d.line(p, fill=INK, width=round(how * k), joint='curve')
            for u, v in p:
                e = how * k / 2
                d.ellipse((u - e, v - e, u + e, v + e), fill=INK)
    im = im.convert('RGBa').resize((2 * r, 2 * r), Image.BOX).convert('RGBA')
    img.paste(im, (int(x - r), int(y - r * 1.5)), im)


def ground(shade, waste, sea):
    """Land, sand and water with their borders, H x W x 3 bytes at the size of the map."""
    h, w = (v * SCALE for v in shade.shape)
    s = {**D.settings('strong'), 'wobble': 5, 'step': 17, 'strokes': 0.5, 'length': 26, 'width': 3.4, 'power': 0.07}
    maps = D.make_maps(h, w, 1, s, SEED)
    dy, dx, press, strokes = (maps[..., i] for i in range(4))
    waste, wet, sand = soft_mask(waste, specks=25), soft_mask(sea > 0.60), soft_mask(sea > 0.54)
    fields = np.stack([large(shade), waste, wet, sand, np.clip((large(sea) - 0.60) * 4.0, 0, 0.99)], -1)
    shade, waste, wet, sand, deep = np.moveaxis(D.warp(fields, dy, dx), -1, 0)
    press = 1 + 0.4 * press

    def over(a, b, field):
        """b instead of a where the field is above a half, with a smooth edge."""
        gy, gx = np.gradient(field)
        return a + (b - a) * np.clip((field - 0.5) / np.maximum(np.hypot(gx, gy), 1e-3) + 0.5, 0, 1)[..., None]

    def ink(a, line, color, power=1.0):
        return a + (np.array(color, np.float32) - a) * line * power

    out = over(tones(GRASS, shade), tones(WASTE, shade), waste)
    out = ink(out, band(waste, 0.5, 5, press), EDGE['waste'])
    out = over(out, tones(SAND, shade), sand)
    out = ink(out, band(sand, 0.5, 5, press), EDGE['sand'])
    lake = ink(tones(WATER, deep), band(wet, 0.9, 5, press), FOAM, 0.75)                 # the surf follows the shore
    out = over(out, lake, wet)
    out = ink(out, band(wet, 0.5, 7, press), INK)
    light = np.where(strokes[..., None] > 0, 255 - out, out)
    out = np.clip(out + strokes[..., None] * s['power'] * light, 0, 255)
    return (out + 0.5).astype(np.uint8)


def main():
    (mw, mh), nodes, links = read_layout()
    w, h = mw // SCALE, mh // SCALE
    rng = np.random.default_rng(SEED)
    rnd = random.Random(SEED)
    xx = np.mgrid[0:h, 0:w][1]

    # Where levels and roads are: kept dry, and clear of trees close to the roads.
    def mask(radius, road):
        img = Image.new('L', (w, h), 0)
        d = ImageDraw.Draw(img)
        for a, b in links:
            d.line([tuple(c / SCALE for c in nodes[a]), tuple(c / SCALE for c in nodes[b])], fill=255, width=road)
        for x, y in nodes.values():
            d.ellipse([x / SCALE - radius, y / SCALE - radius, x / SCALE + radius, y / SCALE + radius], fill=255)
        return img

    dry = np.asarray(mask(120, 150).filter(ImageFilter.GaussianBlur(40)), dtype=np.float32) / 255.0
    path = np.asarray(mask(46, 36), dtype=np.uint8) > 0

    # Biomes.
    shade = fbm(rng, w, h, 96)
    border = xx / w + (fbm(rng, w, h, 220) - 0.5) * 0.45
    waste = border < 0.36
    sea = fbm(rng, w, h, 300) + np.clip((xx / w - 0.82) * 2.2, 0, 1) * 0.5 - dry * 0.9
    water = sea > 0.60
    sand = (sea > 0.54) & ~water

    waves = []
    # Wave dashes.
    for _ in range(w * h // 2600):
        x, y = rnd.randrange(w - 8), rnd.randrange(h)
        if water[y, x] and water[y, x + 7]:
            waves.append((x, y, rnd.randint(3, 7)))

    land = ~water & ~sand

    def free(x, y, r):
        return 0 <= x - r and x + r < w and 0 <= y - r and y + r < h and land[y, x] and land[y, x + r] and land[y, x - r] \
            and not path[y, x] and not path[y - r, x] and not path[y, x - r] and not path[y, x + r]

    # Hills and mountains in clumps, back to front so that nearer ones overlap.
    stamps = []
    clump = fbm(rng, w, h, 140)
    for _ in range(900):
        x, y = rnd.randrange(w), rnd.randrange(h)
        if clump[y, x] > 0.62 and free(x, y, 14):
            stamps.append((y, x, 'hill', rnd.randint(9, 16)))

    # Trees in groves.
    grove = fbm(rng, w, h, 110)
    for _ in range(9000):
        x, y = rnd.randrange(w), rnd.randrange(h)
        if grove[y, x] > (0.66 if waste[y, x] else 0.52) and free(x, y, 6):
            stamps.append((y, x, 'tree', rnd.randint(4, 6)))

    img = Image.fromarray(ground(shade, waste, sea))
    d = ImageDraw.Draw(img)
    hand = random.Random(SEED + 1)                                                       # the layout keeps its own numbers
    for x, y, n in waves:
        x, y, n = x * SCALE, y * SCALE, n * SCALE * 1.5
        sag = hand.uniform(1.5, 3)
        d.line([(x, y), (x + n * 0.3, y - sag), (x + n * 0.7, y - sag), (x + n, y)], fill=FOAM, width=3, joint='curve')
    for y, x, kind, s in sorted(stamps):
        stamp(img, x * SCALE, y * SCALE, (hill if kind == 'hill' else tree)(hand, s), s)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print('saved', OUT, img.size, 'nodes', len(nodes), 'links', len(links))


if __name__ == '__main__':
    main()
