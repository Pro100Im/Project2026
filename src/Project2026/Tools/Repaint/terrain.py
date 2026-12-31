"""Repaints the ground: grass tiles with cliffs, water and foam.

The painter gets whole islands put together from the pack's tiles (pages) and big pieces of plain grass and water
(fields). The tiles are then cut out of the finished pages: border and cliff keep the shape of the pack, the lawn
inside comes from one seamless field of 4 x 4 tiles, so neighbours always continue each other.

    python Tools/Repaint/terrain.py paint --what pages,fields --seeds 1,2      queue pictures (paint.py must run)
    python Tools/Repaint/terrain.py install --what 2,5,water,foam              write the sheets and the tile assets
"""
import argparse
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drawn as D                                                                       # noqa: E402
import paint as P                                                                       # noqa: E402
import palette as C                                                                     # noqa: E402
import sheets as S                                                                      # noqa: E402
import unity_meta as U                                                                  # noqa: E402
from compose import SS, blur, compose, grow                                             # noqa: E402
from repaint import HAND, RAW, ROOT, original, style                                    # noqa: E402
from shapes import FlatShape                                                            # noqa: E402

TILE = 64
TILE_DIR = os.path.join(HERE, "..", "RoadTiles", "source")                              # untouched pack sheets
RAW_DIR = os.path.join(RAW, "terrain")
K = 3                                                                                   # painter's scale
STRENGTH = 0.9                                                                          # lower leaves the rock flat

# Sprite numbers of the pack's sheets, as they lie there.
SHEET = [[0, 1, 2, 3, None, 4, 5, 6, 7],
         [8, 9, 10, 11, None, 12, 13, 14, 15],
         [16, 17, 18, 19, None, 20, 21, 22, 23],
         [24, 25, 26, 27, None, 28, 29, 30, 31],
         [32, None, None, 33, None, 34, 35, 36, 37],
         [38, None, None, 39, None, 40, 41, 42, 43]]
CELL = {n: (x, y) for y, row in enumerate(SHEET) for x, n in enumerate(row) if n is not None}

# Islands for the painter: middle tiles repeat, so there are three paintings of each to choose from.
PAGES = {
    "flat": [[0, 1, 1, 1, 2], [8, 9, 9, 9, 10], [8, 9, 9, 9, 10], [8, 9, 9, 9, 10], [16, 17, 17, 17, 18]],
    "cliff": [[4, 5, 5, 5, 6], [12, 13, 13, 13, 14], [12, 13, 13, 13, 14], [20, 21, 21, 21, 22], [40, 41, 41, 41, 42]],
    "strips": [[7, None, 28, 29, 30], [15, None, 34, 35, 36], [15, None, None, None, 32],
               [23, None, 31, None, 38], [37, None, 43, None, None]],
    "flat_strips": [[3, None, 24, 25, 26], [11, None, None, None, None], [11, None, 27, None, 33],
                    [11, None, None, None, 39], [19, None, None, None, None]],
}
# Plain ground. The painter gets a calm map that already repeats and has the exact colours: wide soft patches (part of
# the field, how much wider than high) and short strokes. It adds the brushwork.
FIELDS = {
    "grass": {"look": [["lawn", 4]], "size": 0.055, "stretch": 1.6,
              "base": "#8fb230", "light": "#a5c23a", "dark": "#7aa22d",
              "strokes": [("#9fbd38", 110, 30, 6), ("#83a82e", 110, 30, 6)],
              "prompt": "a flat green lawn seen straight from above. Short fresh green grass painted with many small soft "
                        "horizontal brush strokes, calm and even, a few small tufts of grass blades, very few tiny white "
                        "and yellow flowers. No stones, no bushes, no bare earth."},
    "water": {"look": [["water", 4]], "size": 0.07, "stretch": 5.0,
              "base": "#4f86ad", "light": "#5b93b9", "dark": "#477ca4",
              "strokes": [("#639cc0", 45, 100, 6), ("#487da6", 18, 120, 7), ("#a5d0e6", 12, 70, 4)],
              "prompt": "calm blue river water seen straight from above. Smooth blended horizontal brush strokes in close "
                        "shades of blue, a few thin light blue ripple lines. No shore, no foam, no rocks, no plants."},
    "dirt": {"look": [["road", 3]], "size": 0.06, "stretch": 2.4,
             "base": "#c98a4b", "light": "#d59758", "dark": "#bb7c43",
             "strokes": [("#dfa668", 80, 40, 7), ("#ad6e3a", 70, 34, 6)],
             "prompt": "a trodden dirt road surface seen straight from above. Warm orange-brown earth painted with small "
                       "soft horizontal brush strokes, calm and even, few tiny pebbles. No grass, no plants."},
}
# Every sheet: the field inside and the sheet whose border colours it has. ("dirt", 2) makes a road like in the menu.
GROUND = {1: ("grass", 1), 2: ("grass", 2), 5: ("dirt", 2)}
CHOSEN = {"flat": 5, "cliff": 5, "strips": 5, "flat_strips": 5, "grass": 10, "water": 10, "dirt": 10}        # best seeds
FIELD_PIXELS, OVERLAP = 1024, 192                                                       # the field repeats every 832


