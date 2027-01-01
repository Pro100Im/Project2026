"""Units from the front and from behind in the pack's own language: whole pixels, a handful of its exact colours, thick ink.

The pack has side views only. The figures drawn here go through repaint.py's steps as more frames of their unit (views.py), so
the paint, the flat tones, the wobble and the ink are those of the side view. What the side shows is cut out of the pack's
frames (shield, sword, torch, fire, arcs of a blow, raised paws); only what it cannot show is drawn: a face, a back.

Coordinates are pixels of the unit's frame, angles are degrees clockwise. A look is a function (view, pose) -> Figure, its
clips are in CLIPS: as many frames as the side clip has, with the side's bob and squash.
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
FREE = os.path.join(HERE, "source/NotMy/Tiny Swords (Free Pack)/Tiny Swords (Free Pack)/Units/Blue Units")
ENEMY = os.path.join(HERE, "source/NotMy/Tiny Swords (Enemy Pack)/Tiny Swords (Enemy Pack)/Enemy Pack/Enemies")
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
        pixels when it is not turned, otherwise it is turned four times larger and sampled back."""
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
        got = np.zeros_like(self.rgba)
        got[good] = big[sy[good], sx[good]]
        m = got[..., 3] == 255
        self.rgba[m], self.effect[m] = got[m], effect


@functools.lru_cache(256)
def _larger(data, shape):
    """A piece four times larger with smooth diagonals, still in its exact colours."""
    rgba = np.frombuffer(data, np.uint8).reshape(shape)
    colors, index = np.unique(rgba.reshape(-1, 4), axis=0, return_inverse=True)
    return colors[S.scale2x(S.scale2x(index.reshape(shape[:2])))]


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
        frames = [f for s, _ in R.clip_files(entry, roots)[:5] for f in R.cells(S.load(R.original(s)), *entry["frame"])]
    frames = [np.asarray(f) for f in frames]
    effects = [R.effect_of(entry, f, i) for i, f in enumerate(frames)]
    return frames, [np.zeros(f.shape[:2], bool) if e is None else np.asarray(e) > 0 for f, e in zip(frames, effects)]


def arc(name, n):
    """The arc or the fire of a side frame."""
    frames, effects = side(name)
    return np.where(effects[n][..., None], frames[n], 0).astype(np.uint8)


def thing(name, n, area):
    """A piece of a side frame without fire and arcs."""
    frames, effects = side(name)
    part = cut(np.where(effects[n][..., None], 0, frames[n]).astype(np.uint8), area)
    y, x = max(pieces(part[..., 3] == 255), key=lambda p: len(p[0]))                     # no crumbs of what was next to it
    out = np.zeros_like(part)
    out[y, x] = part[y, x]
    return out


# ---------------------------------------------------------------- knight
SHIELD = [(60, 87), (66, 86), (71, 90), (75, 94), (82, 96), (92.4, 96), (92.4, 124), (80, 134), (74, 134), (60, 116)]
BACK_OF_SHIELD = [(61, 80), (77, 79), (83, 82), (83, 101), (80, 114.4), (76, 114.6), (75, 116.6), (66, 117.5), (61, 115)]
SWORD = [(146, 64), (132, 66), (121, 82), (115, 99), (111, 101), (111, 124), (123, 124), (126, 118), (138, 118), (138, 104), (146, 84)]
FIST = (118, 113)


