"""Units from the front and from behind in the pack's own language: whole pixels, a handful of its exact colours, thick ink.

The pack has side views only. The figures drawn here go through repaint.py's steps as more frames of their unit (views.py), so
the paint, the flat tones, the wobble and the ink are those of the side view. What the side shows is cut out of the pack's
frames (shield, sword, torch, fire, arcs of a blow, raised paws); only what it cannot show is drawn: a face, a back.

Coordinates are pixels of the unit's frame, angles are degrees clockwise. A look is a function (view, pose) -> Figure, the
poses of its clips come from its *_clips(view): as many frames as the side clip has, with the side's bob and squash.
"""
import functools
import os
from contextlib import contextmanager

import numpy as np
from PIL import Image, ImageDraw

import aseprite_io as A
import palette as C
import sheets as S
from shapes import pieces

HERE = os.path.dirname(os.path.abspath(__file__))
INK, SHADOW = "#161c2e", {"unit": ("#0f121a", 79), "beast": ("#161c2e", 69), "goblin": ("#161c2e", 80)}


def spline(points, n=8):
    """Closed smooth line through the points; a point given twice is a corner."""
    p, out = np.array(points, float), []
    for i in range(len(p)):
        a, b, c, d = (p[(i + j) % len(p)] for j in (-1, 0, 1, 2))
        if np.allclose(b, c):
            continue
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(v) for v in out]


def affine(pivot=(0, 0), dx=0, dy=0, angle=0, sx=1, sy=1):
    """3 x 3: scaled and turned around the pivot, then moved."""
    a, (px, py) = np.radians(angle), pivot
    turn = np.array([[np.cos(a) * sx, -np.sin(a) * sy], [np.sin(a) * sx, np.cos(a) * sy]])
    shift = np.array([px + dx, py + dy]) - turn @ [px, py]
    return np.vstack([np.column_stack([turn, shift]), [0, 0, 1]])