def pack_sheet(number):
    return S.load(os.path.join(TILE_DIR, f"Tilemap_color{number}.png"))


def page_picture(sheet, name):
    """The pack's pixels of a page."""
    rows = PAGES[name]
    out = np.zeros((len(rows) * TILE, len(rows[0]) * TILE, 4), np.uint8)
    for y, row in enumerate(rows):
        for x, n in enumerate(row):
            if n is not None:
                cx, cy = CELL[n]
                out[y * TILE:(y + 1) * TILE, x * TILE:(x + 1) * TILE] = \
                    sheet[cy * TILE:(cy + 1) * TILE, cx * TILE:(cx + 1) * TILE]
    out[(out[..., :3] == C.rgb("#c6f0db")).all(-1)] = 0                                  # foam halo: Water Foam draws it
    return out


def page_shape(number, name):
    return FlatShape(page_picture(pack_sheet(number), name), C.ground(number))


def paint(seeds, what):
    os.makedirs(RAW_DIR, exist_ok=True)
    water = C.rgb(C.WATER)
    for name in PAGES if "pages" in what else ():
        shape = page_shape(2, name)
        box = (0, 0, *shape.size)
        source = os.path.join(RAW_DIR, f"{name}_in.png")
        S.on_background(shape.picture(box, K), water).save(source)
        prompt = ("Redraw image 1 in the art style of image 2: hand-painted 2D fantasy game terrain, crisp dark outlines, "
                  "soft painterly shading with subtle brush texture. Grassy islands seen from above: plain fresh green lawn "
                  "with a scalloped border of darker green leafy grass" +
                  (", grey rock cliff below with vertical cracks, painted stone texture, lit upper edges and shaded sides"
                   if name in ("cliff", "strips") else "") +
                  ". Keep exactly the same shapes, layout, position, size and colors as image 1, add nothing new. "
                  "Even daylight, no light rays, no glow. Plain flat blue background.")
        for s in seeds:
            P.submit({"image": source, "refs": [style("lip", 4)], "prompt": prompt, "seed": s, "strength": STRENGTH,
                      "out": os.path.join(RAW_DIR, f"{name}_{s}.png")}, f"terrain_{name}_{s}")
    for name, f in FIELDS.items() if "fields" in what else ():
        source = os.path.join(RAW_DIR, f"field_{name}_in.png")
        patches(f).save(source)
        prompt = ("Redraw image 1 in the art style of image 2: hand-painted 2D fantasy game ground texture of " + f["prompt"] +
                  " Keep the same patches and the same colors as image 1. Evenly lit, fills the whole picture, no horizon.")
        for s in seeds:
            P.submit({"image": source, "refs": [style(n, k) for n, k in f["look"]], "prompt": prompt, "seed": s,
                      "strength": 0.92, "out": os.path.join(RAW_DIR, f"field_{name}_{s}.png")}, f"terrain_field_{name}_{s}")


