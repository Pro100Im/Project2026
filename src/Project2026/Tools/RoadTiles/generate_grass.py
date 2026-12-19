"""Repaints the grass of the Tiny Swords terrain sheets in the main menu style.

Usage:  python Tools/RoadTiles/generate_grass.py [--preview DIR]

Input:  Tools/RoadTiles/source/Tilemap_color<N>.png   (untouched pack sheets)
Output: Assets/Sources/Tiny Swords (Free Pack)/.../Tileset/Tilemap_color<N>.png

The sheets keep their size, layout and silhouettes, so every sprite, tile asset
and painted level keeps working. Only grass pixels change: the pack's bushy
border keeps its shape and gets new colours, the inside is repainted with a
texture that is periodic over one tile, so any two tiles still meet seamlessly.
Cliff stone is left alone. Run generate_round_pieces.py afterwards: it bends
the straight edges of these sheets into the round grass pieces.
"""
import argparse
import os
import random

import numpy as np
from PIL import Image

TILE = 64
SEED = 4052
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source")
OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "Tiny Swords (Free Pack)",
                       "Tiny Swords (Free Pack)", "Terrain", "Tileset")
FLAT = (0, 0, 256, 256)      # flat ground tiles: outline and foam halo are repainted too
NAVY = "#161c2e"
HALO = "#c6f0db"

# Pack colours of each sheet by role. "inner" colours are the lawn, repainted
# from scratch; "shade" and "deep" draw the bushes along the border.
SOURCE = {
    1: {"inner": ("#b8b958", "#9bb94e", "#80ac5e", "#618559"), "shade": ("#3c7662",), "deep": ("#354f59",)},
    2: {"inner": ("#93ba4f", "#85b156", "#789e5f", "#658660"), "shade": ("#5a7c57", "#3c7662"),
        "deep": ("#455a4b", "#354f59")},
    5: {"inner": ("#63a486", "#569b8d", "#528e89", "#47777c"), "shade": ("#3b6566",), "deep": ("#3e4c56",)},
}

# hi .. dark: lawn ramp; shade / deep: bushes; outline: replaces the navy line
# on flat ground.
PALETTES = {
    # Warm, sunlit meadow.
    1: {"hi": "#e2dc52", "light": "#c2ca40", "base": "#b4c23a", "mid": "#a5b738", "dark": "#7d9433",
        "shade": "#5d7730", "deep": "#3f5a2c", "outline": "#26402a"},
    # Lush green of the main menu background.
    2: {"hi": "#c6d646", "light": "#9dc236", "base": "#8fb832", "mid": "#81ad30", "dark": "#62912d",
        "shade": "#3f6e2b", "deep": "#2a4f2a", "outline": "#1c3a2a"},
    # Cool blue-green for shaded or northern biomes.
    5: {"hi": "#84d2a2", "light": "#56b291", "base": "#4aa78c", "mid": "#419b87", "dark": "#327c78",
        "shade": "#2a6468", "deep": "#234c56", "outline": "#182f3e"},
}


def rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)


# ---------------------------------------------------------------- texture ---
def value_noise(rng, lattice):
    """Smooth value noise in 0..1, periodic over the tile."""
    grid = np.array([[rng.random() for _ in range(lattice)] for _ in range(lattice)])
    f = np.arange(TILE) / (TILE / lattice)
    i0 = f.astype(int)
    t = f - i0
    t = t * t * (3 - 2 * t)
    i1 = (i0 + 1) % lattice
    a, b = grid[np.ix_(i0, i0)], grid[np.ix_(i0, i1)]
    c, d = grid[np.ix_(i1, i0)], grid[np.ix_(i1, i1)]
    tx, ty = t[None, :], t[:, None]
    return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty


