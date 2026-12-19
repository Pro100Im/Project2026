"""Generates hand-placed round pieces (circles, rings, rounded inner corners,
rounded T-junctions) for the road brushes and for the Tiny Swords flat grass.

Usage:  python Tools/RoadTiles/generate_round_pieces.py [--preview DIR]

Output: Assets/Sources/My/Terrain/Round/Round_<variant>.png  (sheets of 64 px tiles)
        Tools/RoadTiles/round_manifest.json                   (sprites + palette layout)

Road pieces reuse generate_road_tiles.py: same depth model (distance to the edge
- INSET - noise in tile-local coordinates) and the same renderers, so every arc
meets the brush tiles seamlessly where it becomes a straight edge. Every arc
touches the straight edges on the border of its own piece, so the brush tiles
around a piece never need to know about the curve.
Grass pieces bend the Tiny Swords straight-edge art along the arcs.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_road_tiles as road  # noqa: E402

TILE = road.TILE
M = road.MARGIN
ROOT = road.ROOT
OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Terrain", "Round")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "round_manifest.json")
SHEET_COLS = 16
GRASS_BAND = 20            # px of edge art taken from the pack's straight edge tiles
GRASS_COLORS = (1, 2, 5)

# convex   N: quarter of a circle of radius N tiles (4 make a circle).
# concave  N: rounded inner corner of radius N, plus the road cells along both
#             edges it blends into (for areas and roads at least 2 tiles wide).
# junction N: a 1-tile road meeting a straight edge, both corners rounded by N.
# bend (a, b): quarter of a ring with inner radius a and outer radius b (4 make a ring).
SHAPES = [("convex", 1), ("convex", 2), ("convex", 3),
          ("concave", 1), ("concave", 2), ("concave", 3),
          ("junction", 1), ("junction", 2),
          ("bend", (1, 2)), ("bend", (2, 3)), ("bend", (1, 3))]
CIRCLES, CORNERS, JUNCTIONS, RINGS = (0, 1, 2), (3, 4, 5), (6, 7), (8, 9, 10)


# --------------------------------------------------------------- geometry ---
class Shape:
    """A shape in its canonical orientation, image coordinates (y down).

    arcs:  (centre, radius, sx, sy, ground_inside); sx/sy are the signs of the
           quadrant the arc lies in, relative to its centre.
    rays:  (start, direction, outward normal of the ground)."""

    def __init__(self, kind, param):
        self.kind, self.param = kind, param
        self.arcs, self.rays = [], []
        if kind == "convex":
            self.w = self.h = param
            S = float(param * TILE)
            self.arcs.append(((0.0, S), S, 1, -1, True))
            self.rays.append(((0.0, 0.0), (-1, 0), (0, -1)))
            self.rays.append(((S, S), (0, 1), (1, 0)))
        elif kind == "concave":
            self.w = self.h = param + 1
            S = float(param * TILE)
            T = float(TILE)
            self.arcs.append(((T + S, 0.0), S, -1, 1, False))
            self.rays.append(((T, 0.0), (0, -1), (1, 0)))
            self.rays.append(((T + S, S), (1, 0), (0, -1)))
        elif kind == "junction":
            self.w, self.h = 2 * param + 1, param + 1
            A = float(param * TILE)
            W = float(self.w * TILE)
            self.arcs.append(((0.0, 0.0), A, 1, 1, False))
            self.arcs.append(((W, 0.0), A, -1, 1, False))
            self.rays.append(((A, 0.0), (0, -1), (-1, 0)))
            self.rays.append(((W - A, 0.0), (0, -1), (1, 0)))
            self.rays.append(((0.0, A), (-1, 0), (0, -1)))
            self.rays.append(((W, A), (1, 0), (0, -1)))
        else:
            inner, outer = param
            self.w = self.h = outer
            S = float(outer * TILE)
            A = float(inner * TILE)
            self.arcs.append(((0.0, S), S, 1, -1, True))
            self.arcs.append(((0.0, S), A, 1, -1, False))
            self.rays.append(((0.0, 0.0), (-1, 0), (0, -1)))
            self.rays.append(((S, S), (0, 1), (1, 0)))
            self.rays.append(((0.0, S - A), (-1, 0), (0, 1)))
            self.rays.append(((A, S), (0, 1), (-1, 0)))
        self.W, self.H = self.w * TILE, self.h * TILE

    def dims(self, k):
        return (self.w, self.h) if k % 2 == 0 else (self.h, self.w)

    def inside(self, x, y):
        T = TILE
        if self.kind == "convex":
            S = self.param * T
            r = np.hypot(x, y - S)
            return ((x <= 0) & (y >= 0)) | ((y >= S) & (x <= S)) | ((x > 0) & (y < S) & (r <= S))
        if self.kind == "concave":
            S = self.param * T
            r = np.hypot(x - T - S, y)
            return (x <= T) | (y >= S) | ((x > T) & (x < T + S) & (y >= 0) & (y < S) & (r >= S))
        if self.kind == "junction":
            A, W = self.param * T, self.W
            left = (x >= 0) & (x < A) & (y >= 0) & (y < A) & (np.hypot(x, y) >= A)
            right = (x > W - A) & (x <= W) & (y >= 0) & (y < A) & (np.hypot(x - W, y) >= A)
            return (y >= A) | ((x >= A) & (x <= W - A)) | left | right
        inner, outer = self.param
        S, A = outer * T, inner * T
        r = np.hypot(x, y - S)
        return (((x < 0) & (y >= 0) & (y <= S - A)) | ((y > S) & (x >= A) & (x <= S)) |
                ((x >= 0) & (y <= S) & (r >= A) & (r <= S)))


def rotate_forward(x, y, W, H, k):
    """Canonical -> final. One step maps q in a (w, h) box to (h - q.y, q.x)."""
    w, h = W, H
    for _ in range(k % 4):
        x, y = h - y, x
        w, h = h, w
    return x, y


def rotate_inverse(x, y, W, H, k):
    stages = [(W, H)]
    for _ in range(k % 4):
        stages.append((stages[-1][1], stages[-1][0]))
    for i in reversed(range(k % 4)):
        _, h = stages[i]
        x, y = y, h - x
    return x, y


def rotate_vector(vx, vy, k):
    for _ in range(k % 4):
        vx, vy = -vy, vx
    return vx, vy


def segment_fields(shape, qx, qy):
    """Distance from canonical points to every boundary segment."""
    out = []
    for (cx, cy), radius, sx, sy, ground_inside in shape.arcs:
        dx, dy = qx - cx, qy - cy
        r = np.hypot(dx, dy)
        in_quadrant = (sx * dx >= 0) & (sy * dy >= 0)
        p0 = (cx, cy + sy * radius)        # end on the vertical through the centre
        p1 = (cx + sx * radius, cy)        # end on the horizontal through the centre
        d_end = np.minimum(np.hypot(qx - p0[0], qy - p0[1]), np.hypot(qx - p1[0], qy - p1[1]))
        out.append((np.where(in_quadrant, np.abs(r - radius), d_end),
                    ("arc", (cx, cy), radius, ground_inside, p0, p1)))
    for (px0, py0), (dx, dy), normal in shape.rays:
        vx, vy = qx - px0, qy - py0
        t = vx * dx + vy * dy
        dist = np.where(t < 0, np.hypot(vx, vy), np.abs(vx * dy - vy * dx))
        out.append((dist, ("ray", (px0, py0), (dx, dy), normal)))
    return out


def final_grid(shape, k, margin):
    w, h = shape.dims(k)
    ix = np.arange(-margin, w * TILE + margin)
    iy = np.arange(-margin, h * TILE + margin)
    px, py = np.meshgrid(ix + 0.5, iy + 0.5)
    qx, qy = rotate_inverse(px, py, shape.W, shape.H, k)
    return ix, iy, px, py, qx, qy


def piece_depth(shape, k, cell_noise, wobble):
    """Depth over the piece plus MARGIN, same model as road.depth_field."""
    ix, iy, _, _, qx, qy = final_grid(shape, k, M)
    dist = np.min(np.stack([d for d, _ in segment_fields(shape, qx, qy)]), axis=0)
    dist = np.where(shape.inside(qx, qy), dist, 0.0)
    noise = np.asarray(cell_noise)[np.ix_(iy % TILE, ix % TILE)]
    return dist - road.INSET - wobble * noise


def cell_depth(depth, cx, cy):
    return depth[cy * TILE: cy * TILE + TILE + 2 * M, cx * TILE: cx * TILE + TILE + 2 * M].tolist()


# ---------------------------------------------------------------- grass ----
def grass_strips(color):
    path = os.path.join(road.GRASS_DIR, f"Tilemap_color{color}.png")
    sheet = np.asarray(Image.open(path).convert("RGBA"))

    def tile(cx, cy):
        return sheet[cy * TILE:(cy + 1) * TILE, cx * TILE:(cx + 1) * TILE]

    top, bottom, left, right, center = tile(1, 0), tile(1, 2), tile(0, 1), tile(2, 1), tile(1, 1)
    # strip[side][d][u]: d = depth into the ground from the cell border, u = along the edge axis.
    strips = {
        "up": top[:GRASS_BAND, :],
        "down": bottom[::-1][:GRASS_BAND, :],
        "left": left[:, :GRASS_BAND].transpose(1, 0, 2),
        "right": right[:, ::-1][:, :GRASS_BAND].transpose(1, 0, 2),
    }
    return strips, center


def side_of(nx, ny):
    """Outward normal of the ground -> which pack edge tile it looks like."""
    nx, ny = np.asarray(nx), np.asarray(ny)
    horizontal = np.abs(nx) > np.abs(ny)
    return np.where(horizontal, np.where(nx > 0, "right", "left"), np.where(ny > 0, "down", "up"))


def render_grass_piece(shape, k, strips, center):
    _, _, px, py, qx, qy = final_grid(shape, k, 0)
    fields = segment_fields(shape, qx, qy)
    dists = np.stack([d for d, _ in fields])
    nearest = np.argmin(dists, axis=0)
    d = np.min(dists, axis=0)
    ground = shape.inside(qx, qy)
    pxi = (px - 0.5).astype(int)
    pyi = (py - 0.5).astype(int)

    out = np.zeros(px.shape + (4,), np.uint8)
    deep = ground & (d >= GRASS_BAND)
    out[deep] = center[pyi[deep] % TILE, pxi[deep] % TILE]

    for i, (_, seg) in enumerate(fields):
        sel = ground & (d < GRASS_BAND) & (nearest == i)
        if not sel.any():
            continue
        if seg[0] == "ray":
            nx, ny = rotate_vector(seg[3][0], seg[3][1], k)
            side = side_of(nx, ny).item()
            sides = np.full(sel.sum(), side)
            u = (pxi[sel] if side in ("up", "down") else pyi[sel]).astype(float)
        else:
            _, (cx, cy), radius, ground_inside, p0, p1 = seg
            rx, ry = qx[sel] - cx, qy[sel] - cy
            sign = 1.0 if ground_inside else -1.0
            nx, ny = rotate_vector(sign * rx, sign * ry, k)
            sides = side_of(nx, ny)
            u = np.zeros(sel.sum())
            # Each half of the arc continues the straight edge at its own end.
            for end in (p0, p1):
                ex, ey = end[0] - cx, end[1] - cy
                enx, eny = rotate_vector(sign * ex, sign * ey, k)
                end_side = side_of(enx, eny).item()
                pick = sides == end_side
                if not pick.any():
                    continue
                fx, fy = rotate_forward(end[0], end[1], shape.W, shape.H, k)
                horizontal = end_side in ("up", "down")
                u_seam = fx if horizontal else fy
                ray = next(r for r in shape.rays
                           if abs(r[0][0] - end[0]) < 1e-6 and abs(r[0][1] - end[1]) < 1e-6)
                rdx, rdy = rotate_vector(ray[1][0], ray[1][1], k)
                along = rdx if horizontal else rdy
                cos = (rx[pick] * ex + ry[pick] * ey) / (np.hypot(rx[pick], ry[pick]) * radius + 1e-9)
                u[pick] = u_seam - np.arccos(np.clip(cos, -1, 1)) * radius * along
        rows = np.clip(np.floor(d[sel]).astype(int), 0, GRASS_BAND - 1)
        cols = np.floor(u).astype(int) % TILE
        colors = np.zeros((sel.sum(), 4), np.uint8)
        for side in ("up", "down", "left", "right"):
            m = sides == side
            colors[m] = strips[side][rows[m], cols[m]]
        out[sel] = colors
    return out


# ------------------------------------------------------------------ build ---
class Variant:
    def __init__(self, name, kind, palette=None, color=None):
        self.name, self.kind, self.palette, self.color = name, kind, palette, color
        self.sprites = []           # np arrays (64, 64, 4)
        self.lookup = {}            # bytes -> sprite index
        self.cells = {}             # (shape index, k) -> {(cx, cy): ("sprite", i) | ("center",) | None}
        self.depths = {}            # (shape index, k) -> full depth (roads only)

    def add(self, img):
        key = img.tobytes()
        if key not in self.lookup:
            self.lookup[key] = len(self.sprites)
            self.sprites.append(img)
        return self.lookup[key]

    def classify(self, img, center, covered=False):
        """covered: the shape's area reaches into the cell. Such a cell keeps a
        tile even when nothing is drawn (brick overlay), so the brush still
        treats it as its own."""
        if not img[..., 3].any() and not covered:
            return None
        if np.array_equal(img, center):
            return ("center",)
        return ("sprite", self.add(img))


def to_array(img):
    return np.asarray(img, dtype=np.uint8).copy()


def build_road_variant(name, palette, ctx):
    style = palette.get("style", "dirt")
    wobble = road.STYLE_WOBBLE[style]
    v = Variant(name, "road", palette=palette)

    def render(depth):
        if style == "brick":
            return to_array(road.render_brick_tile(depth, ctx["brick_tones"], ctx["brick_thresholds"], palette, ctx["fx"]))
        return to_array(road.render_tile(depth, ctx["patch_noise"], ctx["detail_sets"][0], palette, ctx["fx"]))

    v.blob_depth = {m: road.depth_field(m, ctx["cell_noise"], wobble) for m in road.MASKS}
    v.blob = {m: render(v.blob_depth[m]) for m in road.MASKS}
    for si, (kind, param) in enumerate(SHAPES):
        shape = Shape(kind, param)
        for k in range(4):
            depth = piece_depth(shape, k, ctx["cell_noise"], wobble)
            v.depths[(si, k)] = depth
            w, h = shape.dims(k)
            cells = {}
            for cy in range(h):
                for cx in range(w):
                    inner = depth[M + cy * TILE: M + (cy + 1) * TILE, M + cx * TILE: M + (cx + 1) * TILE]
                    covered = bool((inner > 0).any())
                    cells[(cx, cy)] = v.classify(render(cell_depth(depth, cx, cy)), v.blob[255], covered)
            v.cells[(si, k)] = cells
    return v


def build_grass_variant(color):
    v = Variant(f"Grass_color{color}", "grass", color=color)
    strips, center = grass_strips(color)
    v.center = center
    for si, (kind, param) in enumerate(SHAPES):
        shape = Shape(kind, param)
        for k in range(4):
            img = render_grass_piece(shape, k, strips, center)
            w, h = shape.dims(k)
            v.cells[(si, k)] = {
                (cx, cy): v.classify(img[cy * TILE:(cy + 1) * TILE, cx * TILE:(cx + 1) * TILE].copy(), center)
                for cy in range(h) for cx in range(w)}
    return v


# ----------------------------------------------------------------- layout ---
# Where the circle/ring centre ends up for each rotation: 0 bottom-left, 1 top-left,
# 2 top-right, 3 bottom-right -> offset (in radii) of that quarter in a full circle.
QUARTER_OFFSET = {0: (1, 0), 1: (1, 1), 2: (0, 1), 3: (0, 0)}


def palette_layout():
    """[(col, row, shape index, k)] piece origins; rows grow downwards.
    Circles and rings are assembled whole so they can be picked with one box selection."""
    placements = []
    col = 0
    for si in CIRCLES:
        n = SHAPES[si][1]
        for k in range(4):
            ox, oy = QUARTER_OFFSET[k]
            placements.append((col + ox * n, oy * n, si, k))
        col += 2 * n + 1
    col = 0
    for si in RINGS:
        n = SHAPES[si][1][1]
        for k in range(4):
            ox, oy = QUARTER_OFFSET[k]
            placements.append((col + ox * n, 7 + oy * n, si, k))
        col += 2 * n + 1
    top = 14
    for si in CORNERS + JUNCTIONS:
        shape = Shape(*SHAPES[si])
        step = max(shape.w, shape.h) + 1
        for k in range(4):
            placements.append((k * step, top, si, k))
        top += step
    return placements


def palette_cells(v):
    cells = {}
    for col, row, si, k in palette_layout():
        for (cx, cy), cell in v.cells[(si, k)].items():
            if cell is not None:
                cells[(col + cx, row + cy)] = cell[1] if cell[0] == "sprite" else -1   # -1: the brush / centre tile
    return [{"col": c, "row": r, "sprite": s} for (c, r), s in sorted(cells.items())]


def freeze_layout(v, entry):
    """Re-number the sprites the way round_manifest.json has them.

    Sprites are found by comparing pixels, so new art can merge or split cells
    and shift every index after them, while the tile assets and palette prefabs
    address sprites by index. The manifest written for the previous art is the
    reference: each cell keeps its slot and only gets a new picture."""
    center = v.blob[255] if v.kind == "road" else v.center
    empty = np.zeros((TILE, TILE, 4), np.uint8)
    old = {(c["col"], c["row"]): c["sprite"] for c in entry["palette"]}
    slots = [None] * len(entry["sprites"])
    stray = 0                    # pixels lost where a cell must stay the brush tile

    for col, row, si, k in palette_layout():
        cells = v.cells[(si, k)]
        for (cx, cy), cell in list(cells.items()):
            img = empty if cell is None else center if cell[0] == "center" else v.sprites[cell[1]]
            index = old.get((col + cx, row + cy))
            if index is None:
                assert cell is None, f"{v.name}: piece {si}/{k} draws into a cell the palette leaves empty"
            elif index == -1:
                stray += int((img != center).any(axis=2).sum())
                cells[(cx, cy)] = ("center",)
            else:
                assert slots[index] is None or np.array_equal(slots[index], img), (
                    f"{v.name}: cells sharing sprite {index} no longer look the same")
                slots[index] = img
                cells[(cx, cy)] = ("sprite", index)
    assert all(s is not None for s in slots), f"{v.name}: unused sprite slot"
    v.sprites = slots
    return stray


# ------------------------------------------------------------ sheet / io ---
def write_sheet(v):
    n = len(v.sprites)
    rows = (n + SHEET_COLS - 1) // SHEET_COLS
    sheet = np.zeros((rows * TILE, SHEET_COLS * TILE, 4), np.uint8)
    rects = []
    for i, img in enumerate(v.sprites):
        x, y = (i % SHEET_COLS) * TILE, (i // SHEET_COLS) * TILE
        sheet[y:y + TILE, x:x + TILE] = img
        rects.append({"name": f"Round_{v.name}_{i}", "x": x, "y": y})
    alpha = sheet[..., 3]
    assert not ((alpha > 0) & (alpha < 255)).any(), f"{v.name}: semi-transparent pixels"
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"Round_{v.name}.png")
    v.sheet = sheet             # saved by main() once the layout is verified
    opaque = sheet.reshape(-1, 4)
    colors = len(np.unique(opaque[opaque[:, 3] > 0], axis=0))
    return path, rects, colors


# ---------------------------------------------------------------- scenes ----
class Scene:
    """Cells of one tilemap layer for previews and seam checks."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.pieces = {}          # (x, y) -> (shape index, k, cx, cy)
        self.rule = set()         # brush cells

    def piece(self, si, k, x, y):
        w, h = Shape(*SHAPES[si]).dims(k)
        for cy in range(h):
            for cx in range(w):
                self.pieces[(x + cx, y + cy)] = (si, k, cx, cy)

    def fill(self, x0, y0, x1, y1):
        self.rule |= {(x, y) for y in range(y0, y1) for x in range(x0, x1)}