# ------------------------------------------------------------------ fields ---
def patches(f, times=1):
    """Map of soft patches and strokes in exact colours that repeats every (FIELD_PIXELS - OVERLAP) * times."""
    n = (FIELD_PIXELS - OVERLAP) * times
    rng = np.random.default_rng(7)
    fy, fx = np.fft.fftfreq(n)[:, None] * n, np.fft.rfftfreq(n)[None] * n
    wide, high = (f["size"] / times * f["stretch"] ** p for p in (0.5, -0.5))
    v = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((n, n))) *
                      np.exp(-2 * np.pi ** 2 * ((fx * wide) ** 2 + (fy * high) ** 2)), s=(n, n))
    v = (v / v.std())[..., None]
    base, light, dark = (np.array(C.rgb(f[k]), np.float32) for k in ("base", "light", "dark"))
    ramp = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))                  # noqa: E731
    out = base + (light - base) * ramp((v - 0.2) / 1.1) + (dark - base) * ramp((-v - 0.2) / 1.1)
    im = Image.fromarray(out.round().astype(np.uint8))
    draw = ImageDraw.Draw(im)
    for color, count, length, thick in f["strokes"]:
        for _ in range(count * times * times):
            x, y = rng.integers(0, n, 2)
            for _ in range(rng.integers(1, 4)):                                          # strokes come in small stacks
                half = length * rng.uniform(0.35, 1.0) / 2
                bend = rng.uniform(-0.12, 0.12) * half
                for ox in (-n, 0, n):
                    for oy in (-n, 0, n):
                        draw.line([(x + ox - half, y + oy + bend), (x + ox, y + oy), (x + ox + half, y + oy + bend)],
                                  fill=C.rgb(color), width=thick, joint="curve")
                x, y = x + rng.integers(-length // 2, length // 2 + 1), y + int(thick * rng.uniform(1.4, 2.6))
    out = wrap_blur(np.asarray(im).astype(np.float32), 1.2)
    return Image.fromarray(np.pad(out, ((0, OVERLAP), (0, OVERLAP), (0, 0)), mode="wrap").round().astype(np.uint8))


def cut(a, b):
    """Joins two overlapping strips (height x overlap x 3) along the path where they differ least: weight of b."""
    cost = blur(((a - b) ** 2).sum(-1), 1.0)
    h, w = cost.shape
    total = cost.copy()
    for y in range(1, h):
        up = np.pad(total[y - 1], 1, constant_values=np.inf)
        total[y] += np.minimum(np.minimum(up[:-2], up[1:-1]), up[2:])
    path = np.zeros(h, int)
    path[-1] = w // 4 + total[-1, w // 4:-(w // 4)].argmin()
    for y in range(h - 2, -1, -1):
        x0 = max(path[y + 1] - 1, 0)
        path[y] = x0 + total[y, x0:path[y + 1] + 2].argmin()
    weight = (np.arange(w)[None] > path[:, None]).astype(np.float32)
    return blur(weight, 2.0)[..., None]


def seamless(picture, overlap):
    """Picture that continues itself on all sides; `overlap` smaller than the input."""
    for _ in range(2):                                                                   # columns, then rows
        w = picture.shape[1] - overlap
        head, tail = picture[:, :overlap], picture[:, w:]
        weight = cut(tail, head)
        out = picture[:, :w].copy()
        out[:, :overlap] = tail * (1 - weight) + head * weight
        picture = out.transpose(1, 0, 2)
    return picture


def wrap_blur(a, radius):
    n = int(radius * 3) + 1
    return blur(np.pad(a, ((n, n), (n, n), (0, 0)), mode="wrap"), radius)[n:-n, n:-n]


def field(name, size, color, wide_patches=0.8, detail=1.0):
    """Seamless ground of size x size final pixels. The mean colour is exact, wide light and dark patches are softened
    (wide_patches: 0 none, 1 as painted), so that the repeat of the field does not catch the eye."""
    a = np.asarray(Image.open(os.path.join(RAW_DIR, f"field_{name}_{CHOSEN[name]}.png")).convert("RGB")).astype(np.float32) / 255
    a = seamless(a, OVERLAP)
    a = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).resize((size, size), Image.LANCZOS))
    a = a.astype(np.float32) / 255
    wide = wrap_blur(a, size / 14)
    mean = a.mean((0, 1))
    target = np.array(C.rgb(color), np.float32) / 255
    return np.clip(target * (wide / mean) ** wide_patches * (1 + (a / wide - 1) * detail), 0, 1)


