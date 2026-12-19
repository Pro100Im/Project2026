"""Generates the dirt road tile sheets (47-tile blob set + centre variants).

Usage:  python Tools/RoadTiles/generate_road_tiles.py [--preview DIR]

Output: one sheet per entry in PALETTES, Assets/Sources/My/Terrain/Road/<name>.png
(8 x 7 cells of 64 px). All sheets share shape and noise, only colours differ,
so every RuleTile built on one sheet works with any other after a GUID swap.

Tile order (the Road_* RuleTiles rely on it): canonical 8-neighbour masks sorted
ascending, then the extra centre variants. Bits: N=1 NE=2 E=4 SE=8 S=16 SW=32
W=64 NW=128. A diagonal bit is kept only when both adjacent cardinals are set.
"""
import argparse
import math
import os
import random

from PIL import Image

TILE = 64
COLS = 8
ROWS = 7
EXTRA_CENTERS = 3
SEED = 2026
LOBES = 5                 # edge lobes per tile side
LOBE = TILE / LOBES

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Terrain", "Road")
GRASS_DIR = os.path.join(ROOT, "Assets", "Sources", "Tiny Swords (Free Pack)",
                         "Tiny Swords (Free Pack)", "Terrain", "Tileset")


def rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)


CLEAR = (0, 0, 0, 0)

# "dirt" colour roles: edge_dark / edge (ragged damp-earth border, no outline),
# shadow / shadow_soft (the bank's shade on the road), dark / base / light / hi
# (surface ramp), pebble_*, tuft / tuft_dark (grass creeping over the border).
# "brick" colour roles: mortar and the stone tones; each stone also gets a lit
# top-left rim and a shaded bottom-right rim derived from its tone.
# A brick sheet is an overlay: paint it on a tilemap above a dirt road. Bricks
# are solid deep inside the paved area and drop out towards its border, so the
# dirt underneath shows through and the paving blends into the road.
PALETTES = {
    # Warm orange-brown dirt road from the main menu background.
    "Road_dirt": {
        "edge_dark": "#5a3a22", "edge": "#7a4f2c", "shadow": "#96602f", "shadow_soft": "#ae7238",
        "dark": "#b87c40", "base": "#c98a49", "light": "#d9964e", "hi": "#e9ad62",
        "pebble": "#cfc4ae", "pebble_hi": "#f0e7d3", "pebble_dark": "#6e5a48",
        "tuft": "#7c9a2e", "tuft_dark": "#4f6f28",
    },
    # Light, sandy dirt for drier or brighter biomes.
    "Road_dirt_light": {
        "edge_dark": "#6b5034", "edge": "#8c6c44", "shadow": "#b08e5c", "shadow_soft": "#c4a46e",
        "dark": "#d0ae76", "base": "#dcbc84", "light": "#e8cc96", "hi": "#f4dfb0",
        "pebble": "#f1e9d8", "pebble_hi": "#fffaf0", "pebble_dark": "#8f8676",
        "tuft": "#7c9a2e", "tuft_dark": "#4f6f28",
    },
    # Grey cobbles in running bond, overlay for the dirt roads.
    "Road_brick": {
        "style": "brick",
        "mortar": "#4b4550", "brick": "#9b978f", "brick_dark": "#84817d",
        "brick_light": "#afaba1", "brick_warm": "#a99d8a",
    },
}

STYLE_WOBBLE = {"dirt": 0.5, "brick": 0.5}
BRICK_FADE = (7.0, 22.0)   # depth where bricks start to appear / are all present
BRICK_CLIP = 4.0           # no brick pixels closer than this to the paved border

N, NE, E, SE, S, SW, W, NW = 1, 2, 4, 8, 16, 32, 64, 128
# (bit, dx, dy) with image coordinates: y grows downwards.
CELLS = [(N, 0, -1), (NE, 1, -1), (E, 1, 0), (SE, 1, 1),
         (S, 0, 1), (SW, -1, 1), (W, -1, 0), (NW, -1, -1)]
DIAGONALS = [(NE, N, E), (SE, S, E), (SW, S, W), (NW, N, W)]


def canonical(mask):
    for diag, a, b in DIAGONALS:
        if not (mask & a and mask & b):
            mask &= ~diag
    return mask


MASKS = sorted({canonical(m) for m in range(256)})
assert len(MASKS) == 47


