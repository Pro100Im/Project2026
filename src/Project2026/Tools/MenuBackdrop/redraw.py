"""Redraws the background of the main menu by hand, in the look of the interface and of the repainted game.

    python Tools/MenuBackdrop/redraw.py draw    [--line 1.0] [--out picture.png] [--box x0,y0,x1,y1]
    python Tools/MenuBackdrop/redraw.py install [--out picture.png]       puts the drawn picture into the game

The old art (MenuBack.src.png with the chimney) is a soft picture with thin black lines that go in pixel stairs. Everything
stays in its place, only the drawing changes: lines are found, smoothed along their own way and drawn again with a wide
uneven navy ink, soft paint becomes flat patches with hard borders, short strokes lie on top. The brushes are those of the
sprites (Tools/Repaint/drawn.py).

All positions and lengths are pixels of the old art, 1376 x 768, origin top-left. The new picture is SCALE times larger.
"""
import argparse
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REPAINT = os.path.join(HERE, "..", "Repaint")
sys.path[:0] = [HERE, REPAINT]
import add_chimney                                                                      # noqa: E402
import compose as M                                                                     # noqa: E402
import flag as F                                                                        # noqa: E402
import drawn as D                                                                       # noqa: E402
import sheets as S                                                                      # noqa: E402
import unity_meta                                                                       # noqa: E402

WORK = os.path.join(os.environ.get("REPAINT_WORK", "E:/AI/repaint"), "back")
GAME = os.path.join(HERE, "..", "..", "Assets", "Sources", "My", "UI", "MenuBack.png")
SCALE = 2                                                                               # new picture against the old art
LOOK = 2                                                                                # lines and patches are searched at this scale
SS = 4                                                                                  # and drawn at this one, then averaged down
TILE, MARGIN = 172, 20                                                                  # parts that are drawn side by side
GREY = np.array([0.3, 0.59, 0.11], np.float32)
WEIGHT = np.array([0.9, 1.0, 0.9], np.float32)                                          # of r, g, b when colours are compared