def drawn_field(name, size, color, level):
    """field() in flat tones with the short strokes of the interface. The water is drawn without the painter: its field
    is twice as wide, so that nobody sees it repeat."""
    s = D.settings(level, **HAND_FIELD[name])
    if name == "water":
        a = np.asarray(patches(FIELDS[name], 2)).astype(np.float32)[:-OVERLAP, :-OVERLAP] / 255
        a = np.asarray(Image.fromarray((a * 255 + 0.5).astype(np.uint8)).resize((size, size), Image.LANCZOS)) / np.float32(255)
        a = np.clip(a * np.array(C.rgb(color), np.float32) / 255 / a.mean((0, 1)), 0, 1)
    else:
        a = field(name, size, color, 1.15)
    n, rng = 32, np.random.default_rng(11)
    if s["tones"]:
        a = np.pad(a, ((n, n), (n, n), (0, 0)), mode="wrap")
        a = D.flatten(a, D.tones_of(a, np.ones(a.shape[:2], bool), s["tones"]), s["smooth"])[n:-n, n:-n]
        a = wrap_blur(a, 0.5)                                                            # no stairs between the tones
    marks = D.stroke_map(size, size, SCALE, s, rng, wrap=True)[..., None]
    return np.clip(np.where(marks > 0, a + (1 - a) * marks * s["power"], a * (1 + marks * s["power"])), 0, 1)


def ground_field(name, size, color):
    return drawn_field(name, size, color, HAND) if HAND else field(name, size, color)


# Fields drawn by hand: number of flat tones, size of the details that disappear (final pixels), strokes as in drawn.py.
HAND_FIELD = {"grass": {"tones": 9, "smooth": 3, "strokes": 4, "length": 9, "width": 1.5, "power": 0.10},
              "dirt": {"tones": 7, "smooth": 3, "strokes": 4, "length": 10, "width": 1.5, "power": 0.12},
              "water": {"tones": 6, "smooth": 3, "strokes": 1.5, "length": 13, "width": 1.6, "power": 0.10}}
# Borders and cliffs: no ink outside the tile, nothing that would break at a joint.
HAND_PAGE = {"out": 0.2, "cracks": 0}


# ------------------------------------------------------------------- tiles ---
SCALE = 2
T = TILE * SCALE                                                                         # side of a finished tile
GUTTER = 2                                                                               # repeated pixels around it
SEAM = 6                                                                                 # width of the joint at a seam
FIELD = 4                                                                                # the lawn repeats every 4 tiles
WATER_FIELD = 16                                                                         # the water every 16

# Which place of which page a tile is cut from. A list of columns or rows: any of them will do, neighbours take turns.
# "x", "y": the column / row line of the page whose joint all tiles of the block share, so that any of them fit together.
# "under": rows from here on stand under the row above (rock under a lawn): that joint is taken as it was painted.
BLOCKS = [
    {"page": "flat", "tiles": [[0, 1, 2], [8, 9, 10], [16, 17, 18]], "cols": [0, [1, 2, 3], 4], "rows": [0, [1, 2, 3], 4],
     "x": 2, "y": 2},
    {"page": "cliff", "tiles": [[4, 5, 6], [12, 13, 14], [20, 21, 22], [40, 41, 42]], "cols": [0, [1, 2, 3], 4],
     "rows": [0, [1, 2], 3, 4], "x": 2, "y": 2, "under": 3},
    {"page": "strips", "tiles": [[7], [15], [23], [37]], "cols": [0], "rows": [0, [1, 2], 3, 4], "y": 2, "under": 3},
    {"page": "strips", "tiles": [[28, 29, 30], [34, 35, 36]], "cols": [2, 3, 4], "rows": [0, 1], "x": 3, "under": 1},
    {"page": "strips", "tiles": [[31], [43]], "cols": [2], "rows": [3, 4], "under": 1},
    {"page": "strips", "tiles": [[32], [38]], "cols": [4], "rows": [2, 3], "under": 1},
    {"page": "flat_strips", "tiles": [[3], [11], [19]], "cols": [0], "rows": [0, [1, 2, 3], 4], "y": 2},
    {"page": "flat_strips", "tiles": [[24, 25, 26]], "cols": [2, 3, 4], "rows": [0], "x": 3},
    {"page": "flat_strips", "tiles": [[27]], "cols": [2], "rows": [2]},
    {"page": "flat_strips", "tiles": [[33], [39]], "cols": [4], "rows": [2, 3], "under": 1},
]
# A strip follows the lawn only along its own line. These strips also end in a wide lawn on the maps: they get a picture
# for every place of the field. Twelve more pictures a tile; the sheets have just that many places left.
IN_LAWN = {24}