def scene_cells(scene, v):
    """(x, y) -> (image, depth or None). Pieces win over brush cells; brush
    masks treat pieces as their own, like SiblingRuleTile does."""
    placed = {}
    rule = set(scene.rule) - set(scene.pieces)
    for pos, (si, k, cx, cy) in scene.pieces.items():
        cell = v.cells[(si, k)][(cx, cy)]
        if cell is None:
            continue
        if cell[0] == "center":
            rule.add(pos)
        else:
            depth = cell_depth(v.depths[(si, k)], cx, cy) if v.kind == "road" else None
            placed[pos] = (v.sprites[cell[1]], depth)
    occupied = rule | set(placed)
    for (x, y) in rule:
        if v.kind != "road":
            placed[(x, y)] = (v.center, None)
            continue
        mask = 0
        for bit, dx, dy in road.CELLS:
            if (x + dx, y + dy) in occupied:
                mask |= bit
        mask = road.canonical(mask)
        placed[(x, y)] = (v.blob[mask], v.blob_depth[mask])
    return placed


def check_seams(placed, v, thresholds):
    """Worst disagreement (px) about where the road ends on a shared border,
    and the number of border-crossing bricks the two sides disagree on."""
    worst, bad_bricks, where = 0, 0, None
    span = range(M, M + TILE)
    brick = v.palette.get("style") == "brick"
    for (x, y), (_, da) in placed.items():
        right = placed.get((x + 1, y))
        if right is not None:
            db = right[1]
            n = sum(1 for i in span if (da[i][M + TILE] < 0) != (db[i][M] < 0))
            if n > worst:
                worst, where = n, ((x, y), (x + 1, y))
            if brick:
                for top in range(road.BRICK_H, TILE, 2 * road.BRICK_H):
                    if (road.brick_kept(da, TILE - road.BRICK_W // 2, top, thresholds) !=
                            road.brick_kept(db, -road.BRICK_W // 2, top, thresholds)):
                        bad_bricks += 1
        below = placed.get((x, y + 1))
        if below is not None:
            db = below[1]
            n = sum(1 for i in span if (da[M + TILE][i] < 0) != (db[M][i] < 0))
            if n > worst:
                worst, where = n, ((x, y), (x, y + 1))
    return worst, bad_bricks, where


def road_scene():
    """Plaza with R2 corners and a road joining it through a rounded T-junction,
    an S-curve of bends, a ring, a small circle and a 2-wide L turn."""
    s = Scene(22, 20)
    px, py = 1, 6                              # plaza 8 x 6
    s.fill(px, py, px + 8, py + 6)
    s.piece(1, 3, px, py)                      # top-left corner
    s.piece(1, 0, px + 6, py)                  # top-right
    s.piece(1, 1, px + 6, py + 4)              # bottom-right
    s.piece(1, 2, px, py + 4)                  # bottom-left
    s.fill(px + 4, 1, px + 5, py)              # road going up from the plaza
    s.piece(JUNCTIONS[0], 0, px + 3, py - 1)
    s.fill(11, 1, 14, 2)                       # S-curve
    s.piece(RINGS[0], 0, 14, 1)
    s.fill(15, 3, 16, 5)
    s.piece(RINGS[0], 2, 15, 5)
    s.fill(17, 6, 21, 7)
    for k in range(4):                         # ring and small circle
        ox, oy = QUARTER_OFFSET[k]
        s.piece(RINGS[0], k, 11 + 2 * ox, 8 + 2 * oy)
        s.piece(CIRCLES[0], k, 17 + ox, 9 + oy)
    s.fill(3, 14, 10, 16)                      # 2-wide L turn
    s.fill(1, 16, 3, 20)
    s.piece(CIRCLES[1], 3, 1, 14)
    s.piece(CORNERS[0], 1, 2, 15)
    return s


def palette_scene():
    s = Scene(40, 36)
    for col, row, si, k in palette_layout():
        s.piece(si, k, col, row)
    return s


def compose(layers, w, h, background):
    canvas = Image.new("RGBA", (w * TILE, h * TILE))
    for y in range(h):
        for x in range(w):
            canvas.paste(background, (x * TILE, y * TILE))
    for placed in layers:
        for (x, y), (img, _) in placed.items():
            if 0 <= x < w and 0 <= y < h:
                canvas.alpha_composite(Image.fromarray(img), (x * TILE, y * TILE))
    return canvas


def zoom(img, box, path):
    x0, y0, x1, y1 = (c * TILE for c in box)
    part = img.crop((x0, y0, x1, y1))
    part.resize((part.width * 2, part.height * 2), Image.NEAREST).save(path)


def write_previews(directory, variants):
    os.makedirs(directory, exist_ok=True)
    grass = Image.open(os.path.join(road.GRASS_DIR, "Tilemap_color2.png")).convert("RGBA").crop((64, 64, 128, 128))
    water = Image.new("RGBA", (TILE, TILE), (71, 171, 169, 255))
    by_name = {v.name: v for v in variants}
    for v in variants:
        brick = v.palette is not None and v.palette.get("style") == "brick"
        bg = grass if v.kind == "road" else water
        pal = palette_scene()
        layers = [scene_cells(pal, v)]
        if brick:
            under = Scene(pal.w, pal.h)
            under.fill(0, 0, pal.w, pal.h)
            layers.insert(0, scene_cells(under, by_name["Road_dirt"]))
        compose(layers, pal.w, pal.h, bg).save(os.path.join(directory, f"palette_{v.name}.png"))
        if v.kind == "road":
            sc = road_scene()
            layers = [scene_cells(sc, v)]
            if brick:
                layers.insert(0, scene_cells(road_scene(), by_name["Road_dirt"]))
            img = compose(layers, sc.w, sc.h, bg)
            img.save(os.path.join(directory, f"scene_{v.name}.png"))
            zoom(img, (0, 0, 11, 13), os.path.join(directory, f"zoom_plaza_{v.name}.png"))
            zoom(img, (10, 0, 22, 13), os.path.join(directory, f"zoom_curves_{v.name}.png"))
            zoom(img, (0, 13, 11, 20), os.path.join(directory, f"zoom_turn_{v.name}.png"))
        else:
            img = compose(layers, pal.w, pal.h, water)
            zoom(img, (0, 0, 14, 7), os.path.join(directory, f"zoom_circles_{v.name}.png"))
            zoom(img, (0, 7, 18, 14), os.path.join(directory, f"zoom_rings_{v.name}.png"))
            zoom(img, (0, 14, 24, 36), os.path.join(directory, f"zoom_corners_{v.name}.png"))


# ------------------------------------------------------------------- main ---
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", help="directory for preview images")
    parser.add_argument("--allow-layout-change", action="store_true",
                        help="accept a new sprite order (tile assets must be rebuilt)")
    args = parser.parse_args()

    ctx = road.build_context()
    variants = [build_road_variant(name, pal, ctx) for name, pal in road.PALETTES.items()]
    variants += [build_grass_variant(c) for c in GRASS_COLORS]

    frozen = {}
    if os.path.exists(MANIFEST) and not args.allow_layout_change:
        with open(MANIFEST, encoding="utf-8") as f:
            frozen = {e["name"]: e for e in json.load(f)["variants"]}
        for v in variants:
            if v.name in frozen:
                stray = freeze_layout(v, frozen[v.name])
                if stray:
                    print(f"{v.name}: {stray} px differ where a piece reuses the brush tile")

    if args.preview:
        write_previews(args.preview, variants)
        print(f"previews in {args.preview}")

    manifest = {"variants": []}
    sheets = []
    for v in variants:
        if v.kind == "road":
            for scene in (road_scene(),):   # palette pieces stand alone there, only real layouts are checked
                worst, bad, where = check_seams(scene_cells(scene, v), v, ctx["brick_thresholds"])
                assert worst <= 2 and bad == 0, f"{v.name}: seam mismatch {worst} px at {where}, {bad} bricks"
        path, rects, colors = write_sheet(v)
        sheets.append((v.sheet, path))
        entry = {"name": v.name, "kind": v.kind,
                 "sheet": os.path.relpath(path, ROOT).replace("\\", "/"),
                 "sprites": rects, "palette": palette_cells(v)}
        if v.kind == "road":
            entry["ruleTile"] = f"Assets/Prefabs/Level/TilePallete/{v.name}.asset"
        else:
            entry["centerTile"] = f"Assets/Prefabs/Level/TilePallete/Tilemap_color{v.color}_9.asset"
        manifest["variants"].append(entry)
        print(f"built {path}: {len(v.sprites)} tiles, {colors} colours")

    # The sprite order is baked into the tile assets and palette prefabs, so a
    # repaint must not change which cell maps to which sprite.
    if os.path.exists(MANIFEST) and not args.allow_layout_change:
        with open(MANIFEST, encoding="utf-8") as f:
            assert json.load(f) == manifest, (
                "sprite layout differs from round_manifest.json; the tile assets "
                "would point at wrong sprites (--allow-layout-change to accept)")
    for sheet, path in sheets:
        Image.fromarray(sheet).save(path)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=1)
    print(f"wrote {MANIFEST}")


if __name__ == "__main__":
    main()