# What lies how far away. ink: width of the outline, found: its width in the old art, hair: width of the lines inside,
# inner: how dark those are, haze: how much of the colour of the thing is in the ink, strokes: how strong, pale: outlines are
# not black there, the long fine lines are (1: only the longest), weak: how little is enough for a line in the mist, exact: how
# fine the brush is. Later planes lie over earlier ones, their borders are soft.
NEAR = {"ink": 2.5, "found": 1.5, "hair": 1.1, "inner": 1.0, "haze": 0.0, "strokes": 1.0, "pale": 0.0, "weak": 1.0, "exact": 0.0}
PLANES = [
    ("mountains", {"ink": 1.5, "found": 2.8, "hair": 0.8, "inner": 0.0, "haze": 0.5, "strokes": 0.8, "pale": 1.0},
     [[(-9, 60), (270, 40), (330, 75), (450, 165), (520, 130), (600, 190), (730, 175), (840, 140), (912, 205), (905, 262),
       (800, 300), (600, 310), (540, 300), (-9, 260)]]),
    ("hills", {"ink": 2.1, "hair": 0.9, "inner": 0.5, "haze": 0.2, "strokes": 0.9},
     [[(60, 232), (105, 170), (150, 130), (200, 130), (242, 170), (290, 245), (310, 200), (345, 182), (378, 205), (405, 245),
       (440, 195), (480, 183), (520, 205), (560, 295), (440, 305), (290, 262), (180, 275)]]),
    ("far valley", {"ink": 1.2, "found": 1.9, "hair": 0.8, "inner": 0.0, "haze": 0.5, "strokes": 0.5, "pale": 1.0, "exact": 0.8},
     [[(180, 268), (300, 238), (440, 285), (540, 275), (640, 265), (770, 250), (900, 285), (850, 330), (800, 352), (720, 356),
       (640, 372), (600, 380), (530, 362), (420, 358), (330, 300), (240, 270)]]),
    ("woods in the haze", {"ink": 1.5, "hair": 0.9, "inner": 0.6, "haze": 0.35, "strokes": 0.35, "pale": 0.6, "weak": 0.55, "exact": 0.0},
     [[(1090, 340), (1376, 300), (1376, 540), (1262, 470), (1140, 425), (1085, 440)]]),
    ("firs", {"ink": 1.7, "hair": 0.8, "inner": 0.8, "haze": 0.12, "strokes": 0.5},
     [[(-9, 178), (110, 195), (200, 225), (262, 255), (380, 318), (372, 372), (250, 362), (-9, 325)],
      [(958, 430), (1000, 368), (1130, 348), (1150, 420), (1085, 475), (960, 470)]]),
]
BLACK = 0.60, 0.73                                                                      # ink of the old art: 1 - its brightest channel: no, yes
FINE = 60, 420                                                                          # things of this many pixels between their outlines: fully, not at all
# The sky is what these points can reach inside of this area without crossing an outline. calm: what is left of its
# colourfulness. The clouds are everything violet and orange in their boxes, they get a line around them; the one in the sun
# stays without.
SKY = {"seeds": [(100, 20), (500, 120), (840, 110), (1015, 60), (1090, 90), (1180, 20), (1290, 20), (1180, 110), (700, 160)],
       "area": [(-1, -1), (1377, -1), (1377, 8), (1340, 26), (1307, 50), (1299, 103), (1272, 111), (1235, 127), (1221, 151), (1214, 172),
                (1000, 172), (908, 216), (880, 190), (840, 158), (760, 210), (725, 194), (680, 210), (640, 200), (604, 216),
                (575, 190), (520, 148), (450, 184), (410, 160), (380, 130), (352, 136), (330, 94), (310, 96), (270, 58),
                (180, 120), (118, 152), (60, 126), (-1, 92)],
       "solid": [[(1060, 71), (1080, 105), (1041, 105)],                                 # their outlines have gaps
                 [(914, 165), (932, 157), (973, 152), (1000, 160), (1022, 159), (1040, 151), (1046, 172), (1012, 216), (914, 216)],
                 [(836, 159), (870, 176), (893, 200), (904, 216), (750, 216), (800, 184)]],
       "calm": 0.64, "bands": 0.045, "clouds": [(285, 8, 515, 92), (708, 2, 1016, 97), (1085, 35, 1296, 104)],
       "ink": 1.4, "found": 1.6, "hair": 0.8, "inner": 0.0, "haze": 0.85, "strokes": 0.0, "pale": 1.0, "weak": 1.0, "exact": 0.0}


# ------------------------------------------------------------------ tools ---
def ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rank(a, n, high):
    """Largest (or smallest) value within n pixels, 0..1."""
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    for _ in range(n):
        im = im.filter(ImageFilter.MaxFilter(3) if high else ImageFilter.MinFilter(3))
    return np.asarray(im).astype(np.float32) / 255


def enlarge(a, k, how=Image.BICUBIC):
    if k == 1:
        return a.astype(np.float32)
    size = a.shape[1] * k, a.shape[0] * k
    planes = [a] if a.ndim == 2 else [a[..., i] for i in range(a.shape[2])]
    out = [np.asarray(Image.fromarray(p.astype(np.float32)).resize(size, how)) for p in planes]
    return out[0] if a.ndim == 2 else np.stack(out, -1)


def tangent(g, soft, wide):
    """Unit vectors along the edges and lines of g, and how clear the direction is, 0..1."""
    gy, gx = np.gradient(M.blur(g, soft))
    xx, yy, xy = (M.blur(v, wide) for v in (gx * gx, gy * gy, gx * gy))
    clear = np.sqrt((xx - yy) ** 2 + 4 * xy ** 2) / (xx + yy + 1e-7)
    a = 0.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2
    return np.sin(a), np.cos(a), np.where(xx + yy > 1e-7, clear, 0)