def lawn_mask(shape, number):
    """1 deep inside the lawn, 0 at its bushy border and beside it, at the final scale."""
    lawn = {C.rgb(C.GRASS_ROLES[number][r]) for r in ("hi", "light", "mid")}
    is_lawn = np.array([tuple(int(v) for v in c[:3]) in lawn for c in shape.colors])
    off = np.repeat(np.repeat(~is_lawn[shape.index], SCALE, 0), SCALE, 1)
    t = np.clip(1 - 2 * blur(grow(off, 3).astype(np.float32), 4.5), 0, 1)
    return t * t * (3 - 2 * t)


def finished_page(number, name, seed, level=HAND):
    """Painted page in the colours of a sheet: premultiplied RGBA and the lawn mask, H x W x 5."""
    shape = page_shape(number, name)
    painted = np.asarray(Image.open(os.path.join(RAW_DIR, f"{name}_{seed}.png")).convert("RGB"))
    if number != 2:                                                                      # painted in the colours of sheet 2
        swap = {C.GRASS[2][role]: C.GRASS[number][role] for role in C.GRASS[2]}
        painted = C.recolor_soft(painted.astype(np.float32), swap, 26.0).astype(np.uint8)
    layers, hand = shape.layers((0, 0, *shape.size), SS), None
    if level:
        s = D.settings(level, **HAND_PAGE)
        hand = {"s": s, "maps": D.make_maps(*layers["solid"].shape, SS, s, pinned=TILE)}
    rgba, shift = compose(layers, painted, C.rgb(C.WATER), SCALE, lock=0.8, ink=0.6, hand=hand)
    if max(map(abs, shift)) > 1:
        print(f"{name}: the painting is moved by {shift}")
    return np.concatenate([S.premultiply(rgba), lawn_mask(shape, number)[..., None]], -1)


def join(tile, side, strip):
    """Cross-fades the edge of a tile into the shared joint. strip: the same edge of the joint, SEAM pixels wide."""
    w = 1 - (np.arange(SEAM, dtype=np.float32) + 0.5) / SEAM
    w = w * w * (3 - 2 * w)                                                              # 1 at the seam
    if side in ("left", "right"):
        at = np.s_[:, :SEAM] if side == "left" else np.s_[:, -SEAM:]
        w = (w if side == "left" else w[::-1])[None, :, None]
    else:
        at = np.s_[:SEAM] if side == "top" else np.s_[-SEAM:]
        w = (w if side == "top" else w[::-1])[:, None, None]
    tile[at] = tile[at] * (1 - w) + strip * w


def tiles_of(pages, lawn):
    """All tiles with their variants: {(tile, column of the field, row of the field): RGBA}. lawn: seamless RGB field."""
    out = {}
    for b in BLOCKS:
        page, under = pages[b["page"]], b.get("under", 99)
        last_x, last_y = len(b["cols"]) - 1, len(b["rows"]) - 1
        for v, line in enumerate(b["tiles"]):
            for u, n in enumerate(line):
                for i in range(FIELD if "x" in b else 1):
                    for j in range(FIELD if n in IN_LAWN or "y" in b and v < under else 1):
                        col, row = (c if isinstance(c, int) else c[k % len(c)]
                                    for c, k in ((b["cols"][u], i), (b["rows"][v], j)))
                        y, x = row * T, col * T
                        tile = page[y:y + T, x:x + T].copy()
                        if "x" in b:
                            line_x = b["x"] * T
                            if u > 0:
                                join(tile, "left", page[y:y + T, line_x:line_x + SEAM])
                            if u < last_x:
                                join(tile, "right", page[y:y + T, line_x - SEAM:line_x])
                        if "y" in b:
                            line_y = b["y"] * T
                            if 0 < v < under:
                                join(tile, "top", page[line_y:line_y + SEAM, x:x + T])
                            if v < min(last_y, under - 1):
                                join(tile, "bottom", page[line_y - SEAM:line_y, x:x + T])
                        mask = tile[..., 4:]
                        grass = lawn[j * T:(j + 1) * T, i * T:(i + 1) * T]
                        rgba = np.concatenate([tile[..., :3] * (1 - mask) + grass * mask,
                                               tile[..., 3:4] * (1 - mask) + mask], -1)
                        out[n, i, j] = S.unpremultiply(rgba)
    return out