def knight(view, dy=0, sq=1, lean=0, lag=0, head=0, feet=(0, 0), sword=(0, 0, 0), shield=(0, 0, 0), behind=False, blow=None):
    """sword, shield: (dx, dy, angle) from their usual place. behind: the sword is behind the head. blow: (side frame, angle)."""
    f = Figure(192)
    dark, blue, cream, tan = "#485884", "#4697ac", "#efe1ab", "#c8a876"
    down = view == "down"
    s = 1 if down else -1
    fist = (95 + s * 24, 113)
    f.shadow("unit", 95, 126, 42, 17)

    def blade():
        with f.move(dx=sword[0], dy=sword[1] + dy):
            f.put(thing("Warrior", 0, SWORD), FIST, fist, sword[2], flip=not down)

    def strokes():
        if blow:
            f.put(arc("Warrior", blow[0]), (95, 95), (95, 97), blow[1], effect=True)
    if not down:
        strokes()
    if behind:
        blade()
    for x, up in zip((88, 102), feet):                                                   # feet: stubs of ink
        f.part([(x - 2, 118 - up), (x + 2, 118 - up), (x + 2, 126 - up), (x - 2, 126 - up)], INK, 1)
    with f.move(95, 124, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        if not down:
            with f.move(dx=shield[0], dy=shield[1]):
                f.put(thing("Warrior", 17, BACK_OF_SHIELD), (71, 99), (122, 103), shield[2], flip=True)
        trunk = f.part([(80, 104), (110, 104), (112, 113), (110, 121), (95, 122), (80, 121), (78, 113)], dark)
        f.paint(trunk, [(78, 106), (95, 112), (112, 106), (112, 110), (95, 116), (78, 110)], blue)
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
        if down:
            with f.move(dx=shield[0], dy=shield[1]):
                f.put(thing("Warrior", 0, SHIELD), (76, 110), (75, 110), shield[2])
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


# ---------------------------------------------------------------- town worker
def pawn(view, dy=0, sq=1, lean=0, lag=0, feet=(0, 0), hands=((0, 0), (0, 0))):
    f = Figure(192)
    hood, shade, glint, dark, hair = "#977b6b", "#5e5455", "#ada081", "#485884", "#474144"
    cream, tan, blue = "#efe1ab", "#c8a876", "#4697ac"
    f.shadow("unit", 96, 126, 39, 15)
    for x, up in zip((89, 103), feet):
        f.part([(x - 1, 119 - up), (x + 1, 119 - up), (x + 3, 126 - up), (x - 3, 126 - up)], INK, 1, False)
    with f.move(96, 124, dy=dy, angle=lean, sx=2 - sq, sy=sq):
        trunk = f.part([(84, 108), (108, 108), (111, 114), (106, 120), (96, 121), (86, 120), (81, 114)], dark)
        f.paint(trunk, [(87, 112), (105, 112), (103, 116), (89, 116)], blue)
        for s, (hx, hy) in zip((-1, 1), hands):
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
                f._set(f.mask([(93.6, 101), (98.4, 101), (98.4, 102.5), (97, 104), (95, 104), (93.6, 102.5)], False), INK)
            else:
                f.line(X([(97, 90), (97, 93)]), 2.2, shade, m)
                f.line([(74, 97), (84, 100), (96, 98.4), (108, 100), (118, 97)], 1.6, shade, m)
    return f


def pawn_clips(view):
    swing = ((0, 1), (-3, -4), (-1, -2), (0, 1), (2, 1), (1, 0))
    return {"Idle": unit_idle(3, 62, (0, 1, 3, 4, 3, 2, 1, 0)),
            "Run": [dict(p, hands=(swing[i], (-swing[(i + 3) % 6][0], swing[(i + 3) % 6][1]))) for i, p in enumerate(unit_run())]}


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
    f.paint(body, [(127, 84), (146, 88), (155, 100), (158, 112), (155, 120), (158, 125), (152, 123), (150, 131), (145, 126), (140, 133), (136, 127), (131, 131), (124, 127), (118, 134), (114, 128), (108, 133), (106, 125), (99, 128), (101, 120), (95, 121), (97, 108), (104, 92)], top, False)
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
            f.paint(trunk, [(110, 84), (146, 84), (150, 100), (154, 104), (151, 112), (155, 120), (151, 128), (152, 138), (146, 143), (141, 152), (134, 150), (127, 156), (120, 151), (113, 152), (110, 144), (104, 142), (104, 133), (100, 126), (104, 116), (101, 106), (106, 100)], TOP, False)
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


LOOKS = {"Warrior": (knight, knight_clips), "Pawn": (pawn, pawn_clips), "Torch Goblin": (goblin, goblin_clips), "Bear": (bear, bear_clips)}
VIEWS = "down", "up"


def frames(name):
    """[(clip, view, number in the clip, Figure)] of a look."""
    draw, clips = LOOKS[name]
    return [(clip, view, i, draw(view, **pose)) for view in VIEWS for clip, poses in clips(view).items() for i, pose in enumerate(poses)]