def along(a, ty, tx, reach, step):
    """a averaged along a field of directions: closes the gaps of lines and melts pixel stairs."""
    flat = a.ndim == 2
    a = a[..., None] if flat else a
    h, w = a.shape[:2]
    gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
    total, weight, n = a.copy(), 1.0, max(int(round(reach / step)), 1)
    for side in (-1, 1):
        y, x, py, px = gy, gx, side * ty, side * tx
        for i in range(1, n + 1):
            y, x = y + py * step, x + px * step
            k = np.exp(-0.5 * (i / (0.55 * n)) ** 2)
            total += D.warp(a, y - gy, x - gx) * k
            weight += k
            iy, ix = np.clip(y + 0.5, 0, h - 1).astype(int), np.clip(x + 0.5, 0, w - 1).astype(int)
            ny, nx = ty[iy, ix], tx[iy, ix]
            turn = np.where(ny * py + nx * px < 0, -1, 1)
            py, px = ny * turn, nx * turn
    total /= weight
    return total[..., 0] if flat else total


def patches(a, r):
    """Every pixel takes the paint of the calmest of four squares around it: soft passages become borders, small dots and
    dithering disappear, what is left looks laid on with a flat brush."""
    h, w = a.shape[:2]
    n = r + 1
    p = np.pad(a, ((r + 1, r), (r + 1, r), (0, 0)), mode="edge").astype(np.float64)
    g = p @ GREY.astype(np.float64)
    c = np.concatenate([p, g[..., None], (g * g)[..., None]], -1).cumsum(0).cumsum(1)
    total, weight = np.zeros((h, w, 3)), np.zeros((h, w, 1))
    for oy in (0, r):
        for ox in (0, r):
            y, x = slice(oy, oy + h), slice(ox, ox + w)
            yn, xn = slice(oy + n, oy + n + h), slice(ox + n, ox + n + w)
            m = (c[yn, xn] - c[y, xn] - c[yn, x] + c[y, x]) / (n * n)
            k = (np.maximum(m[..., 4] - m[..., 3] ** 2, 0) + 2e-5)[..., None] ** -4.0
            total += m[..., :3] * k
            weight += k
    return (total / weight).astype(np.float32)


def tones_of(rgb, where, count):
    """The flat colours of the picture. Every colour counts by the root of its area: a few pink flowers get their own."""
    grid = 32
    cell = (np.clip(rgb[where], 0, 0.9999) * grid).astype(int) @ (grid * grid, grid, 1)
    size = np.bincount(cell, minlength=grid ** 3)
    mean = np.stack([np.bincount(cell, rgb[where][:, i], grid ** 3) for i in range(3)], -1)[size > 3]
    size = size[size > 3]
    mean, weight, rng = mean / size[:, None], size ** 0.5, np.random.default_rng(3)
    tones = mean[[size.argmax()]]
    far = np.full(len(mean), np.inf)
    while len(tones) < min(count, len(mean)):                                            # far from each other to begin with
        far = np.minimum(far, (((mean - tones[-1]) * WEIGHT) ** 2).sum(-1))
        tones = np.concatenate([tones, mean[[rng.choice(len(mean), p=far * weight / (far * weight).sum())]]])
    for _ in range(12):
        near = (((mean[:, None] - tones[None]) * WEIGHT) ** 2).sum(-1).argmin(1)
        for i in np.unique(near):
            tones[i] = np.average(mean[near == i], axis=0, weights=weight[near == i])
    return tones.astype(np.float32)


def table_of(tones):
    """Number of the nearest tone for every colour of a 64 x 64 x 64 cube."""
    axis = (np.arange(64, dtype=np.float32) + 0.5) / 64
    cube = np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), -1).reshape(-1, 3)
    return np.concatenate([(((c[:, None] - tones[None]) * WEIGHT) ** 2).sum(-1).argmin(-1) for c in np.array_split(cube, 64)]).astype(np.uint8)


def flatten(rgb, tones, smooth):
    """Soft paint -> flat tones with hard borders. tones: (colours, their table), smooth: size in pixels of what disappears."""
    size = min(int(smooth) // 2 * 2 + 1, 9)
    a = np.asarray(Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8)).filter(ImageFilter.MedianFilter(size))).astype(int) // 4
    label = Image.fromarray(tones[1][a @ (4096, 64, 1)]).filter(ImageFilter.ModeFilter(size))
    return tones[0][np.asarray(label)]