def finished_sheet(number, ground=None):
    inside, border = ground or GROUND[number]
    with ProcessPoolExecutor(len(PAGES)) as pool:
        jobs = {name: pool.submit(finished_page, border, name, CHOSEN[name]) for name in PAGES}
        pages = {name: job.result() for name, job in jobs.items()}
    color = C.GRASS[number]["light"] if inside == "grass" else FIELDS[inside]["base"]
    return tiles_of(pages, ground_field(inside, FIELD * T, color))


def mock(tiles, water, rows):
    """A map drawn with the tiles, as the game would. rows: strings of tile numbers separated by spaces, . is water."""
    grid = [r.split() for r in rows]
    h, w = len(grid), len(grid[0])
    out = Image.new("RGBA", (w * T, h * T))
    count = {n: (max(i for m, i, _ in tiles if m == n) + 1, max(j for m, _, j in tiles if m == n) + 1)
             for n in {m for m, _, _ in tiles}}
    for y in range(h):
        for x in range(w):
            wx, wy = x % WATER_FIELD * T, y % WATER_FIELD * T
            out.paste(Image.fromarray((water[wy:wy + T, wx:wx + T] * 255 + 0.5).astype(np.uint8)), (x * T, y * T))
    for y, line in enumerate(grid):
        for x, n in enumerate(line):
            if n != ".":
                cols, lines = count[int(n)]
                out.alpha_composite(Image.fromarray(tiles[int(n), x % cols, y % lines]), (x * T, y * T))
    return out.convert("RGB")


# ----------------------------------------------------------------- install ---
TILESET = "Assets/Sources/NotMy/Tiny Swords (Free Pack)/Tiny Swords (Free Pack)/Terrain/Tileset"
PALETTE = "Assets/Prefabs/Level/TilePallete"                                             # tile assets
PATTERN_TILE = "Assets/Code/Game/Common/Render/PatternTile.cs"


