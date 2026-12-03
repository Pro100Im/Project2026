"""Placeholder terrain for the level map.

Reads the node layout from LevelCatalogDefaults.cs and paints a pixel-art backdrop at half the map
size (the sprite is point-filtered and stretched over the map): wasteland on the left, grassland,
water and sand away from the levels and roads, with scattered trees and hills.

    python Tools/LevelMap/generate_level_map.py
"""
import os
import re
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DEFAULTS = os.path.join(ROOT, 'Assets', 'Code', 'Game', 'StaticData', 'Configs', 'LevelCatalogDefaults.cs')
OUT = os.path.join(ROOT, 'Assets', 'Sources', 'My', 'UI', 'LevelMap', 'LevelMapTerrain.png')
SCALE = 2          # map pixels per texel
SEED = 2026

WASTE = [(176, 96, 58), (196, 112, 66), (208, 128, 78)]
GRASS = [(104, 132, 54), (122, 148, 62), (140, 162, 74)]
SAND = [(214, 180, 112), (228, 198, 132)]
WATER = [(52, 118, 168), (64, 136, 184), (84, 156, 198)]
FOAM = (196, 226, 236)
TREE = [(34, 78, 52), (46, 98, 58)]
TRUNK = (74, 48, 30)
ROCK = [(92, 64, 48), (124, 88, 62), (232, 232, 226)]
OUTLINE = (40, 30, 26)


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


def tones(palette, value, dither):
    """Picks a palette tone per pixel from a 0..1 value, with a checker dither between tones."""
    pal = np.array(palette, dtype=np.uint8)
    idx = np.clip((value * len(palette) + dither).astype(int), 0, len(palette) - 1)
    return pal[idx]


def main():
    (mw, mh), nodes, links = read_layout()
    w, h = mw // SCALE, mh // SCALE
    rng = np.random.default_rng(SEED)
    rnd = random.Random(SEED)

    yy, xx = np.mgrid[0:h, 0:w]
    dither = (((xx + yy) % 2) * 0.5 - 0.25).astype(np.float32)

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

    out = np.where(waste[..., None], tones(WASTE, shade, dither), tones(GRASS, shade, dither))
    out = np.where(sand[..., None], tones(SAND, shade, dither), out)
    out = np.where(water[..., None], tones(WATER, np.clip((sea - 0.60) * 4.0, 0, 0.99), dither), out)
    img = Image.fromarray(out.astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(img)

    # Wave dashes.
    for _ in range(w * h // 2600):
        x, y = rnd.randrange(w - 8), rnd.randrange(h)
        if water[y, x] and water[y, x + 7]:
            d.line([(x, y), (x + rnd.randint(3, 7), y)], fill=FOAM)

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

    for y, x, kind, s in sorted(stamps):
        if kind == 'hill':
            peak = (x, y - s)
            d.polygon([(x - s - 2, y + 1), peak, (x + s + 2, y + 1)], fill=OUTLINE)
            d.polygon([(x - s, y), peak, (x + s, y)], fill=ROCK[1])
            d.polygon([(x - s, y), peak, (x - s // 4, y)], fill=ROCK[0])
            if s > 12:
                d.polygon([(x - s // 4, y - s + s // 3), peak, (x + s // 4, y - s + s // 3)], fill=ROCK[2])
        else:
            d.rectangle([x, y - 1, x, y + 1], fill=TRUNK)
            d.polygon([(x - s + 1, y - 1), (x, y - s * 2), (x + s - 1, y - 1)], fill=TREE[0], outline=OUTLINE)
            d.line([(x, y - s * 2 + 2), (x + s - 3, y - 2)], fill=TREE[1])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT)
    print('saved', OUT, img.size, 'nodes', len(nodes), 'links', len(links))


if __name__ == '__main__':
    main()