def parts(mask):
    """Connected parts of a mask, corners count: (number of the part for every pixel, 0 is empty, and their number)."""
    label, boss = np.zeros(mask.shape, np.int32), [0]

    def top(i):
        while boss[i] != i:
            boss[i] = boss[boss[i]]
            i = boss[i]
        return i
    before = []
    for y, row in enumerate(mask):
        edge = np.flatnonzero(np.diff(np.concatenate([[0], row.astype(np.int8), [0]])))
        runs, j = [], 0
        for x0, x1 in zip(edge[::2], edge[1::2]):
            mine = 0
            while j < len(before) and before[j][1] < x0:
                j += 1
            k = j
            while k < len(before) and before[k][0] <= x1:
                other = top(before[k][2])
                if mine and mine != other:
                    boss[max(mine, other)] = min(mine, other)
                mine = min(mine, other) if mine else other
                k += 1
            if not mine:
                mine = len(boss)
                boss.append(mine)
            label[y, x0:x1] = mine
            runs.append((x0, x1, mine))
        before = runs
    names = np.array([top(i) for i in range(len(boss))])
    _, names = np.unique(names, return_inverse=True)
    return names[label], int(names.max())


def long_ones(mask, least, slim):
    """The parts of a mask that are lines: at least so long, and so much longer than wide."""
    label, n = parts(mask)
    ys, xs = np.nonzero(label)
    which = label[ys, xs]
    size = np.bincount(which, minlength=n + 1)
    box = np.zeros((4, n + 1))
    for i, (v, how) in enumerate(((ys, np.minimum), (ys, np.maximum), (xs, np.minimum), (xs, np.maximum))):
        box[i] = 1e9 if how is np.minimum else -1
        how.at(box[i], which, v)
    length = np.hypot(box[1] - box[0] + 1, box[3] - box[2] + 1)
    good = (length >= least) & (length * length >= slim * size)
    good[0] = False
    return good[label]


def area(h, w, *polygons):
    im = Image.new("L", (w, h))
    for points in polygons:
        ImageDraw.Draw(im).polygon(points, fill=255)
    return np.asarray(im).astype(np.float32) / 255


def flood(free, seeds):
    """What the seeds (x, y) reach within a mask."""
    label, _ = parts(free)
    return np.isin(label, [label[y, x] for x, y in seeds if label[y, x]])


def clouds(art):
    """The clouds and a line around each, 0..1, art size. The old art has no such line."""
    hue, sat, _ = (np.asarray(art.convert("HSV")).astype(np.float32) / 255).transpose(2, 0, 1)
    body, rim = np.zeros(hue.shape, np.float32), np.zeros(hue.shape, np.float32)
    for x0, y0, x1, y1 in SKY["clouds"]:
        h, s = hue[y0:y1, x0:x1] * 360, sat[y0:y1, x0:x1]
        cloud = ((h > 235) & (h < 352) & (s > 0.18)) | (((h < 46) | (h >= 352)) & (s > 0.38))
        soft = M.blur(np.pad(long_ones(cloud, 25, 0).astype(np.float32), 4, mode="edge"), 1.5)[4:-4, 4:-4]
        body[y0:y1, x0:x1], rim[y0:y1, x0:x1] = soft, np.clip(1.25 - np.abs(soft - 0.5) * 4, 0, 1)
    return body, rim


def plane_maps(h, w, sky):
    """{property: picture} of the planes, art size."""
    out = {k: np.full((h, w), v, np.float32) for k, v in NEAR.items()}
    for _, look, areas in PLANES:
        mask = M.blur(area(h, w, *areas), 3.0)
        for k, v in look.items():
            out[k] += (v - out[k]) * mask
    for k in out:
        out[k] += (SKY[k] - out[k]) * sky
    return out