def pack_atlas(pictures):
    """Tiles side by side, each with its edge pixels repeated around it. Returns the sheet and {key: (x, y)}, y down."""
    cell = T + 2 * GUTTER
    cols = int(np.ceil(np.sqrt(len(pictures))))
    rows = -(-len(pictures) // cols)
    sheet, at = np.zeros((rows * cell, cols * cell, 4), np.uint8), {}
    for i, (key, picture) in enumerate(pictures.items()):
        x, y = i % cols * cell, i // cols * cell
        sheet[y:y + cell, x:x + cell] = np.pad(picture, ((GUTTER, GUTTER), (GUTTER, GUTTER), (0, 0)), mode="edge")
        at[key] = x + GUTTER, y + GUTTER
    return sheet, at


def write_sheet(file, base_name, pictures):
    """Replaces a tile sheet. pictures: {(tile, column, row): RGBA}; piece (0, 0) keeps the sprite of the pack.
    Returns {tile: (columns, [sprite ids row by row])}."""
    path = f"{TILESET}/{file}"
    sheet, at = pack_atlas(pictures)
    height = sheet.shape[0]
    rect = {key: (x, height - y - T, T, T) for key, (x, y) in at.items()}
    name = lambda n: f"{base_name}_{n}"                                                  # noqa: E731
    meta = open(original(path) + ".meta.txt", encoding="utf-8").read()
    meta = U.scale_png_meta(meta, SCALE, (sheet.shape[1], height),
                            rects={name(n): r for (n, i, j), r in rect.items() if i == j == 0})
    meta = re.sub(r"^  spriteMeshType: 1$", "  spriteMeshType: 0", meta, flags=re.M)     # plain squares: no cracks
    pieces = [(f"{name(n)} {i}.{j}", rect[n, i, j], name(n)) for n, i, j in pictures if i or j]
    meta, ids = U.add_sprites(meta, pieces)
    ids.update(U.sprite_ids(meta))
    Image.fromarray(sheet).save(os.path.join(ROOT, path))
    with open(os.path.join(ROOT, path) + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(meta)
    out = {}
    for n, i, j in sorted(pictures, key=lambda k: (k[0], k[2], k[1])):
        out.setdefault(n, [0, []])
        out[n][0] = max(out[n][0], i + 1)
        out[n][1].append(ids[f"{name(n)} {i}.{j}" if i or j else name(n)])
    return re.search(r"^guid: (\w+)$", meta, re.M).group(1), out


def write_tile(asset, texture, columns, ids):
    """Turns a tile asset into a PatternTile. Its guid stays, so palettes and levels keep it."""
    path = os.path.join(ROOT, asset)
    script = re.search(r"^guid: (\w+)$", open(os.path.join(ROOT, PATTERN_TILE) + ".meta").read(), re.M).group(1)
    text = open(path, encoding="utf-8").read().split("  m_Pattern:")[0]
    text = re.sub(r"^  m_Script: .*$", f"  m_Script: {{fileID: 11500000, guid: {script}, type: 3}}", text, flags=re.M)
    text = re.sub(r"^  m_EditorClassIdentifier: .*$",
                  "  m_EditorClassIdentifier: Assembly-CSharp::Code.Game.Common.Render.PatternTile", text, flags=re.M)
    refs = "".join(f"  - {{fileID: {i}, guid: {texture}, type: 3}}\n" for i in ids)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"{text}  m_Pattern:\n{refs}  m_Columns: {columns}\n")


def install(number):
    texture, tiles = write_sheet(f"Tilemap_color{number}.png", f"Tilemap_color{number}",
                                 finished_sheet(number))
    done = 0
    for n, (columns, ids) in tiles.items():
        for folder in (PALETTE, TILESET):
            asset = f"{folder}/Tilemap_color{number}_{n}.asset"
            if len(ids) > 1 and os.path.exists(os.path.join(ROOT, asset)):
                write_tile(asset, texture, columns, ids)
                done += 1
    return f"sheet {number}: {len(tiles)} tiles, {sum(len(i) for _, i in tiles.values())} pictures, {done} tile assets"


def install_water():
    water = (ground_field("water", WATER_FIELD * T, C.WATER) * 255 + 0.5).astype(np.uint8)
    water = np.concatenate([water, np.full((*water.shape[:2], 1), 255, np.uint8)], -1)
    pictures = {(0, i, j): water[j * T:(j + 1) * T, i * T:(i + 1) * T] for j in range(WATER_FIELD) for i in range(WATER_FIELD)}
    texture, tiles = write_sheet("Water Background color.png", "Water Background color", pictures)
    write_tile(f"{PALETTE}/Water Background color_0.asset", texture, *tiles[0])
    return f"water: {len(pictures)} pictures"


def install_foam():
    """The animated foam under the shores is only enlarged, smoothed and recoloured."""
    path = f"{TILESET}/Water Foam.png"
    first = S.load(original(path))
    shape = FlatShape(first, C.FOAM, effect=first[..., 3] == 255)
    if shape.missing:
        print("foam: colours without a menu version:", shape.missing)
    frame, strips = first.shape[0], []
    for x in range(0, first.shape[1], frame):
        layer = shape.effect_layer((x, 0, x + frame, frame), SS, crisp=bool(HAND))
        strips.append(S.unpremultiply(S.box_down(layer, SS // SCALE)))
    foam = np.concatenate(strips, 1)
    Image.fromarray(foam).save(os.path.join(ROOT, path))
    meta = open(original(path) + ".meta.txt", encoding="utf-8").read()
    with open(os.path.join(ROOT, path) + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(U.scale_png_meta(meta, SCALE, (foam.shape[1], foam.shape[0])))
    return f"foam: {len(strips)} frames"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("paint", "install"))
    parser.add_argument("--seeds", default="1")
    parser.add_argument("--what", required=True, help="paint: pages,fields   install: 1,2,5,water,foam")
    args = parser.parse_args()
    if args.action == "paint":
        paint([int(s) for s in args.seeds.split(",")], args.what)
        print(f"queued {args.what} with seeds {args.seeds}")
        return
    for what in args.what.split(","):
        print({"water": install_water, "foam": install_foam}[what]() if not what.isdigit() else install(int(what)))


if __name__ == "__main__":
    main()