TUFTS = [                      # (dx, dy, role) blades, drawn with wrap-around
    [(0, 0, "dark"), (1, -1, "dark"), (2, 0, "dark"), (1, 0, "mid")],
    [(0, 0, "hi"), (1, -1, "hi"), (2, -1, "hi"), (3, 0, "hi")],
    [(0, 0, "dark"), (1, -1, "dark"), (2, -2, "dark"), (3, -1, "dark"), (4, 0, "dark"), (2, -1, "mid")],
    [(0, 0, "hi"), (0, -1, "hi"), (2, 0, "hi"), (2, -1, "light")],
    [(0, 0, "mid"), (1, 0, "dark"), (2, 0, "mid")],
]


def build_lawn(rng):
    """Role name for every pixel of the lawn, one tile, periodic."""
    broad = value_noise(rng, 4) * 0.65 + value_noise(rng, 8) * 0.35
    grain = np.array([[rng.random() for _ in range(TILE)] for _ in range(TILE)])
    v = broad + (grain - 0.5) * 0.07
    lawn = np.full((TILE, TILE), "base", dtype=object)
    lawn[v > 0.60] = "light"        # soft patches only: one tile repeats over the whole lawn
    lawn[v < 0.42] = "mid"
    taken = np.zeros((TILE, TILE), bool)
    for _ in range(46):
        shape = rng.choice(TUFTS)
        x, y = rng.randrange(TILE), rng.randrange(TILE)
        cells = [((x + dx) % TILE, (y + dy) % TILE, role) for dx, dy, role in shape]
        if any(taken[(cy + oy) % TILE, (cx + ox) % TILE]
               for cx, cy, _ in cells for ox in (-1, 0, 1) for oy in (-1, 0, 1)):
            continue
        for cx, cy, role in cells:
            # Blades read against their patch: light on dark ground and back.
            if role in ("hi", "light") and lawn[cy, cx] in ("hi", "light"):
                role = "mid"
            elif role in ("dark", "mid") and lawn[cy, cx] in ("dark", "mid"):
                role = "light"
            lawn[cy, cx] = role
            taken[cy, cx] = True
    return lawn, grain


# ------------------------------------------------------------------ depth ---
def chamfer(mask, limit=24.0):
    """Approximate distance from every True pixel to the nearest False one."""
    h, w = mask.shape
    d = np.where(mask, limit, 0.0)
    a, b = 1.0, 1.41
    for y in range(h):
        row = d[y]
        up = d[y - 1] if y else None
        for x in range(w):
            v = row[x]
            if v == 0.0:
                continue
            if x and row[x - 1] + a < v:
                v = row[x - 1] + a
            if up is not None:
                if up[x] + a < v:
                    v = up[x] + a
                if x and up[x - 1] + b < v:
                    v = up[x - 1] + b
                if x < w - 1 and up[x + 1] + b < v:
                    v = up[x + 1] + b
            row[x] = v
    for y in range(h - 1, -1, -1):
        row = d[y]
        down = d[y + 1] if y < h - 1 else None
        for x in range(w - 1, -1, -1):
            v = row[x]
            if v == 0.0:
                continue
            if x < w - 1 and row[x + 1] + a < v:
                v = row[x + 1] + a
            if down is not None:
                if down[x] + a < v:
                    v = down[x] + a
                if x and down[x - 1] + b < v:
                    v = down[x - 1] + b
                if x < w - 1 and down[x + 1] + b < v:
                    v = down[x + 1] + b
            row[x] = v
    return d


# ----------------------------------------------------------------- render ---
def is_color(img, hexes):
    out = np.zeros(img.shape[:2], bool)
    for h in hexes:
        out |= (img == np.array(rgb(h), np.uint8)).all(axis=2)
    return out