# ------------------------------------------------------------------ what is on the picture ---
def analyse(art):
    """Paint without lines, outlines, inner lines and the planes; pictures at LOOK times the art."""
    k = LOOK
    h, w = art.height, art.width
    rgb = np.asarray(art.resize((w * k, h * k), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.42 * k))).astype(np.float32) / 255
    g = rgb @ GREY

    # Lines: what a closing fills up, averaged along their own way.
    reach = round(2.5 * k)
    hat = np.maximum(rank(rank(g, reach, True), reach, False) - g, 0)
    ty, tx, _ = tangent(hat, 0.5 * k, 1.1 * k)
    both = along(np.stack([hat, g, (rgb * [1, 1, 0.6]).max(-1)], -1), ty, tx, 3.5 * k, 0.9 * k)   # brown wood is no ink, a line before the sky is
    hat, dark, black = both[..., 0], both[..., 1], 1 - both[..., 2]
    part = hat / (hat + dark + 0.05)                                                    # on dark ground a line is darker by less
    bold = np.maximum(ramp(hat, 0.10, 0.19), ramp(part, 0.40, 0.56)) * ramp(black, *BLACK)
    weak = enlarge(plane_maps(h, w, 0)["weak"], k, Image.BILINEAR)
    hair = np.maximum(ramp(hat / weak, 0.05, 0.10), ramp(part / weak, 0.17, 0.30)) * (1 - bold)

    # Dots and blots are no lines: they stay patches of paint.
    def gate(line, least, slim):
        small = np.asarray(Image.fromarray((line * 255).astype(np.uint8)).resize((w, h), Image.BOX)) > 80
        keep = long_ones(small, least, slim).astype(np.float32)
        return line * np.clip(enlarge(rank(keep, 1, True), k, Image.BILINEAR), 0, 1)
    core = (hair > 0.5) & (hat > 0.6 * rank(hat, round(1.5 * k), True))                 # half as dark as its middle: the width of a line
    blot = rank(rank(core, k, False), round(1.6 * k), True)                             # as wide as a tuft of grass: paint
    bold, hair = gate(bold, 7, 2.5), gate(hair * (1 - np.clip(blot * 2, 0, 1)), 8, 3.5)

    # Sky: everything that can be reached from it without crossing an outline.
    wall = np.maximum(bold, ramp(hat, 0.10, 0.19) * ramp(-dark, -0.29, -0.20))
    small = np.asarray(Image.fromarray((np.maximum(wall, 0.8 * hair * (dark < 0.47)) * 255).astype(np.uint8)).resize((w, h), Image.BOX)) / 255
    air = flood((small < 0.22) & (area(h, w, SKY["area"]) > area(h, w, *SKY["solid"])), SKY["seeds"]).astype(np.float32)
    planes = plane_maps(h, w, M.blur(air, 0.6))                                         # poles and roofs keep their dark ink,
    sky = M.blur(rank(rank(air, 2, True), 1, False), 0.6)                               # but the paint of the sky goes on under it

    lone = enlarge(M.blur(sky, 2.0), k, Image.BILINEAR) > 0.5                           # a short line on a cloud is no outline
    bold, hair = (np.where(lone, gate(v, 24, 2.5), v) for v in (bold, hair))

    # Far away the outlines are pale: there every long line is one, and so is the border of the sky.
    far = np.clip(enlarge(planes["pale"], k, Image.BILINEAR), 0, 1)
    hair = np.where(far > 0.9, gate(hair, 26, 6), hair)                                 # the tip of a fir is paint there
    bold = np.maximum(bold, hair * (far > 0.9) + gate(hair, 8, 3.5) * ((far > 0.3) & (far <= 0.9)))
    rim = np.clip(1.3 - np.abs(M.blur(sky, 1.0) - 0.42) * 4, 0, 1) * (area(h, w, SKY["area"]) > 0)
    rim[:3], rim[:, :3], rim[:, -3:] = 0, 0, 0
    cloud, cloud_rim = clouds(art)
    bold = np.maximum(bold, np.clip(enlarge(np.maximum(rim, cloud_rim * (sky > 0.5)), k), 0, 1))

    # Sheep, flowers, windows: what is small between outlines is drawn with a fine brush, and so are white and yellow blossoms.
    cell, _ = parts(bold < 0.5)
    size = np.bincount(cell.ravel())[cell] / (k * k)
    fine = np.where((cell > 0) & (size > 5), 1 - ramp(size, *FINE), 0).astype(np.float32)
    light = ramp(g - rank(rank(g, reach, False), reach, True), 0.12, 0.2) * ramp(g, 0.55, 0.7)
    fine = np.clip(M.blur(rank(np.maximum(fine, light), 2 * k, True), 0.8 * k), 0, 1)
    fine = np.maximum(fine, enlarge(planes["exact"], k, Image.BILINEAR))

    full = np.maximum(bold, rank(rank(bold, k, True), k, False))                       # specks between two lines drown in ink
    hole, _ = parts(full < 0.5)
    full = np.maximum(full, (np.bincount(hole.ravel())[hole] <= 10 * k * k) & (hole > 0))
    bold = np.where(fine > 0.5, bold, full)

    # Paint under the lines comes from beside them; its borders are smoothed along their way, then it becomes patches.
    lines = np.maximum(bold, hair)
    cover = np.where(enlarge(sky, k, Image.BILINEAR) > 0.02, rank(lines, 2 * k, True), rank(lines, k, True))
    known = (cover < 0.2) | ((fine > 0.3) & (lines < 0.3))
    tone = M.fill_from(rgb, known, 4 * k)
    cloud = enlarge(cloud * (sky > 0.5), k, Image.BILINEAR) > 0.5                       # the thin end of a cloud is all line: its paint
    tone = np.where((cloud & ~known)[..., None], M.fill_from(rgb, known & cloud, 4 * k), tone)   # comes from the cloud, not the sky
    exact = patches(tone, 1)
    ty, tx, clear = tangent(tone @ GREY, 0.8 * k, 1.5 * k)
    tone += (along(tone, ty, tx, 3.5 * k, 1.0 * k) - tone) * np.clip(clear * 1.5, 0, 1)[..., None]
    tone = patches(patches(tone, round(1.5 * k)), round(1.0 * k))
    tone += (exact - tone) * np.clip(fine * 1.5, 0, 1)[..., None]

    big = enlarge(sky, k, Image.BILINEAR)[..., None]
    grey = (tone @ GREY)[..., None]
    tone = np.clip(tone + (grey + (tone - grey) * SKY["calm"] - tone) * big, 0, 1)
    deep = np.clip(1 - grey / 0.17, 0, 1)                                               # no shadow is darker than the ink
    tone += (D.INK * 1.12 - tone) * deep
    crowd = M.blur(bold, 5.0 * k)                                                       # roofs, flowers, ivy: many lines, each thin
    faint = np.clip(rank(np.maximum(hat / 0.19, part / 0.5), k, True), 0.35, 1)         # pale lines stay pale
    return {"tone": tone, "bold": bold, "hair": hair, "faint": faint, "sky": sky, "crowd": crowd, "fine": fine, **{"plane " + n: p for n, p in planes.items()}}


