"""Generates the dirt road tile sheet (47-tile blob set + centre variants).

Usage:  python Tools/RoadTiles/generate_road_tiles.py [--preview DIR]

Output: Assets/Sources/My/Terrain/Road/Road_dirt.png  (8 x 7 cells of 64 px)

Tile order (the Road_dirt RuleTile relies on it): canonical 8-neighbour masks sorted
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
OUT = os.path.join(ROOT, "Assets", "Sources", "My", "Terrain", "Road", "Road_dirt.png")
GRASS_DIR = os.path.join(ROOT, "Assets", "Sources", "Tiny Swords (Free Pack)",
                         "Tiny Swords (Free Pack)", "Terrain", "Tileset")


def rgb(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), 255)


CLEAR = (0, 0, 0, 0)
OUTLINE = rgb("#161c2e")
EDGE = rgb("#4a3028")
SHADOW = rgb("#7a4b3b")
RIM = rgb("#cb8d5c")
BASE = rgb("#a46e40")
PATCH = rgb("#8e5c3a")
LIGHT = rgb("#d4954a")
PEBBLE = rgb("#b8b0a0")
PEBBLE_DARK = rgb("#6d6a66")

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
    """Light streaks and pebbles for one tile; kept off the tile border so any
    variant can sit next to any other tile."""
    pixels = {}
    for _ in range(9):
        length = rng.randint(3, 7)
        x = rng.randint(3, TILE - 4 - length)
        y = rng.randint(3, TILE - 5)
        for i in range(length):
            pixels[(x + i, y)] = LIGHT
        if length > 4 and rng.random() < 0.6:
            for i in range(1, length - 2):
                pixels[(x + i + 1, y + 1)] = LIGHT
    for _ in range(4):
        x = rng.randint(4, TILE - 7)
        y = rng.randint(4, TILE - 7)
        wide = rng.random() < 0.5
        w = 3 if wide else 2
        for i in range(w):
            pixels[(x + i, y)] = PEBBLE
            pixels[(x + i, y + 1)] = PEBBLE_DARK
    return pixels


# ---------------------------------------------------------------- tiles ----
MARGIN = 6          # depth is sampled a few pixels outside the tile
INSET = 3.0
WOBBLE = 0.5
CORNER = 12.0


def depth_field(mask, cell_noise):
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
            field[iy][ix] = dist - INSET - WOBBLE * noise
    return field


def render_tile(depth, patch_noise, details):
    img = Image.new("RGBA", (TILE, TILE), CLEAR)
    px = img.load()

    def e_at(x, y):
        return depth[y + MARGIN][x + MARGIN]

    for y in range(TILE):
        for x in range(TILE):
            e = e_at(x, y)
            if e < 0:
                continue
            if e < 1.4:
                color = OUTLINE
            elif e < 3.2:
                color = EDGE
            else:
                below = e_at(x, y + 5)
                above = e_at(x, y - 5)
                if e < 9.0 and below < e - 3.0:
                    color = SHADOW
                elif e < 6.0 and above < e - 3.0:
                    color = RIM
                elif patch_noise[y][x] > 0.66:
                    color = PATCH
                else:
                    color = BASE
            px[x, y] = color

    # Details only where the whole neighbourhood is deep inside the road.
    for (x, y), color in details.items():
        if all(e_at(x + ox, y + oy) > 10.0 for ox in (-2, 0, 2) for oy in (-2, 0, 2)):
            px[x, y] = color
    return img


# ---------------------------------------------------------------- checks ---
def check_sheet(sheet, depths):
    data = sheet.get_flattened_data()
    colors = {c for c in data if c[3] != 0}
    assert not [c for c in data if 0 < c[3] < 255], "semi-transparent pixels found"
    assert len(colors) <= 10, f"too many colours: {len(colors)}"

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


def write_preview(directory, tiles, centers):
    os.makedirs(directory, exist_ok=True)
    rng = random.Random(7)
    h, w = len(LAYOUT), len(LAYOUT[0])

    def road(x, y):
        return 0 <= y < h and 0 <= x < w and LAYOUT[y][x] == "#"

    for name in ("Tilemap_color2.png", "Tilemap_color5.png", "Tilemap_color1.png"):
        path = os.path.join(GRASS_DIR, name)
        if not os.path.exists(path):
            continue
        grass = Image.open(path).convert("RGBA").crop((64, 64, 128, 128))
        canvas = Image.new("RGBA", (w * TILE, h * TILE))
        for y in range(h):
            for x in range(w):
                canvas.paste(grass, (x * TILE, y * TILE))
                if not road(x, y):
                    continue
                mask = 0
                for bit, dx, dy in CELLS:
                    if road(x + dx, y + dy):
                        mask |= bit
                mask = canonical(mask)
                tile = tiles[mask]
                if mask == 255:
                    tile = rng.choice([tile] + centers)
                canvas.alpha_composite(tile, (x * TILE, y * TILE))
        canvas.save(os.path.join(directory, "preview_" + name))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", help="directory for preview composites")
    args = parser.parse_args()

    rng = random.Random(SEED)
    cell_noise = build_cell_noise(build_features(rng))
    patch_noise = build_value_noise(rng, 10)
    detail_sets = [build_details(rng) for _ in range(EXTRA_CENTERS + 1)]

    depths = {m: depth_field(m, cell_noise) for m in MASKS}
    tiles = {m: render_tile(depths[m], patch_noise, detail_sets[0]) for m in MASKS}
    centers = [render_tile(depths[255], blend_inside(patch_noise, build_value_noise(rng, 10)),
                           detail_sets[i + 1])
               for i in range(EXTRA_CENTERS)]

    sheet = Image.new("RGBA", (COLS * TILE, ROWS * TILE), CLEAR)
    for i, tile in enumerate([tiles[m] for m in MASKS] + centers):
        sheet.paste(tile, ((i % COLS) * TILE, (i // COLS) * TILE))

    colors, seam = check_sheet(sheet, depths)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print(f"wrote {OUT}: {len(MASKS)} blob tiles + {EXTRA_CENTERS} centre variants, "
          f"{colors} colours, worst seam mismatch {seam} px")

    if args.preview:
        write_preview(args.preview, tiles, centers)
        sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(
            os.path.join(args.preview, "sheet_x2.png"))
        for name in os.listdir(args.preview):
            if name.startswith("preview_"):
                img = Image.open(os.path.join(args.preview, name)).crop((40, 40, 424, 296))
                img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(
                    os.path.join(args.preview, "zoom_" + name[8:]))
        print(f"previews in {args.preview}")


if __name__ == "__main__":
    main()