def repaint(color, lawn, grain):
    src = np.asarray(Image.open(os.path.join(SRC_DIR, f"Tilemap_color{color}.png")).convert("RGBA"))
    pal = {role: np.array(rgb(h), np.uint8) for role, h in PALETTES[color].items()}
    roles = SOURCE[color]
    h, w = src.shape[:2]
    out = src.copy()

    inner = is_color(src, roles["inner"])
    depth = chamfer(inner)
    ys, xs = np.mgrid[0:h, 0:w]
    ty, tx = ys % TILE, xs % TILE
    g = grain[ty, tx]

    def shifted(dy):
        """Depth dy pixels below (positive) or above; outside the sheet counts as deep."""
        res = np.full_like(depth, 24.0)
        if dy > 0:
            res[:-dy] = depth[dy:]
        else:
            res[-dy:] = depth[:dy]
        return res

    under_top = shifted(-5) < depth - 3.0        # a border lies just above: lit crown of the bank
    over_bottom = shifted(5) < depth - 3.0       # a border lies just below: the bushes' own shade

    role = lawn[ty, tx].copy()
    rim_hi = under_top & (depth < 4.5)
    rim_light = under_top & (depth >= 4.5) & (depth < 7.5) & (g > 0.35)
    low_dark = over_bottom & (depth < 4.5)
    low_mid = over_bottom & (depth >= 4.5) & (depth < 8.0) & (g > 0.35)
    side = ~under_top & ~over_bottom & (depth < 3.0)
    role[rim_hi] = "hi"
    role[rim_light] = "light"
    role[low_dark] = "dark"
    role[low_mid] = "mid"
    role[side] = "mid"

    for name in pal:
        sel = inner & (role == name)
        out[sel] = pal[name]
    out[is_color(src, roles["shade"])] = pal["shade"]
    out[is_color(src, roles["deep"])] = pal["deep"]

    x0, y0, x1, y1 = FLAT
    flat = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    out[flat & is_color(src, (NAVY,))] = pal["outline"]
    out[flat & is_color(src, (HALO,))] = (0, 0, 0, 0)
    return src, out


def check(src, out, color):
    assert out.shape == src.shape
    alpha = out[..., 3]
    assert not ((alpha > 0) & (alpha < 255)).any(), "semi-transparent pixels"
    # Nothing appears where the pack had nothing; only the foam halo disappears.
    assert not ((src[..., 3] == 0) & (alpha != 0)).any()
    gone = (src[..., 3] != 0) & (alpha == 0)
    assert (gone <= is_color(src, (HALO,))).all()
    # Deep inside, every tile shows the same periodic lawn as the centre tile.
    center = out[TILE:2 * TILE, TILE:2 * TILE]
    top = out[0:TILE, TILE:2 * TILE]
    assert (top[40:] == center[40:]).all(), f"color{color}: edge tile does not continue the centre tile"
    left = out[TILE:2 * TILE, 0:TILE]
    assert (left[:, 40:] == center[:, 40:]).all(), f"color{color}: edge tile does not continue the centre tile"


def write_preview(directory, color, out):
    os.makedirs(directory, exist_ok=True)
    sheet = Image.fromarray(out)
    water = Image.new("RGBA", sheet.size, (71, 171, 169, 255))
    water.alpha_composite(sheet)
    water.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(
        os.path.join(directory, f"grass_sheet_color{color}_x2.png"))

    def tile(cx, cy):
        return sheet.crop((cx * TILE, cy * TILE, (cx + 1) * TILE, (cy + 1) * TILE))

    w, h = 9, 6                                      # an island of repeated tiles
    island = Image.new("RGBA", (w * TILE, h * TILE), (71, 171, 169, 255))
    for y in range(h):
        for x in range(w):
            cx = 0 if x == 0 else 2 if x == w - 1 else 1
            cy = 0 if y == 0 else 2 if y == h - 1 else 1
            island.alpha_composite(tile(cx, cy), (x * TILE, y * TILE))
    island.save(os.path.join(directory, f"grass_island_color{color}.png"))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", help="directory for preview images")
    args = parser.parse_args()

    lawn, grain = build_lawn(random.Random(SEED))
    for color in PALETTES:
        src, out = repaint(color, lawn, grain)
        check(src, out, color)
        path = os.path.join(OUT_DIR, f"Tilemap_color{color}.png")
        Image.fromarray(out).save(path)
        colors = len(np.unique(out.reshape(-1, 4), axis=0))
        print(f"wrote {path}: {colors} colours")
        if args.preview:
            write_preview(args.preview, color, out)
    if args.preview:
        print(f"previews in {args.preview}")


if __name__ == "__main__":
    main()