# ------------------------------------------------------------------ drawing ---
def brush_maps(h, w, tone, seed=5):
    """Wobble, pressure and strokes of the whole picture at SS. tone: paint at LOOK, the strokes follow it."""
    s = D.settings("strong")
    rng = np.random.default_rng(seed)
    step = s["step"] * SS
    dy, dx = (D.lattice(h * SS, w * SS, step, rng) * 1.05 * SS for _ in range(2))
    press = D.lattice(h * SS, w * SS, step * 1.7, rng)
    low = max(y for _, y in SKY["area"]) * SS                                            # long strokes over the whole sky, in one piece
    bands = np.zeros_like(dy)
    bands[:low] = D.stroke_map(low, w * SS, SS, {"strokes": 1.5, "length": 34, "width": 1.9, "slant": 0.0, "spread": 0.02}, rng)
    k = SS // LOOK
    way = np.repeat(np.repeat(D.direction(tone, LOOK).astype(np.float16), k, 0), k, 1)
    strokes = D.stroke_map(h * SS, w * SS, SS, {**s, "strokes": 8}, rng, way)
    return np.stack([dy, dx, press, bands, strokes], -1).astype(np.float16)


def width_of(line, want, found, press, far):
    """A found line (0..1, here at SS) drawn `want` art pixels wide; press: -1..1 thinner or thicker. far: where a line may
    become thinner than it was found; elsewhere that would tear the fine ones."""
    add = np.clip((want * (1 + 0.38 * press) - found) * SS / 2, np.where(far, -4, 0), 9)
    steps, out = [rank(line, n, False) for n in (4, 3, 2, 1)] + [line], np.zeros_like(line)
    while len(steps) - 5 < np.ceil(add.max()):
        steps.append(rank(steps[-1], 1, True))
    for n, (low, high) in enumerate(zip(steps, steps[1:]), -4):                         # between two whole widths
        here = (add >= n) & (add <= n + 1)
        out[here] = (low + (high - low) * (add - n))[here]
    return np.clip((M.blur(out, 0.3 * SS) - 0.5) * 2.2 + 0.5, 0, 1)