# ---------------------------------------------------------------- noise ----
def build_features(rng):
    """Jittered grid of feature points, periodic over the tile."""
    return [[((gx + rng.uniform(0.25, 0.75)) * LOBE, (gy + rng.uniform(0.25, 0.75)) * LOBE)
             for gx in range(LOBES)] for gy in range(LOBES)]


def build_cell_noise(features):
    """Distance to the nearest feature point, periodic 64 x 64."""
    field = [[0.0] * TILE for _ in range(TILE)]
    for y in range(TILE):
        for x in range(TILE):
            px, py = x + 0.5, y + 0.5
            gx, gy = int(px // LOBE), int(py // LOBE)
            best = 1e9
            for oy in (-1, 0, 1):
                for ox in (-1, 0, 1):
                    cx, cy = gx + ox, gy + oy
                    fx, fy = features[cy % LOBES][cx % LOBES]
                    fx += (cx - cx % LOBES) * LOBE
                    fy += (cy - cy % LOBES) * LOBE
                    d = math.hypot(px - fx, py - fy)
                    if d < best:
                        best = d
            field[y][x] = best * best / (LOBE * 0.6)   # squared: round lobes, sharp notches
    return field


def build_value_noise(rng, lattice):
    """Smooth periodic value noise in 0..1."""
    grid = [[rng.random() for _ in range(lattice)] for _ in range(lattice)]
    step = TILE / lattice
    field = [[0.0] * TILE for _ in range(TILE)]
    for y in range(TILE):
        for x in range(TILE):
            fx, fy = x / step, y / step
            x0, y0 = int(fx), int(fy)
            tx, ty = fx - x0, fy - y0
            tx = tx * tx * (3 - 2 * tx)
            ty = ty * ty * (3 - 2 * ty)
            a = grid[y0 % lattice][x0 % lattice]
            b = grid[y0 % lattice][(x0 + 1) % lattice]
            c = grid[(y0 + 1) % lattice][x0 % lattice]
            d = grid[(y0 + 1) % lattice][(x0 + 1) % lattice]
            field[y][x] = (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
    return field


def blend_inside(base, other):
    """`other` in the middle of the tile, `base` at its border (keeps seams)."""
    out = [[0.0] * TILE for _ in range(TILE)]
    for y in range(TILE):
        for x in range(TILE):
            t = min(x, y, TILE - 1 - x, TILE - 1 - y) / 12.0
            t = min(1.0, t)
            t = t * t * (3 - 2 * t)
            out[y][x] = base[y][x] + (other[y][x] - base[y][x]) * t
    return out


def build_details(rng):
    """Rut streaks, dark scuffs and pebbles for one tile; kept off the tile
    border so any variant can sit next to any other tile."""
    pixels = {}
    for _ in range(7):                                  # light rut streaks
        length = rng.randint(4, 9)
        x = rng.randint(3, TILE - 4 - length)
        y = rng.randint(3, TILE - 5)
        for i in range(length):
            pixels[(x + i, y)] = "hi"
        if length > 5 and rng.random() < 0.6:
            for i in range(1, length - 3):
                pixels[(x + i + 1, y + 1)] = "light"
    for _ in range(6):                                  # dark scuffs
        length = rng.randint(3, 6)
        x = rng.randint(3, TILE - 4 - length)
        y = rng.randint(3, TILE - 5)
        for i in range(length):
            pixels[(x + i, y)] = "shadow_soft"
    for _ in range(4):                                  # pebbles: lit top, shaded base
        x = rng.randint(4, TILE - 8)
        y = rng.randint(4, TILE - 8)
        w = 3 if rng.random() < 0.5 else 2
        for i in range(w):
            pixels[(x + i, y)] = "pebble_hi" if i < w - 1 else "pebble"
            pixels[(x + i, y + 1)] = "pebble"
            pixels[(x + i, y + 2)] = "pebble_dark"
        pixels[(x + w, y + 2)] = "shadow"
    return pixels


# ---------------------------------------------------------------- bricks ---
BRICK_W, BRICK_H = 16, 8          # running bond, periodic over 64 px
BRICK_TONES = ("brick",) * 4 + ("brick_dark", "brick_light", "brick_warm", "brick_warm")


def brick_at(x, y):
    """(row, column, x inside brick, y inside brick) for a pixel."""
    row = (y % TILE) // BRICK_H
    shifted = (x + (BRICK_W // 2 if row % 2 else 0)) % TILE
    return row, shifted // BRICK_W, shifted % BRICK_W, y % BRICK_H


def build_brick_tones(rng):
    rows, cols = TILE // BRICK_H, TILE // BRICK_W
    return [[rng.choice(BRICK_TONES) for _ in range(cols)]
            for _ in range(rows)]


def vary_inner_bricks(rng, tones):
    """New tones for bricks that do not touch the tile border (keeps seams)."""
    border = set()
    for i in range(TILE):
        for x, y in ((i, 0), (i, TILE - 1), (0, i), (TILE - 1, i)):
            row, col, _, _ = brick_at(x, y)
            border.add((row, col))
    out = [list(r) for r in tones]
    for row in range(len(out)):
        for col in range(len(out[row])):
            if (row, col) not in border:
                out[row][col] = rng.choice(BRICK_TONES)
    return out


def build_brick_thresholds(rng):
    rows, cols = TILE // BRICK_H, TILE // BRICK_W
    return [[rng.random() for _ in range(cols)] for _ in range(rows)]


def brick_origin(x, y):
    """Top-left pixel of the physical brick covering (x, y), tile coordinates.
    Bricks that cross the tile's left/right border start at -8 or 56."""
    row = (y % TILE) // BRICK_H
    off = BRICK_W // 2 if row % 2 else 0
    start = ((x + off) // BRICK_W) * BRICK_W - off
    return start, row * BRICK_H


def brick_kept(depth, start, top, thresholds):
    """Same answer in both tiles a brick straddles: depends on the depth at the
    brick centre, which neighbouring tiles agree on, and a periodic threshold."""
    row = (top // BRICK_H) % len(thresholds)
    col = ((start + (BRICK_W // 2 if row % 2 else 0)) // BRICK_W) % len(thresholds[0])
    e = depth[top + BRICK_H // 2 + MARGIN][start + BRICK_W // 2 + MARGIN]
    lo, hi = BRICK_FADE
    return e > lo + thresholds[row][col] * (hi - lo)


def shade(color, k):
    """k > 0 lightens towards white, k < 0 darkens towards black."""
    target = 255 if k > 0 else 0
    return tuple(int(round(c + (target - c) * abs(k))) for c in color[:3]) + (255,)


def render_brick_tile(depth, tones, thresholds, palette, fx):
    pal = {role: rgb(h) for role, h in palette.items() if role != "style"}
    lit = {role: shade(c, 0.28) for role, c in pal.items()}
    dim = {role: shade(c, -0.2) for role, c in pal.items()}
    grain = fx["grain"]
    img = Image.new("RGBA", (TILE, TILE), CLEAR)
    px = img.load()
    kept = {}

    def is_kept(x, y):
        key = brick_origin(x, y)
        if key not in kept:
            kept[key] = brick_kept(depth, key[0], key[1], thresholds)
        return kept[key]

    for y in range(TILE):
        for x in range(TILE):
            if depth[y + MARGIN][x + MARGIN] < BRICK_CLIP:
                continue
            row, col, bx, by = brick_at(x, y)
            if by == BRICK_H - 1 or bx == BRICK_W - 1:
                # A joint is drawn when any brick it borders is present.
                near = [(x, y)]
                if bx == BRICK_W - 1:
                    near.append((x + 1, y))
                if by == BRICK_H - 1:
                    near.append((x, y + 1))
                if any(is_kept(nx, ny) for nx, ny in near if 0 <= ny < TILE):
                    px[x, y] = pal["mortar"]
                continue
            if not is_kept(x, y):
                continue
            tone = tones[row][col]
            last_x, last_y = BRICK_W - 2, BRICK_H - 2
            if (bx in (0, last_x)) and (by in (0, last_y)):
                px[x, y] = pal["mortar"]                 # rounded stone corners
            elif by == 0 or (bx == 0 and by < last_y):
                px[x, y] = lit[tone]
            elif by == last_y or bx == last_x:
                px[x, y] = dim[tone]
            elif grain[y][x] > 0.93:
                px[x, y] = dim[tone]                     # pits
            else:
                px[x, y] = pal[tone]
    return img


# ---------------------------------------------------------------- tiles ----
MARGIN = 10         # depth is sampled a few pixels outside the tile
INSET = 3.0
CORNER = 12.0


def depth_field(mask, cell_noise, wobble):
    """Signed depth inside the road for the tile and a MARGIN border around it."""
    holes = [(dx, dy) for bit, dx, dy in CELLS if not mask & bit]
    size = TILE + 2 * MARGIN
    field = [[0.0] * size for _ in range(size)]
    for iy in range(size):
        for ix in range(size):
            px, py = ix - MARGIN + 0.5, iy - MARGIN + 0.5
            side_x = side_y = diag = 1e9
            for dx, dy in holes:
                x0, y0 = dx * TILE, dy * TILE
                ex = max(x0 - px, 0.0, px - (x0 + TILE))
                ey = max(y0 - py, 0.0, py - (y0 + TILE))
                if dy == 0:
                    side_x = min(side_x, ex)
                elif dx == 0:
                    side_y = min(side_y, ey)
                else:
                    diag = min(diag, math.hypot(ex, ey))
            if side_x < CORNER and side_y < CORNER:      # rounded outer corner
                dist = CORNER - math.hypot(CORNER - side_x, CORNER - side_y)
            else:
                dist = min(side_x, side_y)
            dist = min(dist, diag)
            noise = cell_noise[(iy - MARGIN) % TILE][(ix - MARGIN) % TILE]
            field[iy][ix] = dist - INSET - wobble * noise
    return field


def render_tile(depth, patch_noise, details, palette, fx):
    """fx: tile-periodic helper fields ("grain": white noise, "tuft": blobs).
    Everything that depends on the depth stays within 10 px of the border; the
    round pieces rely on that to reuse the centre tile deep inside."""
    pal = {role: rgb(h) for role, h in palette.items() if role != "style"}
    grain, tuft = fx["grain"], fx["tuft"]
    img = Image.new("RGBA", (TILE, TILE), CLEAR)
    px = img.load()

    def e_at(x, y):
        return depth[y + MARGIN][x + MARGIN]

    for y in range(TILE):
        for x in range(TILE):
            e = e_at(x, y)
            if e < 0:
                continue
            g = grain[y][x]
            n = patch_noise[y][x]
            if e < 3.2:
                # Ragged damp-earth border with grass creeping over it.
                if tuft[y][x] > 0.66:
                    role = "tuft_dark" if e < 1.2 or g < 0.3 else "tuft"
                elif e < 1.4 or g < 0.22:
                    role = "edge_dark"
                else:
                    role = "edge"
            else:
                below = e_at(x, y + 5)
                above = e_at(x, y - 5)
                if e < 6.0 and above < e - 3.0:          # under the upper bank
                    role = "shadow" if e < 4.6 or g < 0.25 else "shadow_soft"
                elif e < 5.0:
                    role = "shadow" if g < 0.18 else "shadow_soft"
                elif e < 9.0 and below < e - 3.0:
                    role = "dark" if e < 7.5 or g < 0.4 else "base"
                elif n > 0.70 or (n > 0.63 and g > 0.5) or g > 0.975:
                    role = "dark"
                elif n < 0.24 or (n < 0.31 and g > 0.5) or g < 0.02:
                    role = "light"
                else:
                    role = "base"
            px[x, y] = pal[role]

    # Details only where the whole neighbourhood is deep inside the road.
    for (x, y), role in details.items():
        if all(e_at(x + ox, y + oy) > 10.0 for ox in (-2, 0, 2) for oy in (-2, 0, 2)):
            px[x, y] = pal[role]
    return img


# ---------------------------------------------------------------- checks ---
def check_sheet(sheet, depths):
    data = sheet.get_flattened_data()
    colors = {c for c in data if c[3] != 0}
    assert not [c for c in data if 0 < c[3] < 255], "semi-transparent pixels found"
    assert len(colors) <= 24, f"too many colours: {len(colors)}"

    # Seams: the road outline a tile predicts just past its own border must
    # match what the neighbouring tile actually draws there.
    worst = 0
    span = range(MARGIN, MARGIN + TILE)
    for a in MASKS:
        for b in MASKS:
            da, db = depths[a], depths[b]
            if a & E and b & W and compatible_east(a, b):
                diff = sum(1 for i in span
                           if (da[i][MARGIN + TILE] < 0) != (db[i][MARGIN] < 0))
                worst = max(worst, diff)
            if a & S and b & N and compatible_south(a, b):
                diff = sum(1 for i in span
                           if (da[MARGIN + TILE][i] < 0) != (db[MARGIN][i] < 0))
                worst = max(worst, diff)
    assert worst <= 1, f"seam mismatch of {worst} px"
    return len(colors), worst


def check_brick_seams(depths, thresholds):
    """Bricks crossing a vertical tile border must be kept or dropped by both tiles."""
    bad = 0
    for a in MASKS:
        for b in MASKS:
            if a & E and b & W and compatible_east(a, b):
                for top in range(BRICK_H, TILE, 2 * BRICK_H):          # odd rows straddle
                    if (brick_kept(depths[a], TILE - BRICK_W // 2, top, thresholds) !=
                            brick_kept(depths[b], -BRICK_W // 2, top, thresholds)):
                        bad += 1
    assert bad == 0, f"{bad} bricks disagree across tile borders"


def compatible_east(a, b):
    """b is the east neighbour of a: shared cells must agree."""
    if bool(a & N) and bool(a & NE) != bool(b & N):
        return False
    if not a & N and b & N and b & NW:
        return False
    if bool(a & S) and bool(a & SE) != bool(b & S):
        return False
    if not a & S and b & S and b & SW:
        return False
    if bool(b & N) and bool(b & NW) != bool(a & N):
        return False
    if bool(b & S) and bool(b & SW) != bool(a & S):
        return False
    return True


def compatible_south(a, b):
    """b is the south neighbour of a."""
    if bool(a & E) and bool(a & SE) != bool(b & E):
        return False
    if not a & E and b & E and b & NE:
        return False
    if bool(a & W) and bool(a & SW) != bool(b & W):
        return False
    if not a & W and b & W and b & NW:
        return False
    if bool(b & E) and bool(b & NE) != bool(a & E):
        return False
    if bool(b & W) and bool(b & NW) != bool(a & W):
        return False
    return True


# --------------------------------------------------------------- preview ---
LAYOUT = [
    "..............",
    ".#####....###.",
    ".#...#....###.",
    ".#...######...",
    ".#...#....#...",
    ".#####..#.#...",
    "...#......##..",
    "...#..####.#..",
    "..###.####.#..",
    "...#..####....",
    "..............",
]


BRICK_LAYOUT = [
    "..............",
    ".###..........",
    ".#...#........",
    ".#...###......",
    ".#...#........",
    ".###..........",
    "..............",
    "..............",
    "......###.....",
    "......###.....",
    "..............",
]


def write_preview(directory, prefix, tiles, centers, under=None):
    """`under`: (tiles, centers) of a dirt road drawn below an overlay sheet."""
    os.makedirs(directory, exist_ok=True)
    rng = random.Random(7)
    h, w = len(LAYOUT), len(LAYOUT[0])

    def road(x, y):
        return 0 <= y < h and 0 <= x < w and LAYOUT[y][x] == "#"

    def paved(x, y):
        return 0 <= y < h and 0 <= x < w and BRICK_LAYOUT[y][x] == "#"

    def stamp(canvas, x, y, inside, set_tiles, set_centers):
        mask = 0
        for bit, dx, dy in CELLS:
            if inside(x + dx, y + dy):
                mask |= bit
        mask = canonical(mask)
        tile = set_tiles[mask]
        if mask == 255:
            tile = rng.choice([tile] + set_centers)
        canvas.alpha_composite(tile, (x * TILE, y * TILE))

    if under is None:
        layers = [(road, tiles, centers)]
    else:
        layers = [(road, under[0], under[1]), (paved, tiles, centers)]

    for name in ("Tilemap_color2.png", "Tilemap_color5.png", "Tilemap_color1.png"):
        path = os.path.join(GRASS_DIR, name)
        if not os.path.exists(path):
            continue
        grass = Image.open(path).convert("RGBA").crop((64, 64, 128, 128))
        canvas = Image.new("RGBA", (w * TILE, h * TILE))
        for y in range(h):
            for x in range(w):
                canvas.paste(grass, (x * TILE, y * TILE))
        for inside, set_tiles, set_centers in layers:
            for y in range(h):
                for x in range(w):
                    if inside(x, y):
                        stamp(canvas, x, y, inside, set_tiles, set_centers)
        canvas.save(os.path.join(directory, f"preview_{prefix}_{name}"))


def build_context():
    """All random inputs of the sheets. Shared with generate_round_pieces.py so
    round pieces use exactly the same noise as the brush tiles."""
    rng = random.Random(SEED)
    ctx = {}
    ctx["cell_noise"] = build_cell_noise(build_features(rng))
    ctx["patch_noise"] = build_value_noise(rng, 10)
    ctx["detail_sets"] = [build_details(rng) for _ in range(EXTRA_CENTERS + 1)]
    ctx["center_noise"] = [blend_inside(ctx["patch_noise"], build_value_noise(rng, 10))
                           for _ in range(EXTRA_CENTERS)]
    # Separate generator so new styles never shift the dirt sheets.
    brick_rng = random.Random(SEED + 1)
    ctx["brick_tones"] = build_brick_tones(brick_rng)
    ctx["brick_center_tones"] = [vary_inner_bricks(brick_rng, ctx["brick_tones"])
                                 for _ in range(EXTRA_CENTERS)]
    ctx["brick_thresholds"] = build_brick_thresholds(brick_rng)
    fx_rng = random.Random(SEED + 2)
    ctx["fx"] = {"grain": [[fx_rng.random() for _ in range(TILE)] for _ in range(TILE)],
                 "tuft": build_value_noise(fx_rng, 8)}
    return ctx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", help="directory for preview composites")
    args = parser.parse_args()

    ctx = build_context()
    cell_noise = ctx["cell_noise"]
    patch_noise = ctx["patch_noise"]
    detail_sets = ctx["detail_sets"]
    center_noise = ctx["center_noise"]
    brick_tones = ctx["brick_tones"]
    brick_center_tones = ctx["brick_center_tones"]
    brick_thresholds = ctx["brick_thresholds"]
    fx = ctx["fx"]

    depth_cache = {}
    rendered = {}
    for name, palette in PALETTES.items():
        style = palette.get("style", "dirt")
        wobble = STYLE_WOBBLE[style]
        if wobble not in depth_cache:
            depth_cache[wobble] = {m: depth_field(m, cell_noise, wobble) for m in MASKS}
        depths = depth_cache[wobble]

        if style == "brick":
            tiles = {m: render_brick_tile(depths[m], brick_tones, brick_thresholds, palette, fx)
                     for m in MASKS}
            centers = [render_brick_tile(depths[255], brick_center_tones[i], brick_thresholds, palette, fx)
                       for i in range(EXTRA_CENTERS)]
        else:
            tiles = {m: render_tile(depths[m], patch_noise, detail_sets[0], palette, fx) for m in MASKS}
            centers = [render_tile(depths[255], center_noise[i], detail_sets[i + 1], palette, fx)
                       for i in range(EXTRA_CENTERS)]

        sheet = Image.new("RGBA", (COLS * TILE, ROWS * TILE), CLEAR)
        for i, tile in enumerate([tiles[m] for m in MASKS] + centers):
            sheet.paste(tile, ((i % COLS) * TILE, (i // COLS) * TILE))

        colors, seam = check_sheet(sheet, depths)
        if style == "brick":
            check_brick_seams(depths, brick_thresholds)
        out = os.path.join(OUT_DIR, name + ".png")
        os.makedirs(OUT_DIR, exist_ok=True)
        sheet.save(out)
        print(f"wrote {out}: {len(MASKS)} blob tiles + {EXTRA_CENTERS} centre variants, "
              f"{colors} colours, worst seam mismatch {seam} px")

        rendered[name] = (tiles, centers)
        if args.preview:
            under = None
            if style == "brick":
                under = rendered["Road_dirt"]
                write_preview(args.preview, name + "_on_light", tiles, centers,
                              rendered["Road_dirt_light"])
            write_preview(args.preview, name, tiles, centers, under)
            sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(
                os.path.join(args.preview, f"sheet_{name}_x2.png"))

    if args.preview:
        for file in os.listdir(args.preview):
            if file.startswith("preview_"):
                img = Image.open(os.path.join(args.preview, file)).crop((40, 40, 424, 296))
                img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(
                    os.path.join(args.preview, "zoom_" + file[8:]))
        print(f"previews in {args.preview}")

if __name__ == "__main__":
    main()