class Figure:
    def __init__(self, size):
        self.size, self.rgba, self.effect = size, np.zeros((size, size, 4), np.uint8), np.zeros((size, size), bool)
        self.at = np.eye(3)

    @contextmanager
    def move(self, *pivot, **how):
        """Everything drawn inside is moved: see affine()."""
        before, self.at = self.at, self.at @ affine(pivot or (0, 0), **how)
        yield
        self.at = before

    def _points(self, points):
        p = np.column_stack([np.array(points, float), np.ones(len(points))]) @ self.at.T
        return [((x + 0.5) * 4, (y + 0.5) * 4) for x, y, _ in p]

    def mask(self, points, smooth=True):
        im = Image.new("L", (self.size * 4,) * 2)
        ImageDraw.Draw(im).polygon(self._points(spline(points) if smooth else points), fill=255)
        return np.asarray(im.resize((self.size,) * 2, Image.BOX)) > 127

    def _set(self, mask, color, alpha=255):
        self.rgba[mask] = (*C.rgb(color), alpha)
        self.effect &= ~mask

    def shadow(self, kind, x, y, w, h):
        yy, xx = np.mgrid[:self.size, :self.size]
        self._set(((xx - x) / (w / 2)) ** 2 + ((yy - y) / (h / 2)) ** 2 <= 1, *SHADOW[kind])

    def part(self, points, color, ink=2, smooth=True):
        """A body part with its outline; returns the mask for paint()."""
        m = self.mask(points, smooth)
        wide, r = np.zeros_like(m), range(-ink, ink + 1)
        for dy in r:
            for dx in r:
                if dx * dx + dy * dy <= ink * ink + 0.5:
                    wide |= np.roll(m, (dy, dx), (0, 1))
        self._set(wide, INK)
        self._set(m, color)
        return m

    def paint(self, inside, points, color, smooth=True):
        self._set(inside & self.mask(points, smooth), color)

    def line(self, points, width=2, color=INK, inside=None):
        im = Image.new("L", (self.size * 4,) * 2)
        ImageDraw.Draw(im).line(self._points(points), fill=255, width=int(width * 4), joint="curve")
        m = np.asarray(im.resize((self.size,) * 2, Image.BOX)) > 110
        self._set(m if inside is None else m & inside, color)

    def put(self, piece, pivot, to=None, angle=0, flip=False, recolor=None, effect=False):
        """A piece of a pack frame (rgba with the rest empty): its pivot goes to the point `to` of the moved figure. Whole
        pixels when it is not turned, otherwise it is turned four times larger and sampled back. effect: the piece is an arc
        or fire, or the mask of its pixels that are."""
        x, y, _ = self.at @ [*(pivot if to is None else to), 1]
        x, y = round(x), round(y)
        if recolor:
            piece = piece.copy()
            for a, b in recolor.items():
                piece[(piece[..., :3] == C.rgb(a)).all(-1), :3] = C.rgb(b)
        big, k = (piece, 1) if not angle else (_larger(piece.tobytes(), piece.shape), 4)
        yy, xx = np.mgrid[:self.size, :self.size].astype(float)
        u, v, a = xx - x, yy - y, np.radians(-angle)
        u, v = np.cos(a) * u - np.sin(a) * v, np.sin(a) * u + np.cos(a) * v
        sx = np.floor(((-u if flip else u) + pivot[0] + 0.5) * k).astype(int)
        sy = np.floor((v + pivot[1] + 0.5) * k).astype(int)
        good = (sx >= 0) & (sy >= 0) & (sx < big.shape[1]) & (sy < big.shape[0])
        got, light = np.zeros_like(self.rgba), np.zeros_like(self.effect)
        got[good] = big[sy[good], sx[good]]
        light[good] = effect if isinstance(effect, bool) else effect[sy[good] // k, sx[good] // k]
        m = got[..., 3] == 255
        self.rgba[m], self.effect[m] = got[m], light[m]


@functools.lru_cache(256)
def _larger(data, shape):
    """A piece four times larger with smooth diagonals, still in its exact colours."""
    rgba = np.frombuffer(data, np.uint8).reshape(shape)
    colors, index = np.unique(rgba.reshape(-1, 4), axis=0, return_inverse=True)
    return colors[S.scale2x(S.scale2x(index.reshape(shape[:2])))]


def _number(rgba):
    return (rgba.astype(np.int64) * [1 << 24, 1 << 16, 1 << 8, 1]).sum(-1)


def rim(piece, ink=2):
    """A piece with its holes of ink filled and an outline around it."""
    m, r = piece[..., 3] > 0, range(-ink, ink + 1)
    wide = np.any([np.roll(m, (y, x), (0, 1)) for y in r for x in r if x * x + y * y <= ink * ink + 0.5], 0)
    out = piece.copy()
    out[wide & ~m] = (*C.rgb(INK), 255)
    return out


def whole(piece):
    """A lump without the notches that fingers left in it: its convex outline filled with the nearest colours."""
    y, x = np.nonzero(piece[..., 3])
    points = sorted({(int(a), int(b)) for a, b in zip(x, y)})
    hull = []
    for run in (points, points[::-1]):
        part = []
        for c in run:
            while len(part) > 1 and (part[-1][0] - part[-2][0]) * (c[1] - part[-2][1]) <= (part[-1][1] - part[-2][1]) * (c[0] - part[-2][0]):
                part.pop()
            part.append(c)
        hull += part[:-1]
    im = Image.new("L", piece.shape[1::-1])
    ImageDraw.Draw(im).polygon(hull, fill=255)
    want, out = np.asarray(im) > 0, piece.copy()
    while (want & (out[..., 3] == 0)).any():
        for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            near = np.roll(out, step, (0, 1))
            fill = want & (out[..., 3] == 0) & (near[..., 3] > 0)
            out[fill] = near[fill]
    return out


def middle(piece):
    """Centre of a piece: its pivot."""
    y, x = np.nonzero(piece[..., 3])
    return (x.min() + x.max()) / 2, (y.min() + y.max()) / 2


def cut(frame, area):
    """The part of a frame inside the polygon."""
    m = Figure(len(frame)).mask(area, False) & (frame[..., 3] == 255)
    return np.where(m[..., None], frame, 0).astype(np.uint8)


@functools.cache
def side(name):
    """All side frames of a look: (pictures, masks of fire and arcs)."""
    import repaint as R
    roots, sprites = R.manifest()
    entry = sprites[name]
    if "aseprite" in entry:
        frames = A.read(R.original(R.expand(entry["aseprite"], roots))).frames
    else:
        frames = [f for s, _ in R.clip_files(entry, roots) for f in R.cells(S.load(R.original(s)), *entry["frame"])]
    frames = [np.asarray(f) for f in frames]
    effects = [R.effect_of(entry, f, i) for i, f in enumerate(frames)]
    return frames, [np.zeros(f.shape[:2], bool) if e is None else np.asarray(e) > 0 for f, e in zip(frames, effects)]


def arc(name, n):
    """The arc or the fire of a side frame."""
    frames, effects = side(name)
    return np.where(effects[n][..., None], frames[n], 0).astype(np.uint8)


def thing(name, n, area, colors=None, lump=False):
    """A piece of a side frame without fire and arcs. colors: only these pack colours of it, with an outline of its own.
    lump: whole() before that."""
    frames, effects = side(name)
    part = cut(np.where(effects[n][..., None], 0, frames[n]).astype(np.uint8), area)
    if colors:
        part[~np.isin(_number(part), [_number(np.array([*C.rgb(c), 255])) for c in colors.split()])] = 0
        return rim(whole(part) if lump else part)
    y, x = max(pieces(part[..., 3] == 255), key=lambda p: len(p[0]))                     # no crumbs of what was next to it
    out = np.zeros_like(part)
    out[y, x] = part[y, x]
    return out


def bits(name, n, area):
    """Everything of a side frame inside the polygon, crumbs too: chains, things in the air."""
    frames, effects = side(name)
    return cut(np.where(effects[n][..., None], 0, frames[n]).astype(np.uint8), area)


# ---------------------------------------------------------------- paladin: the yellow knight of the pack with a hammer and a cape
# The pack's yellow units have the same pixels as the blue ones, only these colours differ.
GOLD = {"#485884": "#886049", "#4697ac": "#dcaa46", "#9cbeaa": "#d5cc45", "#a2beaf": "#d5cc45", "#d4edc2": "#fffaba", "#688c8a": "#ac9256"}


@functools.cache
def hammer():
    """Upright, held at (95, 95)."""
    f = Figure(192)
    light, steel, shade, gold, bright, brown = "#d4edc2", "#9cbeaa", "#688c8a", "#dcaa46", "#fffaba", "#886049"
    m = f.part([(93, 66), (97, 66), (97, 102), (93, 102)], "#b48150", smooth=False)
    f.paint(m, [(95.6, 60), (99, 60), (99, 110), (95.6, 110)], "#866353", False)
    for y in (87, 90.4):                                                                 # the wrapped grip
        f.paint(m, [(92, y), (98, y - 1.6), (98, y - 0.4), (92, y + 1.2)], "#654848", False)
    m = f.part([(92.4, 101), (97.6, 101), (98.4, 104), (95, 106), (91.6, 104)], gold)
    f.paint(m, [(91, 100), (94.4, 100), (94.4, 104), (91, 104)], bright, False)
    m = f.part([(82, 52), (87, 51), (89, 53), (101, 53), (103, 51), (108, 52), (109, 60), (108, 68), (103, 69), (101, 67), (89, 67), (87, 69), (82, 68), (81, 60)], steel)
    f.paint(m, [(78, 46), (112, 46), (112, 56.4), (78, 56.4)], light, False)
    f.paint(m, [(78, 64), (112, 64), (112, 72), (78, 72)], shade, False)
    for x in (87.6, 102.4):                                                              # the edge of the striking faces
        f.line([(x, 53.6), (x, 66.4)], 1.2, shade, m)
    m = f.part([(91.6, 50), (98.4, 50), (98.4, 70), (91.6, 70)], gold, 1, False)
    f.paint(m, [(91, 49), (94, 49), (94, 71), (91, 71)], bright, False)
    f.paint(m, [(97, 49), (99.4, 49), (99.4, 71), (97, 71)], brown, False)
    return f.rgba


def _fist(f, x, y):
    f.part([(x - 3, y - 2), (x, y - 3.4), (x + 3, y - 2), (x + 3.4, y + 1), (x + 1, y + 3.4), (x - 2, y + 3), (x - 3.4, y + 1)], "#c8a876")


def _cape(f, view, swing=0, up=0, slim=0):
    """swing: the hem goes so far to the right, up: so far up, slim: so much narrower at each side. It lies close to the body: from
    the front only its edges show, from the side (behind a figure that looks right) it peeps out from behind the shield."""
    deep, sky = "#485884", "#4697ac"

    def h(*points):
        """The lower a point, the more it moves."""
        return [(95 + (x - 95) * (1 - slim / 28 * low) + swing * low, y - up * low) for x, y, low in ((x, y, max(y - 92, 0) / 32) for x, y in points)]
    if view == "down":
        m = f.part(h((82, 98), (108, 98), (117, 101), (121, 109), (123, 122), (123, 122), (117, 126), (112, 122), (109, 117), (81, 117), (78, 122), (73, 126), (67, 122), (67, 122), (69, 109), (73, 101)), deep)
        f.paint(m, h((113, 99), (118, 102), (121, 110), (123, 121), (118, 125), (117, 112)), sky)
    elif view == "up":
        m = f.part(h((76, 99), (82, 101), (95, 102.6), (108, 101), (114, 99), (118, 108), (120, 117), (122, 126), (122, 126), (115, 128), (108, 125.6), (101, 129), (95, 126.6), (88, 129), (82, 125.6), (75, 128), (68, 126), (68, 126), (70, 117), (72, 108)), deep)
        for a, b, c in ((79, 73, 2.4), (89, 86, 2.2), (101, 104, 2.4), (111, 117, 2)):             # folds
            f.paint(m, h((a - 1, 107), (a + 1, 107), (b + c, 120), (b + c, 131), (b - c, 131), (b - c, 120)), sky)
        f.paint(m, [(70, 95), (82, 101), (95, 102.6), (108, 101), (120, 95), (120, 103), (108, 105.6), (95, 107), (82, 105.6), (70, 103)], GOLD["#4697ac"])
    else:
        m = f.part(h((84, 94), (76, 91), (69, 93), (63, 99), (59, 107), (56, 115), (53, 123), (53, 123), (58, 126), (63, 123), (69, 126), (76, 120), (92, 112)), deep)
        f.paint(m, h((80, 92), (70, 93), (65, 100), (61, 109), (58, 117), (56, 123), (59, 124), (63, 114), (67, 104), (74, 96)), sky)
    return m


# ---------------------------------------------------------------- knight
SHIELD = [(60, 87), (66, 86), (71, 90), (75, 94), (82, 96), (92.4, 96), (92.4, 124), (80, 134), (74, 134), (60, 116)]
BACK_OF_SHIELD = [(61, 80), (77, 79), (83, 82), (83, 101), (80, 114.4), (76, 114.6), (75, 116.6), (66, 117.5), (61, 115)]
SWORD = [(146, 64), (132, 66), (121, 82), (115, 99), (111, 101), (111, 124), (123, 124), (126, 118), (138, 118), (138, 104), (146, 84)]
FIST = (118, 113)


def knight(view, dy=0, sq=1, lean=0, lag=0, head=0, feet=(0, 0), sword=(0, 0, 0), shield=(0, 0, 0), behind=False, blow=None, cape=None):
    """sword, shield: (dx, dy, angle) from their usual place. behind: the sword is behind the head. blow: (side frame, angle).
    cape: the paladin, how far the hem of his cape swings aside and up; he has a hammer and the gold cloth."""
    armed = cape is not None
    f, tint = Figure(192), GOLD if armed else {}
    dark, blue, cream, tan = "#485884", "#4697ac", "#efe1ab", "#c8a876"
    gown, trim = tint.get(dark, dark), tint.get(blue, blue)
    down = view == "down"
    s = 1 if down else -1
    fist = (95 + s * 24, 113)
    f.shadow("unit", 95, 126, 42, 17)

    def blade():
        with f.move(dx=sword[0], dy=sword[1] + dy):
            if armed:
                f.put(hammer(), (95, 95), fist, s * 26 + sword[2], flip=not down)
                f.part([(fist[0] - s * 5 + a, fist[1] + 3 + b) for a, b in ((-3, -2), (0, -3), (3, -2), (3, 2), (0, 3), (-3, 2))], gown)
                _fist(f, *fist)
            else:
                f.put(thing("Warrior", 0, SWORD), FIST, fist, sword[2], flip=not down)

    def strokes():
        if blow:
            f.put(arc("Warrior", blow[0]), (95, 95), (95, 97), blow[1], recolor=tint, effect=True)
    if not down:
        strokes()
    if behind:
        blade()
    if armed and down:
        with f.move(95, 104, dy=dy):
            _cape(f, view, *cape)
    for x, up in zip((88, 102), feet):                                                   # feet: stubs of ink
        f.part([(x - 2, 118 - up), (x + 2, 118 - up), (x + 2, 126 - up), (x - 2, 126 - up)], INK, 1)
    with f.move(95, 124, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if not down:
            with f.move(dx=shield[0], dy=shield[1]):
                f.put(thing("Warrior", 17, BACK_OF_SHIELD), (71, 99), (122, 103), shield[2], flip=True, recolor=tint)
        trunk = f.part([(80, 104), (110, 104), (112, 113), (110, 121), (95, 122), (80, 121), (78, 113)], gown)
        f.paint(trunk, [(78, 106), (95, 112), (112, 106), (112, 110), (95, 116), (78, 110)], trim)
        with f.move(95, 104, dy=head):
            if down:
                helmet = f.part([(83, 70), (95, 67), (107, 70), (112, 84), (114, 97), (106, 104), (95, 108), (95, 108), (84, 104), (76, 97), (78, 84)], cream)
                f.paint(helmet, [(74, 74), (84, 74), (83, 91), (74, 91)], tan, False)
                f.paint(helmet, [(74, 93), (80, 93), (92, 98), (92, 112), (74, 112)], tan, False)
                f.paint(helmet, [(116, 93), (110, 93), (98, 98), (98, 112), (116, 112)], tan, False)
                f.paint(helmet, [(80, 66), (110, 66), (110, 73), (95, 76), (80, 73)], tan)
                f.line([(81, 75), (91, 77)], 2)
                f.line([(109, 75), (101, 77)], 2)
                f.line([(95, 79), (95, 103)], 3.6)                                       # the cross of the visor
                f.paint(helmet, [(82, 88), (95, 86), (108, 88), (108, 90), (97, 94), (93, 94), (82, 90)], INK, False)
                with f.move(95, 73, angle=lag):
                    f.part([(84, 57), (76, 58), (71, 64), (71, 72), (76, 77), (82, 75), (85, 68)], dark)
                    f.line([(79, 64), (80, 69), (77, 71)], 2)
                    m = f.part([(83, 66), (80, 58), (85, 51), (94, 49), (103, 51), (108, 58), (106, 66), (102, 72), (97, 75), (93, 73), (90, 69)], dark)
                    f.paint(m, [(85, 61), (88, 54), (96, 51), (94, 59), (97, 70), (91, 67)], blue)
                    f.paint(m, [(99, 53), (105, 57), (104, 65), (101, 69), (102, 61)], blue)
            else:
                helmet = f.part([(83, 70), (95, 67), (107, 70), (112, 84), (114, 99), (106, 105), (95, 107), (84, 105), (76, 99), (78, 84)], cream)
                f.paint(helmet, [(74, 66), (86, 66), (84, 90), (86, 110), (74, 110)], tan, False)
                f.paint(helmet, [(110, 74), (116, 74), (116, 110), (109, 110), (111, 92)], tan, False)
                f.paint(helmet, [(74, 100), (95, 102), (116, 100), (116, 110), (74, 110)], tan)
                f.line([(79, 97), (95, 101), (111, 97)], 1.2, tan, helmet)
                with f.move(95, 62, angle=lag):                                          # a bush of feathers that falls down the back
                    m = f.part([(84, 67), (80, 59), (84, 52), (94, 48), (105, 51), (110, 59), (107, 69), (109, 78), (113, 84), (113, 84), (107, 84),
                                (104, 81), (103, 86), (100, 92), (100, 92), (96, 87), (95, 82), (91, 85), (85, 86), (85, 86), (87, 79), (87, 73)], dark)
                    f.paint(m, [(84, 60), (89, 53), (95, 51), (92, 59), (93, 70), (90, 80), (89, 70)], blue)
                    f.paint(m, [(97, 52), (101, 53), (99, 62), (101, 74), (100, 86), (96, 76), (95, 62)], blue)
                    f.paint(m, [(104, 54), (107, 59), (104, 67), (106, 78), (102, 70), (102, 60)], blue)
        if armed and not down:
            _cape(f, view, *cape)
        if down:
            with f.move(dx=shield[0], dy=shield[1]):
                f.put(thing("Warrior", 0, SHIELD), (76, 110), (75, 110), shield[2], recolor=tint)
    if down:
        strokes()
    if not behind:
        blade()
    return f


def unit_idle(depth, high, steps=(0, 0, 1, 3, 4, 4, 2, 1)):
    """Breathing of the side clip: the figure sinks by these pixels."""
    return [dict(sq=1 - v * depth / 4 / high, lag=-v * 0.8) for v in steps]


def unit_run(**more):
    """Two steps: on the ground low and wide, in the air high and slim, swaying to the standing foot."""
    return [dict(dy=dy, sq=sq, lean=lean, lag=lag, feet=feet) for dy, sq, lean, lag, feet in (
        (1, 0.94, 0, 5, (0, 0)), (-5, 1.02, 3, -5, (6, 1)), (-4, 1.03, 3, -2, (3, 3)),
        (1, 0.94, 0, 5, (0, 0)), (-5, 1.02, -3, -5, (1, 6)), (-4, 1.03, -3, -2, (3, 3)))]


def knight_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(p, sword=(0, v * 0.7, 0), shield=(0, v * 0.2, 0)) for p, v in zip(unit_idle(4, 75), (0, 0, 1, 3, 4, 4, 2, 1))]
    run = [dict(p, sword=(0, d, a * s), shield=(0, d / 2, 0)) for p, d, a in zip(unit_run(), (2, -1, 0, 2, -1, 0), (4, -3, 0, 4, -3, 0))]
    if down:
        attack = [dict(sword=(-5, -26, -52), behind=True, lag=4, shield=(0, 2, 0)),
                  dict(sword=(-6, -32, -62), behind=True, dy=-1, sq=1.03, lean=3, lag=8, shield=(0, 2, 0)),
                  dict(sword=(-42, -8, -92), dy=3, sq=0.95, lean=-4, lag=-8, blow=(16, 60), shield=(-4, 0, 0)),
                  dict(sword=(-42, -4, -96), dy=3, sq=0.93, lean=-3, lag=-4, blow=(17, 60), shield=(-4, 0, 0))]
        guard = dict(shield=(19, -6, 8), sword=(1, -20, -50), behind=True)
    else:
        attack = [dict(sword=(-2, 2, -50), lag=-4), dict(sword=(-4, 3, -60), dy=1, sq=0.97, lean=-3, lag=-8),
                  dict(sword=(44, -24, 82), behind=True, dy=-4, sq=1.04, lean=5, lag=10, blow=(16, -125)),
                  dict(sword=(44, -21, 88), behind=True, dy=-2, sq=1.0, lean=4, lag=5, blow=(17, -125))]
        guard = dict(shield=(-8, -14, -4), sword=(7, -16, 14), behind=True)
    guard = [dict(guard, sq=1 - v / 100, lag=v, shield=(guard["shield"][0], guard["shield"][1] + v / 2, guard["shield"][2])) for v in (0, 1, 2, 3, 2, 1)]
    return {"Idle": idle, "Run": run, "Attack": attack, "Guard": guard}


# Frames of the pack's side clips for the paladin: where the hammer is held, its angle, whether it is behind the body, how the
# body stands against the first frame, how the hem of the cape swings.
_IDLE = [((119, 114), 25, False, (0, 0), (2, 0)), ((119, 114), 25, False, (0, 1), (2.5, 0)), ((119, 115), 25, False, (0, 3), (3, 0)),
         ((120, 116), 23, False, (0, 4), (2, 1)), ((121, 117), 23, False, (0, 4), (1.5, 1)), ((121, 118), 25, False, (0, 3), (1, 1)),
         ((119, 116), 27, False, (0, 1), (1, 0)), ((119, 115), 26, False, (0, 0), (1.5, 0))]
_RUN = [((116, 119), 25, False, (0, 2), (1, 1)), ((117, 110), 20, False, (2, -3), (2.5, 2)), ((117, 114), 21, False, (1, -1), (2.5, 4)),
        ((116, 118), 25, False, (0, 2), (1, 1)), ((119, 113), 33, False, (-2, -2), (-3, 3)), ((118, 116), 29, False, (-2, 0), (-2, 4))]
_BLOWS = [((114, 89), -6, True, (-2, -1), (1, 0)), ((113, 80), -20, True, (-4, -2), (3, 1)), ((90, 118), -105, False, (7, 4), (-5, 7)),
          ((90, 118), -108, False, (8, 3), (-2, 3)), ((85, 115), -66, False, (7, 0), (1, 0)), ((80, 110), -54, False, (6, -2), (2, 1)),
          ((121, 99), -8, False, (-6, 2), (-1, 5)), ((121, 99), -12, False, (-6, 2), (0, 2))]
_GUARD = [((105, 88), -10, True, (-7, 7 + v), (5, v)) for v in (0, 1, 2, 1, 1, 0)]
PALADIN_SIDE = {"Idle": _IDLE, "Run": _RUN, "Attack1": _BLOWS[:4], "Attack2": _BLOWS[4:], "Guard": _GUARD}
HILTS = {16: (79, 110), 17: (79, 110), 18: (73, 103), 19: (67, 98)}                      # corner of the guard where it lies on the body
BLADES = {14: [(80, 30), (130, 30), (130, 90), (80, 90)], 15: [(70, 30), (130, 30), (130, 90), (70, 90)],
          16: [(30, 100), (92, 100), (92, 123), (74, 127), (57, 130), (51, 138), (30, 138)], 20: [(96, 50), (124, 50), (124, 100), (96, 100)]}    # of it in the arcs: gone
SHIELD_BEHIND = {18: (17, BACK_OF_SHIELD, (71, 99), (70, 102), 24), 19: (0, SHIELD, (76, 110), (72, 105), 26)}    # the blade hides it: taken from another frame


def _spread(mask, r):
    q = range(-r, r + 1)
    return np.any([np.roll(mask, (y, x), (0, 1)) for y in q for x in q if x * x + y * y <= r * r + 0.5], 0)


@functools.cache
def unarmed(n):
    """A side frame of the pack's knight without shadow, sword, arcs and the hand that holds it, his outline closed again."""
    frames, effects = side("Warrior")
    out = np.where(effects[n][..., None] | (frames[n][..., 3:] < 255), 0, frames[n]).astype(np.uint8)

    def of(*colors):
        return (out[..., 3] == 255) & np.any([(out[..., :3] == C.rgb(c)).all(-1) for c in colors], 0)
    line, gone = of(INK), of("#d4edc2", "#9cbeaa", "#688c8a", "#a2beaf")
    for ys, xs in pieces(of("#485884", "#4697ac")):
        corner = xs.min(), ys.min()
        if (25 <= len(ys) <= 70 and corner[0] >= 101) or corner == HILTS.get(n) or (len(ys) < 8 and corner[0] > 82):
            gone[ys, xs] = True
    if n < 14:                                                                           # raised hands stay: they hold the handle
        for ys, xs in pieces(of("#485884", "#4697ac", "#c8a876", "#efe1ab")):
            if len(ys) < 20 and xs.min() > 108:
                gone[ys, xs] = True
    if n in SHIELD_BEHIND:
        gone |= of("#485884", "#4697ac", "#41425b", "#c8a876", "#efe1ab", "#ffffff") & Figure(192).mask(
            [(40, 78), (76, 78), (82, 84), (84, 99), (82, 106), (80, 122), (40, 130)] if n == 18 else
            [(40, 78), (74, 78), (90, 97), (88, 106), (78, 107), (82, 122), (40, 130)], False)
    if n in (20, 21):                                                                    # the blade stood close to the helmet
        gone |= Figure(192).mask([(99, 68), (123, 68), (123, 92), (109, 92), (104, 84)], False) & ~of("#c8a876", "#efe1ab", "#485884")
    gone |= line & _spread(gone, 3)
    out[gone] = 0
    rest = (out[..., 3] == 255) & ~line
    out[_spread(rest, 2) & gone] = (*C.rgb(INK), 255)
    for ys, xs in pieces(out[..., 3] == 255):
        if len(ys) < 60 and xs.mean() < 104:                                             # crumbs of the blade's outline
            out[ys, xs] = 0
    return out


def paladin(view, n=None, at=None, angle=0, behind=False, body=(0, 0), cape=(0, 0), **pose):
    """The side frames: the pack's knight number n in gold cloth, the hammer instead of the sword, the cape behind him."""
    if view != "side":
        return knight(view, behind=behind, cape=cape, **pose)
    f, rgba, frame = Figure(192), unarmed(n), side("Warrior")[0][n]
    if n in (16, 17):                                                                    # the arc has eaten a part of the shadow
        f.shadow("unit", 99, 127.5, 43, 17)
    else:
        f.rgba[(frame[..., 3] > 0) & (frame[..., 3] < 255)] = (*C.rgb(SHADOW["unit"][0]), SHADOW["unit"][1])
    with f.move(*body):
        _cape(f, view, *cape)
    blue, solid, cloth = f.rgba[..., 2] > 100, rgba[..., 3] == 255, rgba.copy()
    for ys, xs in pieces(solid & np.isin(_number(rgba), [_number(np.array([*C.rgb(c), 255])) for c in ("#485884", "#4697ac")])):
        if ys.min() >= 77 or xs.min() > 100:                                             # not the plume, that stays blue
            for a, b in GOLD.items():
                m = (rgba[ys, xs, :3] == C.rgb(a)).all(-1)
                cloth[ys[m], xs[m], :3] = C.rgb(b)
    if behind:
        f.put(hammer(), (95, 95), at, angle)
    if n in SHIELD_BEHIND:
        number, area, pivot, place, turn = SHIELD_BEHIND[n]
        f.put(thing("Warrior", number, area), pivot, place, turn, recolor=GOLD)
    f.rgba[solid] = cloth[solid]
    light = arc("Warrior", n)
    if n in BLADES:
        light[f.mask(BLADES[n], False)] = 0
    for ys, xs in pieces(light[..., 3] > 0):
        if len(ys) < 4:
            light[ys, xs] = 0
    f.put(light, (0, 0), recolor=GOLD, effect=True)
    if not behind:
        x, y = at
        if n < 14:
            f.part([(x - 8, y), (x - 5, y - 1), (x - 2, y + 1), (x - 2, y + 4), (x - 5, y + 5), (x - 8, y + 4)], GOLD["#485884"])
        f.put(hammer(), (95, 95), at, angle)
        _fist(f, x, y)
    for ys, xs in pieces(blue & ~solid & np.isin(_number(f.rgba), [_number(np.array([*C.rgb(c), 255])) for c in ("#485884", "#4697ac")])):
        if len(ys) < 24:                                                                 # a crumb of the cape between helmet and shield
            f.rgba[ys, xs] = (*C.rgb(INK), 255)
    for ys, xs in pieces(f.rgba[..., 3] < 255):
        if len(ys) < 24 and not f.effect[ys.min() - 1:ys.max() + 2, xs.min() - 1:xs.max() + 2].any():      # holes between shield and handle
            f.rgba[ys, xs] = (*C.rgb(INK), 255)
    return f


def paladin_clips(view):
    if view != "side":
        sway = {"Idle": [(0, 0), (0.5, 0), (1, 0), (1, 1), (0.5, 1), (0, 1), (-1, 0), (-0.5, 0)], "Run": [(-2, 1), (-1, 3), (1, 4), (2, 1), (1, 3), (-1, 4)],
                "Attack": [(0, 0, 3), (1, 1, 3), (2, 5, 4), (1, 2, 4)] if view == "down" else [(-1, 0), (-1, 1), (-1, 4), (0, 2)], "Guard": [(0, v / 2, 4 if view == "down" else 0) for v in (0, 1, 2, 3, 2, 1)]}
        clips = {clip: [dict(pose, cape=cape) for pose, cape in zip(poses, sway[clip])] for clip, poses in knight_clips(view).items()}
        if view == "down":                                                               # the head of a hammer is wide: beside the head, not behind it
            for pose, place in zip(clips["Attack"] + clips["Guard"], ((1, -28, -22), (0, -34, -34))):
                pose["sword"] = place
            for pose in clips["Guard"]:
                pose["sword"] = (2, -22, -28)
        return clips
    n, clips = 0, {}
    for clip, poses in PALADIN_SIDE.items():
        clips[clip] = [dict(n=n + i, at=at, angle=angle, behind=behind, body=body, cape=cape) for i, (at, angle, behind, body, cape) in enumerate(poses)]
        n += len(poses)
    return clips


def paladin_portrait():
    """For windows: the pack's yellow knight. Helmet and plume in the colours of the knight's portrait (Avatars_21), so that
    they get its paint; the plate behind them is golden."""
    import repaint as R
    f, (roots, _) = Figure(256), R.manifest()
    knight = S.load(R.original(R.expand("{pack}/UI Elements/UI Elements/Human Avatars/Avatars_11.png", roots)))
    f.put(knight, (0, 0), recolor={"#dcaa46": "#5e6f86", "#886049": "#434055",                            # plume
                                   "#bbb552": "#dcaa46", "#e6e195": "#fffaba", "#a78f62": "#ac9256", "#6f5a48": "#866353"})
    return f.rgba


# ---------------------------------------------------------------- town worker
# (side frame, its area, the fist in it, whether the side shows it in the near hand)
TOOLS = {"Axe": (42, [(50, 97), (74.4, 97), (74.4, 108), (82, 112), (82, 126), (50, 126)], (70, 114), True),
         "Pickaxe": (66, [(50, 90), (74.4, 90), (74.4, 102), (80.4, 104), (80.4, 117), (62, 122), (50, 122)], (69, 109), True),
         "Hammer": (57, [(119, 86), (146, 86), (146, 118), (119, 118)], (126, 109), False),
         "Knife": (60, [(122, 94), (142, 94), (142, 116), (122, 116)], (127, 109), False)}
SLASH = {26: [(110, 118), (131, 118), (131, 141), (110, 141)], 27: [(110.6, 112), (129, 112), (129, 138), (110.6, 138)]}   # hand and knife in a blow
LUMP, GLINT = [(104, 92), (134, 92), (134, 125), (104, 125)], (3, 3, 3, 3, 4, 5)            # the glint runs over a lump as in the side clip
LUMPS = {"Gold": (47, "#e9f044 #fbffa8 #cea554 #ac7a58 #ffffff"), "Crystal": (83, "#5cd0f4 #aaecfc #3898d6 #2664a8 #e2fcff"),
         "Stone": (89, "#9da0a7 #bec2ca #727480 #474c52 #dce0e6")}
LOG = [(78, 70), (130, 70), (130, 98), (113.4, 98), (113.4, 94), (90, 94), (90, 98), (78, 98)]
BOOKS = [(110, 101.6), (130.4, 101.6), (130.4, 115), (128, 116), (128, 122.4), (110, 122.4)]


def _load(f, name, i, x, y):
    """What a worker carries, its middle at a point."""
    if name == "Wood":
        piece = thing("Pawn", 74, LOG, "#b48150 #866353 #654848 #dab570 #c8a876")
    elif name == "Books":
        piece = thing("Pawn", 82, BOOKS)
    else:
        first, colors = LUMPS[name]
        piece = thing("Pawn", first + GLINT[i], LUMP, colors, lump=True)
    f.put(piece, middle(piece), (x, y))


def pawn(view, dy=0, sq=1, lean=0, lag=0, feet=(0, 0), hands=((0, 0), (0, 0)), tool=None, load=None, shout=False, blow=None):
    """tool: (name, dx, dy, angle) in one hand. load: (name, number in the clip, dy) in both. blow: (side frame, angle): the
    hand with the knife and its arc as they are there, turned around the body."""
    f = Figure(192)
    hood, shade, glint, dark, hair = "#977b6b", "#5e5455", "#ada081", "#485884", "#474144"
    cream, tan, blue = "#efe1ab", "#c8a876", "#4697ac"
    if tool or blow:
        number, area, fist, near = TOOLS[tool[0] if tool else "Knife"]
        side_of_tool = (-1 if near else 1) * (1 if view == "down" else -1)               # the near hand is the right one
    f.shadow("unit", 96, 126, 39, 15)

    def hand(x, y):
        f.part([(x - 2, y - 4), (x + 2, y - 4), (x + 3, y), (x + 1, y + 4), (x - 2, y + 4), (x - 3, y)], tan)
    if load and load[0] != "Wood" and view == "up":                                     # seen past the body
        with f.move(96, 124, dy=dy + load[2], angle=lean):
            _load(f, load[0], load[1], 118, 109)
            hand(129, 115)

    def held():
        if tool:
            with f.move(dx=tool[1], dy=tool[2] + dy):
                f.put(thing("Pawn", number, area), fist, (96 + side_of_tool * 24, 114), tool[3], flip=view == "up")

    def strokes():
        if blow:
            how = dict(pivot=(96, 108), to=(96, 97 if view == "down" else 88), angle=blow[1], flip=view == "up")
            f.put(thing("Pawn", blow[0], SLASH[blow[0]]), **how)
            f.put(arc("Pawn", blow[0]), **how, effect=True)
    if view == "up":
        strokes()
    for x, up in zip((89, 103), feet):
        f.part([(x - 1, 119 - up), (x + 1, 119 - up), (x + 3, 126 - up), (x - 3, 126 - up)], INK, 1, False)
    with f.move(96, 124, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        trunk = f.part([(84, 108), (108, 108), (111, 114), (106, 120), (96, 121), (86, 120), (81, 114)], dark)
        f.paint(trunk, [(87, 112), (105, 112), (103, 116), (89, 116)], blue)
        for s, (hx, hy) in zip((-1, 1), hands):
            if load or (tool or blow) and s == side_of_tool:
                continue
            with f.move(96 + s * 19, 115, dx=hx, dy=hy, angle=s * -18):
                f.part([(96 + s * 19 - 2, 111), (96 + s * 19 + 2, 111), (96 + s * 19 + 3, 115), (96 + s * 19 + 1, 119), (96 + s * 19 - 2, 119), (96 + s * 19 - 3, 115)], tan)
        with f.move(96, 108, angle=lag * 0.6):
            down = view == "down"
            for s in (-1, 1):                                                            # dark hair looks out at the sides
                x = 96 + s * 20
                f.part([(x - 4, 96), (x + 4, 96), (x + s * 7, 103), (x + s * 7, 103), (x + s * 3, 104), (x + s * 4, 109), (x + s * 4, 109), (x - s * 5, 107)], hair)
            if not down:
                f.part([(80, 98), (112, 98), (113, 106), (108, 111), (103, 109), (96, 112), (89, 109), (84, 111), (79, 106)], hair)
            s = 1 if down else -1                                                        # the soft top hangs to the back of the side view
            X = lambda points: [(96 + s * (x - 96), y) for x, y in points]
            for e in (-1, 1) if down else ():                                            # flaps over the ears
                flap = f.part([(96 + e * 12, 90), (96 + e * 21, 88), (96 + e * 23, 98), (96 + e * 20, 109), (96 + e * 15, 112), (96 + e * 12, 106)], shade)
                f.paint(flap, [(96 + e * 16, 88), (96 + e * 24, 88), (96 + e * 21, 106), (96 + e * 18, 106)], hood)
            if down:
                face = f.part([(84, 92), (96, 89), (108, 92), (110, 100), (106, 108), (96, 110), (86, 108), (82, 100)], cream)
                f.paint(face, [(78, 86), (114, 86), (114, 96), (104, 94.5), (88, 96), (85, 110), (78, 110)], tan, False)
            crown = X([(79, 72), (79, 72), (82, 65), (91, 62), (98, 64), (103, 70), (111, 73), (117, 81), (120, 91), (120, 95), (112, 95), (104, 92), (96, 91), (88, 92),
                       (80, 95), (72, 95), (72, 91), (77, 85), (75, 79), (75, 79)]) if down else \
                X([(79, 72), (79, 72), (82, 65), (91, 62), (98, 64), (104, 70), (111, 74), (117, 82), (119, 92), (117, 101), (109, 104), (96, 102), (83, 104), (75, 101),
                   (73, 92), (77, 85), (75, 79), (75, 79)])
            m = f.part(crown, hood)
            f.paint(m, X([(70, 66), (82, 74), (91, 75), (86, 79), (84, 86), (88, 92), (80, 110), (68, 110)]), shade, False)
            f.paint(m, X([(104, 67), (106, 76), (112, 82), (113, 90), (109, 96), (124, 110), (124, 66)]), shade, False)
            f.paint(m, X([(114, 78), (116, 84), (117, 91), (121, 92), (121, 78)]), hood, False)
            f.line(X([(80, 72), (86, 74), (91, 72)]), 2, INK, m)                         # folds
            f.line(X([(78, 84), (82, 85)]), 2, INK, m)
            f.line(X([(106, 76), (108, 80)]), 1.6, INK, m)
            f.paint(m, X([(86, 65), (93, 64), (95, 67), (90, 70), (84, 70)]), glint, False)
            f.paint(m, X([(99, 78), (104, 77), (107, 81), (104, 85), (99, 84)]), glint, False)
            f.paint(m, X([(91, 79), (94, 78), (95, 82), (92, 83)]), glint, False)
            for p, q in (((97, 66), (98, 69)), ((97, 72), (97, 75)), ((97, 78), (97, 81)), ((96, 84), (96, 87))):
                f.line(X([p, q]), 2.2, shade, m)                                         # the seam
            if down:
                f.line([(74, 92), (84, 89), (96, 87.6), (108, 89), (118, 92)], 1.4, shade, m)     # the hem
                for x in (89, 103):
                    f._set(f.mask([(x - 1, 99), (x + 1, 99), (x + 1, 101.6), (x - 1, 101.6)], False), INK)
                if shout:
                    f._set(f.mask([(91.6, 100.6), (100.4, 100.6), (100.4, 103), (98, 106), (94, 106), (91.6, 103)], False), INK)
                    f._set(f.mask([(93.6, 101), (98.4, 101), (98.4, 102.4), (93.6, 102.4)], False), "#ffffff")
                else:
                    f._set(f.mask([(93.6, 101), (98.4, 101), (98.4, 102.5), (97, 104), (95, 104), (93.6, 102.5)], False), INK)
            else:
                f.line(X([(97, 90), (97, 93)]), 2.2, shade, m)
                f.line([(74, 97), (84, 100), (96, 98.4), (108, 100), (118, 97)], 1.6, shade, m)
    if load and (view == "down" or load[0] == "Wood"):
        with f.move(96, 124, dy=dy + load[2], angle=lean):
            if load[0] == "Wood":
                _load(f, "Wood", 0, 96, 82)
            else:
                _load(f, load[0], load[1], 96, 115)
                hand(85, 119)
                hand(107, 119)
    if view == "down":
        strokes()
    held()
    return f


def pawn_clips(view):
    swing = ((0, 1), (-3, -4), (-1, -2), (0, 1), (2, 1), (1, 0))
    run = [dict(p, hands=(swing[i], (-swing[(i + 3) % 6][0], swing[(i + 3) % 6][1]))) for i, p in enumerate(unit_run())]
    clips = {"Idle": unit_idle(3, 62, (0, 1, 3, 4, 3, 2, 1, 0)), "Run": run}
    for name, (_, _, _, near) in TOOLS.items():
        s = (-1 if near else 1) * (1 if view == "down" else -1)
        if name != "Knife":
            clips["Run " + name] = [dict(p, tool=(name, *p["hands"][s > 0], a * s)) for p, a in zip(run, (0, 8, 4, 0, -6, -3))]
    for name in ("Books", "Crystal", "Gold", "Stone", "Wood"):
        clips["Run " + name] = [dict(p, load=(name, i, d)) for i, (p, d) in enumerate(zip(run, (1, -1, 0, 1, -1, 0)))]
    return clips


def knife_clips(view):
    """The worker who defends the castle."""
    clips, s = pawn_clips(view), 1 if view == "down" else -1
    idle = [dict(p, tool=("Knife", 0, v * 0.5, 0), hands=((0, v * 0.5), (0, v * 0.5))) for p, v in zip(clips["Idle"], (0, 1, 3, 4, 3, 2, 1, 0))]
    run = [dict(p, tool=("Knife", *p["hands"][s > 0], a * s)) for p, a in zip(clips["Run"], (0, -8, -4, 0, 6, 3))]
    if view == "down":
        blow = [dict(tool=("Knife", 3, -14, -14), dy=-1, sq=1.03, lean=-3, lag=4, hands=((1, 1), (0, 0))),
                dict(dy=2, sq=0.95, lean=4, lag=-6, hands=((-6, -10), (0, 0)), shout=True, blow=(26, 62)),
                dict(dy=2, sq=0.95, lean=3, lag=-4, hands=((-5, -8), (0, 0)), shout=True, blow=(27, 62)),
                dict(tool=("Knife", -4, 4, 50), dy=1, sq=0.97, lean=1, lag=-1, hands=((-2, -3), (0, 0)))]
    else:
        blow = [dict(tool=("Knife", -3, 2, 14), dy=1, sq=0.97, lean=3, lag=-4, hands=((0, 0), (0, 1))),
                dict(dy=-3, sq=1.04, lean=-4, lag=6, hands=((0, 0), (5, -8)), blow=(26, 100)),
                dict(dy=-2, sq=1.03, lean=-3, lag=4, hands=((0, 0), (4, -6)), blow=(27, 100)),
                dict(tool=("Knife", 2, -8, 10), dy=-1, sq=1.01, lean=-1, lag=1, hands=((0, 0), (2, -2)))]
    return {"Idle": idle, "Run": run, "Attack": blow}


# ---------------------------------------------------------------- archer
# bow of a side frame: (its area, the fist on it)
BOWS = {0: ([(113, 82), (130, 82), (130, 112), (124, 121), (117, 121), (115, 128), (106, 128), (106, 120.6), (113, 115), (114, 106), (112, 106)], (120, 114)),
        10: ([(109.6, 74), (129, 74), (129, 110), (123, 120), (112.6, 120), (112.6, 113), (110, 90)], (123, 103)),
        11: ([(103.6, 71), (112, 71), (126, 86), (126, 102), (121, 115), (112, 115), (110.6, 108), (106.4, 88), (105.4, 80)], (121, 97)),
        13: ([(99, 68), (131, 68), (131, 103), (103, 103), (100.6, 99), (100.6, 91.6), (98.6, 91.6)], (126, 84)),
        15: ([(103, 57), (141, 57), (141, 96), (126, 96), (126, 86), (103, 74)], (129, 80)),
        16: ([(103.6, 69), (132, 69), (132, 112), (118, 112), (116, 92), (106, 90), (105.6, 79)], (127, 93)),
        17: ([(111, 78), (129, 78), (129, 112), (122, 123), (112, 123), (111.6, 86)], (124, 108))}
NOCK, QUIVER = (104, 97), [(54, 82), (74.4, 82), (74.4, 103), (77, 110), (70, 110), (54, 101)]
ARROW = [(52, 72), (66, 72), (66, 82), (68, 87), (71, 91), (70.4, 101), (61, 102), (60.6, 93), (63, 91), (60, 85), (52, 84)]   # and the hand that took it out
PLUME = [(60, 44), (101, 44), (101, 62), (99, 67), (76, 70), (60, 72)]


def _with_string(n, area):
    """A piece with the string, and the string."""
    frames, effects = side("Archer")
    return cut(frames[n], area), effects[n]


def _plume(n):
    """The feather of a side frame and its root."""
    piece = cut(side("Archer")[0][n], PLUME)
    helmet = np.isin(_number(piece), [_number(np.array([*C.rgb(c), 255])) for c in ("#9cbeaa", "#688c8a", "#d4edc2")])
    piece[helmet] = 0
    y, x = np.nonzero((piece[..., :3] == C.rgb("#485884")).all(-1) & (piece[..., 3] > 0))
    return piece, (round(x[y == y.max()].mean()), y.max())


def archer(view, dy=0, sq=1, lean=0, lag=0, head=(0, 0), feet=(0, 0), wide=0, plume=0, hand=(0, 0), bow=(0, 0, 0, 0), aim=None, arrow=None, quiver=0):
    """bow: (side frame, dx, dy, angle) from its usual place. aim: (dx, dy, angle) of the drawn bow from where it points straight.
    arrow: (dx, dy, angle) of the arrow in the hand that took it out. plume: side frame of the feather."""
    f = Figure(192)
    steel, shade, shine, dark, blue = "#9cbeaa", "#688c8a", "#d4edc2", "#485884", "#4697ac"
    cream, tan = "#efe1ab", "#c8a876"
    down = view == "down"
    s = 1 if down else -1                                                                # the side of the bow
    arrows = plume if plume < 10 else 0                                                  # the feathers in the quiver wave as well
    f.shadow("unit", 95, 127, 36 + wide, 15)

    def holding():
        if aim:
            piece, string = _with_string(13, BOWS[13][0])
            with f.move(dx=aim[0], dy=aim[1] + dy):
                f.put(piece, NOCK, (95, 101 if down else 74), (135 if down else -45) + aim[2], effect=string)
                if down:
                    f.part([(92.6, 94), (97, 93.4), (98.6, 96), (97, 99.4), (93, 99.4), (91.4, 97)], cream)
        elif bow:
            area, fist = BOWS[bow[0]]
            piece, string = _with_string(bow[0], area)
            with f.move(dx=bow[1], dy=bow[2] + dy):
                f.put(piece, fist, (95 + s * 25, 114), bow[3], flip=not down, effect=string)

    def free():
        if aim:
            return
        with f.move(dx=hand[0], dy=hand[1] + dy):
            if arrow:
                f.put(thing("Archer", 11, ARROW), (65, 98), (95 - s * 19, 115), arrow[2], flip=not down)
            else:
                x = 95 - s * 19
                f.part([(x - 2, 111), (x + 2, 111), (x + 3, 114), (x + 2, 118), (x - 2, 118), (x - 3, 115)], cream)
                f.line([(x + s, 115), (x + s * 3, 117)], 1.6)
    if not down:
        holding()
    for x, up in zip((88 - wide / 2, 102 + wide / 2), feet):                             # sticks of ink
        out = -1 if x < 95 else 1
        f.line([(x - out * wide / 3, 118), (x, 128 - up)], 2.2)
        f.line([(x, 127.6 - up), (x + out * 2.4, 127.6 - up)], 1.6)
    with f.move(95, 126, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if down:                                                                         # the feathers of the arrows look over the shoulder
            f.put(thing("Archer", arrows, QUIVER), (74, 106), (80, 104 + quiver))
        f.part([(81, 108), (109, 108), (112, 113), (110, 118), (104, 120), (95, 120.6), (86, 120), (80, 118), (78, 113)], dark)
        collar = f.part([(80, 101), (110, 101), (109, 107), (103, 110), (95, 111), (87, 110), (81, 107)], blue)
        f.paint(collar, [(76, 98), (84, 98), (84, 112), (76, 112)], dark, False)
        with f.move(95, 106, dx=head[0], dy=head[1], angle=lag * 0.5):
            hood = f.part([(81, 82), (81, 82), (109, 82), (109, 82), (112.4, 92), (111, 101), (104, 105), (95, 106), (86, 105), (79, 101), (77.6, 92)], dark)
            if down:
                face = f.part([(83, 91), (107, 91), (109, 96), (106, 101), (100, 104), (90, 104), (84, 101), (81, 96)], tan)
                f.paint(face, [(86, 99), (90, 96), (95, 98), (101, 98), (106, 93), (112, 92), (112, 107), (84, 107)], cream, False)
                for x in (86.5, 103.5):
                    f._set(f.mask([(x - 1, 92.5), (x + 1, 92.5), (x + 1, 94.5), (x - 1, 94.5)], False), INK)
            helmet = f.part([(95, 62), (101, 64), (107, 70), (111, 78), (112, 86), (112, 86), (104, 88), (95, 89), (86, 88), (78, 86), (78, 86), (79, 78), (83, 70), (89, 64)], steel)
            f.paint(helmet, [(90, 63), (92, 63), (88, 70), (86, 78), (86, 92), (80, 92), (81, 80), (84, 71)], shade, False)
            f.paint(helmet, [(99, 60), (116, 60), (116, 92), (110, 92), (110, 80), (106, 71)], shade, False)
            f.paint(helmet, [(95, 67), (98, 67), (98, 71), (96, 71)], shine, False)
            f.paint(helmet, [(99, 67), (103, 69), (107, 76), (107, 80), (104, 79), (101, 73)], shine, False)
            if down:
                guard = f.part([(92, 82), (95, 81), (98, 82), (98.6, 88), (98, 96), (95, 97), (92, 96), (91.4, 88)], steel)
                f.paint(guard, [(90, 80), (100, 80), (100, 83), (96, 82.6), (93, 84), (90, 86)], shade, False)
                f.paint(guard, [(97, 82), (100, 82), (100, 99), (97, 99)], shade, False)
                f._set(f.mask([(93, 79), (97, 79), (98, 81), (92, 81)], False) & helmet, shade)
            else:
                f.line([(84, 97), (95, 100), (106, 97)], 2, INK, hood)                   # folds of the hood on the neck
            piece, root = _plume(plume)
            with f.move(95, 64, angle=lag):
                f.put(piece, root, (95, 65), round(lag), flip=not down)
        if not down:                                                                     # the quiver hangs on the back
            tube = f.part([(84.6, 111.6), (86, 115), (89.6, 115.6), (104, 104), (98, 98)], dark, smooth=False)
            f.paint(tube, [(95, 101), (98, 97), (106, 105), (102, 108)], blue, False)
            f.put(thing("Archer", arrows, [(54, 82), (74.4, 82), (74.4, 97), (68, 102), (54, 101)]), (68, 98), (103, 99 + quiver), flip=True)
    if down:
        holding()
    free()
    return f


def archer_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(plume=i) for i in range(6)]                                             # as in the side clip only the feathers move
    run = [dict(dy=dy, sq=sq, lean=lean, feet=feet, plume=6 + i, bow=(0, 0, d, 0), hand=(h, d), quiver=q) for i, (dy, sq, lean, feet, d, h, q) in enumerate((
        (1, 0.95, 0, (2, 2), 0, -2 * s, 0), (-2, 1.02, 2, (6, 0), -1, 2 * s, -1), (-1, 1.0, 0, (1, 1), 1, 0, 0), (-2, 1.02, -2, (0, 6), -1, -1 * s, -1)))]
    shoot = [dict(hand=(-6, -18) if down else (0, -23), bow=(10, 3 * s, -11, 0), plume=10, wide=2, head=(1, 0)),
             dict(hand=(-9, -20) if down else (6, -21), arrow=(0, 0, 0), bow=(11, 3 * s, -17, 0), plume=11, wide=4, sq=0.99),
             dict(aim=(-3, -4, 24), plume=12, wide=6, sq=0.98, head=(0, -1)), dict(aim=(0, 0, 0), plume=13, wide=8, sq=0.97, head=(0, -2)),
             dict(aim=(0, 0, 0), plume=14, wide=8, sq=0.965, head=(0, -2)),
             dict(hand=(-8 * s, 3), bow=(15, -25, 12, 135) if down else (15, 25, -66, 45), plume=15, wide=8, sq=0.96, head=(0, 1)),
             dict(hand=(-4 * s, 3), bow=(16, -3, -4, 60) if down else (16, 4, -42, 24), plume=16, wide=6, sq=0.98),
             dict(hand=(-1 * s, 1), bow=(17, 4 * s, -6, 0), plume=17, wide=2)]
    return {"Idle": idle, "Run": run, "Attack": shoot}


# ---------------------------------------------------------------- monk
# The side shows him almost from the front, so his frames are taken as they are: the body, the head, the hands are only
# moved to the middle. Head of frame 0 (looks down, the bald crown is seen) and of frame 15 (looks up) with their moves.
HEAD = {0: [(69, 62), (124, 62), (124, 97.6), (117, 97.6), (115, 101), (108, 105.4), (104, 107), (90, 107), (84, 103.4), (80, 99), (69, 99)],
        6: [(69, 62), (124, 62), (124, 88), (122.4, 90), (120.4, 92.6), (118.4, 95), (116, 97.6), (115, 101), (108, 105.4), (104, 107), (90, 107), (84, 103.4), (80, 99),
            (71.6, 98.4), (71.6, 90), (69, 88)],                                         # between the arms that are wide open in the run
        15: [(67, 66), (122, 66), (122, 93), (116.4, 94), (115, 99), (110, 103), (104, 106), (86, 106), (80, 101.6), (78, 98), (71.6, 98), (71.6, 90), (67, 89)]}
LOOKS_UP = {n: (0, 0) for n in range(13, 19)} | {11: (1, 2), 12: (0, 1), 19: (0, 1)}
LOOKS_DOWN = {0: (0, 0), 1: (1, 1), 2: (0, 2), 3: (-1, 2), 4: (-2, 1), 5: (-1, 0), 6: (-2, -1), 7: (-1, -2), 8: (-2, -1), 9: (-3, -2), 10: (0, 1), 20: (-2, 1)}
SHOUTS = (12, 13, 15, 17, 19)


def _halves(piece, axis, rows, left=True):
    """One half of some rows (from, to) repeated on the other side of the axis."""
    x = np.arange(piece.shape[1])
    source = np.clip(np.where(x > axis if left else x < axis, 2 * axis - x, x), 0, len(x) - 1).astype(int)
    out = piece.copy()
    out[slice(*rows)] = piece[slice(*rows)][:, source]
    return out


def monk(view, n, flip=False):
    """n: the side frame he is made of, flip: its body the other way round."""
    f = Figure(192)
    robe, blue, hair, brown, tan = "#485884", "#4697ac", "#977b6b", "#5e5455", "#c8a876"
    frames, effects = side("Monk")
    down, up = view == "down", n in LOOKS_UP
    kind = 15 if up else 0
    dx, dy = (LOOKS_UP if up else LOOKS_DOWN)[n]
    ox = {11: 2, 12: 1}.get(n, 0)                                                        # he sways before he spreads the arms
    f.shadow("unit", 95.5, 123.5, 58, 20)
    px = lambda x0, y0, x1, y1, color: f._set(f.mask([(x0 - 0.5, y0 - 0.5), (x1 + 0.5, y0 - 0.5), (x1 + 0.5, y1 + 0.5), (x0 - 0.5, y1 + 0.5)], False), color)

    body = np.where((effects[n] | (frames[n][..., 3] < 255))[..., None], 0, frames[n]).astype(np.uint8)
    head = cut(body, [(x + dx + ox, y + dy) for x, y in HEAD[6 if 6 <= n <= 9 else kind]])
    body[head[..., 3] > 0] = 0
    if 6 <= n <= 9:
        if not down:                                                                     # soles without toes
            toes = body[119:]
            toes[(toes[..., :3] == C.rgb(tan)).all(-1)] = (*C.rgb(hair), 255)
        f.put(body, (96, 0), flip=flip)
    elif up:
        axis = 96 + ox
        f.put(_halves(body, axis, (84, 122), left=False), (axis, 0), (96, 0))
    else:
        f.put(_halves(body, 96, (98, 124)), (96, 0))
    wide = 3 if 11 < n < 19 else 0
    f.part([(80 - wide, 95), (112 + wide, 95), (114 + wide, 101), (111, 107), (96, 109), (81, 107), (78 - wide, 101)], robe, 0)
    if n < 6 or n in (10, 20):
        if down:
            area = [(95.6, 103), (112, 103), (112.6, 121), (95, 121)] if n < 6 else [(92, 104), (116.4, 104), (116.4, 121), (92, 121)]
            hands = cut(body, [(x + dx, y + dy * 0.5) for x, y in area])
            f.put(hands, middle(hands), (96, middle(hands)[1]))
        else:
            f.part([(80, 98), (112, 98), (117, 105), (116, 115), (112, 119), (96, 120.4), (80, 119), (76, 115), (75, 105)], robe)
            f.part([(84, 110.6), (96, 112.4), (108, 110.6), (108, 113.6), (96, 115.6), (84, 113.6)], hair)
            for s in (-1, 1):                                                            # sleeves at the sides, the hands are in front
                arm = f.part([(96 + s * 16, 100), (96 + s * 20, 103), (96 + s * 21, 110), (96 + s * 19, 116), (96 + s * 15, 116), (96 + s * 13, 109)], robe, 1)
                f.paint(arm, [(96 + s * 19, 106), (96 + s * 19.6, 111), (96 + s * 17, 115), (96 + s * 14, 113), (96 + s * 15, 107)], blue)
    else:
        y = {11: 1, 12: 0.6}.get(n, 0) if up else -2.4
        w = 1 if up else 0
        f._set(f.mask([(80 - w, 104 + y), (112 + w, 104 + y), (113 + w, 116 + y), (110 + 2 * w, 122.6 + y), (82 - 2 * w, 122.6 + y), (79 - w, 116 + y)], False), robe)
        belt = f.part([(78, 107 + y), (85, 111 + y), (96, 113 + y), (107, 111 + y), (114, 107 + y), (114.6, 110 + y), (107, 114.4 + y), (96, 116.4 + y), (85, 114.4 + y),
                       (77.4, 110 + y)], hair)
        f.paint(belt, [(74, 100), (82, 100), (84, 118), (74, 118)], brown, False)
        if down:
            knot = thing("Monk", 15, [(98.4, 110.6), (104.4, 110.6), (105, 114), (107.6, 117), (107.6, 122.4), (103, 122.4), (101, 118.4), (97, 122.4), (91.6, 122.4), (91.6, 118.4), (97, 115)])
            f.put(knot, (101, 115), (96, 114.6 + y))

    head = cut(np.where((effects[kind] | (frames[kind][..., 3] < 255))[..., None], 0, frames[kind]).astype(np.uint8), HEAD[kind])
    head[np.isin(_number(head), [_number(np.array([*C.rgb(c), 255])) for c in (robe, blue)])] = 0
    with f.move(dx=dx, dy=dy):
        if not down:
            with f.move(dy=6 if up else 0):
                f.put(thing("Monk", 0, [(75, 82), (118, 80), (117, 88), (112, 93.6), (90, 93.6), (82, 90.4), (75, 88)], "#977b6b #5e5455"), (96, 0), (96, 11), flip=True)
                f.put(thing("Monk", 0, [(69, 62), (124, 62), (122, 88), (114, 92), (78, 92), (69, 88)], "#977b6b #5e5455 #efe1ab #c8a876"), (96, 0))
        elif up:
            head[95:103, 89:100] = (*C.rgb(tan), 255)                                    # without its mouth
            f.put(_halves(head, 95, (86, 110)), (95, 0))
            px(91, 90, 99, 94, tan)                                                      # the nose hangs down, otherwise it is a smile
            px(91, 92, 91, 95, INK), px(99, 92, 99, 95, INK), px(92, 95, 98, 96, INK)
            px(*((92, 99, 98, 102) if n in SHOUTS else (93, 100, 97, 101)), INK)
        else:
            f.put(_halves(head, 96, (90, 110)), (96, 0))
            px(93, 93, 99, 98, tan)
            px(91, 95, 92, 98, INK), px(100, 95, 101, 98, INK), px(92, 99, 100, 99, INK), px(93, 100, 99, 100, INK)
    f.put(arc("Monk", n), (0, 0), effect=True)
    return f


def monk_clips(view):
    heal = [dict(n=n) for n in range(10, 21)]
    run = [dict(n=6), dict(n=9, flip=True), dict(n=6, flip=True), dict(n=9)]
    return {"Idle": [dict(n=n) for n in range(6)], "Run": run if view == "down" else run[2:] + run[:2], "Heal": heal}


# ---------------------------------------------------------------- torch goblin
TORCH = [(54, 97), (69, 95), (70, 106), (77, 114), (77, 128), (68, 128), (60, 119), (56, 110)]


def goblin(view, dy=0, sq=1, lean=0, lag=0, feet=(0, 0), torch=(0, 0, 0), fire=0, over=False, hand=(0, 0), ears=0, blow=None, roar=0):
    """torch: (dx, dy, angle) from its usual place, fire: side frame with its flame, over: the torch is in front."""
    f = Figure(192)
    down = view == "down"
    s = -1 if down else 1                                                                # the side of the torch
    green, teal, dark = "#8abc61", "#417168", "#404e55"
    rust, brown, tan, stitch, pink, rose = "#714646", "#8d6e52", "#9a7655", "#aea076", "#a66d79", "#c99696"
    f.shadow("goblin", 97, 126, 42, 15)

    def burning():
        with f.move(dx=torch[0], dy=torch[1] + dy):
            grip = (97 + s * 27, 113)
            with f.move(*grip, angle=torch[2]):
                if fire is not None:
                    tip = (97 + s * 36, 97)
                    with f.move(*tip, angle=-torch[2]):
                        f.put(arc("Torch Goblin", fire), (61, 99), tip, flip=not down, effect=True)
            f.put(thing("Torch Goblin", 0, TORCH), (70, 113), grip, torch[2], flip=not down)

    def strokes():
        if blow:
            f.put(arc("Torch Goblin", blow[0]), (97, 97), (97, 99), blow[1], flip=True, effect=True)
    if not down:
        strokes()
    if not over:
        burning()
    for x, up in zip((89, 105), feet):
        f.part([(x - 1, 120 - up), (x + 1, 120 - up), (x + 3, 125 - up), (x - 3, 125 - up)], INK, 1, False)
    with f.move(97, 124, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        with f.move(dx=hand[0], dy=hand[1]):                                             # the free hand, a mitten
            x = 97 - s * 21
            f.part([(x - 2, 109), (x + 2, 109), (x + 3, 113), (x + 1, 117), (x - 2, 117), (x - 3, 113)], teal)
        pants = f.part([(81, 110), (113, 110), (113, 117), (107, 122), (102, 120), (97, 118), (92, 120), (87, 122), (81, 117)], rust)
        f.paint(pants, [(84, 112), (110, 112), (110, 117), (104, 119), (97, 116), (90, 119), (84, 117)], brown)
        shirt = f.part([(81, 102), (113, 102), (116, 107), (111, 112), (97, 114), (83, 112), (78, 107)], dark)
        f.paint(shirt, [(84, 105), (110, 105), (106, 110), (97, 112), (88, 110)], teal)
        with f.move(97, 106, angle=lag * 0.5):
            for e in (-1, 1):                                                            # ears
                with f.move(97 + e * 16, 90, angle=e * ears):
                    ear = f.part([(97 + e * 15, 84), (97 + e * 23, 82), (97 + e * 31, 86), (97 + e * 31, 86), (97 + e * 28, 91), (97 + e * 21, 94), (97 + e * 15, 95)], green)
                    f.paint(ear, [(97 + e * 15, 89), (97 + e * 27, 88), (97 + e * 22, 96), (97 + e * 15, 97)], teal, False)
            with f.move(97, 74, angle=lag):                                              # the tail of the hood
                f.part([(88, 76), (86, 70), (80, 68), (74, 64), (74, 64), (79, 63), (88, 63), (97, 66), (100, 74)], rust)
            hood = f.part([(97, 65), (107, 68), (114, 76), (117, 87), (116, 98), (110, 105), (97, 107), (84, 105), (78, 98), (77, 87), (80, 76), (87, 68)], rust)
            f.paint(hood, [(93, 67), (104, 68), (111, 75), (112, 81), (101, 78), (91, 74)], tan)
            if down:
                f.paint(hood, [(76, 84), (82, 84), (84, 100), (88, 107), (78, 104)], brown)
                f.paint(hood, [(118, 84), (112, 84), (110, 100), (106, 107), (116, 104)], brown)
                face = f.part([(97, 79), (107, 80), (112, 87), (112, 96), (106, 103), (97, 105), (88, 103), (82, 96), (82, 87), (87, 80)], green)
                f.paint(face, [(80, 78), (86, 78), (85, 90), (89, 99), (97, 101), (105, 99), (109, 92), (114, 92), (112, 108), (82, 108)], teal, False)
                f.line([(84, 83), (88, 84), (92, 86)], 2.2, teal, face)                  # brows
                f.line([(110, 83), (106, 84), (102, 86)], 2.2, teal, face)
                for x in (89, 105):
                    f._set(f.mask([(x - 1, 87), (x + 1, 87), (x + 1, 89.6), (x - 1, 89.6)], False), INK)
                if roar:
                    f._set(f.mask([(90, 98), (104, 98), (103, 102), (97, 103.4), (91, 102)]), INK)
                else:
                    f.line([(91, 99), (94, 101), (100, 101), (103, 99)], 2.4)
                nose = f.part([(93, 90), (97, 88), (101, 90), (102, 94), (97, 97), (92, 94)], pink, 1)
                f.paint(nose, [(95, 89), (99, 89), (99, 92), (95, 92)], rose, False)
            else:
                f.paint(hood, [(76, 92), (88, 99), (97, 100), (106, 99), (118, 92), (116, 110), (78, 110)], brown)
                f.paint(hood, [(97, 79), (104, 80), (102, 90), (97, 93), (93, 88)], tan)
                for y in (77, 84, 91):                                                   # stitches
                    f.line([(86, y - 1), (91, y + 1)], 2.4, stitch, hood)
                    f.line([(91, y - 2), (87, y + 2)], 2.2, stitch, hood)
                f.line([(81, 98), (97, 102), (113, 98)], 2, INK, hood)
    if down:
        strokes()
    if over:
        burning()
    return f


def goblin_clips(view):
    s = 1 if view == "down" else -1
    idle = [dict(p, fire=i, torch=(0, v, 0), hand=(0, v), ears=v * 2) for i, (p, v) in enumerate(zip(unit_idle(3, 62, (0, 0, 1, 2, 2, 1, 1, 0)), (0, 0, 1, 2, 2, 1, 1, 0)))]
    run = [dict(p, fire=i, torch=(0, d, -6 * s), hand=(h, d), ears=e) for i, (p, d, h, e) in
           enumerate(zip(unit_run(), (2, -1, 0, 2, -1, 0), (0, 3, 2, 0, -2, -1), (10, -12, -4, 10, -12, -4)))]
    if view == "down":
        attack = [dict(torch=(-2, -3, -12), fire=1, lag=5, ears=-6), dict(torch=(-4, -9, -24), fire=2, dy=-2, sq=1.04, lean=-4, lag=9, ears=-14),
                  dict(torch=(16, 0, -100), fire=None, over=True, dy=3, sq=0.93, lean=4, lag=-10, ears=18, blow=(16, -75), roar=1),
                  dict(torch=(14, 0, -104), fire=None, over=True, dy=3, sq=0.92, lean=3, lag=-6, ears=12, blow=(17, -75), roar=1),
                  dict(torch=(13, 0, -100), fire=None, over=True, dy=2, sq=0.94, lean=2, lag=-3, ears=8, blow=(18, -75), roar=1),
                  dict(torch=(7, 1, -66), fire=3, over=True, dy=1, sq=0.96, lean=1, ears=4), dict(torch=(2, 1, -28), fire=4, sq=0.98), dict(torch=(0, 0, -8), fire=5)]
    else:
        attack = [dict(torch=(2, 1, 14), fire=1, lag=-4, ears=6), dict(torch=(4, 3, 30), fire=2, dy=1, sq=0.95, lean=3, lag=-8, ears=10),
                  dict(torch=(-20, -20, -44), fire=None, dy=-4, sq=1.05, lean=-5, lag=10, ears=-16, blow=(16, 105)),
                  dict(torch=(-20, -18, -48), fire=None, dy=-3, sq=1.03, lean=-4, lag=6, ears=-10, blow=(17, 105)),
                  dict(torch=(-16, -16, -42), fire=None, dy=-2, sq=1.02, lean=-3, lag=4, ears=-6, blow=(18, 105)),
                  dict(torch=(-8, -10, -26), fire=3, dy=-1, lean=-1, ears=-3), dict(torch=(-2, -4, -10), fire=4), dict(torch=(0, 0, 0), fire=5)]
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- bear
TOP, LOW, LIGHT, CLAW, WHITE = "#7a624c", "#584c51", "#9f8e6c", "#9cbeaa", "#ffffff"
RAISED = [(133, 82), (142, 72), (147, 63), (142, 56), (142, 44), (150, 38), (169, 38), (170, 58), (164, 69), (157, 81), (147, 97), (139, 92)]


def _paw(f, x, y, w, h, toes=3, lean=0):
    """A soft leg; lean moves its upper end."""
    a, u = w / 2, x + lean
    leg = f.part([(u - a, y - h), (u + a, y - h), (x + a + 1, y - h / 2), (x + a - 1, y - 9), (x + a + 3, y - 4), (x + a, y), (x - a, y),
                  (x - a - 3, y - 4), (x - a + 1, y - 9), (x - a - 1, y - h / 2)], "#584c51")
    for i in range(toes):
        cx = x + (i - (toes - 1) / 2) * w / toes * 1.05
        f._set(f.mask([(cx - 2, y - 2.5), (cx + 2, y - 2.5), (cx + 2, y + 2.5), (cx - 2, y + 2.5)], False), INK)
        f._set(f.mask([(cx - 1, y - 1.5), (cx + 1, y - 1.5), (cx + 1, y + 1), (cx - 1, y + 1)], False), "#9cbeaa")
    return leg



def _fur(f, points):
    for x, y, h in points:
        f._set(f.mask([(x - 1, y), (x + 1, y), (x + 1, y + h), (x - 1, y + h)], False), LIGHT)



def _spikes(f, points):
    """Strokes of ink that cut into the back, as on the pack's hump."""
    for x, y, dx in points:
        f.line([(x, y - 2), (x + dx, y + 4)], 2)


def _bear_head(f, mouth, hump):
    """mouth: shut, teeth or open. hump: the head lies in front of the back, no line between them."""
    top, low, light = TOP, LOW, LIGHT
    for s in (-1, 1):                                                                # ears
        e = f.part([(127 + s * 17, 109), (127 + s * 18, 101), (127 + s * 25, 98), (127 + s * 31, 103), (127 + s * 29, 113), (127 + s * 22, 117)], top if s < 0 else low)
        f.paint(e, [(127 + s * 20, 110), (127 + s * 22, 103), (127 + s * 27, 103), (127 + s * 26, 111)], light if s < 0 else low)
    tuft = lambda x, y, dx, dy: [(x, y), (x + dx, y + dy), (x + dx, y + dy)]             # a corner of fur
    head = f.part([(127, 107), (141, 108), (152, 117), (155, 128), *tuft(155, 133, 4, 5), *tuft(153, 140, 3, 6), *tuft(149, 146, 2, 6), (143, 152),
                   (137, 159), (127, 162), (117, 159), (111, 152), *tuft(105, 146, -2, 6), *tuft(101, 140, -3, 6), *tuft(99, 133, -4, 5), (99, 128),
                   (102, 117), (113, 108)], top)
    if hump:
        f._set(f.mask([(117, 103), (122, 105), (132, 105), (138, 103), (136, 109), (118, 109)], False), top)  # no line where the head meets the hump
        for x, d in ((116, 3), (123, 1), (131, -1), (138, -3)):
            f.line([(x, 103), (x + d, 109)], 2)
    f.paint(head, [(95, 137), (101, 140), (104, 137), (107, 144), (111, 141), (114, 149), (119, 152), (119, 165), (95, 165)], low, False)
    f.paint(head, [(160, 124), (153, 122), (149, 127), (152, 134), (146, 137), (147, 143), (141, 143), (140, 150), (135, 152), (135, 165), (160, 165)], low, False)
    f.paint(head, [(99, 124), (104, 116), (108, 118), (105, 122), (107, 125), (102, 129)], low, False)
    f.paint(head, [(123, 126), (131, 126), (134, 134), (139, 141), (138, 149), (131, 151), (127, 149), (123, 151), (116, 149), (115, 141), (120, 134)], light, False)
    for s in (-1, 1):
        f.paint(head, [(127 + s * 8, 130), (127 + s * 21, 126), (127 + s * 21, 131), (127 + s * 14, 134), (127 + s * 8, 133)], light, False)
        f.line([(127 + s * 5, 132), (127 + s * 11, 129), (127 + s * 17, 128), (127 + s * 24, 123)], 3.2)  # angry brows
        f.line([(127 + s * 12, 130), (127 + s * 14, 133)], 3)
        for x, d in ((11, 0), (15, 1), (20, 2)):
            f.line([(127 + s * x, 128 - d), (127 + s * (x + 2), 125 - 2 * d)], 1.6)
        f.line([(127 + s * 27, 138), (127 + s * 22, 142)], 2)
        f.line([(127 + s * 24, 145), (127 + s * 20, 148)], 2)
    f._set(f.mask([(118, 138), (136, 138), (136, 143), (130, 149), (124, 149), (118, 143)]), INK)
    if mouth == "open":
        f._set(f.mask([(117, 150), (127, 147), (137, 150), (136, 158), (131, 163), (123, 163), (118, 158)]), INK)
        for x, y, h in ((119, 151, 4), (123, 150, 2), (130, 150, 2), (134, 151, 4), (122, 160, -3), (131, 160, -3)):
            f._set(f.mask([(x - 1, y), (x + 1.4, y), (x + 1.4, y + h), (x - 1, y + h)], False), WHITE)
    else:
        f.line([(127, 148), (127, 153)], 2)
        f.line([(118, 154), (123, 155), (127, 153), (131, 155), (136, 154)], 2)
    if mouth == "teeth":
        for x, y in ((119, 156), (122, 157), (125, 156), (129, 156), (132, 157), (135, 156)):
            f._set(f.mask([(x - 1, y), (x + 1, y), (x + 1, y + 1.5), (x - 1, y + 1.5)], False), WHITE)
    f._set(f.mask([(121, 140), (124, 140), (124, 141.6), (121, 141.6)], False), light)
    _fur(f, [(124, 108, 5), (130, 109, 4)])
    f.paint(head, [(140, 109), (153, 117), (154, 124), (147, 117)], low, False)
    f.line([(119, 113), (122, 116)], 1.6, low)
    f.line([(135, 113), (132, 116)], 1.6, low)


def _bear_back(f):
    top, low = TOP, LOW
    body = f.part([(125, 87), (140, 89), (152, 97), (159, 108), (164, 120), (163, 131), (166, 142), (159, 153), (143, 160), (127, 160), (111, 160), (95, 153), (88, 141), (91, 130), (90, 119), (95, 107), (102, 97), (113, 89)], low)
    f.paint(body, [(127, 84), (146, 88), (155, 100), (158, 112), (155, 120), (158, 125), (152, 123), (150, 131), (145, 126), (140, 133), (136, 127), (131, 131), (124, 127),
                   (118, 134), (114, 128), (108, 133), (106, 125), (99, 128), (101, 120), (95, 121), (97, 108), (104, 92)], top, False)
    _fur(f, [(115, 93, 5), (121, 92, 9), (127, 91, 13), (133, 93, 9), (139, 95, 5), (109, 99, 4), (145, 101, 4), (118, 105, 4), (136, 107, 4)])
    _spikes(f, [(112, 91, 3), (119, 88, 1), (126, 86, 0), (134, 88, -2), (142, 91, -3)])
    for s in (-1, 1):                                                                # tufts at the border of the light fur
        f.line([(127 + s * 30, 127), (127 + s * 28, 132)], 2, top)
        f.line([(127 + s * 14, 131), (127 + s * 12, 136)], 2, top)
        f.line([(127 + s * 37, 112), (127 + s * 33, 118)], 2)
        f.line([(127 + s * 38, 138), (127 + s * 34, 144)], 2)
    for s in (-1, 1):                                                                # the haunches catch a little light
        f.paint(body, [(127 + s * 20, 141), (127 + s * 29, 138), (127 + s * 33, 143), (127 + s * 30, 150), (127 + s * 28, 145), (127 + s * 24, 146)], top, False)
    return body


def _haunch(f, s, up):
    """A hind leg from behind, its foot lifted."""
    _paw(f, 127 + s * 23, 172 - up, 19, 26 - up / 2, 0, s)
    f._set(f.mask([(127 + s * 10, 150), (127 + s * 14, 139), (127 + s * 30, 139), (127 + s * 36, 146), (127 + s * 32, 158 - up / 2), (127 + s * 14, 158 - up / 2)]), LOW)
    f.line([(127 + s * 11, 161 - up / 2), (127 + s * 11, 154), (127 + s * 15, 147)], 2)
    f.line([(127 + s * 35, 147), (127 + s * 31, 155), (127 + s * 31, 160 - up / 2)], 2)
    f.line([(127 + s * 19, 150), (127 + s * 17, 155)], 2)
    for x in (18, 24, 29):
        f.line([(127 + s * x, 168 - up), (127 + s * x, 173 - up)], 2)


def _standing(f, view, sink, arms, mouth):
    """On the hind legs, the front paws high."""
    down = view == "down"
    for s in (-1, 1):
        _paw(f, 127 + s * 21, 171, 18, 26, 3 if down else 0, -s * 2)
    with f.move(127, 168, dy=0, sx=1 + sink / 120, sy=1 - sink / 120):
        for s in (-1, 1):
            f.put(thing("Bear", 16, RAISED), (141, 88), (127 + s * 28, 94), s * arms, flip=s < 0,
                  recolor=None if down else {LIGHT: LOW, TOP: LOW})
        trunk = f.part([(127, 70), (146, 73), (158, 84), (161, 102), (164, 122), (161, 142), (150, 157), (127, 162), (104, 157), (93, 142), (90, 122), (93, 102), (96, 84), (108, 73)], LOW)
        if down:
            f.paint(trunk, [(110, 84), (146, 84), (150, 100), (154, 104), (151, 112), (155, 120), (151, 128), (152, 138), (146, 143), (141, 152), (134, 150),
                            (127, 156), (120, 151), (113, 152), (110, 144), (104, 142), (104, 133), (100, 126), (104, 116), (101, 106), (106, 100)], TOP, False)
            f.paint(trunk, [(114, 92), (138, 92), (144, 103), (143, 110), (147, 120), (144, 134), (137, 140), (131, 147), (122, 144), (115, 142), (112, 130), (108, 121), (112, 110), (110, 102)], LIGHT, False)
        else:
            f.paint(trunk, [(106, 74), (148, 74), (154, 88), (157, 102), (152, 112), (147, 108), (143, 118), (136, 112), (131, 121), (125, 113), (119, 120), (113, 112), (106, 117), (102, 108), (97, 111), (97, 96), (101, 84)], TOP, False)
            _fur(f, [(115, 84, 5), (121, 82, 10), (127, 81, 14), (133, 83, 10), (139, 85, 5), (118, 99, 4), (137, 101, 4)])
            for s in (-1, 1):
                f.line([(127 + s * 30, 112), (127 + s * 26, 118)], 2)
                f.line([(127 + s * 20, 122), (127 + s * 17, 128)], 2)
                f.line([(127 + s * 34, 130), (127 + s * 30, 136)], 2)
            with f.move(dy=8):
                _tail(f)
        for s in (-1, 1):                                                                # tufts at the sides
            for y in (92, 118, 140):
                f.line([(127 + s * (36 if y > 100 else 33), y), (127 + s * (30 if y > 100 else 28), y + 4)], 2)
        if down:
            with f.move(127, 133, dy=-75, sx=0.9, sy=0.9):
                _bear_head(f, mouth, False)
        else:
            with f.move(127, 84, dy=4, sx=1.08):
                for s in (-1, 1):
                    f.part([(127 + s * 12, 46), (127 + s * 13, 36), (127 + s * 20, 32), (127 + s * 26, 38), (127 + s * 24, 48), (127 + s * 18, 52)], LOW)
                skull = f.part([(127, 37), (141, 40), (150, 51), (151, 64), (147, 75), (137, 82), (127, 84), (117, 82), (107, 75), (103, 64), (104, 51), (113, 40)], TOP)
                f._set(f.mask([(105, 70), (149, 70), (154, 90), (100, 90)], False), TOP)     # the neck goes over into the back
                _spikes(f, [(114, 41, 2), (121, 38, 1), (133, 38, -1), (140, 41, -2), (99, 76, 4), (155, 76, -4)])
                _fur(f, [(121, 46, 5), (127, 44, 8), (133, 46, 5), (118, 62, 4), (136, 64, 4), (126, 68, 5)])
                f.paint(skull, [(150, 48), (145, 52), (147, 58), (142, 62), (146, 70), (152, 70)], LOW, False)
    return f


def _tail(f):
    tail = f.part([(126, 131), (131, 131), (134, 136), (133, 141), (129, 142), (128, 146), (128, 146), (125, 142), (121, 141), (120, 135)], LOW)
    f.paint(tail, [(125, 129), (131, 130), (133, 134), (128, 134), (126, 138), (122, 134)], TOP, False)


def bear(view, dy=0, sq=1, lean=0, head=0, legs=(0, 0, 0, 0), mouth="shut", rear=None, reach=None, blow=None):
    """legs: how high the near left, near right, far left, far right foot is. rear: (sink, arms, mouth) on the hind legs.
    reach: (dx, dy) of the front paw that strikes."""
    f = Figure(256)
    f.shadow("beast", 127, 165, 82, 27)
    if rear:
        return _standing(f, view, *rear)

    def strokes():
        if blow:
            f.put(arc("Bear", blow[0]), (127, 130), (127, 132), blow[1], effect=True)
    body = dict(dy=dy, angle=lean, sx=2 - sq, sy=sq)
    if view == "down":
        for x, up in zip((109, 145), legs[2:]):
            _paw(f, x, 161 - up, 15, 20, 0)
        with f.move(127, 170, **body):
            top, low = TOP, LOW
            hump = f.part([(125, 85), (138, 86), (150, 94), (158, 106), (164, 117), (163, 132), (165, 143), (154, 155), (127, 158), (101, 155), (90, 143), (92, 131), (89, 119), (95, 105), (102, 95), (113, 88)], low)
            f.paint(hump, [(127, 82), (143, 86), (152, 98), (155, 108), (150, 126), (104, 126), (97, 124), (94, 127), (90, 117), (93, 103), (107, 87)], top)
            _fur(f, [(116, 91, 5), (122, 90, 9), (128, 89, 12), (134, 91, 8), (140, 93, 4), (111, 96, 4), (146, 98, 4)])
            _spikes(f, [(107, 92, 3), (114, 88, 2), (121, 85, 1), (134, 85, -1), (141, 88, -2), (148, 92, -3)])
        _paw(f, 104, 171 - legs[0], 17, 36 - legs[0] / 2, 3, -4)
        if reach:                                                                        # under the head first, over it at the end
            _paw(f, 152 + reach[0], 173 + reach[1], 19, 42 + reach[1], 3, 2 - reach[0])
        else:
            _paw(f, 152, 173 - legs[1], 17, 38 - legs[1] / 2, 3, 2)
        with f.move(127, 170, **body):
            with f.move(127, 133, dy=head):
                _bear_head(f, mouth, head < 3)
        strokes()
    else:
        strokes()
        for x, up in zip((108, 146), legs[2:]):
            _paw(f, x, 160 - up, 14, 20, 0)
        with f.move(127, 170, **body):
            low = LOW
            if reach:                                                                    # the paw flies out behind the back
                f.put(thing("Bear", 16, RAISED), (141, 88), (150, 110), reach[0], recolor={LIGHT: LOW, TOP: LOW})
            with f.move(dy=head):
                for s in (-1, 1):
                    f.part([(127 + s * 12, 97), (127 + s * 13, 88), (127 + s * 20, 84), (127 + s * 26, 89), (127 + s * 25, 99), (127 + s * 19, 104)], low)
            _bear_back(f)
        for s, up in zip((-1, 1), legs[:2]):
            _haunch(f, s, up)
        with f.move(127, 170, **body):
            _tail(f)
    return f


def bear_clips(view):
    down = view == "down"
    idle = [dict(sq=1 - v / 88, head=v * 0.5) for v in (0, 1, 2, 3, 3, 1, 0, 0)]
    run = [dict(dy=dy, sq=sq, lean=lean, head=head, legs=legs, mouth="teeth") for dy, sq, lean, head, legs in (
        (-3, 1.01, 2, -1, (7, 0, 0, 4)), (-5, 1.02, 3, -2, (11, 0, 0, 6)), (-4, 1.01, 0, 0, (3, 3, 3, 3)),
        (-3, 1.0, -3, 1, (0, 11, 6, 0)), (1, 0.95, -1, 3, (0, 5, 3, 0)))]
    up = [(5, 12, "teeth"), (0, 0, "open"), (1, -3, "open"), (0, 1, "open")]
    if down:
        blow = [dict(dy=3, sq=0.95, lean=3, head=4, mouth="teeth", reach=(-10, 9), blow=(19, 70)),
                dict(dy=3, sq=0.95, lean=2, head=3, mouth="teeth", reach=(-8, 7), blow=(20, 70)), dict(dy=1, sq=0.98, head=1, reach=(-2, 2), blow=(21, 70))]
    else:
        blow = [dict(dy=-3, sq=1.02, lean=3, head=-3, reach=(-14, 0), blow=(19, -110)), dict(dy=-2, sq=1.01, lean=2, head=-2, reach=(-6, 0), blow=(20, -110)),
                dict(dy=-1, head=-1, blow=(21, -110))]
    return {"Idle": idle, "Run": run, "Attack": [dict(sq=0.97, head=2), dict(sq=0.93, dy=1, head=-3, legs=(0, 4, 0, 0))] + [dict(rear=v) for v in up] + blow}


# ---------------------------------------------------------------- skeleton
BONE_SWORD = [(58, 55), (78, 55), (78, 88), (82, 88), (82, 95.6), (80, 97), (80.6, 104), (79, 112), (69, 112), (67, 104), (67, 99.4), (59, 99.4), (59, 90), (64, 88)]
BONE_SHIELD = [(112, 84), (120, 82.6), (127, 90), (132, 98), (130, 108), (122, 116), (110, 116), (104.6, 109), (104.6, 98), (106, 91)]    # its inner side with the hand
BOSS_SHIELD = [(94, 78), (100, 73), (110, 73), (119, 80), (123, 92), (120, 104), (112, 110), (100, 107), (93, 99), (92, 88)]


def skeleton(view, dy=0, sq=1, lean=0, lag=0, feet=(0, 0), step=0, sword=(0, 0, 0), shield=(0, 0, 0), over=False, guard=False, blow=None, shut=False):
    """sword, shield: (dx, dy, angle) from their usual place; no sword: its thrust is the arc. over: the sword is in front. guard: the shield is before him.
    blow: (side frame, angle, dx, dy) of the arc. shut: the eyes are pressed together. step: the legs are wider."""
    f = Figure(192)
    bone, tan, dim = "#efe1ab", "#c8a876", "#a88774"
    down = view == "down"
    s = -1 if down else 1                                                                # the side of the sword
    f.shadow("beast", 94, 120, 46, 19)

    def blade():
        if not sword:
            return
        with f.move(dx=sword[0], dy=sword[1] + dy):
            f.put(thing("Skull", 1, BONE_SWORD), (75, 100), (94 + s * 22, 101), sword[2], flip=not down)

    def board():
        with f.move(dx=shield[0], dy=shield[1] + dy):
            if down:
                f.put(thing("Skull", 22, BOSS_SHIELD), (108, 91), (94 + 21, 98), shield[2])
            else:
                f.put(thing("Skull", 1, BONE_SHIELD), (118, 99), (94 - 22, 99), shield[2], flip=True)

    def strokes():
        if blow:
            f.put(arc("Skull", blow[0]), (96, 104), (94 + blow[2], 100 + blow[3]), blow[1], flip=not down, effect=True)
    if not down:
        strokes()
        if guard:
            board()
        if over:
            blade()
    for e, up in zip((-1, 1), feet):                                                     # thin legs and long feet
        x = 94 + e * (12 + step)
        f.line([(94 + e * 7, 108 + dy), (94 + e * (10 + step * 0.6), 113 + dy / 2 - up / 2), (x, 119 - up)], 5.4)
        f.line([(94 + e * 7, 108 + dy), (94 + e * (10 + step * 0.6), 113 + dy / 2 - up / 2), (x, 119 - up)], 1.8, dim)
        if down:
            f.part([(x - 2.6, 117.6 - up), (x + 2.6, 117.6 - up), (x + 3.4, 121 - up), (x - 3.4, 121 - up)], tan, 2, False)
        else:
            f.part([(x - 2.4, 117 - up), (x + 2.4, 117 - up), (x + 2.4, 120 - up), (x - 2.4, 120 - up)], tan, 2, False)
    with f.move(94, 120, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        f.part([(84, 105.4), (88, 105), (91, 106.4), (97, 106.4), (100, 105), (104, 105.4), (103.6, 109), (99, 109.6), (96, 108.4), (92, 108.4), (89, 109.6), (84.4, 109)], bone)
        if down:
            f.part([(91, 104), (97, 104), (97, 109.4), (91, 109.4)], bone, 1, False)
        cage = f.part([(83, 88), (105, 88), (107, 94), (104, 101), (98, 103), (90, 103), (84, 101), (81, 94)], INK)
        for y, w, c in ((89, 20, tan), (93, 23, bone), (97, 22, bone), (101, 14, tan)):  # ribs, at the back they go down from the spine
            e = 1 if down else -1
            f.line([(94 - w / 2, y - e), (94 - w / 4, y + e * 0.6), (94, y + e), (94 + w / 4, y + e * 0.6), (94 + w / 2, y - e)], 2.2, c, cage)
        if down:
            f._set(f.mask([(92.4, 88), (95.6, 88), (95.6, 103), (92.4, 103)], False), tan)
            f._set(f.mask([(93.4, 92), (94.6, 92), (94.6, 102), (93.4, 102)], False), bone)
        else:
            f._set(f.mask([(92.4, 88), (95.6, 88), (95.6, 105), (92.4, 105)], False), tan)   # the spine
            f._set(f.mask([(93.4, 88), (94.6, 88), (94.6, 105), (93.4, 105)], False), bone)
        with f.move(94, 92, angle=lag):
            skull = f.part([(94, 59), (103, 61), (110, 67), (113, 75), (111, 83), (106, 88), (94, 89), (82, 88), (77, 83), (75, 75), (78, 67), (85, 61)], bone)
            f.paint(skull, [(85, 60), (90, 60), (83, 68), (82, 76), (85, 84), (88, 90), (72, 90), (72, 70)], tan, False)
            f.paint(skull, [(79, 68), (82, 65), (79, 72), (79, 80), (77, 80), (76, 73)], bone, False)
            f.paint(skull, [(103, 58), (108, 65), (111, 74), (109, 84), (104, 90), (118, 90), (118, 58)], tan, False)
            if down:
                f.paint(skull, [(90, 69), (98, 69), (96, 73), (94, 75), (92, 73)], tan, False)
                jaw = f.part([(87, 84), (101, 84), (101, 88), (98, 91), (90, 91), (87, 88)], bone)
                f.paint(jaw, [(86, 82), (102, 82), (102, 86), (86, 86)], bone, False)
                for x in (91, 94, 97):
                    f.line([(x, 88), (x, 92)], 1.4, INK, jaw)
                for e in (-1, 1):
                    if shut:
                        f.line([(94 + e * 3, 80), (94 + e * 8, 77.6), (94 + e * 13, 75.6)], 2.6)
                        f.line([(94 + e * 4, 80), (94 + e * 12, 82.4)], 2.4)
                    else:
                        f._set(f.mask([(94 + e * 2, 79), (94 + e * 4, 73.6), (94 + e * 8, 73), (94 + e * 11, 77), (94 + e * 10.4, 83), (94 + e * 5, 85), (94 + e * 2, 83)]), INK)
                        f._set(f.mask([(94 + e * 6 - 1, 79.5), (94 + e * 6 + 1, 79.5), (94 + e * 6 + 1, 81.5), (94 + e * 6 - 1, 81.5)], False), "#ff4242")
                f.paint(skull, [(93.5, 82), (94.5, 82), (95.5, 86), (92.5, 86)], tan, False)
            else:
                f.paint(skull, [(78, 82), (88, 86), (100, 86), (110, 82), (106, 92), (82, 92)], tan, False)
                f.line([(95, 66), (93, 69), (95, 72), (93, 75)], 1.4, tan, skull)        # a crack
                f.line([(86, 88), (94, 89.4), (102, 88)], 2, INK)
    if down or not guard:
        board()
    if down:
        strokes()
    if down or not over:
        blade()
    return f


def skeleton_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(sq=1 - v / 65, sword=(0, v * 0.7, 0), shield=(0, v * 0.6, 0), lag=v * 0.5) for v in (0, 0, 1, 2, 2, 2, 2, 1)]
    run = [dict(dy=dy, sq=sq, lean=lean, feet=feet, lag=-lean * 0.7, sword=(0, d, a * s), shield=(0, -d, 0)) for dy, sq, lean, feet, d, a in (
        (-2, 1.0, 2, (6, 0), 0, -3), (0, 0.98, 1, (3, 0), 1, 0), (2, 0.96, 0, (0, 0), 2, 3), (-2, 1.0, -2, (0, 6), 0, -3), (0, 0.98, -1, (0, 3), 1, 0), (2, 0.96, 0, (0, 0), 2, 3))]
    if down:
        attack = [dict(sword=(-4, -4, -14), shield=(1, -6, 0), lag=-4, step=1), dict(sword=(-7, -9, -26), shield=(2, -9, 0), lag=-6, step=2, sq=1.02),
                  dict(sword=None, over=True, dy=3, sq=0.95, lean=-3, lag=5, step=3, shield=(4, -3, 0), blow=(17, 92, 0, 14), shut=True),
                  dict(sword=(18, 7, 180), over=True, dy=3, sq=0.95, lean=-2, lag=4, step=3, shield=(4, -2, 0), blow=(18, 92, 0, 10), shut=True),
                  dict(sword=(17, 5, 180), over=True, dy=2, sq=0.96, lean=-2, lag=2, step=3, shield=(3, -2, 0)),
                  dict(sword=(8, 2, 116), over=True, dy=1, sq=0.98, lean=-1, step=2, shield=(1, 0, 0)), dict(sword=(0, 1, 20), sq=0.99, step=1)]
        block = dict(guard=True, shield=(-17, -3, 0), sword=(0, 0, 0), step=2)
    else:
        attack = [dict(sword=(3, 2, 14), shield=(-1, 2, 0), lag=3, step=1), dict(sword=(5, 5, 24), shield=(-2, 4, 0), lag=5, step=2, sq=0.98),
                  dict(sword=None, dy=-2, sq=1.02, lean=-3, lag=-5, step=3, shield=(-2, 4, 0), blow=(17, 92, 4, -14), shut=True),
                  dict(sword=(-16, -24, -4), over=True, dy=-2, sq=1.02, lean=-2, lag=-4, step=3, shield=(-2, 4, 0), blow=(18, 92, 4, -14), shut=True),
                  dict(sword=(-15, -22, -2), over=True, dy=-1, sq=1.01, lean=-2, lag=-2, step=3, shield=(-1, 3, 0)),
                  dict(sword=(-5, -12, -4), dy=0, step=2), dict(sword=(-1, -3, -2), step=1)]
        block = dict(guard=True, shield=(9, -14, 0), sword=(0, 0, 0), step=2)
    guard = [dict(block, sq=1 - v / 65, shield=(block["shield"][0], block["shield"][1] + v * 0.6, 0), sword=(0, v * 0.6, 0)) for v in (0, 0, 1, 2, 1, 0, 0)]
    return {"Idle": idle, "Run": run, "Attack": attack, "Guard": guard}


# ---------------------------------------------------------------- thief
DAGGER = [(54, 115), (63, 106), (69, 105.6), (71, 108), (77, 107.6), (78.6, 104), (83, 105), (82.4, 110), (79, 114), (78.6, 121.6), (72, 123), (61, 128), (54, 128)]
PALM = [(119, 114), (123, 112.4), (131, 115), (131, 123.4), (119, 123.4)]


def thief(view, dy=0, sq=1, lean=0, lag=0, feet=(0, 0), step=0, dagger=(0, 0, 0), hand=(0, 0), tail=0, over=True, blow=None):
    """dagger: (dx, dy, angle) from its usual place, the thin arm stretches after it. hand: the free one. tail: how the end of the
    hood flies. blow: (side frame, angle, dx, dy)."""
    f = Figure(192)
    cloth, light, glint, robe, tan, cream = "#3a4859", "#596975", "#aaab90", "#352945", "#c8a876", "#efe1ab"
    down = view == "down"
    s = -1 if down else 1                                                                # the side of the dagger
    f.shadow("goblin", 95, 126, 49, 12)

    def arm(start, end, color):
        bend = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 3)
        f.line([start, bend, end], 5.6)
        f.line([start, bend, end], 1.8, color)

    def armed():
        x, y = 95 + s * 21 + dagger[0], 111 + dagger[1] + dy
        arm((95 + s * 16, 106 + dy), (x, y), cream if over else tan)
        f.put(thing("Thief", 0, DAGGER), (74, 111), (x, y), dagger[2], flip=not down)

    def strokes():
        if blow:
            f.put(arc("Thief", blow[0]), (96, 100), (95 + blow[2], 100 + blow[3]), blow[1], effect=True)
    if not down:
        strokes()
    if not over:
        armed()
    for e, up in zip((-1, 1), feet):
        x = 95 + e * (14 + step)
        f.line([(95 + e * 10, 117 + dy), (x, 124.6 - up)], 4)
        f.line([(x - e * 2, 124.6 - up), (x + e * 3, 124.6 - up)], 3.4)
    with f.move(95, 124, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        f.part([(79, 104), (111, 104), (114, 111), (110, 118), (95, 120.6), (80, 118), (76, 111)], robe)
        x, y = 95 - s * 27 + hand[0], 117 + hand[1]
        arm((95 - s * 18, 107), (x - 0 * s, y - 2), tan)
        f.put(thing("Thief", 0, PALM), (124, 117), (x, y), flip=not down)
        with f.move(95, 106, angle=lag):
            if down:                                                                     # the end of the hood hangs behind
                with f.move(80, 80, angle=tail):
                    f.part([(82, 72), (75, 75), (69, 80), (63, 85), (60, 91), (63, 95), (68, 93), (72, 89), (82, 89)], cloth)
            ragged = [(74, 96), (116, 96), (118.6, 103), (117, 109.6), (113, 107), (109, 112.6), (105, 108.4), (100.6, 113.4), (95, 109.6), (89.4, 113.4), (85, 108.4),
                      (81, 112.6), (77, 107), (73, 109.6), (71.4, 103)]
            collar = f.part(ragged, cloth, 2, False)
            f.line([ragged[i] for i in range(2, 15)], 2.4, glint, collar)
            hood = f.part([(92, 59), (92, 59), (97, 61), (104, 64), (111, 71), (115.6, 81), (117.4, 93), (115, 103), (106, 108), (95, 109), (84, 108), (75, 103), (72.6, 93),
                           (74.4, 82), (79, 72), (86, 65)], cloth)
            f.paint(hood, [(90, 60), (98, 60), (107, 67), (108, 70), (97, 70), (85, 72), (88, 64)], light, False)
            f.paint(hood, [(80, 80), (85, 75), (97, 72), (110, 73), (113, 77), (100, 77), (90, 80), (82, 87), (77, 88)], light, False)
            f.line([(98, 71), (105, 70.6), (111, 72)], 2, INK, hood)
            f.line([(103, 78), (109, 78.4), (115, 80)], 2, INK, hood)
            f.paint(hood, [(101, 74), (107, 74), (106, 76), (100, 76.6)], glint, False)
            if down:
                f.paint(hood, [(74, 95), (80, 87), (90, 82), (102, 81), (112, 84), (118, 95), (112, 90), (102, 86), (88, 86), (79, 93)], light, False)
                f.paint(hood, [(99, 81.4), (108, 82), (106, 84), (98, 83.6)], glint, False)
                f._set(f.mask([(95, 86), (104, 88), (110, 94), (110, 101), (104, 106), (95, 107.6), (86, 106), (80, 101), (80, 94), (86, 88)]), INK)
                for e in (-1, 1):
                    f._set(f.mask([(95 + e * 4, 98.6), (95 + e * 4, 97), (95 + e * 9, 94.4), (95 + e * 11, 94.4), (95 + e * 10, 97.6), (95 + e * 7, 99)], False), glint)
            else:
                f.paint(hood, [(74, 92), (82, 87), (95, 85), (110, 84), (116, 88), (104, 90), (90, 92), (78, 98)], light, False)
                f.line([(104, 84), (110, 83.6), (116, 85)], 2, INK, hood)
                f.line([(76, 101), (86, 104), (100, 104), (112, 101)], 2, INK, hood)
                with f.move(94, 66, angle=tail):                                         # its end falls down the back
                    m = f.part([(92, 59), (97, 61), (104, 68), (106, 77), (102, 86), (100, 93), (104, 99), (104, 99), (97, 100), (91, 94), (88, 84), (84, 76), (86, 66)], cloth, 1, False)
                    edge = [(104.6, 70), (106, 77), (102, 86), (100, 93), (104, 99), (97, 100), (91, 94), (88, 84), (84, 75)]
                    f.paint(m, [(92, 60), (97, 62), (100, 70), (98, 80), (95, 91), (91, 84), (87, 74), (88, 66)], light, False)
                    f.line(edge, 2.2, INK, hood | m)
    if down:
        strokes()
    if over:
        armed()
    return f


def thief_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(dy=dy, sq=1 - v / 60, dagger=(0, v * 0.6, 0), hand=(0, v * 0.5), tail=w, lag=0) for dy, v, w in zip((0, -1, -1, -1, 0, 0), (1, 0, 0, 0, 1, 2), (-6, 4, 14, 10, 2, -6))]
    run = [dict(dy=dy, sq=sq, lean=lean, feet=feet, lag=-lean * 0.6, tail=w * s, dagger=(x * s, y, a * s), hand=(-x * 0.6 * s, -y * 0.8)) for dy, sq, lean, feet, w, x, y, a in (
        (0, 0.95, 0, (0, 0), 16, 2, -1, 8), (-4, 1.03, 3, (6, 0), -18, 4, 3, 16), (-5, 1.02, 2, (3, 2), -8, 2, 4, 12),
        (0, 0.95, 0, (0, 0), 16, -2, 2, -4), (-4, 1.03, -3, (0, 6), -18, -4, -3, -12), (-5, 1.02, -2, (2, 3), -8, -2, -4, -8))]
    if down:
        attack = [dict(dy=-9, sq=1.05, lean=-4, lag=-3, dagger=(-21, -14, 44), hand=(5, -16), feet=(0, 5), tail=-16),
                  dict(dy=-9, sq=1.06, lean=-5, lag=-4, dagger=(-23, -15, 48), hand=(5, -17), feet=(0, 5), tail=10),
                  dict(dy=2, sq=0.93, lean=5, lag=5, step=4, dagger=(36, 34, -62), hand=(4, -22), tail=40, blow=(14, 90, 0, 0)),
                  dict(dy=3, sq=0.92, lean=4, lag=4, step=4, dagger=(35, 32, -58), hand=(4, -20), tail=30, blow=(15, 90, 0, 0)),
                  dict(dy=3, sq=0.93, lean=4, lag=3, step=4, dagger=(34, 31, -56), hand=(4, -19), tail=20, blow=(16, 90, 0, 0)),
                  dict(dy=-1, sq=1.0, lean=1, lag=1, step=1, dagger=(8, 4, -50), hand=(0, -2), tail=6)]
    else:
        attack = [dict(dy=3, sq=0.95, lean=4, lag=3, dagger=(18, 2, 10), hand=(-5, -14), step=2, tail=14, over=True),
                  dict(dy=3, sq=0.94, lean=5, lag=4, dagger=(20, 1, 6), hand=(-5, -15), step=2, tail=-6, over=True),
                  dict(dy=-7, sq=1.06, lean=-5, lag=-5, step=3, dagger=(-38, -54, -120), hand=(-3, 2), tail=-30, over=False, blow=(14, -90, 0, -6)),
                  dict(dy=-6, sq=1.05, lean=-4, lag=-4, step=3, dagger=(-37, -52, -116), hand=(-3, 2), tail=-22, over=False, blow=(15, -90, 0, -6)),
                  dict(dy=-6, sq=1.05, lean=-4, lag=-3, step=3, dagger=(-36, -51, -114), hand=(-3, 2), tail=-14, over=False, blow=(16, -90, 0, -6)),
                  dict(dy=-2, sq=1.02, lean=-1, step=1, dagger=(4, -8, -40), hand=(0, 0), tail=-4)]
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- gnome
CLUB, CLUB_COLORS = [(50, 68), (81, 68), (81, 90), (74, 100), (50, 100)], "#6d5e51 #a79158 #4d4541"
STANDING_CLUB = [(137, 96), (160, 96), (160, 129), (137, 129)]


def gnome(view, dy=0, sq=1, lean=0, lag=0, feet=(0, 0), club=(0, 0, 0), strike=None, tip=0, whiskers=0, low=0, blow=None):
    """club: (dx, dy, angle) of the club on the shoulder. strike: (dx, dy, angle) of the club before him on the ground instead.
    tip: how the end of the hat bends, whiskers: how high they fly, low: how deep he bends."""
    f = Figure(192)
    red, wine, glint, cream, tan, beard, white = "#ef6735", "#975454", "#f7bd90", "#efe1ab", "#c8a876", "#9cbeaa", "#ffffff"
    down = view == "down"
    s = -1 if down else 1                                                                # the shoulder with the club
    f.shadow("beast", 96, 119, 43, 13)

    def fist(x, y, r=3):
        f.part([(x - r, y - 1), (x - 1, y - r), (x + 1, y - r), (x + r, y - 1), (x + r, y + 1), (x + 1, y + r), (x - 1, y + r), (x - r, y + 1)], cream)

    def on_shoulder():
        if strike:
            return
        x, y = 96 + s * 14 + club[0], 103 + club[1] + dy
        with f.move(x, y, angle=club[2]):
            f.line([(x + s * 16, y - 14), (x - s * 5, y + 8)], 5.6)
            f.line([(x + s * 16, y - 14), (x - s * 5, y + 8)], 2, "#6d5e51")
        piece = thing("Gnome", 1, CLUB, CLUB_COLORS)
        f.put(piece, (80, 103), (x, y), club[2], flip=not down)
        fist(x + s * 4, y - 3, 2.4)
        fist(x, y + 2)

    def on_ground():
        if strike:
            x, y = 96 + strike[0], 122 + strike[1]
            with f.move(x, y, angle=strike[2]):
                f.line([(x, y - 34 if down else y + 30), (x, y - 8 if down else y + 8)], 6)
                f.line([(x, y - 34 if down else y + 30), (x, y - 8 if down else y + 8)], 2.2, "#6d5e51")
                f.put(thing("Gnome", 19, STANDING_CLUB, CLUB_COLORS), (148, 112), (x, y), strike[2] + (0 if down else 180))
            if down:
                fist(x - 2, y - 26)
                fist(x + 2, y - 19)

    def strokes():
        if blow:
            f.put(arc("Gnome", blow[0]), (110, 100), (96 + blow[2], 96 + blow[3]), blow[1], flip=not down, effect=True)
    if not down:
        strokes()
        on_ground()
    for e, up in zip((-1, 1), feet):
        f.part([(96 + e * 11 - 2, 113 - up), (96 + e * 11 + 2, 113 - up), (96 + e * 13 + 2, 117 - up), (96 + e * 13 - 3, 117 - up)], INK, 1, False)
    with f.move(96, 118, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        top = 96 if down else 87
        robe = f.part([(86, top), (106, top), (110, 106), (111, 113), (104, 114.6), (96, 113.4), (88, 114.6), (81, 113), (82, 106)], wine)
        f.line([(80, 112), (88, 113.4), (96, 112), (104, 113.4), (112, 112)], 2.6, beard, robe)
        if not down:
            f.line([(96, 100), (95, 105), (96, 109)], 1.8, INK, robe)
        with f.move(96, 104, dy=low, angle=lag):
            if down:
                m = f.part([(84, 92), (108, 92), (110, 99), (106, 104), (100, 106), (96, 108), (92, 106), (86, 104), (82, 99)], beard)
                f.paint(m, [(80, 98), (86, 102), (91, 101), (96, 104), (101, 101), (106, 102), (112, 98), (112, 112), (80, 112)], white, False)
                f.line([(88, 98), (96, 101), (104, 98)], 1.8, INK, m)
            for e in (-1, 1):                                                            # ears
                ear = f.part([(96 + e * 13, 92), (96 + e * 14, 86), (96 + e * 18, 82.6), (96 + e * 21, 85), (96 + e * 20, 90), (96 + e * 16, 93)], cream)
                f.paint(ear, [(96 + e * 15, 92), (96 + e * 16, 87), (96 + e * 18.6, 86), (96 + e * 18, 91)], tan)
            if down:
                f.part([(84, 88), (108, 88), (108, 94), (96, 96), (84, 94)], tan)
            for e in (-1, 1):                                                            # the moustache of a cat
                w = whiskers * (1 if e > 0 else 0.7)
                ends = [(96 + e * 3, 94), (96 + e * 10, 93), (96 + e * 18, 93 - w * 0.3), (96 + e * 25, 93.4 - w * 0.7), (96 + e * 31, 92 - w), (96 + e * 31, 92 - w),
                        (96 + e * 26, 97 - w * 0.6), (96 + e * 21, 96.4 - w * 0.3), (96 + e * 17, 99), (96 + e * 12, 97.6), (96 + e * 7, 100), (96 + e * 3, 97)]
                if down:
                    f.part(ends, white)
                else:
                    f.part([p for p in ends if abs(p[0] - 96) > 15], white)
            hat = f.part([(94, 67), (98, 67), (103, 76), (108, 85), (110, 90), (110, 90), (103, 91.4), (96, 92), (89, 91.4), (82, 90), (82, 90), (84, 85), (89, 76)], red)
            f.paint(hat, [(94, 66), (90, 78), (91, 93), (80, 93), (82, 84), (88, 74)], wine, False)
            f.paint(hat, [(84, 84), (82, 91), (84.6, 91), (87, 82)], red, False)
            f.paint(hat, [(98, 66), (112, 91), (107, 91), (103, 82), (97, 70)], wine, False)
            f.paint(hat, [(98, 73), (100, 73), (103, 80), (104, 83), (102, 83)], glint, False)
            f.paint(hat, [(103.4, 85), (105, 85), (105.6, 88), (103.6, 88)], glint, False)
            with f.move(96, 69, angle=tip):                                              # the end of the hat
                m = f.part([(91, 71), (89, 66), (91, 61), (95, 58), (95, 58), (96, 63), (100, 66), (101, 71)], red)
                f.paint(m, [(95, 62), (99, 65), (102, 72), (96, 72)], wine, False)
            f._set(f.mask([(91, 69.6), (100, 69.6), (101, 73), (90, 73)], False) & ~f.mask([(0, 0), (191, 0), (191, 1), (0, 1)], False), red)
            f.paint(hat, [(90, 69), (94, 69), (92, 74), (88, 74)], wine, False)
            if down:
                f.part([(93.4, 90), (98.6, 90), (100, 93), (98, 96.4), (94, 96.4), (92, 93)], cream)
            else:
                f.line([(83, 88), (96, 90), (109, 88)], 1.4, wine, hat)
    on_shoulder()
    if down:
        strokes()
        on_ground()
    return f


def gnome_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(sq=1 - v / 60, club=(0, v * 0.5, 0), tip=w * s, whiskers=v * 0.8) for v, w in zip((0, 1, 2, 2, 1, 1, 0, 0), (0, 6, 12, 10, 4, 0, -4, -4))]
    run = [dict(dy=dy, sq=sq, lean=lean, feet=feet, lag=-lean * 0.5, tip=w * s, whiskers=h, club=(0, c, a * s)) for dy, sq, lean, feet, w, h, c, a in (
        (-3, 1.03, 3, (5, 0), -24, -5, 1, -4), (-1, 1.0, 2, (2, 0), -14, 0, 0, 0), (1, 0.95, 0, (0, 0), 4, 8, 1, 4),
        (-3, 1.03, -3, (0, 5), -24, -5, 1, -4), (-1, 1.0, -2, (0, 2), -14, 0, 0, 0), (1, 0.95, 0, (0, 0), 4, 8, 1, 4))]
    if down:
        attack = [dict(sq=0.96, club=(0, 1, -4)), dict(dy=-2, sq=1.04, lean=-4, club=(-3, -4, -12), tip=-8, whiskers=-4, feet=(0, 3)),
                  dict(dy=-2, sq=1.04, lean=-5, club=(-4, -5, -14), tip=-14, whiskers=-2, feet=(0, 3)),
                  dict(dy=1, sq=0.9, low=7, strike=(1, 21, 0), tip=100, whiskers=10, blow=(18, 90, 0, 0)),
                  dict(dy=1, sq=0.9, low=7, strike=(1, 21, 0), tip=130, whiskers=5, blow=(19, 90, 0, 0)),
                  dict(sq=0.96, low=3, strike=(3, 15, -8), tip=60, whiskers=-6), dict(sq=0.99, club=(0, 1, 4), tip=14, whiskers=-3)]
    else:
        attack = [dict(sq=0.96, club=(0, 1, 4)), dict(dy=1, sq=0.97, lean=4, club=(3, 2, 14), tip=8, whiskers=-4, feet=(0, 0)),
                  dict(dy=1, sq=0.97, lean=5, club=(4, 3, 16), tip=14, whiskers=-2, feet=(0, 0)),
                  dict(dy=-3, sq=1.04, low=-3, strike=(0, -78, 0), tip=-10, whiskers=8, blow=(18, 90, 0, -6)),
                  dict(dy=-3, sq=1.04, low=-3, strike=(0, -78, 0), tip=-30, whiskers=4, blow=(19, 90, 0, -6)),
                  dict(dy=-1, sq=1.02, strike=(4, -66, 10), tip=-16, whiskers=-5), dict(sq=1.0, club=(0, 0, -6), tip=-10, whiskers=-3)]
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- spear goblin
GLAIVE = [(78, 46), (92, 46), (97, 76), (102, 92), (101, 99), (95, 101), (86, 94), (78, 78)]


def spearman(view, dy=0, sq=1, lean=0, lag=0, head=0, feet=(0, 0), step=0, spear=(0, 0, 0), over=True, hands=0, ears=0, shut=False, blow=None, ride=None, elbow=8):
    """spear: (dx, dy, angle) around the hands from its usual place, over: in front of the body. hands: how far they move to the
    other side. ears: how high their ends fly. shut: the mouth. blow: side frame with the trace around him.
    ride: (figure, what draws the animal under him). elbow: how far it is outside of the hands."""
    f = ride[0] if ride else Figure(256)
    steel, mid, pale, skin, leaf, red, plum = "#688c8a", "#9cbeaa", "#d4edc2", "#417168", "#95d562", "#b65555", "#693d5b"
    down = view == "down"
    s = -1 if down else 1                                                                # the side of the spear
    X = lambda x: 124 + s * (124 - x)                                                    # drawn for the front, where it is on the left
    if not ride:
        f.shadow("goblin", 123, 164, 49, 14)

    def armed():
        x, y = X(113.5 + hands) + spear[0], 147.5 + spear[1] + dy
        with f.move(x, y, angle=spear[2]):
            at = lambda a, b: (x + (a - 113.5) * -s, y + b - 147.5)
            f.line([at(96, 96), at(121, 173)], 5.8)
            f.line([at(96, 96), at(121, 173)], 2, steel)
            f.put(thing("Spear Goblin", 0, GLAIVE), (96, 96), at(96, 96), spear[2], flip=not down)

    def grip():
        x, y = X(113.5 + hands) + spear[0], 147.5 + spear[1]
        shoulder, bend = (X(107 + hands * 1.1), 140), (x + s * (elbow if hands < 14 else -elbow), y - 5)
        for width, color in ((6, INK), (2, skin)):
            f.line([shoulder, bend, (x, y - 2)], width, color)
        with f.move(x, y, angle=spear[2]):
            for a, b in ((-1.5, -4), (1.5, 3.6)):
                f.part([(x - s * a - 3, y + b - 1), (x - s * a - 1, y + b - 3.4), (x - s * a + 1, y + b - 3.4), (x - s * a + 3, y + b - 1), (x - s * a + 3, y + b + 1),
                        (x - s * a + 1, y + b + 3.4), (x - s * a - 1, y + b + 3.4), (x - s * a - 3, y + b + 1)], leaf, 2)
    if blow:
        f.put(arc("Spear Goblin", blow), (133, 130), (124, 130), flip=not down, effect=True)
    if not over:
        armed()
    if ride and not down:
        ride[1]()
    for e, up in zip((-1, 1), () if ride else feet):
        x = 124 + e * (15 + step)
        f.line([(124 + e * 11, 155 + dy), (x, 163 - up)], 5)
        f.line([(x - e * 2.6, 163.4 - up), (x + e * 4, 163.4 - up)], 3.4)
    with f.move(124, 163, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        shirt = f.part([(108, 137), (140, 137), (144, 146), (141, 153), (134, 156), (124, 157), (114, 156), (107, 153), (104, 146)], red)
        f.paint(shirt, [(103, 151), (114, 153), (124, 154), (134, 153), (145, 151), (145, 160), (103, 160)], plum, False)
        f.line([(103, 150.4), (114, 152.6), (124, 153.4), (134, 152.6), (145, 150.4)], 1.8, INK, shirt)
        if down:
            f.paint(shirt, [(100, 134), (148, 134), (141, 143), (132, 148), (124, 149), (116, 148), (107, 143)], plum)
            f.line([(116, 146), (122, 149)], 2.6, pale)
            f.line([(132, 146), (126, 149)], 2.6, pale)
        else:
            f.paint(shirt, [(104, 134), (144, 134), (140, 142), (131, 149), (124, 151), (117, 149), (108, 142)], plum)
        with f.move(124, 138, dy=head, angle=lag):
            for e in (-1, 1):                                                            # ears
                up = ears * (1 if e > 0 else 0.7)
                E = lambda *points: [(124 + e * (x - 124), y) for x, y in points]
                m = f.part(E((142, 119), (149, 119.4), (156, 122 - up * 0.3), (162, 121 - up * 0.7), (168, 117 - up), (168, 117 - up), (168.6, 122 - up), (164, 127 - up * 0.7),
                             (157, 129 - up * 0.2), (149, 129), (142, 128)), skin)
                f.paint(m, E((155, 118), (162, 117 - up), (170, 113 - up), (170, 124 - up), (163, 128.4 - up * 0.7), (155, 127)), leaf, False)
                if not down:
                    f.paint(m, E((146, 117), (156, 120), (163, 121), (160, 126), (152, 125.4), (146, 123)), leaf, False)
            if down:
                face = f.part([(109, 122), (139, 122), (142, 130), (144.6, 135), (142, 141), (134, 144.6), (124, 145.6), (114, 144.6), (106, 141), (103.4, 135), (106, 130)], skin)
                f.line([(115, 130), (117.4, 126.6), (121, 126.2), (124, 129), (127, 126.2), (130.6, 126.6), (133, 130)], 1.9, INK, face)
                if shut:
                    f.line([(108, 133), (113, 136.4), (124, 137.4), (135, 136.4), (140, 133)], 2.2, INK, face)
                    for e in (-1, 1):
                        f._set(f.mask([(124 + e * 7, 133.4), (124 + e * 10, 132.4), (124 + e * 10.4, 136), (124 + e * 7, 137)], False), pale)
                else:
                    mouth = f.mask([(107.6, 133), (112, 130.4), (124, 131), (136, 130.4), (140.4, 133), (139, 139), (133, 141.6), (124, 142), (115, 141.6), (109, 139)])
                    f._set(mouth, INK)
                    for e in (-1, 1):
                        for x, y in ((3.6, 132), (10.6, 131.6)):                          # teeth above and below
                            f._set(f.mask([(124 + e * x - 2, y), (124 + e * x + 2, y), (124 + e * x + 1.6, y + 4), (124 + e * x - 1.6, y + 4)], False) & mouth, pale)
                        f._set(f.mask([(124 + e * 7 - 2, 137), (124 + e * 7 + 2, 137), (124 + e * 7 + 2, 141), (124 + e * 7 - 2, 141)], False) & mouth, pale)
                        f._set(f.mask([(124 + e * 10.6 - 2, 134.4), (124 + e * 10.6 + 2, 134.4), (124 + e * 10.6 + 2, 136), (124 + e * 10.6 - 2, 136)], False) & mouth, mid)
                        f._set(f.mask([(124 + e * 7 - 2, 139.6), (124 + e * 7 + 2, 139.6), (124 + e * 7 + 2, 141), (124 + e * 7 - 2, 141)], False) & mouth, mid)
                    f._set(f.mask([(122, 138), (126, 138), (126, 141.6), (122, 141.6)], False) & mouth, pale)
                helmet = f.part([(124, 102.6), (133, 104), (141, 108.6), (145.4, 116), (146, 123), (143, 129), (138, 132), (135, 127), (130, 122.6), (124, 121.6), (118, 122.6), (113, 127),
                                 (110, 132), (105, 129), (102, 123), (102.6, 116), (107, 108.6), (115, 104)], mid)
                f.paint(helmet, [(98, 100), (113, 100), (108, 110), (107, 118), (112, 123), (114, 134), (98, 134)], steel, False)
                f.paint(helmet, [(150, 110), (143, 112), (141, 121), (136, 124), (134, 134), (150, 134)], steel, False)
                f.paint(helmet, [(112, 120), (118, 119), (124, 118.4), (130, 119), (137, 120), (136, 126), (112, 126)], steel, False)
                f.paint(helmet, [(115, 109), (119, 109), (120, 112), (117, 115), (113.4, 115), (113, 112)], pale, False)
                f.paint(helmet, [(131, 108), (134, 109), (135, 112), (132, 112)], pale, False)
                f.line([(124, 101), (124.4, 110), (124, 124)], 2.6, INK, helmet)
                for x, y in ((107, 124), (141, 124), (118, 119), (130, 119)):            # rivets
                    f._set(f.mask([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 1), (x - 1, y + 1)], False) & helmet, INK)
                    f._set(f.mask([(x - 0.6, y + 1), (x + 1, y + 1), (x + 1, y + 2.6), (x - 0.6, y + 2.6)], False) & helmet, pale)
            else:
                f.part([(108, 126), (140, 126), (143.6, 132), (140, 138.6), (132, 141), (124, 141.6), (116, 141), (108, 138.6), (104.4, 132)], skin)
                helmet = f.part([(124, 102.6), (133, 104), (141, 108.6), (145.6, 117), (145, 125), (140, 129.4), (132, 130.6), (124, 131), (116, 130.6), (108, 129.4), (103, 125),
                                 (102.4, 117), (107, 108.6), (115, 104)], mid)
                f.paint(helmet, [(98, 100), (111, 102), (107, 111), (106, 119), (110, 123), (124, 124.6), (138, 123), (142, 117), (141, 109), (137, 102), (150, 100), (150, 136), (98, 136)], steel, False)
                f.paint(helmet, [(114, 109), (118, 109), (119, 112), (116, 116), (112.4, 116), (112, 112)], pale, False)
                f.paint(helmet, [(131, 108), (134, 109), (135, 113), (132, 113)], pale, False)
                f.line([(124, 101), (123.6, 112), (124, 133)], 2.6, INK, helmet)
                for x, y in ((109, 125.6), (116, 127), (132, 127), (139, 125.6)):
                    f._set(f.mask([(x - 1, y - 1), (x + 1, y - 1), (x + 1, y + 1), (x - 1, y + 1)], False) & helmet, INK)
    if ride and down:
        ride[1]()
    if over:
        armed()
    with f.move(dy=dy):
        grip()
    return f


def spearman_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(head=h, sq=1 - v / 80, spear=(0, v * 0.5, a * s), ears=e) for h, v, a, e in zip((0, 1, 0, -1, -2, -2, -2, -1), (1, 2, 2, 1, 0, 0, 0, 0), (0, -5, -4, -2, 0, 2, 2, 3), (0, -3, -4, -1, 3, 5, 3, 1))]
    run = [dict(dy=dy, sq=sq, lean=lean, feet=feet, lag=-lean * 0.5, ears=e, spear=(-2 * s, y, a * s), shut=True) for dy, sq, lean, feet, e, y, a in (
        (-6, 1.0, 3, (5, 0), -6, 0, -12), (-5, 1.01, 2, (3, 1), -2, 1, -13), (0, 0.95, 0, (0, 0), 8, 1, -10),
        (-6, 1.0, -3, (0, 5), -6, 0, -13), (-5, 1.01, -2, (1, 3), -2, 1, -14), (0, 0.95, 0, (0, 0), 8, 1, -11))]
    if down:
        attack = [dict(dy=-2, sq=1.02, lean=-3, head=-1, spear=(-5, 0, -13), ears=-3), dict(dy=-3, sq=1.03, lean=-6, head=-2, spear=(-12, -2, -28), ears=-6),
                  dict(dy=0, sq=0.98, lean=5, step=3, hands=32, spear=(6, 0, -26), over=False, ears=10, shut=True, blow=24),
                  dict(dy=0, sq=0.97, lean=5, step=3, hands=32, spear=(8, 1, -20), over=False, ears=8, shut=True, blow=25),
                  dict(dy=0, sq=0.98, lean=2, step=2, hands=30, spear=(0, 0, 40), ears=-8, shut=True, blow=26),
                  dict(dy=1, sq=0.95, lean=-2, hands=10, spear=(2, 4, -128), ears=-10), dict(dy=-1, sq=1.0, lean=-2, spear=(-4, 0, -20), ears=4)]
    else:
        attack = [dict(dy=-2, sq=1.02, lean=3, head=-1, spear=(5, 0, 13), ears=-3), dict(dy=-3, sq=1.03, lean=6, head=-2, spear=(12, -2, 28), ears=-6),
                  dict(dy=0, sq=0.98, lean=-5, step=3, hands=32, spear=(-6, 0, 26), over=False, ears=10, blow=24),
                  dict(dy=0, sq=0.97, lean=-5, step=3, hands=32, spear=(-8, 1, 20), over=False, ears=8, blow=25),
                  dict(dy=0, sq=0.98, lean=-2, step=2, hands=30, spear=(0, 0, -40), over=False, ears=-8, blow=26),
                  dict(dy=-3, sq=1.03, lean=2, spear=(-2, -6, -52), over=False, ears=-10), dict(dy=-1, sq=1.0, lean=2, spear=(4, 0, 20), ears=4)]
    return {"Idle": idle, "Run": run, "Attack Fast": attack}


# ---------------------------------------------------------------- gnoll
BONE = [(111, 124.6), (111, 112), (117, 104.4), (122, 98), (127, 95), (127, 79), (146, 79), (146, 92), (137, 96), (133, 106), (126, 115), (125.6, 124.6)]
GNOLL_FOOT = [(70, 117), (77, 115), (82, 118), (88, 122), (88, 131), (76, 131)]
GNOLL_TAIL = [(48, 78), (69, 78), (71, 90), (70, 104.6), (62, 103), (48, 98)]


def gnoll(view, dy=0, sq=1, lean=0, lag=0, head=(0, 0), feet=(0, 0), step=0, hold="front", bone=(0, 0, 0), tail=0, rise=0, bow=0):
    """hold: the bone in front of the chest, behind the head, or thrown away. rise: how much longer the body gets. bow: how far
    the crest falls over the face."""
    f = Figure(192)
    fur, tan, lilac, mane, shade, light, white = "#efe054", "#af8c58", "#b492a7", "#6d5e51", "#514744", "#b1a174", "#ffffff"
    down = view == "down"
    s, away = 1 if down else -1, view == "up" and hold == "none"                         # away: he bends forward, the head is behind the body
    f.shadow("beast", 89, 123.5, 52, 21)

    def sway(angle, at, flip=False):
        f.put(thing("Gnoll", 1, GNOLL_TAIL, f"{mane} {shade}"), (69, 101), at, angle, flip=flip)

    def arm(*points, color=tan):
        f.line(points, 6.6)
        f.line(points, 2.6, color)

    def fist(x, y):
        f.part([(x - 4, y - 2), (x - 1, y - 4), (x + 2, y - 4), (x + 4, y - 1), (x + 4, y + 2), (x + 1, y + 4), (x - 2, y + 4), (x - 4, y + 2)], mane)

    def held(at, angle, flip):
        f.put(thing("Gnoll", 1, BONE), (123, 107), at, angle, flip=flip)

    def in_front():
        x, y = 89 + bone[0], (107 if down else 99) + bone[1]
        with f.move(dy=dy):
            arm((89 - s * 16, 95), (89 - s * 14, 102), (x - s * 4, y + 3))
            arm((89 + s * 16, 95), (89 + s * 13, 101), (x + s * 4, y - 3))
            held((x, y), (24 + bone[2]) * s, not down)

    def above():
        with f.move(89, 113, dy=dy, angle=lean):
            y = 84 - rise
            for e in (-1, 1):
                arm((89 + e * 14, y + 10), (89 + e * 21, y - 12), (89 + e * 9 + bone[0], y - 31 + bone[1]), color=fur)
            held((89 + bone[0], y - 33 + bone[1]), (60 + bone[2]) * s, not down)

    def skull():
        with f.move(89, 96, dx=head[0], dy=head[1] - rise, angle=lag):
            crest = [(70, 84), (67, 76), (67, 76), (72, 74), (70, 67), (70, 67), (77, 68), (79, 61), (79, 61), (85, 64), (89, 58), (89, 58), (94, 64), (100, 60), (100, 60), (102, 67),
                     (109, 66), (109, 66), (107, 73), (112, 75), (112, 75), (108, 84)]
            if down:
                f.part(crest, mane)
                for e in (-1, 1):                                                        # ears
                    m = f.part([(89 + e * 12, 82), (89 + e * 13, 76), (89 + e * 17, 73.6), (89 + e * 20, 76), (89 + e * 19, 81), (89 + e * 15, 84)], fur if e < 0 else tan)
                    f.paint(m, [(89 + e * 14, 82), (89 + e * 15, 78), (89 + e * 18, 77), (89 + e * 17.6, 81)], tan)
                face = f.part([(89, 74), (99, 75), (105, 81), (105, 89), (100, 95), (97, 101), (89, 103.6), (81, 101), (78, 95), (73, 89), (73, 81), (79, 75)], fur)
                f.paint(face, [(89, 88), (97, 90), (104, 94), (100, 106), (78, 106), (74, 94), (81, 90)], tan)
                for e in (-1, 1):
                    f.paint(face, [(89 + e * 4, 86), (89 + e * 9, 83), (89 + e * 15, 82), (89 + e * 14, 85), (89 + e * 6, 88)], tan, False)
                    f._set(f.mask([(89 + e * 3.6, 89.4), (89 + e * 4, 87), (89 + e * 13, 82.6), (89 + e * 14.4, 85), (89 + e * 12, 89), (89 + e * 8, 91)], False), INK)
                    f._set(f.mask([(89 + e * 5.6, 88.4), (89 + e * 12.4, 84.6), (89 + e * 11.4, 87.6), (89 + e * 8, 89.4)], False), white)
                f.part([(84.6, 91), (89, 90), (93.4, 91), (92.4, 94.4), (89, 96), (85.6, 94.4)], lilac, 2)
                f.line([(78, 97), (83, 99.4), (89, 98), (95, 99.4), (100, 97)], 2.2, INK, face)
                for x, h in ((80.6, 3), (85, 4), (93, 4), (97.4, 3)):                     # fangs
                    f._set(f.mask([(x - 1.6, 98), (x + 1.6, 98), (x + 0.6, 98 + h), (x - 0.6, 98 + h)], False), white)
                lock = f.part([(89, 60), (95, 64), (101, 66), (104, 73), (105, 79), (105, 79), (99, 77 + bow * 0.6), (95, 79 + bow), (95, 79 + bow), (91, 75 + bow * 0.8), (87, 81 + bow),
                               (87, 81 + bow), (82, 77 + bow * 0.6), (75, 80 + bow * 0.4), (75, 80 + bow * 0.4), (74, 72), (78, 65), (84, 63)], mane, 2)
            else:
                for e in (-1, 1):
                    f.part([(89 + e * 13, 82), (89 + e * 14, 75), (89 + e * 18, 73), (89 + e * 21, 76), (89 + e * 20, 82), (89 + e * 16, 85)], fur)
                lock = f.part(crest[:-1] + [(107, 79), (108, 84), (108, 84), (102, 83), (100, 89), (100, 89), (94, 86), (89, 94), (89, 94), (84, 86), (78, 89), (78, 89), (76, 82),
                                            (70, 84), (70, 84), (71, 79)], mane)
            for points in ([(78, 65), (80, 62), (84, 65), (80, 67)], [(87, 62), (89, 59), (92, 63), (90, 65), (88, 64)], [(97, 64), (100, 61), (101, 65), (99, 67)], [(70, 69), (76, 69), (74, 72)]):
                f.paint(lock, points, light, False)
            f.paint(lock, [(101, 66), (110, 66), (113, 76), (109, 90), (102, 90), (103, 78)], shade, False)
            f.line([(85, 65), (86, 70), (84, 74)], 1.8, INK, lock)
            f.line([(95, 64), (95.6, 70), (98, 74)], 1.8, INK, lock)
            if not down:
                f.line([(82, 77), (83, 82), (81, 85)], 1.8, INK, lock)
                f.line([(96, 77), (95, 82), (97, 85)], 1.8, INK, lock)
                f.paint(lock, [(88, 73), (91, 81), (89, 91), (87, 81)], shade, False)

    if down:
        sway(tail, (69, 102 + dy))
        if hold == "behind":
            above()
    elif hold == "front":
        in_front()
    for e, up in zip((-1, 1), feet):
        x = 89 + e * (10 + step)
        f.line([(89 + e * 9, 111 + dy), (x, 119 - up)], 5)
        f.put(thing("Gnoll", 1, GNOLL_FOOT), (78, 122), (x + e, 121 - up), flip=e < 0)
    with f.move(89, 113, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if away:
            skull()
        top = 82 - rise
        body = f.part([(89, top), (101, top + 3), (108, 92 - rise * 0.5), (110, 101), (105, 109.6), (97, 112), (89, 112.6), (81, 112), (73, 109.6), (68, 101), (70, 92 - rise * 0.5), (77, top + 3)], fur)
        if down:
            f.paint(body, [(89, 90 - rise), (99, 94 - rise * 0.6), (104, 102), (102, 114), (89, 116), (76, 114), (74, 102), (79, 94 - rise * 0.6)], tan)
        else:
            f.paint(body, [(64, 103), (76, 106.6), (89, 108), (102, 106.6), (114, 103), (114, 116), (64, 116)], tan)
        spots = ((71, 95, 2.6), (107, 97, 2.2), (72, 103, 1.6)) if down else ((74, 92, 3.4), (103, 94, 3.6), (79, 101, 2), (97, 103, 2.4), (108, 102, 1.6), (71, 100, 1.4))
        for x, y, w in spots:
            y -= rise * 0.4
            f.paint(body, [(x - w, y), (x, y - w), (x + w, y), (x, y + w)], lilac)
        if not away:
            skull()
    if down:
        if hold == "front":
            in_front()
        elif hold == "none":
            with f.move(dy=dy):
                for e, y in ((-1, 119), (1, 122)):
                    arm((89 + e * 17, 96), (89 + e * 18, 107), (89 + e * 13 + bone[0], y - 3 + bone[1]), color=fur)
                    fist(89 + e * 13 + bone[0], y + bone[1])
    else:
        sway(tail * 0.7 - 100, (89, 99 - rise * 0.2 + dy), True)
        if hold == "behind":
            above()
    return f


def gnoll_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(sq=1 - v / 70, tail=a, bone=(0, v * 0.6, 0), lag=v * 0.4 * s) for v, a in zip((0, 0, 2, 4, 2, 1), (0, -12, -34, -44, -28, -8))]
    walk = [dict(dy=dy, sq=sq, lean=lean, feet=feet, lag=-lean * 0.6, tail=a, bone=(0, v, b)) for dy, sq, lean, feet, a, v, b in (
        (-4, 1.03, 3, (4, 0), -8, 0, 0), (-1, 1, 2, (1, 0), -30, 1, -4), (1, 0.96, 0, (0, 0), -46, 0, -24), (-1, 1, -2, (0, 2), -62, -1, -44),
        (-4, 1.03, -3, (0, 4), -40, -1, -54), (-1, 1, -2, (0, 1), -20, 0, -40), (1, 0.96, 0, (0, 0), -8, 1, -20), (-1, 1, 2, (2, 0), 0, 0, -4))]
    throw = [dict(dy=2, sq=0.9, bone=(0, 3, 8), tail=-10), dict(dy=-1, sq=1.05, rise=6, lag=-3 * s, bone=(0, -22, -30), tail=-4),
             dict(rise=20, sq=1.03, step=3, hold="behind", bone=(-3 * s, 2, -8), lag=-4 * s, tail=-60), dict(rise=23, sq=1.04, step=4, hold="behind", bone=(-5 * s, 0, 0), lag=-6 * s, lean=-2 * s, tail=-70),
             dict(rise=21, sq=1.03, step=5, feet=(0, 3) if down else (3, 0), hold="behind", bone=(-7 * s, -1, 8), lag=-5 * s, lean=-4 * s, tail=-50),
             dict(dy=2, sq=0.88 if down else 0.97, head=(0, 9), bow=9, step=3, hold="none", tail=8 if down else 150, lag=5 * s),
             dict(dy=1, sq=0.9 if down else 0.98, head=(0, 8), bow=7, step=4, feet=(3, 0) if down else (0, 3), hold="none", bone=(-3 * s, -2), tail=40 if down else 180, lag=8 * s),
             dict(sq=0.96, head=(0, 3), bow=2, step=1, hold="none", bone=(0, -4), tail=10)]
    return {"Idle": idle, "Walk": walk, "Throw": throw}


# ---------------------------------------------------------------- hex shaman
# Side frames: box of the open hand, box of the staff, the green fist on it, how far the body stands to the right.
HEX = {0: ((42, 84, 60.4, 105), (118, 107, 143, 137), (130, 112), 0), 8: ((40, 98, 57, 112), (117, 112, 139, 137), (128, 117), 3),
       9: ((46, 83, 63, 98), (126, 97, 145, 126), (137, 103), 6), 10: ((46, 76, 63, 94), (129, 100, 148, 124), (137, 105), 7),
       11: ((44, 86, 58.6, 103), (126, 105, 151, 136), (135, 110), 0), 12: ((43, 78, 59, 92), (123, 94, 142, 124), (131, 99), 0),
       13: ((42, 66, 58.4, 86), (123, 82, 146, 107), (129, 86), 0), 14: ((42, 66, 58.4, 86), (128.6, 70, 156, 92), (132, 81), 0),
       17: ((148, 98, 166, 117), (124, 111, 149, 136), (141, 116), 10), 18: ((134.6, 98, 150, 115), (117, 103, 136, 135), (126, 108), 0),
       19: ((42, 84, 60.4, 105), (119, 107, 138, 137), (128, 112), 0), 20: ((42, 84, 60.4, 105), (121, 107, 140, 137), (131, 112), 0)}
HEX |= {n: HEX[0] for n in range(1, 8)} | {15: HEX[14], 16: HEX[14], 21: HEX[0]}


def _box(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def shaman(view, n, dy=0, sq=1, lean=0, lag=0, head=0, ears=0, hand=(0, 0, 0), flame=None, low=0):
    """n: the side frame that gives the open hand, the fire over it and the staff. hand: (dx, dy, angle) of that hand, flame: its
    own way for the fire (box in the side frame, pivot, to, angle)."""
    f = Figure(192)
    bone, grey, leaf, green, purple, pink, slate, white = "#f6d6a1", "#af9e93", "#95d562", "#457c71", "#a479cd", "#ebaaea", "#4f4f70", "#ffffff"
    down = view == "down"
    s = 1 if down else -1
    X = lambda x: 93 + s * (x - 93)
    palm, staff, fist, dx = HEX[n]
    thrown = n in (17, 18)
    f.shadow("beast", 93, 124, 63, 18)
    if fist[1] > 106:
        f.shadow("beast", X(131 - dx), 133.6, 11, 5)

    def stick():
        x, y = X(fist[0] - dx), fist[1]
        f.line([(X(112), 107 + dy), (X(119), min(112, y + 4)), (x, y)], 3.8)
        f.put(thing("Hex Shaman", n, _box(*staff), f"#ba876a #816563 {green}"), fist, (x, y), flip=not down)

    def open_hand():
        source = n if n not in (19, 20) else 0
        cx, cy = (palm[0] + palm[2]) / 2, (palm[1] + palm[3]) / 2
        x, y = X(cx - dx + hand[0]), cy + hand[1]
        if thrown:
            f.line([(X(72), 106 + dy), (X(70), 112 + dy), (x, y - 6)] if down else [(X(74), 102 + dy), (x, y + 6)], 3.8)
        else:
            f.line([(X(74), 104 + dy), (X(64), 109 + min(hand[1], 0) * 0.4 + (cy - 95) * 0.5), (X(cx - dx + hand[0] + 3), y + 6)], 3.8)
        f.put(thing("Hex Shaman", source, _box(*palm), f"{green} {leaf}"), (cx, cy), (x, y), hand[2] * s, flip=not down)

    def fire():
        if flame:
            box, pivot, to, angle = flame
            part = cut(side("Hex Shaman")[0][n], _box(*box))
            part[~np.isin(_number(part), [_number(np.array([*C.rgb(c), 255])) for c in ("#fdb2fc", white)])] = 0
            f.put(part, pivot, to, angle, flip=not down, effect=True)
        elif not thrown and n not in (19, 20):
            f.put(arc("Hex Shaman", n), (93, 100), (X(93 - dx + hand[0]), 100 + hand[1]), flip=not down, effect=True)

    def ear(e):
        up = ears * (1 if e > 0 else 0.8)
        E = lambda *points: [(93 + e * (x - 93), y) for x, y in points]
        m = f.part(E((109, 88), (115, 86.4), (120, 84 - up * 0.4), (126, 80 - up), (126, 80 - up), (125, 85 - up * 0.7), (121, 89 - up * 0.3), (115, 92), (109, 93)), green)
        f.paint(m, E((116, 84), (121, 82 - up * 0.5), (129, 76 - up), (128, 84 - up), (122, 88 - up * 0.3), (116, 89)), leaf, False)
    if not down:
        fire()
        open_hand()
        stick()
    elif not thrown:
        open_hand()
        stick()
    with f.move(93, 126, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        skirt = f.part([(74, 110), (112, 110), (117, 116), (121, 121), (117, 126), (110, 125), (104, 128.6), (97, 126), (91, 129), (84, 126), (78, 128), (72, 125), (66, 125), (66, 119), (70, 115)], slate)
        f.line([(83, 120), (82, 126)], 1.8, INK, skirt)
        f.line([(104, 120), (105, 126)], 1.8, INK, skirt)
        robe = f.part([(80, 97), (106, 97), (113, 102), (118, 109), (119, 114), (110, 115), (101, 118), (93, 118.6), (85, 118), (76, 115), (67, 114), (68, 109), (73, 102)], purple)
        for e in (-1, 1):
            f.paint(robe, [(93 + e * 21, 104), (93 + e * 25, 110), (93 + e * 24, 114), (93 + e * 19, 110)], pink, False)
            f.paint(robe, [(93 + e * 15, 113), (93 + e * 18, 113), (93 + e * 15, 117), (93 + e * 11, 117)], pink, False)
        if down:
            f.line([(74, 102), (80, 111), (93, 115.4), (106, 111), (112, 102)], 4.6, INK, robe)
            f.line([(74, 102), (80, 111), (93, 115.4), (106, 111), (112, 102)], 2, bone, robe)
            f.line([(79, 102), (85, 108), (93, 110), (101, 108), (107, 102)], 4.2, INK, robe)
            f.line([(79, 102), (85, 108), (93, 110), (101, 108), (107, 102)], 2, bone, robe)
            for x, y in ((82, 115), (93, 119), (104, 115)):                              # small bones on the string
                f.part([(x - 2, y - 2.6), (x + 2, y - 2.6), (x + 3, y), (x + 1.6, y + 2.6), (x - 1.6, y + 2.6), (x - 3, y)], bone)
                f._set(f.mask(_box(x - 1.4, y - 1.6, x + 1.4, y + 1), False), white)
        else:
            f.line([(72, 105), (82, 101), (93, 100), (104, 101), (114, 105)], 4.6, INK, robe)
            f.line([(72, 105), (82, 101), (93, 100), (104, 101), (114, 105)], 2, bone, robe)
            f.line([(93, 104), (92, 110), (94, 117)], 1.8, INK, robe)
        with f.move(93, 104, dx=head, dy=low, angle=lag):
            ear(-1)
            ear(1)
            if not down:
                m = f.part([(81, 84), (105, 84), (108, 90), (105, 97), (99, 101), (93, 101.6), (87, 101), (81, 97), (78, 90)], green)
                f.line([(93, 93), (93, 103)], 1.6, INK, m)
            base = [(112, 84), (115, 88), (114.6, 94), (110, 98), (107, 99), (106, 105), (93, 106), (80, 105), (79, 99), (76, 98), (71.4, 94), (71, 88), (74, 84)] if down else \
                [(111, 84), (104, 88.6), (93, 90), (82, 88.6), (75, 84)]
            mask = f.part([(90, 60), (95, 59.6), (100, 62), (102.4, 67), (103.4, 70.4), (109, 74), (112, 79)] + base + [(74, 79), (77, 74), (82, 70.4), (83.6, 66), (86, 62)], bone)
            f.paint(mask, [(80, 62), (87, 62), (86.4, 68), (90, 71), (99, 71.6), (106, 69), (106, 74), (99, 74.6), (88, 74), (82, 72)], grey)
            f.paint(mask, [(70, 72), (79, 73), (78, 79), (83, 83), (93, 84.6), (103, 83), (114, 78), (116, 83), (106, 87), (93, 88), (80, 87), (70, 84)], grey)
            f.paint(mask, [(90.6, 62), (95, 62), (95, 65), (90.6, 65)], white, False)
            f.paint(mask, [(94, 76), (101, 75), (102, 78), (95, 79)], white, False)
            f.paint(mask, [(86, 76.6), (90, 76), (90, 78.4), (86, 78.4)], white, False)
            if down:
                f.paint(mask, [(70, 84), (78, 86), (93, 87), (108, 86), (117, 84), (117, 99), (70, 99)], bone, False)
                f.paint(mask, [(76, 98), (84, 96), (93, 91), (102, 96), (110, 98), (108, 108), (78, 108)], grey)
                for e in (-1, 1):
                    f._set(f.mask([(93 + e * 4, 91), (93 + e * 6, 87.6), (93 + e * 11, 86.4), (93 + e * 15.6, 89), (93 + e * 15.6, 93), (93 + e * 11, 95.4), (93 + e * 6, 94.4)]), INK)
                    f._set(f.mask(_box(92.6 + e * 10, 88.4, 96.4 + e * 10, 92), False), bone)
                    f._set(f.mask(_box(92.6 + e * 10, 90.6, 94.4 + e * 10, 92), False), INK)
                f._set(f.mask([(91.6, 94), (94.4, 94), (95.4, 98.4), (93, 97), (90.6, 98.4)], False), INK)
                for x, y in ((84, 101), (90, 101.6), (96, 101.6), (102, 101)):            # the teeth
                    f.line([(x, y), (x, 108)], 2, INK, mask)
    if down:
        if thrown:
            stick()
            open_hand()
        fire()
    return f


def shaman_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(n=n, lag=w * s, ears=e) for n, w, e in zip(range(8), (0, 1.6, 2.4, 1.6, 0, -1.6, -2.4, -1.6), (0, 2, 3, 2, -2, -3, -2, 0))]
    run = [dict(n=8, dy=-3, sq=1.12, lean=2 * s, ears=-9), dict(n=9, dy=-7, sq=0.98, lean=1 * s, ears=6), dict(n=10, dy=-1, sq=0.97, lean=-1 * s, ears=9), dict(n=11, sq=0.9, lean=-2 * s, ears=5)]
    attack = [dict(n=12, sq=1.03, lag=-2 * s), dict(n=13, sq=1.06, lag=-3 * s, ears=2), dict(n=14, sq=1.07, lag=-4 * s, ears=4), dict(n=15, sq=1.08, lag=-4 * s, ears=4), dict(n=16, sq=1.08, lag=-5 * s, ears=3)]
    if down:
        attack += [dict(n=17, dy=1, sq=0.84, low=3, ears=9, hand=(-64, 30, 90)), dict(n=18, dy=-1, sq=1.04, ears=-9, hand=(-59, 27, 90), flame=((146, 100, 160, 116), (151, 107), (83, 146), 90)),
                   dict(n=19, sq=0.94, ears=-4, hand=(8, 8, -20), flame=((71, 99, 136, 110), (74, 104), (62, 112), 90)),
                   dict(n=20, sq=0.97, ears=0, hand=(4, 4, -8), flame=((62, 98, 134, 110), (66, 102), (57, 110), 90)), dict(n=21, sq=0.99)]
    else:
        attack += [dict(n=17, dy=-1, sq=0.9, low=2, ears=9, hand=(-60, -62, -90)), dict(n=18, dy=-2, sq=1.06, ears=-9, hand=(-56, -62, -90), flame=((146, 100, 160, 116), (151, 107), (100, 32), 90)),
                   dict(n=19, sq=0.94, ears=-4, hand=(6, -8, 10), flame=((71, 99, 136, 110), (74, 104), (128, 78), 90)),
                   dict(n=20, sq=0.97, ears=0, hand=(2, -4, 4), flame=((62, 98, 134, 110), (66, 102), (132, 82), 90)), dict(n=21, sq=0.99)]
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- minotaur
MAUL, MAUL_COLORS = [(54, 82), (102, 82), (126, 93), (131, 118), (121, 129), (129, 143), (121, 151), (112, 146), (100, 153), (78, 153), (54, 130)], "#b8d2c3 #789e9c #576064 #7a685d #9f976a #92806f"
LOW_MAUL = [(50, 166), (110, 166), (120, 186), (128, 188), (128, 196), (126, 216), (116, 240), (80, 240), (60, 214), (50, 190)]
MINO = {"arm": [(119, 142.6), (132, 142.6), (142, 150), (142, 160), (134, 168.6), (128, 171), (121, 177), (106, 177), (102, 168), (102, 156), (106, 147), (113, 145)],
        "grip": [(136, 162), (156, 162), (160, 167), (176, 161), (179, 168.6), (199, 168.6), (196, 178), (186, 183), (174, 184), (178, 198), (170, 202), (162, 200), (149, 183.6), (140, 185)],
        "leg": [(126.6, 168), (136, 168), (142, 184), (147, 186), (141.6, 191), (141.6, 204), (121, 204), (121, 190), (130, 184)],
        "horn": [(142, 128), (142, 112), (150.6, 109), (151, 91), (158, 91), (167, 107), (166.6, 121), (160, 128)],
        "tuft": [(165, 98), (184, 100), (183, 112), (184, 126), (168, 126), (166, 112)],
        "nose": [(173, 141.6), (201, 141.6), (201, 152), (199.6, 167), (190, 169), (180, 169), (174.6, 161), (172.6, 150)]}


def minotaur(view, dy=0, sq=1, lean=0, lag=0, head=(0, 0), feet=(0, 0), step=0, maul=(0, 0, 0), other=False, over=None, guard=False, low=False, blow=None):
    """maul: (dx, dy, angle) of the hammer and both arms from the shoulder where it lies, other: on the other shoulder. over: the
    angle of the hammer over the head. low: behind him near the ground. blow: (side frame, angle, dx, dy)."""
    f = Figure(320)
    sky, slate, dark, pink = "#78a7ab", "#667279", "#3e4151", "#e1cbd1"
    down = view == "down"
    s = (1 if down else -1) * (-1 if other else 1)                                       # 1: the hammer is on the left of the picture
    X = lambda x: 159 + s * (x - 159)
    f.shadow("beast", 159.5, 198, 88, 31)
    piece = lambda name: thing("Minotaur", 1, MINO[name])

    def hammer():
        x, y = X(138) + maul[0], 158 + maul[1] + dy
        if over is not None:
            f.put(thing("Minotaur", 1, MAUL, MAUL_COLORS), (116, 138), (159 + maul[0], 118 + maul[1] + dy), over * s, flip=s < 0)
        elif low:
            f.put(thing("Minotaur", 30, LOW_MAUL, MAUL_COLORS), (122, 190), (X(122) + maul[0], 190 + maul[1] + dy), maul[2] * s, flip=s < 0)
        else:
            f.put(thing("Minotaur", 1, MAUL, MAUL_COLORS), (138, 158), (x, y), maul[2] * s, flip=s < 0)

    def arm(points, tufts=()):
        m = f.part(points, slate)
        for p in tufts:
            f.paint(m, p, sky)
        return m

    def strokes():
        if blow:
            f.put(arc("Minotaur", blow[0]), (160, 150), (160 + blow[2], 150 + blow[3]), blow[1], effect=True)
    if not down:
        strokes()
    if down and not guard or over is not None:
        hammer()
    if guard and not down:
        for width, color in ((10, INK), (6, "#7a685d"), (2.4, "#9f976a")):
            f.line([(190, 205 + dy), (120, 149 + dy)], width, color)
    for e, up in zip((-1, 1), feet):
        f.put(piece("leg"), (132, 200), (159 + e * (25 + step), 200 - up), flip=e > 0)
    with f.move(159, 196, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        trunk = f.part([(159, 126), (176, 128), (187, 136), (193, 149), (190, 166), (183, 178), (172, 183), (159, 184), (146, 183), (135, 178), (128, 166), (125, 149), (131, 136), (142, 128)], slate)
        if down:
            f.paint(trunk, [(138, 138), (180, 138), (185, 152), (179, 166), (168, 172), (150, 172), (139, 166), (133, 152)], dark)
            f.paint(trunk, [(146, 170), (150, 176), (154, 171), (159, 178), (164, 171), (168, 176), (172, 170), (170, 182), (159, 185), (148, 182)], sky)
            for e in (-1, 1):                                                            # shoulders
                E = lambda *points: [(159 + e * (x - 159), y) for x, y in points]
                m = f.part(E((174, 130), (178, 124), (178, 124), (182, 128), (187, 126), (187, 126), (189, 131), (195, 134), (195, 134), (197, 144), (194, 153), (186, 156), (178, 150), (174, 140)), sky)
                f.paint(m, E((174, 146), (183, 148), (192, 143), (199, 136), (199, 158), (174, 158)), slate)
        else:
            f.paint(trunk, [(124, 160), (194, 160), (190, 180), (172, 190), (146, 190), (128, 180)], dark)
            for e in (-1, 1):
                E = lambda *points: [(159 + e * (x - 159), y) for x, y in points]
                m = f.part(E((180, 132), (192, 135), (200, 144), (203, 156), (198, 168), (190, 172), (184, 166), (183, 152)), slate)
                f.paint(m, E((184, 134), (193, 137), (200, 146), (196, 152), (188, 147)), sky)
        with f.move(159, 130, dx=head[0], dy=head[1], angle=lag):
            for e in (-1, 1):                                                            # ears
                E = lambda *points: [(159 + e * (x - 159), y) for x, y in points]
                m = f.part(E((177, 125), (186, 121), (192, 123), (192, 123), (190, 130), (184, 134), (177, 133)), sky if e < 0 else slate)
                f.paint(m, E((178, 129), (188, 127), (186, 134), (178, 134)), slate)
            for e in (-1, 1):
                f.put(piece("horn"), (164, 122), (159 + e * 11, 121), flip=e > 0)
            if down:
                skull = f.part([(159, 114), (171, 116), (179, 123), (181, 132), (177, 142), (173, 152), (167, 162), (159, 164), (151, 162), (145, 152), (141, 142), (137, 132), (139, 123), (147, 116)], slate)
                f.paint(skull, [(147, 137), (171, 137), (174, 143), (159, 145), (144, 143)], sky)
                for e in (-1, 1):
                    E = lambda *points: [(159 + e * (x - 159), y) for x, y in points]
                    f.part(E((174, 140), (179, 139), (184, 142), (181, 145), (182, 150), (182, 150), (176, 150), (172, 154), (172, 154), (170, 147)), sky, 2)   # beard
                    f._set(f.mask(E((161, 134), (165, 129), (173, 127), (174, 135), (170, 140), (163, 140)), False), INK)
                    f._set(f.mask(E((164.4, 136), (167.6, 135), (168.6, 138), (165, 139)), False), pink)
                    f.paint(skull, E((164, 122), (171, 121), (175, 126), (176, 133), (176, 133), (172, 130), (169, 134), (169, 134), (166, 129)), sky)          # fringe over the eyes
                f.line([(159, 126), (159, 136)], 2, INK, skull)
                f.put(piece("nose"), (187, 155), (159, 155))
            else:
                mane = f.part([(146, 114), (159, 112), (172, 114), (182, 124), (192, 133), (195, 145), (195, 145), (188, 146), (186, 156), (186, 156), (179, 151), (173, 162), (173, 162),
                               (166, 154), (159, 167), (159, 167), (152, 154), (145, 162), (145, 162), (139, 151), (132, 156), (132, 156), (130, 146), (123, 145), (123, 145), (126, 133), (136, 124)], slate)
                f.paint(mane, [(148, 117), (159, 115), (170, 117), (168, 124), (159, 127), (150, 124)], sky)
                for e in (-1, 1):
                    E = lambda *points: [(159 + e * (x - 159), y) for x, y in points]
                    f.paint(mane, E((176, 125), (184, 131), (190, 139), (183, 140), (177, 134)), sky)
                    f.line(E((170, 131), (173, 138), (169, 145)), 2.2, INK, mane)
                    f.line(E((181, 140), (182, 146), (178, 150)), 2.2, INK, mane)
                f.line([(160, 137), (157, 145), (160, 154)], 2.2, INK, mane)
            f.put(piece("tuft"), (174, 125), (159, 120))
        if guard:
            if down:
                f.line([(127, 207), (194, 157)], 10)
                f.line([(127, 207), (194, 157)], 6, "#7a685d")
                f.line([(127, 205.6), (194, 155.6)], 2.4, "#9f976a")
                for e, points, x, y in ((-1, [(126, 146), (120, 160), (126, 176), (140, 190), (150, 184), (142, 172), (138, 158)], 147, 191), (1, [(192, 146), (198, 158), (194, 172), (180, 178), (172, 172), (180, 160)], 176, 171)):
                    arm(points, [[(x - 9 if e < 0 else x + 2, y - 16), (x - 2 if e < 0 else x + 12, y - 12), (x - 2, y - 6), (x - 8, y - 6)]])
                    f.part([(x - 7, y - 3), (x - 2, y - 7), (x + 4, y - 7), (x + 8, y - 2), (x + 7, y + 4), (x + 1, y + 7), (x - 5, y + 5)], sky)
    if not down and over is None and not guard:
        hammer()
    if down and not guard:
        if over is None:
            x, y = X(138) + maul[0], 158 + maul[1] + dy
            f.put(piece("grip"), (138, 158), (x - maul[0] * 0.6, y - maul[1] * 0.6), maul[2] * s * 0.4, flip=s < 0)
            f.put(piece("arm"), (138, 158), (x, y), maul[2] * s, flip=s < 0)
        else:
            for e in (-1, 1):
                E = lambda *points: [(159 + maul[0] * 0.5 + e * (x - 159), y + dy) for x, y in points]
                arm(E((178, 148), (192, 150), (196, 140), (186, 126), (172, 116), (166, 122), (176, 134)), [E((188, 148), (194, 140), (186, 130), (182, 136))])
    if down:
        strokes()
    return f


def minotaur_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(sq=1 - v / 90, head=(0, v * 0.3), maul=(0, v * 0.8, 0)) for v in (0, 0, 0, 2, 3, 4, 4, 4, 4, 3, 2, 0, 0, 0, 0, 0)]
    walk = [dict(dy=dy, sq=sq, lean=lean, lag=-lean * 0.7, feet=feet, maul=(-m * s, m * 0.5, -m * 0.5)) for dy, sq, lean, feet, m in (
        (-1, 1.0, 1, (3, 0), 1), (-2, 1.01, 2, (7, 0), 3), (-1, 1.0, 1, (4, 0), 4), (1, 0.98, 0, (0, 0), 1), (-1, 1.0, -1, (0, 3), 0), (-2, 1.01, -2, (0, 7), -1), (-1, 1.0, -1, (0, 4), -1), (1, 0.98, 0, (0, 0), 0))]
    lift = dict(dy=-4, sq=1.06, step=7, lag=-3 * s, head=(0, -2), maul=(3 * s, -14, 6))
    attack = [dict(dy=-2, sq=1.02, step=3, maul=(1 * s, -7, 3))] + [lift] * 4
    if down:
        attack += [dict(dy=2, sq=0.95, step=7, lean=4, lag=4, maul=(-14, -14, -34))]
        attack += [dict(dy=3, sq=0.93, step=8, lean=-3, lag=-5, head=(0, 5), other=True, maul=(6, 2, 14), blow=(n, 90, 0, 0)) for n in (31, 32, 33)]
        attack += [dict(dy=-1, sq=1.0, step=7, maul=(4, 0), over=42), dict(dy=2, sq=0.95, step=3, lag=-3, head=(0, 3), maul=(-4, 8, -14)), dict(dy=1, sq=0.97, step=1, maul=(-1, 4, -4))]
    else:
        attack += [dict(dy=2, sq=0.95, step=7, lean=-4, lag=-4, maul=(10, 2, 0), low=True)]
        attack += [dict(dy=-3, sq=1.04, step=8, lean=3, lag=5, head=(0, -3), other=True, maul=(-4, -6, 8), blow=(n, -90, 0, 0)) for n in (31, 32, 33)]
        attack += [dict(dy=-1, sq=1.0, step=7, maul=(-4, 0), over=42), dict(dy=2, sq=0.95, step=3, lag=3, head=(0, 3), maul=(4, 8, -14)), dict(dy=1, sq=0.97, step=1, maul=(1, 4, -4))]
    guard = [dict(guard=True, dy=2, sq=0.93 - v / 120, step=2, head=(0, 8 if down else 4)) for v in (0, 0, 1, 2, 2, 2, 2, 1, 1, 0, 0)]
    return {"Idle": idle, "Walk": walk, "Attack": attack, "Guard": guard}


# ---------------------------------------------------------------- panda
PANDA_HAT = [(96, 103), (107, 98), (120, 80), (124, 76.6), (130, 76.6), (162, 99), (162, 104.6), (155, 108.6), (153, 111.6), (146, 111.6), (139, 115.6), (132, 117.6), (118, 117.6), (114, 114.6),
             (106, 112), (102, 110.6), (96, 110.6)]
PANDA_LEGS = [(98, 143), (110, 145), (114, 153), (112.4, 164.6), (104, 166.6), (95.6, 162), (95.6, 156), (99, 151)], [(141, 153), (150, 149), (154, 143), (157, 150), (159.4, 158), (157, 164.6), (145, 164.6), (141, 159)]
# Arms of the side frames: (left one, right one), then how far to move them so that they stand on both sides of the middle.
PANDA_ARMS = {"hang": ([(56, 106), (95, 106), (97, 118), (101, 123), (106, 128), (106, 141), (99, 145), (96, 150), (94, 180), (56, 180)],
                       [(153, 120), (196, 117), (196, 180), (164, 180), (164, 151), (154, 144.6), (152, 140), (152, 128)], 0),
              "out": ([(56, 118), (94, 118), (95, 130), (99, 134), (106, 138), (106, 141), (99, 145), (96, 150), (94, 180), (56, 180)],
                      [(159, 122), (196, 122), (196, 180), (164, 180), (164, 151), (154, 144.6), (152, 140), (152, 135), (156, 131)], 0),
              "high": ([(16, 50), (80, 50), (84, 94), (87, 106), (91, 112), (94, 124), (102, 130), (100, 137), (90, 137), (70, 122), (66, 136), (16, 136)],
                       [(118, 60), (172, 60), (172, 122), (158, 122), (152, 130), (147, 134), (140, 128), (140, 118), (143, 108), (146, 96), (134, 84), (118, 84)], 9)}
PANDA_FIST = [(157, 136.6), (160, 125), (164, 119), (176, 119), (176, 135), (170, 140), (168, 147), (162, 154.6), (154.6, 150), (154.6, 144), (157, 140)]  # right hand with folded sticks, frame 13


def panda(view, n, arms="hang", dy=0, sq=1, lean=0, lag=0, head=(0, 0), feet=(0, 0), step=0, left=(0, 0, 0), right=(0, 0, 0), thrust=None, ears=0, hat=0, away=False, blow=None):
    """n: the side frame that gives the arms and the sticks. arms: hang, high, or fists with folded sticks: fold, guard. left, right:
    (dx, dy, angle) of an arm around its shoulder. thrust: (height, sticks flying ahead), both arms forward instead. hat: how far it is
    pulled over the face. away: he bows away, the hat is behind the back."""
    f = Figure(256)
    night, steel, cream, shade, wood, chain = "#2d3047", "#435060", "#faf1cd", "#d7bca3", "#b3845f", "#9cbeaa"
    down = view == "down"
    s = 1 if down else -1
    f.shadow("beast", 127.5, 161.5, 70, 18)
    if blow:
        k, pivot, to, angle = blow
        whirl = lambda: f.put(arc("Panda", k), pivot, to, angle, effect=True)

    def hands():
        if thrust:
            for e in (-1, 1):
                E = lambda *points: [(127.5 + e * (x - 127.5), y) for x, y in points]
                if down:
                    y = 154 + thrust[0] + e * 2
                    m = f.part(E((145, 132), (154, 135), (153, 146), (147, y - 2), (143, y + 3), (137, y + 2), (136, y - 5), (140, 146)), night)
                    f.paint(m, E((130, y - 7), (150, y - 7), (150, y + 8), (130, y + 8)), steel)
                    f.line(E((141, y + 4), (140, y + 11)), 6.4)
                    f.line(E((141, y + 4), (140, y + 11)), 2.6, wood)
                    f.line(E((140, y + 9), (140, y + 11)), 2.6, chain)
                    if thrust[1]:
                        f.put(bits("Panda", 27, _box(214, 150, 244, 165)), (220, 157), (127.5 + e * 15, y + 26), 90 + e * 8, flip=False)
                        f._set(f.mask(_box(126.5 + e * 13, y + 16, 128.5 + e * 13, y + 18), False), chain)
                        f._set(f.mask(_box(126.5 + e * 14, y + 20, 128.5 + e * 14, y + 22), False), chain)
                else:
                    y = 100 - thrust[0] + e * 2
                    m = f.part(E((145, 138), (155, 138), (162, 124), (166, y + 3), (163, y - 3), (157, y - 4), (153, y + 2), (152, 118)), night)
                    f.paint(m, E((150, y - 6), (170, y - 6), (170, y + 7), (150, y + 7)), steel)
                    f.line(E((158, y - 4), (157, y - 12)), 6.4)
                    f.line(E((158, y - 4), (157, y - 12)), 2.6, wood)
                    f.line(E((157, y - 10), (157, y - 12)), 2.6, chain)
                    if thrust[1]:
                        f.put(bits("Panda", 27, _box(214, 150, 244, 165)), (220, 157), (127.5 + e * 28, y - 28), -90 + e * 8)
                        f._set(f.mask(_box(126.5 + e * 29, y - 19, 128.5 + e * 29, y - 17), False), chain)
                        f._set(f.mask(_box(126.5 + e * 28, y - 23, 128.5 + e * 28, y - 21), False), chain)
            return
        if arms in PANDA_ARMS:
            for e, area, way in zip((-1, 1), PANDA_ARMS[arms][:2], (left, right)):
                dx = PANDA_ARMS[arms][2]
                f.put(bits("Panda", n, area), (127.5 + e * 24 - dx, 134), (127.5 + s * e * 24 + way[0], 134 + way[1]), way[2] * s, flip=not down)
            return
        for e, way in zip((-1, 1), (left, right)):
            E = lambda *points: [(127.5 + e * (x - 127.5), y) for x, y in points]
            dy = way[1]
            if arms == "guard":
                if down:
                    m = f.part(E((146, 126), (154, 130), (157, 138), (153, 146), (144, 147), (137, 143), (137, 135), (144, 133)), night)
                    f.paint(m, E((130, 130), (148, 133), (150, 150), (130, 150)), steel)
                    f.put(bits("Panda", 13, PANDA_FIST), (163, 143), (127.5 + e * 11, 137 + dy), -24 * e, flip=e < 0)
                else:
                    f.part(E((146, 126), (154, 129), (160, 137), (159, 144), (152, 147), (146, 142)), night)
                continue
            m = f.part(E((143, 129), (152, 130), (160, 137 + dy), (160, 146 + dy), (152, 149 + dy / 2), (144, 144)), night)
            f.paint(m, E((151, 128), (170, 128), (170, 160), (153, 160)), steel)
            f.put(bits("Panda", 13, PANDA_FIST), (163, 143), (127.5 + e * (33 + way[0]), 143 + dy), way[2] * e, flip=e < 0)

    def skull():
        with f.move(127.5, 130, dx=head[0], dy=head[1], angle=lag):
            for e in (-1, 1):
                E = lambda *points: [(127.5 + e * (x - 127.5), y) for x, y in points]
                m = f.part(E((147, 114), (149, 108 - ears), (154, 106 - ears), (158, 109 - ears), (158, 114 - ears), (153, 118)), night)
                f.paint(m, E((150, 111 - ears), (154, 109 - ears), (155, 113 - ears), (151, 115 - ears)), steel)
            face = f.part([(127.5, 108), (145, 110), (152, 116), (152, 124), (145, 130), (127.5, 132), (110, 130), (103, 124), (103, 116), (110, 110)], cream)
            if down:
                f.paint(face, [(102, 122), (112, 126), (127.5, 129), (143, 126), (153, 122), (148, 134), (107, 134)], shade)
                for e in (-1, 1):
                    E = lambda *points: [(127.5 + e * (x - 127.5), y) for x, y in points]
                    f.paint(face, E((132, 116), (143, 115), (147, 119), (145, 125), (139, 126), (134, 121)), INK)
                    f.paint(face, E((136, 118), (143, 117), (145, 120), (143, 123), (139, 123)), night)
                f._set(f.mask([(124, 121), (131, 121), (131, 124), (128.6, 126), (126.4, 126), (124, 124)], False), INK)
                f.line([(123.6, 128.6), (127.5, 127), (131.4, 128.6)], 1.6, INK, face)
            else:
                f.paint(face, [(102, 108), (112, 110), (116, 122), (127.5, 128), (140, 127), (152, 122), (148, 134), (107, 134), (100, 124)], shade)
            f.put(thing("Panda", 1, PANDA_HAT), (128, 112), (127.5, (112 if down else 114) + hat), lag, flip=not down)

    if blow and not down:
        whirl()
    behind = not down and (thrust or arms == "guard")
    if behind:
        hands()
    for e, up, leg in zip((-1, 1), feet, PANDA_LEGS):
        f.put(thing("Panda", 1, leg), (127.5, 160), (127.5 + e * step, 160 - up))
    with f.move(127.5, 160, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if away:
            skull()
        trunk = f.part([(127.5, 122), (145, 124), (153, 131), (155, 142), (151, 151), (141, 156), (127.5, 157), (114, 156), (104, 151), (100, 142), (102, 131), (110, 124)], cream)
        if down:
            f.paint(trunk, [(98, 132), (112, 136), (116, 148), (126, 158), (100, 160)], shade)
            f.paint(trunk, [(96, 118), (160, 118), (160, 134), (151, 134), (147, 139), (147, 139), (142, 136), (135, 140), (135, 140), (128, 137), (120, 140), (120, 140), (114, 136), (108, 139), (108, 139), (104, 134), (96, 134)], night)
        else:
            f.paint(trunk, [(96, 142), (112, 148), (127.5, 150), (144, 148), (160, 142), (160, 162), (96, 162)], shade)
            f.paint(trunk, [(96, 118), (160, 118), (160, 138), (152, 138), (148, 142), (148, 142), (142, 139), (135, 143), (135, 143), (128, 140), (120, 143), (120, 143), (114, 139), (107, 142), (107, 142), (103, 138), (96, 138)], night)
            f.part([(124, 148), (128, 146.4), (132, 148), (133, 151.6), (130, 154.4), (126, 154.4), (123, 151.6)], cream)
        if not away:
            skull()
    flying = thrust and thrust[1]
    if blow and down and flying:
        whirl()
    if not behind:
        with f.move(dy=dy):
            hands()
    if blow and down and not flying:
        whirl()
    return f


def panda_clips(view):
    down = view == "down"
    s = 1 if down else -1
    idle = [dict(n=n, sq=1 - v / 75, lag=v * 0.3 * s) for n, v in zip(range(1, 11), (0, 1, 2, 3, 3, 3, 2, 1, 0, 0))]
    run = [dict(n=13, arms="fold", dy=dy, sq=sq, lean=lean, lag=-lean, feet=feet, ears=e, left=(0, a, -a * 2), right=(0, -a, a * 2)) for dy, sq, lean, feet, e, a in (
        (-4, 1.02, 3, (6, 0), -2, 3), (-6, 1.03, 2, (4, 1), 0, 1), (1, 0.96, 0, (0, 0), 3, -1), (-4, 1.02, -3, (0, 6), -2, -3), (-6, 1.03, -2, (1, 4), 0, -1), (1, 0.96, 0, (0, 0), 3, 1))]
    attack = [dict(n=17, sq=0.98)] + [dict(n=n, arms="high", dy=-1, sq=1.04, step=2, head=(0, -3), lag=-2 * s, ears=-2) for n in (18, 19, 20, 21)]
    if down:
        bow = dict(n=1, dy=1, sq=0.93, step=3, head=(0, 11), ears=3, hat=8)
        attack += [dict(bow, thrust=(0, False), blow=(22, (128, 140), (128, 132), 90))] + [dict(bow, thrust=(d, False), blow=(n, (192, 150), (128, 196), 90)) for n, d in ((23, 1), (24, 0), (25, 2), (26, 0))]
        attack += [dict(bow, thrust=(1, True), blow=(27, (200, 140), (134, 196), 90))]
    else:
        bow = dict(n=1, dy=0, sq=0.98, step=3, head=(0, 4), ears=3, away=True)
        attack += [dict(bow, thrust=(0, False), blow=(22, (128, 140), (128, 130), -90))] + [dict(bow, thrust=(d, False), blow=(n, (192, 150), (128, 62), -90)) for n, d in ((23, 1), (24, 0), (25, 2), (26, 0))]
        attack += [dict(bow, thrust=(1, True), blow=(27, (200, 140), (122, 66), -90))]
    attack += [dict(n=5, arms="hang" if down else "out", sq=0.96, head=(0, 2), left=(0, 1, 28), right=(0, 1, -28)), dict(n=29, sq=0.98)]
    guard = [dict(n=n, arms="guard", sq=0.94 - v / 150, head=(0, 7), hat=9 if down else 3) for n, v in zip(range(30, 38), (0, 1, 2, 2, 2, 1, 0, 0))]
    return {"Idle": idle, "Run": run, "Attack": attack, "Guard": guard}


# ---------------------------------------------------------------- troll
TROLL = {"arm": (1, [(150, 150), (156, 150), (158, 162), (153, 172), (147, 181), (141.4, 198), (141.4, 226), (146, 240), (146.6, 247), (140, 256), (106, 256), (106, 150)], "#718f5a #e0bf6d #b09377"),
         "flap": (1, [(178, 241), (198, 246), (229, 246), (230, 256), (226, 268), (222, 273), (177, 273)], "#b09377 #e0bf6d"),
         "foot": (31, [(144, 250), (170, 254), (170, 262), (166, 272), (174, 277), (172, 284), (162, 289), (150, 285), (143, 280), (147, 272), (142, 260)], "#4e5c56"),
         "ear": (1, [(154, 128), (164, 127), (171, 132), (171, 140), (172, 150), (168, 153), (154, 152)], "#718f5a #e0bf6d #b09377"),
         "grip": (1, [(211, 152), (216, 152), (232, 164), (240, 164), (256, 165), (263, 176), (262, 188), (276, 200), (276, 213), (264, 212), (258, 206), (252, 202), (246, 196), (238, 187), (232, 180), (226, 173), (220, 167), (211, 160)],
                  "#574045 #845e54 #a6805b #718f5a"),
         "maul": (28, [(126, 84), (156, 83), (197, 126), (193, 130), (193, 142), (180, 147), (150, 138), (126, 120)], "#a6805b #845e54 #574045"),
         "cross": (28, [(192, 177), (200, 182), (222, 192), (226, 186), (232, 180), (238, 174), (244, 170), (256, 168), (266, 170), (272, 178), (284, 186), (284, 198), (266, 196), (262, 200), (250, 204),
                        (246, 211), (232, 219), (222, 222), (202, 221), (192, 214)], "#718f5a #e0bf6d #b09377 #845e54 #a6805b #574045"),
         "low": (31, [(38, 118), (70, 118), (90, 136), (120, 168), (156, 200), (172, 198), (199, 198), (199, 222), (189.4, 227), (189.4, 239), (184, 239.4), (172, 230),
                      (168, 234), (150, 236), (146, 224), (124, 225), (119, 216), (118, 204), (110, 197), (102, 193), (60, 168), (38, 150)], "#a6805b #845e54 #574045 #bbad7c #718f5a #e0bf6d #b09377")}


def troll(view, dy=0, sq=1, lean=0, lag=0, head=(0, 0), feet=(0, 0), step=0, arms="rest", maul=(0, 0, 0), swing=0, roar=False, blow=None):
    """arms: rest (one hangs, one holds the club on the shoulder), cross (both hold it), low (club beside him in both hands), none
    (the club is in the arc). maul: (dx, dy, angle) of the club on the shoulder. blow: side frame of the arc, it goes round him."""
    f = Figure(384)
    light, mid, dark, high, belt = "#718f5a", "#597557", "#4e5c56", "#99a676", "#b09377"
    down = view == "down"
    s = 1 if down else -1
    X = lambda x: 193 + s * (x - 193)
    f.shadow("goblin", 193, 274, 135, 45)
    piece = lambda name: thing("Troll", *TROLL[name])

    def put(name, pivot, to, angle=0, flip=False):
        f.put(piece(name), pivot, (X(to[0]), to[1]), angle * s, flip=flip ^ (not down))

    def whirl():
        sweep = arc("Troll", blow)
        yy, xx = np.mgrid[:384, :384]
        if blow == 33:                                                                   # his shape is cut out of this one
            sweep = np.where((((xx - 193) / 90) ** 2 + ((yy - 180) / 84) ** 2 > 1)[..., None], sweep, 0).astype(np.uint8)
        f.put(sweep, (193, 200), (193, 200 if down else 190), 0 if down else 180, effect=True)
        if blow == 30:
            f.put(bits("Troll", 30, [(38, 128), (90, 128), (112, 156), (112, 178), (100, 176), (80, 150), (60, 205), (38, 205)]), (193, 200), (193, 200 if down else 190), 0 if down else 180)

    def club():
        if arms in ("rest", "cross"):
            put("maul", (165, 115), (161 + maul[0], 117 + maul[1]), maul[2])

    def skull():
        with f.move(193, 156, dx=head[0], dy=head[1], angle=lag):
            E = lambda *points: [(X(x), y) for x, y in points]
            m = f.part(E((214, 131), (221, 127), (228, 131), (228, 141), (222, 148), (214, 146)), light)
            f.paint(m, E((212, 134), (220, 133), (223, 140), (219, 150), (212, 150)), mid)
            put("ear", (163, 140), (161, 139))
            for a, b in (((193, 98), (193, 88)), ((193, 92), (187, 88)), ((193, 94), (200, 89)), ((193, 96), (186, 94))):
                f.line([a, b], 2.4)
            m = f.part([(193, 95), (197, 97), (204, 108), (211, 121), (217, 134), (219, 148), (214, 158), (193, 163), (172, 158), (167, 148), (169, 134), (175, 121), (182, 108), (189, 97)], mid)
            if down:
                f.paint(m, [(193, 96), (197, 99), (203, 111), (209, 124), (213, 138), (211, 148), (193, 150), (177, 148), (174, 138), (177, 124), (183, 111), (189, 99)], light)
                f.paint(m, [(189, 92), (197, 92), (197, 101), (189, 101)], high, False)
                f.paint(m, [(195, 105), (200, 112), (204, 122), (200, 125), (197, 117)], high)
                f.paint(m, [(188, 129), (193, 127), (198, 129), (201, 138), (197, 142), (189, 142), (185, 138)], high)
                for e in (-1, 1):
                    E = lambda *points: [(193 + e * (x - 193), y) for x, y in points]
                    f.paint(m, E((198, 133), (208, 131), (211, 136), (205, 141), (199, 138)), mid)
                    f.paint(m, E((196, 129), (199, 130), (202, 138), (199, 142), (198, 136)), dark)
                    f._set(f.mask(E((196, 132), (196, 128), (200, 129), (203, 125), (205, 128), (209, 123), (210, 127), (214, 126), (212, 131), (204, 131), (199, 134)), False), INK)
                    f._set(f.mask(E((200, 133), (202.6, 133), (202.6, 135.6), (200, 135.6)), False), "#ffffff")
                f.line([(191, 141), (195, 141)], 2, INK, m)
                if roar:
                    f._set(f.mask([(171, 145), (193, 148), (215, 145), (216, 157), (193, 161), (170, 157)], False), INK)
                    for x in (178, 184, 190, 196, 202):
                        f._set(f.mask(_box(x, 149, x + 4, 151), False), "#ffffff")
                        f._set(f.mask(_box(x, 155, x + 4, 157), False), "#ffffff")
                y = 11 if roar else 0
                f.part([(193, 149 + y), (206, 148 + y), (215, 151 + y), (217, 158 + y), (209, 166 + y * 0.6), (193, 169 + y * 0.6), (177, 166 + y * 0.6), (169, 158 + y), (171, 151 + y), (180, 148 + y)], light)
                for e in (-1, 1):
                    f.part([(193 + e * 15, 151 + y * 0.7), (193 + e * 22, 139 + y * 0.7), (193 + e * 23, 151 + y * 0.7)], "#ffffff", 2, False)
            else:
                f.paint(m, [(193, 96), (197, 99), (202, 111), (206, 124), (208, 140), (204, 152), (193, 156), (182, 152), (178, 140), (180, 124), (184, 111), (189, 99)], light)
                f.paint(m, [(189, 92), (197, 92), (197, 101), (189, 101)], high, False)
                f.paint(m, [(188, 105), (186, 112), (182, 123), (186, 125), (190, 116)], high)
                f.line([(180, 146), (193, 150), (206, 146)], 2, dark, m)

    if blow and not down:
        whirl()
    for e, up in zip((-1, 1), feet):
        if down:
            f.put(piece("foot"), (158, 284), (193 + e * (33 + step), 281 - up), flip=e > 0)
        else:
            E = lambda *points: [(193 + e * (x + step - 193), y - up) for x, y in points]
            m = f.part(E((213, 250), (238, 246), (240, 258), (236, 268), (241, 275), (236, 281), (222, 281), (215, 276), (217, 268)), dark)
            f.line(E((218, 274), (225, 277), (232, 274)), 2, INK, m)
    with f.move(193, 278, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if down:
            club()
        elif arms in ("rest", "cross"):
            put("grip", (248, 178), (248, 180))
        elif arms == "low":
            f.put(piece("low"), (150, 212), (236, 208), flip=True)
        if not down:
            skull()
            if arms in ("rest", "cross"):
                with f.move(193, 156, dx=s * maul[0], dy=maul[1], angle=maul[2] * s):    # its thin half goes over the other shoulder
                    m = f.part([(206, 120), (216, 144), (213, 148), (168, 180), (156, 168), (163, 158)], "#845e54", 2, False)
                    f.paint(m, [(206, 117), (206, 129), (162, 166), (156, 160)], "#a6805b", False)
                    f.paint(m, [(216, 149), (209, 139), (166, 174), (168, 182)], "#574045", False)
                    f.put(bits("Troll", 28, [(126, 84), (156, 83), (188, 114), (188, 126), (176, 147), (150, 138), (126, 120)]), (165, 115), (225, 117), maul[2] * s, flip=True)
        m = f.part([(193, 150), (214, 151), (232, 158), (244, 175), (250, 196), (252, 216), (248, 232), (236, 244), (215, 251), (193, 252), (171, 251), (150, 244), (138, 232), (134, 216), (136, 196), (142, 175),
                    (154, 158), (172, 151)], mid)
        if down:
            f.paint(m, [(150, 222), (160, 212), (176, 212), (193, 204), (210, 212), (226, 212), (236, 222), (240, 236), (226, 252), (160, 252), (146, 236)], light)
            f.paint(m, [(174, 209), (193, 202), (212, 209), (210, 213), (193, 207), (176, 213)], dark)
            for e in (-1, 1):
                E = lambda *points: [(193 + e * (x - 193), y) for x, y in points]
                f.paint(m, E((199, 176), (212, 172), (228, 175), (238, 188), (238, 200), (226, 209), (210, 207), (200, 196)), light)
                f.line(E((200, 201), (208, 208), (220, 211), (232, 208), (239, 199)), 2.4, INK, m)
                f.put(bits("Troll", 1, _box(173, 199, 181, 207)), (177, 203), (193 + e * 30, 201), flip=e > 0)
                for a, b in (((196, 178), (198, 182)), ((200, 184), (198, 188)), ((195, 192), (197, 195))):
                    f.line(E(a, b), 2, INK, m)
                for x, y in ((197, 224), (206, 219), (216, 226), (226, 220), (208, 234), (221, 238), (199, 242)):
                    f.line(E((x, y), (x + 2, y + 4)), 2, mid, m)
            f.line([(172, 169), (182, 175), (204, 175), (214, 169)], 2, dark, m)
        else:
            f.paint(m, [(140, 226), (160, 232), (193, 236), (226, 232), (246, 226), (246, 244), (226, 254), (160, 254), (140, 244)], light)
            for e in (-1, 1):
                E = lambda *points: [(193 + e * (x - 193), y) for x, y in points]
                f.paint(m, E((199, 164), (214, 161), (230, 168), (240, 184), (238, 200), (224, 206), (208, 202), (200, 186)), light)
                f.line(E((206, 205), (222, 210), (236, 205)), 2.4, INK, m)
                f.line(E((249, 217), (238, 224), (222, 226)), 2.4, INK, m)
                for a, b in (((207, 168), (211, 172)), ((214, 170), (218, 174)), ((226, 236), (230, 239)), ((212, 240), (216, 243))):
                    f.line(E(a, b), 2, mid, m)
            f.line([(193, 168), (193, 182), (193, 198), (193, 216)], 2.4, dark, m)
        for e in (-1, 1):                                                                # belt
            E = lambda *points: [(193 + e * (x - 193), y) for x, y in points]
            b = f.part(E((193, 247), (214, 245), (234, 237), (249, 226), (251, 232), (246, 242), (234, 250), (214, 256), (193, 258)), belt)
            f.line(E((214, 251), (232, 245), (247, 234)), 2, INK, b)
        f.put(piece("flap"), (204, 246), (193, 248), flip=not down)
        if arms in ("rest", "none") or not down:                                         # the arm with the club, from behind also the other one when it reaches ahead
            for e in (1, -1) if not down and arms != "rest" else (1,):
                E = lambda *points: [(X(193 + e * (x - 193)), y) for x, y in points]
                a = f.part(E((233, 158), (245, 161), (256, 171), (262, 185), (261, 198), (253, 204), (244, 200), (239, 187), (235, 172)), light)
                f.paint(a, E((236, 190), (250, 196), (262, 186), (266, 206), (240, 208)), mid)
                f.line(E((257, 168), (262, 164)), 2)
                f.line(E((261, 176), (266, 173)), 2)
        if arms == "rest":
            if down:
                put("grip", (248, 178), (248, 180))
            put("arm", (146, 160), (146, 161), swing)
            for a, b in (((143, 163), (135, 158)), ((131, 176), (125, 173))):
                f.line([(X(a[0]), a[1]), (X(b[0]), b[1])], 2)
        if down:
            if arms == "cross":
                a = f.part([(148, 157), (162, 158), (178, 168), (190, 177), (198, 187), (198, 215), (184, 211), (162, 203), (144, 190), (138, 172)], light)
                f.paint(a, [(136, 176), (150, 190), (166, 201), (184, 209), (206, 222), (160, 222), (130, 200)], mid)
                put("cross", (200, 195), (198, 196))
                f._set(f.mask([(184, 176), (196, 181.6), (196, 214), (184, 206)], False), light)
            if arms in ("low", "none"):
                a = f.part([(194, 201), (208, 194), (219, 182), (226, 166), (238, 161), (249, 170), (253, 188), (247, 206), (232, 217), (212, 223), (194, 224)], light)
                f.paint(a, [(224, 158), (256, 158), (258, 200), (244, 190), (234, 180), (222, 182)], mid)
                m = piece("low")
                if arms == "none":
                    m = cut(m, [(112, 199), (156, 199), (240, 170), (240, 230), (192, 226), (170, 236), (112, 236)])
                f.put(m, (150, 212), (150, 214))
            skull()
    if blow and down:
        whirl()
    return f


def troll_clips(view):
    s = 1 if view == "down" else -1
    idle = [dict(sq=1 - v / 190, lag=v * 0.3 * s, maul=(0, 0, v * 0.3), swing=-v * 0.5) for v in (0, 0, 1, 3, 4, 5, 5, 4, 2, 1, 0, 0)]
    walk = [dict(dy=dy, sq=sq, lean=lean, lag=-lean * 0.6, feet=feet, swing=swing, maul=(0, 0, lean * 0.5)) for dy, sq, lean, feet, swing in (
        (0, 0.985, 2, (5, 0), 4), (-3, 1, 3, (9, 0), 2), (-5, 1.01, 3, (7, 0), 0), (-5, 1.01, 2, (2, 0), -3), (0, 0.99, 0, (0, 0), -5), (0, 0.985, -2, (0, 5), -4), (-3, 1, -3, (0, 9), -1),
        (-5, 1.01, -3, (0, 7), 2), (-2, 1, -2, (0, 2), 4), (0, 0.965, 0, (0, 0), 5))]
    attack = [dict(arms="cross", sq=0.98, lean=2 * s, lag=3 * s, head=(0, 3), roar=True), dict(arms="cross", dy=-4, sq=1.02, lean=3 * s, lag=3 * s, head=(0, 2), roar=True, maul=(0, -4, -4)),
              dict(arms="none", sq=0.97, step=3, head=(0, 2), roar=True, blow=30), dict(arms="low", sq=0.98, step=4, lag=-4 * s, head=(0, 1), roar=True),
              dict(arms="low", sq=0.975, step=4, lag=-5 * s, head=(0, 1), roar=True), dict(arms="cross", sq=1, lag=-3 * s, head=(0, 2), roar=True, blow=33)]
    return {"Idle": idle, "Walk": walk, "Attack": attack}


# ---------------------------------------------------------------- harpoon shark
SHARK_EYE = [(82.6, 86.6), (91.4, 86.6), (91.4, 94), (90, 95.4), (82.6, 95.4)]
SHARK_FOOT = [(79, 120.6), (88, 122.6), (88, 128), (84, 130), (80, 130)]
HARPOON = [(36, 55), (42, 55), (71, 84), (69, 94), (66, 94), (44, 84)]                   # frame 14: the blade and half of the shaft


def harpoon_shark(view, dy=0, sq=1, lean=0, feet=(0, 0), arms=(-38, -38), tail=0, fin=0, harpoon=None, narrow=False):
    """arms: angle of both fins, 0 hangs, above it stands out, below it lies on the belly. harpoon: angle of it in the raised
    fin on the left of the front view, 0 is up. narrow: the eyes of the throw."""
    f = Figure(192)
    teal, dark, light, belly, tooth, steel = "#289092", "#195d6b", "#40ac92", "#bfc3bf", "#e0dbcf", "#6f9193"
    down = view == "down"
    s = 1 if down else -1
    f.shadow("beast", 92.5, 128, 42, 15)

    def weapon():
        x, y = 92.5 - s * 23, 89
        f.put(thing("Harpoon Shark", 14, HARPOON), (66, 91), (x, y), (40 + harpoon) * s if down else -40 + harpoon * s, flip=not down)
        with f.move(x, y, angle=harpoon * s):
            f.line([(x, y + 1), (x, y + 17)], 5.6)
            f.line([(x, y + 1), (x, y + 15)], 2, "#9ec9be")
            f.line([(x - 0.8, y + 1), (x - 0.8, y + 15)], 1.2, steel)

    def raised():
        X = lambda *points: [(92.5 + s * (x - 92.5), y) for x, y in points]
        m = f.part(X((64, 90), (67, 86), (73, 88), (78, 97), (79, 106), (72, 104), (66, 98)), teal)
        f.paint(m, X((62, 92), (68, 98), (80, 102), (80, 110), (62, 106)), dark)

    def flipper(e, angle):
        x = 92.5 + e * 21
        with f.move(x, 100, angle=-angle * e):
            E = lambda *points: [(x + e * a, 100 + b) for a, b in points]
            m = f.part(E((-4, -3), (3, -4), (4.4, 3), (3.4, 10), (0.6, 16.6), (-1.6, 16.6), (-3.4, 9)), teal)
            f.paint(m, E((1.4, -6), (8, -6), (8, 18), (0.4, 18), (2, 8)), dark)

    if harpoon is not None and not down:
        weapon()
    for e, up in zip((-1, 1), feet):
        f.put(thing("Harpoon Shark", 0, SHARK_FOOT, dark), (84, 124), (92.5 + e * 11, 124 + min(dy, 0) * 0.8 - up * 0.6), flip=e > 0)
    with f.move(92.5, 124, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if down:
            with f.move(92.5, 70, angle=fin):
                m = f.part([(92.5, 58.6), (92.5, 58.6), (95.4, 63), (97, 71), (88, 71), (89.6, 63)], dark)
                f.paint(m, [(92.5, 57), (88, 64), (87, 72), (92, 72)], teal)
        else:
            for e, a in zip((-1, 1), arms):
                if a is not None and a <= 20:
                    flipper(e, max(a, 8))
        m = f.part([(92.5, 67), (103, 69), (111, 76), (115, 87), (115, 99), (112, 110), (105, 118), (97, 121), (88, 121), (80, 118), (73, 110), (70, 99), (70, 87), (74, 76), (82, 69)], teal)
        for e in (-1, 1):
            f.paint(m, [(92.5 + e * x, y) for x, y in ((24, 78), (20.4, 88), (20, 101), (16, 111), (7, 119), (7, 124), (24, 124))], dark)
        f.paint(m, [(80, 75), (86, 72.4), (88.6, 73), (87, 78), (82, 80.6), (79, 79)], light)
        f.paint(m, [(76, 81), (78.4, 80), (78.4, 84), (76, 84)], light, False)
        if down:
            f.paint(m, [(70, 97), (76, 94), (84, 91.4), (92.5, 90.6), (101, 91.4), (109, 94), (115, 97), (112.6, 106), (107, 113), (98, 116), (87, 116), (78, 113), (72.4, 106)], belly)
            for x, y in ((81, 112), (86, 114), (91, 115.6), (100, 113.6), (105, 112)):
                f.line([(x, y), (x, y + 4)], 1.4, teal, m)
            for e in (-1, 1):
                E = lambda *points: [(92.5 + e * x, y) for x, y in points]
                f.put(bits("Harpoon Shark", 18 if narrow else 0, [(88.6, 92), (99.4, 92), (99.4, 97), (88.6, 97)] if narrow else SHARK_EYE), (94, 94) if narrow else (87, 91), (92.5 + e * 14, 89), flip=e > 0)
            f.paint(m, [(87, 82), (92.5, 80.6), (98, 82), (99.4, 85.6), (92.5, 88), (85.6, 85.6)], dark)
            f.line([(89, 78), (96, 77.4)], 1.4, dark, m)
            for a, b in (((79, 103), (84, 98.6)), ((106, 103), (101, 98.6)), ((84, 98.6), (101, 98.6))):
                f.line([a, b], 3, teal, m)
            f.line([(78, 102), (81, 97.4), (86, 94.8), (92.5, 94), (99, 94.8), (104, 97.4), (107, 102)], 2.6, INK, m)
            for x, y in ((82.8, 97.8), (87.6, 96), (92.5, 95.6), (97.4, 96), (102.2, 97.8)):
                f._set(m & f.mask([(x - 1.8, y), (x + 1.8, y), (x + 1, y + 4), (x - 1, y + 4)], False), tooth)
        else:
            f.line([(80, 103), (92.5, 107), (105, 103)], 1.6, dark, m)
            with f.move(92.5, 84, angle=fin):
                b = f.part([(92.5, 58), (92.5, 58), (96, 64), (97.4, 76), (94.6, 86), (90.4, 86), (87.6, 76), (89, 64)], dark)
                f.paint(b, [(92, 57), (88, 65), (86, 76), (90, 86), (92, 80)], teal)
            if harpoon is None:                                                          # the next harpoon
                b = f.part([(86.6, 91), (98.4, 91), (96.6, 98), (92.5, 102), (88.4, 98)], steel, 2, False)
                f.paint(b, [(92.5, 90), (99, 90), (97, 99), (92.5, 103)], "#365862", False)
            with f.move(92.5, 106, angle=tail):
                b = f.part([(90.4, 106), (94.6, 106), (96, 112), (103, 117), (107, 123.6), (107, 123.6), (99, 122), (92.5, 117.6), (86, 122), (78, 123.6), (78, 123.6), (82, 117), (89, 112)], dark)
                f.paint(b, [(90, 104), (92.4, 104), (92, 114), (84, 120), (76, 125), (82, 116), (88, 112)], teal)
        if down and harpoon is not None:
            weapon()
        for e, a in zip((-1, 1), arms):
            if a is not None and (down or a > 20):
                flipper(e, a)
        if harpoon is not None:
            raised()
    return f


def harpoon_shark_clips(view):
    down = view == "down"
    s = 1 if down else -1
    both = lambda a, b: (a, b) if down else (b, a)                                       # the throwing fin first
    idle = [dict(sq=1 - v / 60, arms=(-38 + v * 3,) * 2, tail=t) for v, t in ((0, 0), (1, 5), (1, 8), (2, 5), (3, 0), (2, -5), (1, -8), (0, -5))]
    run = [dict(dy=dy, sq=sq, lean=lean, feet=feet, arms=(a, a), tail=t, fin=-lean * 2) for dy, sq, lean, feet, a, t in (
        (0, 0.95, 2, (2, 0), 30, 12), (-3, 1, 4, (5, 0), 75, 16), (-3, 1.01, 3, (3, 0), 45, 8), (0, 0.95, -2, (0, 2), -20, -12), (-3, 1, -4, (0, 5), -42, -16), (-3, 1.01, -3, (0, 3), -30, -8))]
    throw = [dict(sq=1.01, lean=-2 * s, arms=both(None, -36), harpoon=-36), dict(sq=0.98, lean=-4 * s, arms=both(None, 20), harpoon=8)]
    throw += [dict(sq=v, dy=0, lean=-3 * s, arms=both(None, 52), harpoon=172 if down else 0, tail=10) for v in (0.94, 0.92)]
    throw += [dict(sq=0.9 if down else 1.02, dy=3 if down else -4, lean=3 * s, arms=both(-52, 70), narrow=True, tail=-16, feet=(0, 0) if down else (3, 3)),
              dict(sq=0.94, dy=1 if down else -1, lean=2 * s, arms=both(-48, 20), tail=-8), dict(sq=0.97, arms=both(-44, -20), tail=4), dict()]
    return {"Idle": idle, "Run": run, "Throw": throw}


# ---------------------------------------------------------------- paddle shark
WOOD = "#a79158 #6d5e51"
PADDLES = {"hold": (0, [(64, 134), (64, 120), (90, 110), (110, 102), (120, 90), (150, 74), (164, 74), (164, 92), (140, 110), (122, 112), (90, 126), (80, 134)], (102, 112)),
           "back": (15, [(36, 30), (52, 30), (76, 54), (114, 92), (114, 100), (104, 100), (72, 70), (60, 68), (36, 46)], (104, 96)),
           "bent": (16, [(38, 32), (52, 32), (80, 46), (102, 66), (110, 84), (110, 98), (104, 98), (98, 76), (82, 62), (60, 62), (38, 48)], (107, 92)),
           "down": (18, [(84, 95), (94, 95), (96, 102), (112, 101), (140, 108), (186, 112), (186, 135), (160, 135), (134, 124), (110, 110), (84, 108)], (96, 104))}
STALK = [(57, 79), (74, 79), (81, 80), (84, 84), (84, 90), (81, 92.6), (75, 94.6), (72, 99), (66, 101), (57, 100)]


def paddle_shark(view, dy=0, sq=1, lean=0, feet=(0, 0), stalks=0, tail=0, paddle=("hold", 0, 0, 0), grit=0, step=0, blow=None):
    """paddle: (piece, dx, dy, angle). stalks: how far the eyes swing. grit: wider mouth. blow: side frame of the arc."""
    f = Figure(192)
    skin, dark, light, belly, tooth = "#6f9193", "#365862", "#8db3a5", "#b9cbc4", "#e0dbcf"
    down = view == "down"
    s = 1 if down else -1
    X = lambda *points: [(95.5 + s * (x - 95.5), y) for x, y in points]
    f.shadow("beast", 95.5, 126, 40, 13)
    name, px, py, angle = paddle

    def wood():
        n, area, hands = PADDLES[name]
        to = {"hold": (100, 112), "back": (95, 99), "bent": (95, 96), "down": (95.5, 102)}[name]
        turn = 90 * s if name == "down" else 0
        if name == "hold":                                                               # under the fins of the side frame
            x, y = 95.5 + s * (to[0] - 95.5 + px), to[1] + py + dy
            with f.move(x, y, angle=angle * s):
                for width, color in ((5.8, INK), (2.4, "#a79158")):
                    f.line([(x - s * 20, y + 10.4), (x + s * 20, y - 9.4)], width, color)
        f.put(thing("Paddle Shark", n, area, WOOD), hands, (95.5 + s * (to[0] - 95.5 + px), to[1] + py + dy), turn + angle * s, flip=not down and name != "down")

    def whirl():
        y = 96 if down else 104
        f.put(arc("Paddle Shark", blow), (95, 104), (95.5, y), 90 * s, effect=True)
        if blow == 17:
            f.put(bits("Paddle Shark", 17, [(122, 112), (150, 112), (150, 118), (184, 121), (184, 134), (150, 134), (120, 128), (112, 122)]), (95, 104), (95.5, y), 90 * s)

    def fin(*points):
        m = f.part(X(*points), skin)
        f.paint(m, [(x, y + 5) for x, y in X(*points)], dark)
        f.paint(m, [(x, y - 1.4) for x, y in X(*points)], skin)

    if not down:
        if blow:
            whirl()
        if name in ("hold", "down") and blow != 17:
            wood()
    for e, up in zip((-1, 1), feet):
        x, y = 95.5 + e * (9 + step), 124 + min(dy, 0) * 0.8 - up * 0.6
        f.part([(x - 4, y - 5), (x + 4, y - 5), (x + e * 2, y + 2), (x - e * 1, y + 1)], dark)
    with f.move(95.5, 122, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if not down:
            for e in (-1, 1):
                f.part([(95.5 + e * x, y) for x, y in ((19, 101), (23, 103), (26, 109), (24, 114), (18, 112))], skin)
        for e in (-1, 1):
            with f.move(95.5 + e * 15, 84, angle=e * stalks):
                if down:
                    f.put(thing("Paddle Shark", 0, STALK, "#6f9193 #365862 #fef07c"), (80, 86), (95.5 + e * 16, 82), e * stalks, flip=e > 0)
                else:
                    E = lambda *points: [(95.5 + e * x, y) for x, y in points]
                    m = f.part(E((12, 77), (22, 77), (29, 77), (34, 80), (35, 86), (32, 93), (27, 94), (23, 90), (18, 89), (12, 90)), skin)
                    f.paint(m, E((10, 85), (20, 84.6), (27, 87), (33, 84), (40, 82), (38, 98), (10, 98)), dark)
                    f.line(E((25, 79), (24, 84)), 1.6, dark, m)
        m = f.part([(95.5, 64), (105, 66), (112, 73), (115.5, 83), (117.6, 95), (117, 107), (111, 116.6), (103, 120.6), (88, 120.6), (80, 116.6), (74, 107), (73.4, 95), (75.5, 83), (79, 73), (86, 66)], skin)
        for e in (-1, 1):
            f.paint(m, [(95.5 + e * x, y) for x, y in ((25, 78), (19, 88), (18.4, 100), (15, 110), (6, 118), (6, 124), (25, 124))], dark)
        f.paint(m, [(99, 67), (104, 68), (108, 72), (107, 75), (103, 72), (99, 71)], light)
        f.paint(m, [(94.4, 70), (97.6, 70), (97.6, 73), (94.4, 73)], light, False)
        for e in (-1, 1):                                                                # gills
            for a, b in (((15, 74), (11.6, 79)), ((18, 79), (15, 83))):
                f.line([(95.5 + e * a[0], a[1]), (95.5 + e * b[0], b[1])], 1.8, dark, m)
        if down:
            f.paint(m, [(83, 96), (89, 92), (95.5, 91), (102, 92), (108, 96), (111.4, 104), (109, 112), (102, 116), (89, 116), (82, 112), (79.6, 104)], belly)
            f.paint(m, [(91.4, 95.4), (99.6, 95.4), (98, 98.4), (93, 98.4)], skin)
            g = grit
            w = lambda points: [(95.5 + e * (x - 95.5), y) for e, run in ((1, points), (-1, points[::-1])) for x, y in run]
            f.paint(m, w([(95.5, 78 - g * 0.3), (103, 79.4 - g * 0.3), (109 + g, 84), (112 + g, 93), (108 + g, 94.6), (102, 91.4), (95.5, 90.4)]), dark)
            f._set(m & f.mask(w([(95.5, 79.8 - g * 0.3), (102.4, 81 - g * 0.3), (107.4 + g, 85), (109.8 + g, 92), (107 + g, 92.4), (101.6, 89.6), (95.5, 88.6)])), INK)
            for x in (-10.4, -6.4, -2.2, 2.2, 6.4, 10.4):
                y = 81.4 + x * x * 0.032 - g * 0.2
                f._set(m & f.mask([(95.5 + x - 1.6, y), (95.5 + x + 1.6, y), (95.5 + x + 1.4, y + 3), (95.5 + x - 1.4, y + 3)], False), tooth)
                if abs(x) < 10:
                    f._set(m & f.mask([(95.5 + x - 1.6, y + 4.4), (95.5 + x + 1.6, y + 4.4), (95.5 + x + 1.6, y + 6.2), (95.5 + x - 1.6, y + 6.2)], False), tooth)
        else:
            f.line([(82, 100), (95.5, 103), (109, 100)], 1.6, dark, m)
            f.line([(95.5, 74), (95.5, 90)], 1.6, dark, m)
            with f.move(95.5, 105, angle=tail):
                b = f.part([(93, 105), (98, 105), (99, 111), (105, 116), (108, 122.6), (108, 122.6), (101, 121), (95.5, 116.6), (90, 121), (83, 122.6), (83, 122.6), (86, 116), (92, 111)], dark)
                f.paint(b, [(93, 103), (95.6, 103), (95, 113), (88, 118), (81, 124), (86, 115), (91, 111)], skin)
    with f.move(dy=dy):
        if down:
            if name == "hold" and blow is None:
                with f.move(dy=-dy):
                    wood()
                with f.move(dx=px, dy=py):
                    fin((75, 105), (81, 107), (89, 112), (95, 116), (92, 119.6), (84, 119.6), (77, 116), (73, 110))
                    fin((118, 98), (121, 103), (120, 109), (114, 110), (111, 106), (113, 101))
            elif name in ("back", "bent"):
                with f.move(dy=-dy):
                    wood()
                fin((75, 100), (79, 94), (86, 89), (92, 90), (91, 95), (85, 100), (79, 105))
                fin((117, 98), (112, 93), (104, 92), (99, 96), (101, 100), (108, 100), (114, 105))
            else:
                if blow:
                    whirl()
                if blow != 17:
                    with f.move(dy=-dy):
                        wood()
                fin((75, 98), (81, 97), (88, 99), (94, 102), (92, 106.6), (84, 106), (76, 105))
                fin((116, 98), (110, 97), (103, 99), (97, 103), (99, 107.6), (107, 106), (115, 105))
        elif name in ("back", "bent"):                                                   # over the shoulder, towards us
            n, area, hands = PADDLES[name]
            f.put(cut(thing("Paddle Shark", n, area, WOOD), [(30, 20), (100, 20), (100, 80), (88, 84), (30, 84)]), hands, (95.5 - (px - 0.5), (99 if name == "back" else 96) + py), -angle, flip=True)
    return f


def paddle_shark_clips(view):
    s = 1 if view == "down" else -1
    idle = [dict(sq=1 - v / 60, stalks=v, tail=t, paddle=("hold", 0, v * 0.6, 0)) for v, t in ((0, 0), (1, 5), (2, 8), (3, 5), (4, 0), (2, -5), (1, -8), (0, -5))]
    run = [dict(dy=dy, sq=sq, lean=lean, stalks=st, feet=feet, tail=t, paddle=("hold", 0, py, a)) for dy, sq, lean, st, feet, t, py, a in (
        (0, 0.94, 2, 6, (2, 0), 12, 1, 0), (-4, 1.01, 3, 0, (5, 0), 16, 0, -2), (-5, 1.01, 2, -5, (3, 0), 8, -1, -2),
        (0, 0.94, -2, 6, (0, 2), -12, 1, 1), (-4, 1.01, -3, 0, (0, 5), -16, 0, 2), (-3, 1, -2, -5, (0, 3), -8, 0, 1))]
    attack = [dict(sq=0.98, lean=-2 * s, paddle=("hold", -3, -6, -38)), dict(sq=0.99, lean=-3 * s, stalks=-4, step=4, paddle=("back", 0, 0, 0), tail=10),
              dict(sq=1.02, lean=-4 * s, stalks=-8, step=4, paddle=("bent", 0, 0, 0), tail=14)]
    attack += [dict(sq=0.95 if s > 0 else 1, dy=1 if s > 0 else -2, lean=2 * s, stalks=8, grit=2, paddle=("down", 0, 0, 0), tail=-16, blow=17),
               dict(sq=1.0, dy=0 if s > 0 else -3, lean=2 * s, stalks=3, grit=2, paddle=("down", 0, 0 if s > 0 else 2, 0), tail=-12, blow=18), dict(sq=0.95, stalks=4, paddle=("hold", 2, 2, 4), tail=6)]
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- bomb fish
BOMB = {"lips": (0, [(95, 88), (100, 81), (110, 80.6), (114, 84), (113.6, 91), (108, 95), (101, 98), (97.4, 98.6), (96, 92)], (104.6, 89.4)),
        "eye": (0, [(76.6, 87), (85.4, 87), (85.4, 96.4), (76.6, 96.4)], (80.6, 91.6)),
        "fin": (8, [(56, 103), (64, 102), (70, 104), (74.6, 106.6), (74.6, 109.6), (69, 110), (66.6, 113), (65, 117), (60, 117.4), (56, 110)], (74, 108)),
        "wide": (17, [(80, 76), (82, 66), (92, 59), (104, 57.6), (118, 60), (124.4, 67), (125, 80), (121, 88), (114, 94.6), (100, 95.6), (88, 91), (82, 84)], (103.4, 76.4)),
        "up": (18, [(88, 70), (92, 60), (100, 55), (112, 54), (122, 61), (124, 72), (121, 82), (113, 88.4), (100, 90), (90, 84)], (105.4, 72)),
        "small": (19, [(95, 88), (97, 80), (104, 77), (112, 78.6), (115.6, 84), (114, 93), (106, 99), (98, 97)], (105.4, 88))}


def bomb_fish(view, dy=0, sq=1, lean=0, feet=(0, 0), fins=(0, 0), tail=0, mouth="lips", my=0, full=0, eyes=0, blow=None):
    """fins: angles of both, above 0 is up. mouth: piece of the side frames, my: how far up it slides. full: 0..1, the belly of a
    gulp. eyes: 0 open, 1 half shut, 2 shut. blow: side frame with the drops."""
    f = Figure(192)
    orange, red, sand, belly, tan = "#be7a42", "#945656", "#c4a05c", "#e6d579", "#b98664"
    down = view == "down"
    wide = 1 + full * 0.45
    M = lambda e, *points: [(94.5 + e * (x - 94.5) * wide, 122 + (y - 122) * (1 - full * 0.16)) for x, y in points]
    f.shadow("beast", 94.5, 127, 42 * (1 + full * 0.55), 13)
    if blow:
        f.put(cut(arc("Bomb Fish", blow), _box(0, 100, 192, 192)), (95, 124), (94.5, 124), effect=True)

    def jaws(y=0):
        n, area, pivot = BOMB[mouth]
        f.put(bits("Bomb Fish", n, area), pivot, (94.5, y - my), 31 if mouth == "lips" else 0)

    def drops():
        if blow:
            f.put(cut(arc("Bomb Fish", blow), _box(0, 0, 192, 96)), (105.4, 72), (94.5, 73), effect=True)

    if not down:
        if mouth in ("wide", "up"):                                                      # it spits upwards: the rim of the lips from behind
            with f.move(94.5, 122, dy=dy, angle=lean):
                jaws({"wide": 76, "up": 73}[mouth])
        drops()
    for e, up in zip((-1, 1), feet):
        x, y = 94.5 + e * 10, min(dy, 0) * 0.8 - up * 0.6
        m = f.part([(x - 5, 116 + y), (x + 5, 116 + y), (x + 3.4, 123 + y), (x + e * 0.6, 126.6 + y), (x - 3.4, 123 + y)], red)
        if down:
            f.paint(m, [(x - 3, 114 + y), (x + 3, 114 + y), (x + 2, 121 + y), (x, 123 + y), (x - 2, 121 + y)], orange)
    with f.move(94.5, 122, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        side_fins = lambda: [f.put(bits("Bomb Fish", *BOMB["fin"][:2]), BOMB["fin"][2], M(e, (117, 104))[0], e * -a * 1.0, flip=e > 0) for e, a in zip((-1, 1), fins)]
        if not down:
            side_fins()
        for x, y in ((94.5, 69.6), (84, 72), (105, 72), (75.6, 79), (113.4, 79), (70.6, 88), (118.4, 88), (68.6, 98), (120.4, 98)):
            f.part([(px + dx, py + ddy) for px, py in M(1, (x, y)) for dx, ddy in ((0, -2.4), (2.4, 0), (0, 2.4), (-2.4, 0))], orange)
        m = f.part(M(1, (94.5, 69.6), (105, 72), (113.6, 79), (118.6, 89), (120, 100), (116.6, 111), (108, 118.6), (94.5, 121.4), (81, 118.6), (72.4, 111), (69, 100), (70.4, 89), (75.4, 79), (84, 72)), orange)
        if down:
            for e in (-1, 1):
                f.paint(m, M(e, (121, 90), (114, 100), (113, 112), (104, 122), (124, 124), (126, 90)), red)
            f.paint(m, M(1, (77, 101), (86, 98), (94.5, 99), (103, 98), (112, 101), (115, 109), (108, 118), (94.5, 121), (81, 118), (74, 109)), tan)
            f.paint(m, M(1, (78.6, 103), (86, 100), (94.5, 101), (103, 100), (110.4, 103), (112.4, 109), (106, 115), (94.5, 117), (83, 115), (76.6, 109)), belly)
            f.paint(m, M(1, (90, 76), (98, 75), (102, 78), (97, 81.6), (88, 81)), red)
            for x, y in ((82, 78), (106, 77), (94, 73), (88, 84), (101, 84.4)):
                f.paint(m, M(1, (x - 2.4, y - 1.4), (x + 2, y - 1.4), (x + 2.4, y + 1.4), (x - 2, y + 1.4)), sand, False)
            for e in (-1, 1):
                f.paint(m, M(e, (108, 84), (115, 87), (117.6, 94), (114, 101), (106, 103), (100, 99), (99, 91), (102, 86)), tan)
                f.paint(m, M(e, (108, 85), (114, 88), (116, 94), (112.6, 100), (106, 101.4), (101.4, 98), (100.6, 92), (103, 87)), belly)
                x, y = M(e, (113.4, 86))[0]
                if eyes == 0:
                    f.put(bits("Bomb Fish", *BOMB["eye"][:2]), BOMB["eye"][2], (x, y), flip=e > 0)
                else:
                    if eyes == 1:
                        f._set(m & f.mask(_box(x - 3, y, x + 3, y + 3), False), "#fef07c")
                        f.line([(x - 3, y + 4), (x + 3, y + 4)], 1.4, INK, m)
                    f.line([(x - 4, y + 1), (x - e * 1, y if eyes == 1 else y + 3), (x + 4, y + 1)], 2, INK, m)
            if mouth == "gulp":
                arch = M(1, (78, 98), (80, 91), (87, 86), (94.5, 84.6), (102, 86), (109, 91), (111, 98), (104, 95), (94.5, 93), (85, 95))
                f.part(arch, "#785680")
                f._set(f.mask([(x, y + 2.6) for x, y in arch]) & m, "#f780cd")
                f.part(M(1, (77, 104), (80, 96.6), (88, 92), (94.5, 91), (101, 92), (109, 96.6), (112, 104), (110, 112), (102, 118), (94.5, 119), (87, 118), (79, 112)), belly)
            else:
                jaws({"lips": 91, "wide": 78, "up": 73, "small": 88}[mouth])
            side_fins()
        else:
            f.paint(m, M(1, (66, 104), (76, 106), (86, 110), (94.5, 111), (103, 110), (113, 106), (123, 104), (122, 124), (67, 124)), red)
            f.paint(m, M(1, (88, 80), (95, 77), (103, 80), (102, 86), (95, 88.6), (87, 86)), red)
            for x, y, a, b in ((76, 92, 4, 2.6), (112, 93, 4, 2.6), (94, 97, 4, 2.4), (80, 82, 3, 2)):
                f.paint(m, M(1, (x - a, y), (x, y - b), (x + a, y), (x, y + b)), red)
            for x, y in ((84, 76), (105, 76), (94, 73.6), (82, 89), (107, 88), (93, 92), (74, 98), (115, 99), (101, 101), (87, 101)):
                f.paint(m, M(1, (x - 2.6, y - 1.6), (x + 2, y - 1.6), (x + 2.6, y + 1.4), (x - 2, y + 1.4)), sand, False)
            x, y = M(1, (94.5, 110))[0]
            with f.move(x, y, angle=tail):
                b = f.part([(x - 2.4, y - 2), (x + 2.4, y - 2), (x + 3, y + 3), (x + 9, y + 5), (x + 10, y + 10), (x + 5, y + 12.6), (x, y + 9), (x - 5, y + 12.6), (x - 10, y + 10), (x - 9, y + 5), (x - 3, y + 3)], red)
                for e in (-1, 1):
                    f.line([(x + e * 2, y + 5), (x + e * 6, y + 7), (x + e * 5.6, y + 9.6)], 1.6, INK, b)
    if down:
        drops()
    return f


def bomb_fish_clips(view):
    down = view == "down"
    idle = [dict(sq=1 - v / 55, fins=(a, a), tail=t) for v, a, t in ((0, 0, 0), (0, 4, 6), (1, 8, 10), (2, 10, 6), (2, 6, 0), (1, 0, -6), (1, -4, -10), (0, -2, -6))]
    run = [dict(dy=dy, sq=sq, lean=lean, feet=feet, fins=(a, b), tail=t) for dy, sq, lean, feet, a, b, t in (
        (-4, 1.02, 3, (5, 0), 16, 30, 12), (-2, 1.01, 2, (3, 0), 26, 36, 8), (1, 0.93, 0, (0, 0), -6, -6, 0), (-4, 1.02, -3, (0, 5), 30, 16, -12), (-2, 1.01, -2, (0, 3), 36, 26, -8), (1, 0.93, 0, (0, 0), -6, -6, 0))]
    gulp = "gulp" if down else "lips"
    shoot = [dict(sq=0.95, fins=(10, 10)), dict(sq=0.9, full=0.8, mouth=gulp, fins=(24, 24)), dict(sq=0.92, full=1, mouth=gulp, fins=(32, 32)),
             dict(dy=-1, sq=1, mouth="wide", my=3, fins=(-34, -34), feet=(0, 0), blow=17), dict(sq=1.02, mouth="up", my=0, fins=(-50, -50), eyes=1, blow=18),
             dict(sq=0.93, mouth="small" if down else "lips", fins=(-14, -14), eyes=2, blow=19), dict(sq=0.97, fins=(-8, -8), eyes=1, blow=20)]
    return {"Idle": idle, "Run": run, "Shoot": shoot}


# ---------------------------------------------------------------- pig
def _soft(f, m, color, area):
    """The outline of a part in another colour inside the area: the pack draws ink only on the shaded side of soft bodies."""
    r = range(-2, 3)
    wide = np.any([np.roll(m, (y, x), (0, 1)) for y in r for x in r if x * x + y * y <= 4.5], 0)
    f._set(wide & ~m & f.mask(area, False), color)


def _pig(f, view, dy=0, sq=1, lean=0, feet=(0, 0), ears=0, tail=0, legs=None):
    """A pig in the coordinates of its own frame. ears: angle, above 0 is up. tail: angle of the curl. legs: draws those of a rider."""
    pink, shade, dark, light = "#db8594", "#a76883", "#815773", "#ebb39f"
    down = view == "down"
    M = lambda e, *points: [(94.5 + e * (x - 94.5), y) for x, y in points]
    for e, up in zip((-1, 1), feet):
        x, y = 94.5 + e * 10.6, min(dy, 0) - up
        leg = f.part([(x - 4.4, 114 + y), (x + 4.4, 114 + y), (x + 2.6, 126 + y), (x - 2.6, 126 + y)], shade, 2, False)
        f.paint(leg, [(x - 6, 112 + y), (x - 1.4, 112 + y), (x - 1, 128 + y), (x - 6, 128 + y)], dark, False)
    with f.move(94.5, 122, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        def flaps():
            for e in (-1, 1):
                with f.move(94.5 + e * 14, 91, angle=-e * ears):
                    m = f.part(M(e, (107.4, 90), (111, 87), (116, 87), (119.6, 91), (120, 96), (120, 96), (115.6, 94.6), (111.6, 96)), pink)
                    f.paint(m, M(e, (104, 92.6), (112, 91.6), (116, 92.6), (122, 98), (112, 99), (104, 98)), shade, False)
        if not down:
            flaps()
        m = f.part([(94.5, 85), (105, 87), (113, 93.6), (117, 103), (115.6, 112), (108, 118.6), (94.5, 120.6), (81, 118.6), (73.4, 112), (72, 103), (76, 93.6), (84, 87)], pink)
        _soft(f, m, dark, _box(40, 60, 150, 110))
        for e in (-1, 1):
            f.paint(m, M(e, (112, 90), (114, 98), (113, 108), (118, 116), (124, 104), (118, 90)), shade, False)
        f.paint(m, [(68, 109), (80, 112), (94.5, 114.6), (109, 112), (121, 109), (121, 126), (68, 126)], shade, False)
        f.paint(m, [(68, 114), (80, 116), (94.5, 117.6), (109, 116), (121, 114), (121, 126), (68, 126)], dark, False)
        if down:
            f.paint(m, [(80, 91), (84, 89), (85.6, 92), (83, 97), (79.6, 97)], light, False)
            f.paint(m, [(100, 91), (107, 89), (110, 91), (105, 95), (100.6, 97)], light, False)
            for e in (-1, 1):                                                            # shut eyes
                f.paint(m, M(e, (103, 99), (108, 98), (111.6, 101), (111, 105), (105, 105), (102.6, 102)), shade)
                f._set(f.mask(M(e, (104, 99.6), (106.4, 99.6), (106.4, 102), (104, 102)), False), INK)
                f._set(f.mask(M(e, (106.4, 102), (109, 102), (109, 104.4), (106.4, 104.4)), False), INK)
            f.part([(86, 110), (94.5, 112), (103, 110), (101, 117.6), (94.5, 119), (88, 117.6)], INK, 1)
            f._set(f.mask([(94.5, 99.6), (101.4, 101.4), (104.2, 107.6), (101.4, 113.8), (94.5, 115.4), (87.6, 113.8), (84.8, 107.6), (87.6, 101.4)]), shade)
            f._set(f.mask([(94.5, 101.8), (99.8, 103.2), (102, 108), (99.8, 113), (94.5, 114.6), (89.2, 113), (87, 108), (89.2, 103.2)]), light)
            for e in (-1, 1):
                f._set(f.mask(M(e, (96.4, 106), (98, 105), (99.4, 106), (99.4, 110), (98, 111), (96.4, 110)), False), dark)
            if legs:
                legs()
            flaps()
        else:
            f.paint(m, [(79, 92), (84, 89.4), (87, 92), (83, 96), (79.6, 98)], light, False)
            f.paint(m, [(98, 89), (106, 90), (109, 93), (103, 94), (98.6, 93)], light, False)
            f.paint(m, [(90, 87), (94.5, 86), (97, 90), (95, 97), (92, 96)], shade)
            f.paint(m, [(86, 104), (94.5, 101), (103, 104), (100, 111), (95.6, 120), (93.4, 120), (89, 111)], shade)
            f.line([(94.5, 108), (94.5, 122)], 2.2, dark, m)
            with f.move(94.5, 107, angle=tail):
                f.line([(94.5, 108), (98.4, 105), (98.8, 100.6), (95.4, 97.8), (91.4, 99), (90.4, 102.4), (93, 104.2)], 2.6)
            if legs:
                legs()


def pig(view, **pose):
    f = Figure(192)
    f.shadow("goblin", 92.5, 127.5, 40, 13)
    _pig(f, view, **pose)
    return f


PIG_RUN = [dict(dy=-4, lean=2, feet=(4, 1), ears=16, tail=14), dict(dy=-3, sq=1.01, lean=1, feet=(1, 4), ears=22, tail=6), dict(dy=1, sq=0.96, lean=-2, feet=(0, 1), ears=-4, tail=-12),
           dict(dy=1, sq=0.88, lean=-1, ears=-12, tail=-6)]


def pig_clips(view):
    return {"Idle": [dict(sq=1 - v / 38, ears=-v * 3, tail=t) for v, t in zip((0, 0, 1, 2, 2, 2, 2, 1, 0, 0), (0, 6, 10, 6, 0, -6, -10, -6, 0, 0))], "Run": PIG_RUN}


def rider(view, pig=None, blow=None, knees=0, rein=True, **pose):
    """The spear goblin on the pig. knees: how far his legs fly out."""
    f = Figure(256)
    down, leaf = view == "down", "#95d562"
    f.shadow("goblin", 124.5, 159, 40, 13)
    if blow:
        f.put(arc("Pig Rider Spear Goblin", blow), (128.5, 101), (126.5, 101), flip=not down, effect=True)
    pig = pig or {}
    bob = pig.get("dy", 0) + (1 - pig.get("sq", 1)) * 36

    def mount():
        def legs():                                                                      # over the sides of the pig
            for e in (-1, 1):
                L = lambda *points: [(94.5 + e * x, y) for x, y in points]
                f.line(L((15, 91), (24 + knees, 97 - knees * 0.3), (22 + knees, 105 - knees * 0.6)), 4.4)
                f.line(L((21 + knees, 105 - knees * 0.6), (27.6 + knees, 106 - knees * 0.8)), 3.8)
        before, f.at = f.at, affine(dx=32, dy=32)
        _pig(f, view, legs=legs, **pig)
        f.at = affine(dy=bob)
        if down and rein:
            f.part([(137, 116), (141, 114.6), (145, 117), (145.6, 120), (141, 121), (137, 119)], leaf)
        f.at = before
    with f.move(dx=2.5, dy=-33 + bob):
        spearman(view, ride=(f, mount), **pose)
    return f


def rider_clips(view):
    down = view == "down"
    s = 1 if down else -1
    clips = spearman_clips(view)
    aside = lambda p, x=9, a=9: dict(p, spear=(p["spear"][0] - x * s, p["spear"][1], p["spear"][2] + a * s), elbow=0)   # past the face of the pig
    idle = [dict(aside({k: v for k, v in p.items() if k != "sq"}), pig=q) for p, q in zip(clips["Idle"], [dict(sq=1 - v / 38, ears=-v * 3, tail=t) for v, t in zip((0, 0, 1, 2, 2, 2, 1, 0), (0, 6, 10, 4, -4, -10, -6, 0))])]
    run = [dict(pig=q, shut=True, lean=l, lag=-l, ears=e, knees=k, elbow=0, spear=(-10 * s, y, a * s)) for q, l, e, k, y, a in zip(PIG_RUN, (3, 2, -2, -3), (-8, -2, 9, 5), (1, 3, 4, 1), (1, -1, 1, 2), (5, -1, -5, 3))]
    hop = [{}, dict(sq=0.97, ears=-4), dict(dy=-2, lean=3, feet=(3, 0), ears=14, tail=12), dict(dy=-3, lean=3, feet=(3, 1), ears=18, tail=8), dict(dy=0, sq=0.95, ears=-6, tail=-8), dict(sq=0.94, ears=-8, tail=-4), {}]
    attack = []
    for i, (p, q) in enumerate(zip(clips["Attack Fast"], hop)):
        p = {k: v for k, v in p.items() if k not in ("step", "dy", "sq", "blow")}
        if i == 5:                                                                       # the blade is low beside the pig
            p.update(hands=12, spear=(4 * s, 3, -100 * s), over=True, elbow=2)
        attack.append(dict(aside(p) if i in (0, 6) else p, pig=q, rein=i in (0, 6)) | (dict(blow=12 + i, knees=3) if 2 <= i <= 4 else {}))
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- turtle
TURTLE = {"dome": (1, [(117, 156), (121, 141), (128, 129), (139, 119), (150, 115), (163, 115), (171, 120), (181, 129), (188, 142), (192, 147), (186, 152), (183, 158), (186, 166), (190, 171), (189, 176),
                       (182, 179.6), (176, 180), (171, 188), (166, 190), (138, 190), (131, 182), (128, 175.6), (117, 175.6)]),
          "front": (1, [(177.4, 186), (181, 181), (196, 181), (203, 190), (203, 209), (174, 209), (174, 196.6), (177.4, 192)]),
          "hind": (1, [(109, 184), (114, 178.6), (125, 178.6), (130.6, 186), (131, 195), (124, 204), (118, 207), (101, 201), (101, 192), (106, 187)])}


def turtle(view, dy=0, sq=1, lean=0, shell=(1, 1), legs=((0, 0, 0), (0, 0, 0)), far=0, head=(0, 0), jaw=0, neck=0, size=1, tail=0, hide=0):
    """legs: (out, down, angle) of both. neck: how far the head has shot out. jaw: 0..1, open mouth. size: of a head that is
    near. hide: 1 when head and legs are in the shell. far: how far the legs behind stick out."""
    f = Figure(320)
    green, light, dark, yellow = "#5b8243", "#94a35c", "#375c46", "#fff977"
    down, X = view == "down", 155
    M = lambda e, *points: [(X + e * x, y) for x, y in points]
    f.shadow("beast", X, 180, 92, 48)

    def skull():
        """The head around (0, 0) from the front or from behind."""
        H = lambda e, *points: [(e * x, y) for x, y in points]
        if down:
            if jaw:
                f.part([(-11, 6), (11, 6), (11, 15 + jaw * 7), (5, 20 + jaw * 8), (0, 21 + jaw * 8), (-5, 20 + jaw * 8), (-11, 15 + jaw * 7)], green)
                f._set(f.mask([(-9, 4), (9, 4), (8.6, 13 + jaw * 6), (0, 16 + jaw * 7), (-8.6, 13 + jaw * 6)]), INK)
                f._set(f.mask([(-6, 14 + jaw * 4), (0, 11 + jaw * 4), (6, 14 + jaw * 4), (0, 16 + jaw * 6)]), dark)
                f._set(f.mask([(-5, 18 + jaw * 7), (0, 17.6 + jaw * 7), (5, 18 + jaw * 7), (0, 20.6 + jaw * 8)]), light)
            end = 16 if jaw else 19
            m = f.part([(0, -15), (7, -18), (13, -15), (17, -7), (17, 1), (13.6, 8), (8, 11.6), (4, end - 4), (0, end), (0, end), (-4, end - 4), (-8, 11.6), (-13.6, 8), (-17, 1), (-17, -7), (-13, -15), (-7, -18)], green)
            for e in (-1, 1):
                f.paint(m, H(e, (18, 2), (10, 3), (5, 8), (6, 14), (10, 14), (19, 8)), dark)
                f.paint(m, H(e, (9, -9), (14, -7), (15, -1), (11, 3), (6, 2), (4, -4)), light)
                f.paint(m, H(e, (4, -15), (8, -17), (12, -14), (9, -12), (5, -12)), light)
            f.paint(m, [(0, -8), (3.6, -2), (4, 6), (0, 16), (-4, 6), (-3.6, -2)], light)
            for e in (-1, 1):
                f.line(H(e, (15, -10.6), (9, -8.4), (4, -4.6)), 2.6, INK, m)
                f._set(f.mask(H(e, (7, -5.6), (12, -7), (12, -3), (8, -3)), False) & m, yellow)
                f.line(H(e, (7, -2), (12, -2)), 1.6, INK, m)
                f._set(f.mask(H(e, (1.4, 5), (3.2, 4.4), (3.2, 7), (1.4, 7)), False) & m, INK)
            if not jaw:
                f.line([(-11, 8), (-5, 9.6), (0, 14), (5, 9.6), (11, 8)], 1.6, INK, m)
        else:
            m = f.part([(0, -16), (7, -18), (13, -14), (16, -6), (16, 2), (12, 9), (0, 12), (-12, 9), (-16, 2), (-16, -6), (-13, -14), (-7, -18)], green)
            f.paint(m, [(-17, 4), (0, 7), (17, 4), (17, 14), (-17, 14)], dark)
            f.paint(m, [(-10, -15), (0, -17), (10, -15), (8, -9), (0, -6), (-8, -9)], light)
            f.paint(m, [(-3, -4), (0, -6), (3, -4), (2, 6), (-2, 6)], dark)

    def put_head():
        if hide:
            return
        x, y = X + head[0], (181 if down else 152) + head[1] + neck * (34 if down else -54)
        if down:
            column = f.part([(X - 9, 187), (X - 6.4, 182.6), (X + 6.4, 182.6), (X + 9, 187), (x + 7.4, max(y, 188)), (x - 7.4, max(y, 188))], green, 2, False)
            f.paint(column, _box(X - 20, 170, X + 20, 190 + neck * 5), dark, False)
        else:
            f.part([(X - 9, 150), (X + 9, 150), (x + 7.4, y), (x - 7.4, y)], green, 2, False)
        with f.move(0, 0, dx=x, dy=y, sx=size, sy=size):
            skull()

    def limbs():
        n, area = TURTLE["front" if down else "hind"]
        for e, (out, low, angle) in zip((-1, 1), legs):
            pivot, flip = ((188, 186), e < 0) if down else ((118, 184), e > 0)
            if low > 3:
                f.part(M(e, (18, 180), (34, 176), (37 + out, 190 + low), (25 + out, 192 + low)), green)
            f.put(thing("Turtle", n, area), pivot, (X + e * (31 + out), 184 + low), e * -angle, flip=flip)

    if not down:
        with f.move(X, 190, dy=dy):
            put_head()
    if not hide:
        for e in (-1, 1):                                                                # the far pair
            f.part(M(e, (36, 150 + dy), (44 + far, 146 + dy), (48 + far, 152 + dy), (46 + far, 161 + dy), (38, 166 + dy)), dark)
        if not down:
            with f.move(X, 190, dy=dy, angle=tail):
                m = f.part([(X - 4, 188), (X + 4, 188), (X + 3, 197), (X + 5, 203), (X + 2, 210), (X + 2, 210), (X - 1, 204), (X - 3, 198)], green)
                f.paint(m, [(X - 2, 196), (X + 2, 197), (X + 3, 203), (X + 2, 211), (X - 1, 203)], light)
    with f.move(X, 195, dy=dy, angle=lean, sx=(2 - sq) * shell[0], sy=sq * shell[1]):
        rim_ = f.part(M(1, (-38, 148), (-43, 160), (-42, 173), (-35, 183), (-20, 190.6), (0, 193), (20, 190.6), (35, 183), (42, 173), (43, 160), (38, 148)), green)
        for e in (-1, 1):
            f.paint(rim_, M(e, (38, 154), (42, 156), (42, 166), (38, 170)), light)
            f.paint(rim_, M(e, (19, 183), (29, 178), (33, 180), (26, 187), (20, 189)), light)
        dome = thing("Turtle", *TURTLE["dome"])
        at = f.at @ affine(dx=X - 153.5, dy=-1)                                          # stretched with the shell: moved pixel by pixel
        inverse = np.linalg.inv(at)
        yy, xx = np.mgrid[:320, :320]
        u = inverse[0, 0] * xx + inverse[0, 1] * yy + inverse[0, 2]
        v = inverse[1, 0] * xx + inverse[1, 1] * yy + inverse[1, 2]
        u, v = np.round(u if down else 307 - u).astype(int), np.round(v).astype(int)
        good = (u >= 0) & (v >= 0) & (u < 320) & (v < 320)
        got = np.zeros_like(dome)
        got[good] = dome[v[good], u[good]]
        m = got[..., 3] == 255
        f.rgba[m] = got[m]
        if hide:
            hole = M(1, (-12, 184), (0, 181), (12, 184), (10, 190), (0, 192), (-10, 190)) if down else M(1, (-5, 188), (0, 186.6), (5, 188), (3, 191), (-3, 191))
            f._set(f.mask(hole), INK)
    if not hide:
        with f.move(X, 195, dy=dy * 0.5):
            limbs()
        if down:
            with f.move(X, 190, dy=dy):
                put_head()
    return f


def turtle_clips(view):
    idle = [dict(sq=1 - v / 76, head=(0, v * 0.6 + h), tail=t) for v, h, t in zip((0, 0, 1, 2, 2, 1, 0, 0, 0, 0), (0, 0, 0, 1, 1, 1, 0, 0, -1, -1), (0, 4, 8, 10, 8, 4, 0, -4, -8, -4))]
    step = (0, -3, -5, -3, 1, 3, 2), (0, 3, 3, 1, -3, -5, -2)
    walk = [dict(dy=dy, lean=lean, legs=((-a * 0.5, a, a * 2), (-b * 0.5, b, b * 2)), head=(-lean, dy), tail=-lean * 5, far=f)
            for dy, lean, a, b, f in zip((1, -1, -1, 1, -1, -1, -1), (0, 1.4, 2, 1, -1, -2, -1), *step, (0, 2, 3, 1, 0, 2, 1))]
    attack = [dict(), dict(head=(0, -3), jaw=0.5, sq=1.01), dict(head=(0, -5), jaw=1, sq=1.02, tail=10), dict(head=(0, -5), jaw=1, sq=1.02, tail=-10), dict(head=(0, -6), jaw=1, sq=1.02, tail=10),
              dict(neck=1.15, size=1.16, sq=0.97, tail=-18, far=3), dict(neck=1, size=1.12, sq=0.98, tail=-10, far=2), dict(neck=1, size=1.12, sq=0.98, tail=-4, far=1),
              dict(neck=0.72, size=1.06, tail=4), dict(neck=0.25, size=1, tail=6)]
    block = [dict(dy=-5, legs=((4, 8, 14), (4, 8, 14)), far=7, head=(0, -4), shell=(0.97, 1.0), tail=16), dict(dy=-4, shell=(0.84, 1.1), legs=((-6, 4, -10), (-6, 4, -10)), head=(0, -8), tail=0),
             dict(dy=-9, shell=(0.97, 1.0), hide=1), dict(dy=6, shell=(1.06, 0.94), hide=1), dict(dy=6, shell=(0.98, 1.03), hide=1), dict(dy=6, hide=1)]
    return {"Idle": idle, "Walk": walk, "Attack": attack, "Guard In": block}


# ---------------------------------------------------------------- snake
def curve(points, step=0.5):
    """Open smooth line through the points, points every `step` pixels, and their distance along it."""
    p, out = np.array(points, float), []
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.vstack(out + [p[-2:-1]])
    way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(out, axis=0).T))])
    at = np.arange(0, way[-1], step)
    return np.column_stack([np.interp(at, way, out[:, 0]), np.interp(at, way, out[:, 1])]), at


def tube(f, points, radius, color, ink=2.4, start=0):
    """A round body along a line, its end lies above its beginning. radius: pairs (place 0..1, pixels). color(s, u, v, t): number of
    a colour for the pixels at s pixels from the beginning, u to the right of the way and v below its middle (-1..1), t = 0..1."""
    colors, pick = color
    line, way = curve((np.column_stack([np.array(points, float), np.ones(len(points))]) @ f.at.T)[:, :2])
    r = np.interp(way / way[-1], *zip(*radius))
    d = np.gradient(line, axis=0)
    d /= np.hypot(*d.T)[:, None]
    yy, xx = np.mgrid[:f.size, :f.size].astype(float)
    step, back = 10, 26                                                                  # half pixels: a piece at a time, and how much of what lies below it is filled again
    for a in range(int(start * len(line)), len(line), step):
        b = min(a + step, len(line))
        x0, x1 = (int(v) for v in np.clip([line[max(a - back, 0):b, 0].min() - 20, line[max(a - back, 0):b, 0].max() + 20], 0, f.size))
        y0, y1 = (int(v) for v in np.clip([line[max(a - back, 0):b, 1].min() - 20, line[max(a - back, 0):b, 1].max() + 20], 0, f.size))
        X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]

        def near(i, j):
            away = np.hypot(X[..., None] - line[i:j, 0], Y[..., None] - line[i:j, 1]) - r[i:j]
            k = away.argmin(-1)
            return np.take_along_axis(away, k[..., None], -1)[..., 0], k + i
        box = f.rgba[y0:y1, x0:x1]
        away, _ = near(a, b)
        box[away < ink] = (*C.rgb(INK), 255)
        f.effect[y0:y1, x0:x1][away < ink] = False
        first = max(a - back, int(start * len(line)))
        away, k = near(first, b)
        m = (away < 0) & ((k > first) | (a - back <= first and first == int(start * len(line))))
        k = k[m]
        px, py = X[m] - line[k, 0], Y[m] - line[k, 1]
        number = pick(way[k], (px * -d[k, 1] + py * d[k, 0]) / r[k], py / r[k], way[k] / way[-1])
        box[m] = np.array([(*C.rgb(c), 255) for c in colors], np.uint8)[number.astype(int)]


SNAKE = "#ffb13e #7a5f74 #b97091 #ffea94 #b9a58e #ffffff".split() + [INK]                # orange, its stripes, the shade, the belly, its stripes, the rattle


def _scales(lying, rattle, belly=(2, 2)):
    """Colours of the body: cream where it lies on the ground (places from .. to), its front side with the belly (from .. to), the rattle at the beginning."""
    def pick(s, u, v, t):
        stripe = (s + np.abs(u) * 1.6) % 10 < 3.6
        out = np.where(stripe, 1, 0)
        out = np.where(~stripe & (u > 0.35), 2, out)
        ground = (t > lying[0]) & (t < lying[1]) & (v > 0.25)
        out = np.where(ground, np.where(stripe, 4, 3), out)
        front = (t > belly[0]) & (t < belly[1]) & (np.abs(u) < 0.72)
        out = np.where(front, np.where((s + 3 - u * u * 2.4) % 6 < 1.9, 4, 3), out)
        if rattle is not None:
            r = s < 12 if rattle else t > 2
            out = np.where(r, np.where(s % 3.6 < 0.9, 6, 5), out)
        return out
    return SNAKE, pick


def _snake_head(f, down, jaw=0):
    """The head around (0, 0)."""
    orange, violet, mauve, cream, tan, white, _ = SNAKE
    H = lambda e, *points: [(e * x, y) for x, y in points]
    if not down:
        m = f.part([(0, -10), (6, -9.4), (11, -5), (13, 1), (11, 7), (6, 10), (0, 11), (-6, 10), (-11, 7), (-13, 1), (-11, -5), (-6, -9.4)], orange)
        for e in (-1, 1):
            f.paint(m, H(e, (14, -4), (9, -2), (8, 5), (4, 12), (14, 12)), mauve)
            f.paint(m, H(e, (0, -3.6), (6, -5.4), (12, -4), (12, -1), (6, -2), (0, 0)), violet, False)
        f.paint(m, [(-2, -12), (2, -12), (1.6, -6), (-1.6, -6)], violet, False)
        f.paint(m, [(-7, 5), (0, 7.6), (7, 5), (7, 8), (0, 10.4), (-7, 8)], violet, False)
        return
    if jaw:
        low = f.part([(-9, 2), (9, 2), (8.6, 10 + jaw * 5), (4, 14 + jaw * 7), (0, 15 + jaw * 7), (-4, 14 + jaw * 7), (-8.6, 10 + jaw * 5)], cream)
        f.paint(low, _box(-3.4, 8, 2, 30), tan, False)
        f._set(f.mask([(-8.4, -4), (8.4, -4), (7.6, 8 + jaw * 3), (0, 12 + jaw * 5), (-7.6, 8 + jaw * 3)]), INK)
        f._set(f.mask([(-5, 6 + jaw * 2), (0, 2 + jaw * 2), (5, 6 + jaw * 2), (0, 10 + jaw * 4)]), violet)
        for e in (-1, 1):
            f._set(f.mask(H(e, (3.4, 12 + jaw * 4), (7, 10 + jaw * 4), (5.6, 5 + jaw * 3)), False), white)
    m = f.part([(0, -11), (6, -10.4), (11, -6), (13.6, 0), (11.6, 4), (6, 3), (0, 2), (-6, 3), (-11.6, 4), (-13.6, 0), (-11, -6), (-6, -10.4)] if jaw else
               [(0, -11), (6, -10.4), (11, -6), (13.8, 0), (12.6, 6), (7, 9.6), (0, 10.6), (-7, 9.6), (-12.6, 6), (-13.8, 0), (-11, -6), (-6, -10.4)], orange)
    f.paint(m, [(-2, -13), (2, -13), (1.4, -6), (-1.4, -6)], violet, False)
    for e in (-1, 1):
        f.paint(m, H(e, (8, -12), (14, -7), (14, -2), (11.4, -4), (7, -8)), violet, False)
        f.paint(m, H(e, (2, -2), (10, -6), (12, -1), (9, 2.4), (3, 1.6)), mauve)
        f._set(f.mask(H(e, (3.4, -1.6), (10, -4.8), (10.6, -2.4), (5, 0.6)), False) & m, white)
        f.line(H(e, (11, -6.6), (3, -2.6)), 1.5, INK, m)
    if jaw:
        for e in (-1, 1):
            f._set(f.mask(H(e, (4, 1.6), (8, 2), (6.4, 8.4)), False), white)
    else:
        f.paint(m, [(-15, 4), (-9, 4.6), (0, 3.6), (9, 4.6), (15, 4), (15, 14), (-15, 14)], cream, False)
        f.paint(m, _box(-5.6, 6.6, -2, 12), tan, False)
        f.paint(m, _box(5, 6.6, 8.6, 12), tan, False)
        f.line([(-13.6, 2.6), (-10, 5.8), (-7, 2.8), (-3.6, 6.4), (0, 3), (3.6, 6.4), (7, 2.8), (10, 5.8), (13.6, 2.6)], 2.2, INK, m)


def snake(view, wave=0, dy=0, head=(0, 0), tail=0, jaw=0, rise=0, strike=0, tilt=0, blow=None):
    """wave: 0..1, phase of the crawling. head: shift. tail: angle of the rattle. rise: pixels the head is higher, 0..1 strike: the
    neck bends over and the head hits the ground in front. blow: (side frame, angle)."""
    f = Figure(192)
    down = view == "down"
    s = 1 if down else -1
    f.shadow("beast", 94, 112, 66, 17)
    a, b = np.sin(2 * np.pi * wave) * 5, np.cos(2 * np.pi * wave) * 5

    def strokes():
        if blow:
            trace = cut(arc("Snake", blow[0]), [(90, 0), (192, 0), (192, 192), (151.6, 192), (151.6, 99), (90, 99)])   # the head has the colours of the trace
            f.put(trace, (100, 100), (94, 80 if down else 117), blow[1], effect=True)

    def turned(points, pivot, angle):
        m = affine(pivot, angle=angle)
        return [tuple((m @ [x, y, 1])[:2]) for x, y in points]
    hx, hy, thick = 94 + head[0], 84 + head[1] + dy - rise, 1.2 if strike else rise * 0.06
    far = turned([(62, 71), (69, 66), (76, 70), (76, 80)], (72, 92), tail * 1.0)
    if down:
        tail_ = far + [(69 - a * 0.4, 90), (70 - a, 99), (84, 102), (102, 95 + b * 0.3), (118 + b, 97), (124 + b, 106), (114 + b * 0.5, 113), (98, 114)]
        if strike:
            neck = [(100, 104), (106, 88), (99, 78), (92, 88), (93, 104), (94 + head[0], 120 + head[1])]
            line, lying, belly = tail_ + neck, (0.42, 0.68), (2, 2)
        else:
            neck = [(93, 107), (94 + head[0] * 0.5, 97 - rise * 0.5), (hx, hy + 2)]
            line, lying, belly = tail_ + neck, (0.3, 0.88), (0.89 - rise * 0.003, 2)
        tube(f, line, [(0, 2), (0.06, 2.3), (0.3, 3.3), (0.6, 4.2), (0.8, 4.6), (1, 4.8 + thick)], _scales(lying, True, belly))
        x, y, k = (94 + head[0], 127 + head[1], 1.12) if strike else (hx, hy, 1)
        with f.move(0, 0, dx=x, dy=y, angle=tilt, sx=k, sy=k):
            _snake_head(f, True, jaw)
        strokes()
    else:
        strokes()
        if strike:
            with f.move(0, 0, dx=94 + head[0], dy=62 + head[1], angle=tilt):
                _snake_head(f, False)
            neck = [(94 + head[0], 64 + head[1]), (92, 72), (88, 86), (93, 99)]
        else:
            with f.move(0, 0, dx=hx, dy=hy, angle=tilt):
                _snake_head(f, False)
            neck = [(hx, hy + 6), (95 - head[0] * 0.3, 97 - rise * 0.4)]
        body = [(106, 103), (120 + b * 0.6, 101), (124 + b, 108), (112 + b * 0.5, 114), (94, 113), (78, 110 + a * 0.3), (66 - a, 112)]
        near = turned([(61 - a * 0.5, 104), (64, 95), (70, 89), (69, 82), (62, 80)], (64, 100), -tail)
        line = (neck + body + near)[::-1]
        # the rattle is at the beginning of the line, but it is the nearest part: drawn from the head on
        colors, pick = _scales((0.3, 0.78), True)
        total = curve(line)[1][-1]
        tube(f, line[::-1], [(0, 4.8 + thick), (0.25, 4.6), (0.45, 4.2), (0.7, 3.3), (0.94, 2.3), (1, 2)], (colors, lambda s_, u, v, t: pick(total - s_, -u, v, 1 - t)))
    return f


def snake_clips(view):
    down = view == "down"
    idle = [dict(wave=0, head=(x, y), tail=t) for x, y, t in zip((0, 0, 1, 1, 0, -1, -1, 0), (0, 2, 3, 1, -2, 0, 2, 1), (0, 14, 24, 10, -8, -20, -12, -4))]
    run = [dict(wave=i / 8, head=(np.sin(2 * np.pi * i / 8) * 3, y), tail=t, tilt=np.sin(2 * np.pi * i / 8) * 5) for i, y, t in zip(range(8), (-2, -4, -2, 1, 4, 6, 4, 1), (-6, -14, -8, 4, 12, 14, 8, 0))]
    turn = 90 if down else -90
    attack = [dict(rise=14, jaw=0.6, head=(-2, 0), tail=-14, tilt=-4), dict(rise=24, jaw=1, head=(-3, 0), tail=-24, tilt=-8), dict(rise=27, jaw=1, head=(3, 0), tail=-10, tilt=10),
              dict(strike=1, head=(0, 3 if down else -4), tail=20, blow=(19, turn)), dict(strike=1, head=(0, 2 if down else -3), tail=10, blow=(20, turn)), dict(strike=1, head=(0, -3 if down else 4), tail=-6, blow=(21, turn))]
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- lizard
LIZARD = {"horn": [(77, 24), (93, 24), (93, 41), (89.6, 43.6), (78, 44), (77, 40)],
          "flap": [(88, 82), (95.4, 82), (95.4, 92), (97.4, 98), (97.4, 108), (95, 114), (93.4, 118), (93.4, 126), (88, 126), (87.4, 121), (66, 122), (64, 103), (80, 101), (84, 92)],
          "foot": [(110.4, 134), (115, 134), (123, 137), (123, 145), (111, 145)],            # frame 18
          "tail": [(42, 94), (62, 94), (65, 116), (68, 127), (78, 122), (85, 126), (78, 137), (60, 139), (54, 130), (53, 112), (42, 114)]}


@functools.cache
def _fan(n):
    """The spread frill of a side frame without the head, ribs in its place: the right half and the mirrored one."""
    yellow, green, teal = "#ffed44", "#3cbe57", "#4b867b"
    f = Figure(192)
    frame = side("Lizard")[0][n]
    m = frame[..., 3] == 255
    if n in (16, 22):
        m &= np.mgrid[:192, :192][0] > (69 if n == 16 else 77)
    f.rgba[m] = frame[m]
    if n not in (16, 22):
        hole = f.mask([(94, 64), (112, 64), (121, 67), (112, 84), (104, 96), (94, 99)], False)
        if n not in (17, 21):                                                            # the snout was over the hem
            f.line([(97, 57.6), (108, 61.4), (121, 63.4)], 2.4, INK)
            f.line([(97, 60), (108, 63.6), (121, 65.6)], 2.4, yellow)
        f._set(hole, teal)
        for width, color in ((5, green), (2.4, yellow)):
            f.line([(95.5, 56), (95.5, 104)], width, color, hole | f.mask(_box(90, 60, 100, 104), False))
            f.line([(95.5, 92), (110, 79), (126, 64)], width, color, hole)
            f.line([(95.5, 93), (108, 92)], width, color, hole)
        f._set(f.mask([(95.5, 84), (100, 90), (99.6, 99), (95.5, 103), (91.4, 99), (91, 90)]), green)
    out = f.rgba.copy()
    out[:, :96] = out[:, :95:-1]
    return out


def lizard(view, dy=0, sq=1, lean=0, head=(0, 0), nod=0, feet=(0, 0), step=0, horn=0, tail=0, flap=0, fan=None, shut=False):
    """feet: how high, step: how wide apart. flap: degrees the cloak flies up. fan: side frame with the spread frill. shut: eyes."""
    f = Figure(192)
    green, teal, yellow, plum, white = "#3cbe57", "#4b867b", "#ffed44", "#693d5b", "#ffffff"
    down, X = view == "down", 95.5
    M = lambda e, *points: [(X + e * (x - X), y) for x, y in points]
    wide = fan in (17, 18, 19, 20, 21)
    f.shadow("goblin", X if wide else 91, 126 if wide else 141.5, 104 if wide else 42, 42 if wide else 19)

    def behind(flip):
        f.put(thing("Lizard", 2, LIZARD["tail"]), (80, 129), (X + (6 if flip else -6) * (1 if down else 0.3), (125 if down else 127) + dy), (-tail if flip else tail) + (0 if down else (8 if flip else -8)), flip=flip)

    def legs():
        for e, up in zip((-1, 1), feet):
            x, y = X + e * (8 + step), 142 - up
            f.line([(X + e * 5, 128 + dy), (X + e * (6 + step * 0.5), 134 + dy * 0.6 - up * 0.3), (x, y - 1)], 3.6)
            f.put(thing("Lizard", 18, LIZARD["foot"]), (113, 139), (x, y - 1), flip=e < 0)

    def face(x, y):
        with f.move(0, 0, dx=x, dy=y, angle=nod):
            H = lambda e, *points: [(e * a, b) for a, b in points]
            f.put(thing("Lizard", 2, LIZARD["horn"]), (87.6, 43), (0, -12), nod + horn, flip=not down)
            skull = [(0, -14), (6, -12.6), (10, -8), (10.6, 0), (8, 7), (6.6, 13), (3, 15.6), (0, 16), (-3, 15.6), (-6.6, 13), (-8, 7), (-10.6, 0), (-10, -8), (-6, -12.6)]
            if not down:                                                                 # eyelids from behind
                for e in (-1, 1):
                    f.part(H(e, (10, -7), (14, -5), (15.4, -1), (13.6, 3), (9.6, 4), (7, -1)), teal)
                skull = [(x * 1.02, y * (0.84 if y > 0 else 1)) for x, y in skull]
            m = f.part(skull, green)
            if down:
                f.paint(m, H(1, (-9, 6), (-6, 9), (0, 10.6), (6, 9), (9, 6), (9, 20), (-9, 20)), yellow, False)
                f.paint(m, H(1, (-8, 4), (-5, 7), (-4.6, 11), (0, 13), (4.6, 11), (5, 7), (8, 4), (4, -4), (-4, -4)), green)
                f.line([(-5, -8), (-2, -12)], 1.6, teal, m)
                f.line([(-1, -7), (2.6, -12)], 1.6, teal, m)
                f.line([(3, -7), (6, -10.6)], 1.6, teal, m)
                for e in (-1, 1):
                    f.paint(m, H(e, (3, 4), (8, 3), (9, 7), (6, 8)), teal)
                    f._set(f.mask(H(e, (1.6, 7.4), (3.4, 7.4), (3.4, 9.4), (1.6, 9.4)), False), INK)
                    eye = f.part(H(e, (10, -7.4), (13.6, -6), (15.2, -2), (13.6, 2), (10, 3.4), (6.4, 2), (4.8, -2), (6.4, -6)), green if shut else white)
                    if shut:
                        f.line(H(e, (5, -1), (8, 1), (12, 1), (15, -1)), 2, INK, eye)
                    else:
                        f.line(H(e, (9.4, -8), (9.4, 4)), 2.2, green, eye)
            else:
                f.line([(-6, -8), (-2, -4), (2, -4), (6, -8)], 1.8, teal, m)
                f.line([(-9, -2), (-3, 2), (3, 2), (9, -2)], 1.8, teal, m)
                f.paint(m, [(-9, 7), (0, 9), (9, 7), (9, 18), (-9, 18)], teal, False)
                for b in (-8, -1, 6):                                                    # the comb down the nape
                    f.part([(-1.8, b - 1.6), (1.8, b - 1.6), (0, b + 2.6)], yellow, 1, False)

    if fan:
        if not wide:
            behind(not down)
        y = {17: 78, 18: 75, 19: 76, 20: 76, 21: 79, 16: 53, 22: 62}[fan]
        spread = _fan(fan)
        f.put(spread, (95, 100), (95, 100 + dy))
        if down or not wide:                                                             # from behind a spread frill hides the head
            face(X + head[0], y + head[1] + dy)
        if not down and wide:
            behind(True)
        return f
    if down:
        behind(False)
    legs()
    with f.move(X, 130, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        m = f.part([(82, 116), (109, 116), (110, 122), (105, 127.4), (X, 130), (86, 127.4), (81, 122)], plum)
        f.part([(91.4, 60 + head[1]), (99.6, 60 + head[1]), (101.6, 90), (89.4, 90)], green, 2, False)
        for e in (-1, 1):
            f.put(thing("Lizard", 2, LIZARD["flap"]), (92, 84), (X + e * 3.5, 84), (flap if e < 0 else -flap) + lean, flip=e > 0)
        collar = f.mask([(91.4, 60 + head[1]), (99.6, 60 + head[1]), (101.4, 88), (89.6, 88)], False)
        f._set(collar, green)
        f._set(collar & f.mask(_box(80, 40, 112, 75 + head[1] * 0.6), False), teal)
        if down:
            f.line([(X, 82), (X, 98)], 2)
        else:
            back = [(91.6, 84), (99.4, 84), (104, 100), (108.6, 117), (102, 119.6), (X, 122), (89, 119.6), (82.4, 117), (87, 100)]
            f._set(f.mask([(X, 121), (100, 120), (X + 0.5, 130), (91, 120)], False), INK)
            f._set(f.mask([(X - 2, 121), (X + 2, 121), (X, 127)], False), white)
            m = f.mask(back)
            f.line([(82.4, 118), (89, 120.6), (X, 123), (102, 120.6), (108.6, 118)], 3)
            f._set(m, green)
            f.line([(82, 116), (89, 118.6), (X, 121), (102, 118.6), (109, 116)], 2.6, yellow, m)
            f.line([(X, 84), (X, 121)], 2.2, yellow, m)
            for e in (-1, 1):
                f.paint(m, M(e, (98, 96), (102, 98), (103, 103), (98, 101)), teal)
                f.paint(m, M(e, (98, 107), (104, 109), (105, 114), (98, 112)), teal)
        face(X + head[0], 54 + head[1])
    if not down:
        behind(True)
    return f


def lizard_clips(view):
    down = view == "down"
    idle = [dict(head=(0, v), horn=h, tail=t, sq=1 - v / 200) for v, h, t in zip((0, 2, 3, 5, 6, 1, -1), (0, -4, -8, -12, -8, 4, 2), (0, -10, -18, -22, -12, -4, 4))]
    low = 9 if down else 4
    run = [dict(dy=dy, sq=sq, lean=lean, nod=-lean, head=(h, low + n), feet=feet, step=step, horn=horn, tail=tail, flap=flap) for dy, sq, lean, h, n, feet, step, horn, tail, flap in (
        (-6, 1.02, 3, 2, 0, (8, 2), 5, -14, 18, 7), (-4, 1.02, 2, 1, -2, (4, 1), 3, 6, 22, 4), (1, 0.97, -1, 0, 0, (0, 2), 0, 12, 12, 0),
        (-6, 1.02, -3, -2, 0, (2, 8), 5, -14, 18, 7), (-4, 1.02, -2, -1, -2, (1, 4), 3, 6, 22, 4), (1, 0.97, 1, 0, 0, (2, 0), 0, 12, 12, 0))]
    attack = [dict(dy=-5, sq=1.03, head=(0, -5), feet=(3, 3), step=7, horn=-14, tail=14, flap=3), dict(fan=16, horn=-24, tail=24), dict(fan=17, shut=True, horn=-38, tail=-10), dict(fan=18, horn=-56, tail=6),
              dict(fan=19, horn=-46, tail=0), dict(fan=20, horn=-42, tail=4), dict(fan=21, shut=True, horn=-34, tail=-8), dict(fan=22, horn=-16, tail=-6), dict(head=(0, 2), horn=2, tail=-4)]
    return {"Idle": idle, "Run": run, "Attack": attack}


# ---------------------------------------------------------------- spider
def spider(view, dy=0, sq=1, lean=0, step=None, head=(0, 0), fangs=0, blink=0, hump=0, low=0, blow=None):
    """step: 0..1, phase of the walk. fangs: how far they are spread. blink: 1..3 the row of eyes that is shut, 4 all. hump: pixels
    the abdomen is raised. low: how far the front legs reach ahead. blow: (side frame, angle)."""
    f = Figure(192)
    violet, dark, light, night, yellow, tan, white = "#764e7b", "#4c375e", "#b487a3", "#2c283e", "#dde678", "#beb080", "#ffffff"
    down, X = view == "down", 94.5
    s = 1 if down else -1
    H = lambda e, *points: [(X + e * x, y) for x, y in points]
    f.shadow("beast", X, 113, 62, 20)

    def strokes():
        if blow:
            f.put(arc("Spider", blow[0]), (150, 112), (X, 138 if down else 45), blow[1], effect=True)

    def legs():
        # hip, knee, shin and foot of the four legs of a side, the nearest to the viewer last
        rows = [((8, 92), (31, 62), (43, 84), (50, 100)), ((9, 95), (38, 72), (49, 96), (55, 112)), ((10, 99), (34, 80), (43, 108), (48, 124)), ((9, 103), (22, 86), (30, 116), (34, 134))]
        for n, row in enumerate(rows):
            front = n if down else 3 - n                                                 # 3: the pair that reaches ahead
            for e in (-1, 1):
                ahead = lift = 0
                if step is not None:
                    t = (step + (0.5 if (n + (e > 0)) % 2 else 0)) % 1
                    ahead, lift = (-4 + 16 * t, 7 * np.sin(2 * np.pi * t)) if t < 0.5 else (12 - 16 * t, 0)
                ahead = ahead * s + low * s * (front - 1) * 0.5
                (hx, hy), (kx, ky), (sx, sy), (fx, fy) = row
                f.line(H(e, (hx, hy + dy), (kx, ky + dy * 0.7 + ahead * 0.4 - lift * 0.7)), 4)
                f.line(H(e, (kx, ky + dy * 0.7 + ahead * 0.4 - lift * 0.7), (sx, sy + ahead * 0.8 - lift), (fx, fy + ahead - lift)), 3.4)
                f.line(H(e, (kx - 2.6, ky + 4 + dy * 0.7 + ahead * 0.4 - lift * 0.7), (kx, ky - 1 + dy * 0.7 + ahead * 0.4 - lift * 0.7), (kx + 2, ky + 5 + dy * 0.7 + ahead * 0.4 - lift * 0.7)), 4.4)

    def abdomen(y):
        with f.move(X, y + 25, dy=dy - hump, angle=lean, sx=2 - sq, sy=sq):
            A = lambda e, *points: [(X + e * a, y + b) for a, b in points]
            for (a, b), (c, d) in (((-20, -18), (-24, -22.6)), ((-10, -24), (-12, -29.6)), ((5, -25), (6.4, -30.6)), ((17, -20.6), (20.6, -25.6)),
                                   ((25, -9), (30.6, -11.4)), ((-25.6, -7), (-31.6, -8)), ((26, 6), (31, 8)), ((-26, 7), (-31, 9.6))):
                f.line([(X + a, y + b), (X + c, y + d)], 2.6)
            m = f.part(A(1, (0, -25), (11, -23.6), (20, -17.4), (26, -7), (27, 4), (23, 15), (13, 22.6), (0, 25), (-13, 22.6), (-23, 15), (-27, 4), (-26, -7), (-20, -17.4), (-11, -23.6)), violet)
            f.paint(m, A(1, (-29, 2), (-20, 6), (-13, 4), (-6, 8), (1, 6), (8, 8), (15, 4), (21, 6), (29, 2), (29, 30), (-29, 30)), dark)
            f.paint(m, A(1, (-22, 13), (-12, 20), (0, 22), (12, 20), (22, 13), (20, 20), (0, 28), (-20, 20)), violet)
            f.paint(m, A(1, (-25, 2), (-21, 3), (-20, 8), (-23, 9)), violet)
            f.paint(m, A(1, (17, 8), (20, 7), (21, 11), (18, 12)), violet)
            f.paint(m, A(1, (-18, -9), (-14, -17), (-5, -22), (6, -22), (14, -17), (18, -9), (17, -2), (13, -5), (11, 2), (6, -3), (3, 5), (-1, -2), (-5, 3), (-9, -3), (-13, 1), (-16, -3)), light)
            for a, b, w, h in ((-7, -12, 5.4, 4.6), (6.6, -12.4, 4.6, 4.4)):
                f.paint(m, A(1, (a - w, b), (a, b - h), (a + w, b), (a, b + h)), violet)
            f.paint(m, A(1, (-10, 5), (-7, 4), (-5, 7), (-8, 9)), light)
            f.paint(m, A(1, (7, 5), (10, 5), (10, 8), (7, 8)), light)
            if not down:                                                                 # spinnerets
                f.part(A(1, (-4.6, 20), (0, 17.6), (4.6, 20), (3.4, 25), (0, 27), (-3.4, 25)), night)
                f.line(A(1, (0, 20), (0, 26)), 1.4)

    def skull(x, y, size=1):
        with f.move(0, 0, dx=x, dy=y, sx=size, sy=size):
            E = lambda e, *points: [(e * a, b) for a, b in points]
            if down:
                for e in (-1, 1):
                    with f.move(e * 6, 9, angle=-e * fangs):
                        f.part(E(e, (3.4, 11), (8.4, 11), (8.6, 16), (6.6, 22), (5, 23.6), (5, 23.6), (4.6, 18)), white)
                        f.part(E(e, (2.6, 8), (9.6, 7.6), (10, 11.6), (6, 13.6), (2.6, 12)), violet)
            m = f.part([(0, -13), (8, -12), (13, -6.4), (14.6, 1), (12.4, 8), (6, 11.4), (0, 12), (-6, 11.4), (-12.4, 8), (-14.6, 1), (-13, -6.4), (-8, -12)], dark)
            f.paint(m, [(-9, -12), (0, -14), (9, -12), (8, -8), (0, -7), (-8, -8)], violet)
            if not down:
                f.paint(m, [(-3, -8), (3, -8), (2, 8), (-2, 8)], night)
                return
            f.paint(m, [(-10, 6), (0, 9.4), (10, 6), (8, 12), (-8, 12)], violet)
            for row, a, b, r in ((3, 4.4, -9, 1.9), (2, 10.6, -4, 2.2), (2, 4.7, -2.6, 3.3), (1, 7.4, 4.4, 2.6)):
                for e in (-1, 1):
                    ring = lambda q, c=0: [(e * a + q * np.cos(t), b + c + q * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 9)[:-1]]
                    if blink in (row, 4):
                        f.line([(e * a - r, b - 0.6), (e * a, b + 0.8), (e * a + r, b - 0.6)], 2, INK, m)
                    else:
                        f._set(f.mask(ring(r + 1.5)) & m, INK)
                        f._set(f.mask(ring(r)) & m, yellow)
                        f._set(f.mask(ring(r)) & m & f.mask([(e * a - 9, b + r * 0.35), (e * a + 9, b + r * 0.35), (e * a + 9, b + 9), (e * a - 9, b + 9)], False), tan)

    if down:
        abdomen(78)
        legs()
        neck = max(102, 100 + head[1])
        m = f.part(H(1, (-9, 91 + dy), (9, 91 + dy), (10, neck + dy), (-10, neck + dy)), dark)
        f.paint(m, H(1, (-5, 90 + dy), (5, 90 + dy), (4, 97 + dy), (-4, 97 + dy)), violet)
        skull(X + head[0], 106 + head[1] + dy * 0.6, 1 + max(head[1], 0) * 0.006)
        strokes()
    else:
        strokes()
        legs()
        skull(X + head[0], 74 - head[1] + dy * 0.6)
        abdomen(86)
    return f


def spider_clips(view):
    down = view == "down"
    idle = [dict(sq=1 - v / 50, blink=b, head=(0, h)) for v, b, h in zip((0, 1, 5, 4, -1, 2, 1, 1), (0, 1, 2, 3, 0, 0, 0, 0), (0, 0, 1, 1, 0, 1, 0, 0))]
    run = [dict(step=i / 5, sq=q, lean=lean, head=(lean * 0.5, h)) for i, q, lean, h in zip(range(5), (0.98, 0.9, 1.04, 1.0, 1.02), (0, 2, 1, -1, -2), (0, 0, -2, -1, -1))]
    turn = 90 if down else -90
    back = dict(hump=9, sq=1.05, head=(0, -12), fangs=24, low=-5)
    attack = [dict(), dict(back, hump=8, head=(0, -11)), dict(back), dict(back, head=(0, -12.6), fangs=28), dict(dy=2, sq=0.82, head=(0, 15), blink=4, low=8, fangs=-10, blow=(17, turn)),
              dict(sq=1.02, head=(0, 13), blink=4, low=6, fangs=-4, blow=(18, turn)), dict(sq=0.97, head=(0, 12), blink=4, low=6, fangs=-4, blow=(19, turn)), dict(head=(0, 5), low=2)]
    return {"Idle": idle, "Run": run, "Attack": attack}


LOOKS = {"Warrior": (knight, knight_clips), "Paladin": (paladin, paladin_clips), "Pawn": (pawn, pawn_clips), "Pawn Knife": (pawn, knife_clips), "Archer": (archer, archer_clips), "Monk": (monk, monk_clips),
         "Torch Goblin": (goblin, goblin_clips), "Bear": (bear, bear_clips),
         "Skull": (skeleton, skeleton_clips), "Thief": (thief, thief_clips), "Gnome": (gnome, gnome_clips),
         "Spear Goblin": (spearman, spearman_clips), "Gnoll": (gnoll, gnoll_clips), "Hex Shaman": (shaman, shaman_clips),
         "Minotaur": (minotaur, minotaur_clips), "Panda": (panda, panda_clips), "Troll": (troll, troll_clips),
         "Harpoon Shark": (harpoon_shark, harpoon_shark_clips), "Paddle Shark": (paddle_shark, paddle_shark_clips),
         "Bomb Fish": (bomb_fish, bomb_fish_clips), "Pig": (pig, pig_clips), "Pig Rider Spear Goblin": (rider, rider_clips),
         "Turtle": (turtle, turtle_clips), "Snake": (snake, snake_clips), "Lizard": (lizard, lizard_clips), "Spider": (spider, spider_clips)}
VIEWS = "down", "up"


def frames(name, views=VIEWS):
    """[(clip, view, number in the clip, Figure)] of a look. The view "side" is only there for looks that the pack has not got."""
    draw, clips = LOOKS[name]
    return [(clip, view, i, draw(view, **pose)) for view in views for clip, poses in clips(view).items() for i, pose in enumerate(poses)]