def draw_part(job):
    """One part of the picture, final pixels."""
    part, maps, tones, air, line, box = job
    k = SS // LOOK
    tone, bold, hair = enlarge(part["tone"], k), np.clip(enlarge(part["bold"], k), 0, 1), np.clip(enlarge(part["hair"], k), 0, 1)
    plane = {n[6:]: enlarge(p, SS, Image.BILINEAR) for n, p in part.items() if n.startswith("plane ")}
    crowd = enlarge(part["crowd"], k, Image.BILINEAR)
    dy, dx, press = (maps[..., i].astype(np.float32) for i in range(3))
    far = np.clip(plane["ink"] / NEAR["ink"], 0.45, 1)
    fine = enlarge(part["fine"], k, Image.BILINEAR)
    far = far * (1 - 0.4 * fine)
    moved = D.warp(np.concatenate([tone, bold[..., None], hair[..., None], enlarge(part["sky"], SS, Image.BILINEAR)[..., None]], -1), dy * far, dx * far)
    tone, bold, hair, sky = np.clip(moved[..., :3], 0, 1), moved[..., 3], moved[..., 4], moved[..., 5] > 0.5

    s = D.settings("strong")
    flat = flatten(tone, tones, 1.5 * SS)
    flat += M.blur(tone - flat, 3.0 * SS)                                               # hard borders, but the colour of the place
    if sky.any():
        flat = np.where(sky[..., None], flatten(tone, air, 1.5 * SS), flat)
    strokes = maps[..., 4].astype(np.float32) * plane["strokes"] * np.clip(1.6 - 4 * crowd, 0, 1)
    light = 1.1 * (1 - flat) * np.clip(0.3 + 2.4 * (flat @ GREY), 0, 1)[..., None]                        # no scratches in the dark
    flat = np.clip(flat + strokes[..., None] * 0.8 * s["power"] * np.where(strokes[..., None] > 0, light, flat), 0, 1)
    flat = np.where(sky[..., None], np.clip(flat * (1 + maps[..., 3:4].astype(np.float32) * SKY["bands"]), 0, 1), flat)

    thin = np.minimum(np.clip(1.28 - 1.7 * crowd, 0.5, 1), 1 - 0.45 * fine)
    away = plane["pale"] > 0.9
    ink = width_of(bold, plane["ink"] * line * thin, plane["found"], press, away)
    inner = width_of(hair, plane["hair"] * line * thin, NEAR["found"], press, away) * plane["inner"] * enlarge(part["faint"], k, Image.BILINEAR)
    ink *= np.where((plane["pale"] > 0.3) & ~away, enlarge(part["faint"], k, Image.BILINEAR), 1)          # firs fade into the mist
    haze = plane["haze"][..., None]
    own = 0.48 * M.blur(flat, 1.0 * SS)                                                 # a deep shade of what is beside the line
    color = D.INK * (1 - haze) + (0.55 * own + 0.45 * D.INK + 0.06) * haze
    soft = 0.72 * own + 0.28 * D.INK
    out = flat * (1 - inner[..., None]) + soft * inner[..., None]
    out = out * (1 - ink[..., None]) + color * ink[..., None]
    x0, y0, x1, y1 = (v * SS for v in box)
    small = S.box_down(out[y0:y1, x0:x1].astype(np.float32), SS // SCALE)
    return (np.clip(small, 0, 1) * 255 + 0.5).astype(np.uint8)


def draw(seen, line=1.0, box=None, seed=5, processes=None):
    """The new picture (or a box of it) from analyse()."""
    h, w = seen["sky"].shape
    maps = brush_maps(h, w, seen["tone"], seed)
    above = enlarge(seen["sky"], LOOK, Image.BILINEAR)
    tones, air = tones_of(seen["tone"], above < 0.02, 250), tones_of(seen["tone"], above > 0.98, 28)
    tones, air = (tones, table_of(tones)), (air, table_of(air))
    x0, y0, x1, y1 = box or (0, 0, w, h)
    jobs, places = [], []
    for ty in range(y0, y1, TILE):
        for tx in range(x0, x1, TILE):
            bx, by = min(tx + TILE, x1), min(ty + TILE, y1)
            ax0, ay0, ax1, ay1 = max(tx - MARGIN, 0), max(ty - MARGIN, 0), min(bx + MARGIN, w), min(by + MARGIN, h)

            def piece(a, k):
                return a[ay0 * k:ay1 * k, ax0 * k:ax1 * k]
            small = {n: piece(a, LOOK if a.shape[0] == h * LOOK else 1) for n, a in seen.items()}
            jobs.append((small, piece(maps, SS), tones, air, line, (tx - ax0, ty - ay0, bx - ax0, by - ay0)))
            places.append((tx - x0, ty - y0))
    out = np.zeros(((y1 - y0) * SCALE, (x1 - x0) * SCALE, 3), np.uint8)
    with ProcessPoolExecutor(processes or min(max((os.cpu_count() or 4) - 4, 2), 10)) as pool:
        for (x, y), part in zip(places, pool.map(draw_part, jobs)):
            out[y * SCALE:y * SCALE + part.shape[0], x * SCALE:x * SCALE + part.shape[1]] = part
    return Image.fromarray(out)


def install(path):
    """The picture goes into the game under the old name and guid, its .meta learns the new size."""
    picture = Image.open(path).convert("RGB")
    assert picture.size == tuple(SCALE * v for v in add_chimney.with_chimney().size), f"{path} is {picture.size}, a part?"
    with open(GAME + ".meta", encoding="utf-8", newline="") as f:
        text = f.read()
    grown = picture.width / unity_meta.rects(text)[0][2]                                 # 1 when it is installed again
    picture.save(GAME, optimize=True)
    with open(GAME + ".meta", "w", encoding="utf-8", newline="") as f:
        f.write(unity_meta.scale_png_meta(text, grown, picture.size))
    print(f"{os.path.normpath(GAME)} {picture.size}, sprite {unity_meta.rects(text)[0][2:]} x {grown:g}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["draw", "install"])
    ap.add_argument("--line", type=float, nargs="+", default=[1.0], help="width of all lines, 1 is the width of the sprites; several: several pictures")
    ap.add_argument("--box", help="x0,y0,x1,y1: only this part, for a look")
    ap.add_argument("--out", default=os.path.join(WORK, "drawn.png"))
    args = ap.parse_args()
    if args.what == "install":
        return install(args.out)
    start = time.time()
    seen = analyse(F.erase(add_chimney.with_chimney()))
    print(f"seen in {time.time() - start:.0f} s", flush=True)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    for line in args.line:
        out = args.out if len(args.line) == 1 else args.out.replace(".png", f"_{line:g}.png")
        box = [int(v) for v in args.box.split(",")] if args.box else None
        picture = F.stamp(draw(seen, line, box), SCALE, box[:2] if box else (0, 0))      # the flags are those of the crest
        picture.save(out)
        print(f"{out} {picture.size} {time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
