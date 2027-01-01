"""
Builds the chaos tower sprites: the fire tower body turned acid green, with the skull of the death effect
(Assets/Sources/NotMy/Dead/Dead.png) on top and a jaw that opens for the beam.

    python Tools/TowerAnim/generate_chaos_tower_anim.py [preview_dir]
    python Tools/TowerAnim/generate_chaos_tower_anim.py --beam    only chaos_beam.png
    python Tools/TowerAnim/generate_chaos_tower_anim.py --bodies  only the first drawings of the bodies, see below

Writes to Assets/Sources/My/Towers/ChaosTower (K = 2 times larger than the sizes and all numbers below say):
    ChaosTowerLvl1..3.png        128x256, first idle frame (icons, build menu)
    ChaosTowerLvl1..3_Anim.png   8x4 grid of 160x288 frames, pivot on the static sprite centre
    chaos_beam.png               beam atlas (body tile, muzzle flash, impact flash), one row per beam style (chaos, ice, light), see make_beam_atlas
with their .meta files, and Tools/TowerAnim/chaos_tower_anim_manifest.json (guids, sprite ids, mouth position).

Frames, in sheet order: Idle x6, Windup x4, Shot x8 (the mouth stays open while the beam burns), Recharge x8.
Ids and guids are derived from names, so a re-run keeps every reference valid.

The body of a tower is a painted picture: --bodies writes its first drawing into Tools/Repaint/source, Tools/Repaint
paints it (entries ChaosTowerLvl1_Body..) into Tools/TowerAnim/bodies. The head, the fire and all that moves is drawn here,
in the same hand: flat tones, navy ink and lines that wander a little.

The beams are too narrow on the screen to be redrawn by Tools/Repaint, they are painted at the final size at once.
"""
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw

sys.dont_write_bytecode = True
import generate_fire_tower_anim as fire  # noqa: E402
from generate_fire_tower_anim import (BASE_Y, COLS, FH, FW, INK, OX, OY, ROOT, SH, SW, Painter, blur, components,  # noqa: E402
                                      dilate, over, premul, smooth, stable_guid, stable_id, to_image, write_meta)

sys.path.insert(0, fire.REPAINT)
import drawn  # noqa: E402
import sheets  # noqa: E402
from unity_meta import scale_png_meta  # noqa: E402

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Towers", "ChaosTower")
HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "chaos_tower_anim_manifest.json")
PHASES = (("Idle", 6), ("Windup", 4), ("Shot", 8), ("Recharge", 8))
PLAIN_TOWER = os.path.join(ROOT, "Assets", "Sources", "NotMy", "Tiny Swords (Free Pack)", "Tiny Swords (Free Pack)",
                           "Buildings", "Black Buildings", "Tower.png")
BODIES = ["FireTowerLvl1", "FireTowerLvl2", "FireTowerLvl2.1"]

K = 2                              # size of the pictures against the numbers here
R = 2 * K                          # a frame is drawn at this scale and averaged down: smooth edges
CX = OX + 63                       # skull axis, frame px
FOOT = OY + 110                    # chin line: puts the head in the middle of the platform

SMOKE = ((94, 116, 96), (140, 164, 134), (190, 208, 176))     # shade, body, light
GREEN = [(0.0, (8, 26, 20)), (0.3, (14, 84, 40)), (0.55, (44, 176, 48)), (0.8, (142, 244, 66)), (1.0, (232, 255, 176))]

Y1, X1 = np.mgrid[0:FH, 0:FW].astype(np.float32) + 0.5            # pixels of the first drawing


def bent_grid():
    """Places of the drawn pixels in frame px, always bent in the same way: every line drawn on this grid wanders a little."""
    rng, h, w = np.random.default_rng(5), FH * R, FW * R
    y, x = (np.mgrid[0:h, 0:w].astype(np.float32) + 0.5) / R
    return y + 0.6 * drawn.lattice(h, w, 7 * R, rng), x + 0.6 * drawn.lattice(h, w, 7 * R, rng)


YY, XX = bent_grid()
BENT = np.clip((YY * R).astype(int), 0, FH * R - 1), np.clip((XX * R).astype(int), 0, FW * R - 1)


def ramp(t):
    xs = [k for k, _ in GREEN]
    return np.dstack([np.interp(t, xs, [c[i] / 255 for _, c in GREEN]) for i in range(3)])


def flat(color, cov):
    return premul(np.broadcast_to(np.array(color, dtype=np.float32) / 255, (*cov.shape, 3)), cov.astype(np.float32))


def around(x0, y0, x1, y1, margin=3):
    """Slices of the part of a frame with these corners, frame px."""
    return np.s_[max(int((y0 - margin) * R), 0):max(int((y1 + margin) * R), 0),
                 max(int((x0 - margin) * R), 0):max(int((x1 + margin) * R), 0)]


def grown(mask, px):
    """The mask and px frame pixels around it, with round corners."""
    return mask | (blur(mask.astype(np.float32), px * R / 1.175) > 0.12)


def soft(a, px):
    return blur(a.astype(np.float32), px * R)


def scale_about(pm, sx, sy, ax, ay):
    return fire.scale_about(pm, sx, sy, ax * R, ay * R)


def finished(pm):
    """The picture of a frame that was drawn at scale R."""
    return to_image(sheets.box_down(np.clip(pm, 0, 1), R // K))


def curve(points, closed=False, step=10):
    """Catmull-Rom through the points."""
    p = np.array(points, dtype=np.float32)
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        idx = [(i - 1) % n, i, (i + 1) % n, (i + 2) % n] if closed else \
              [max(i - 1, 0), i, i + 1, min(i + 2, n - 1)]
        a, b, c, d = p[idx]
        for k in range(step):
            t = k / step
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                              + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


def poly(points):
    """Mask of a polygon in frame px."""
    img = Image.new("L", (FW * R, FH * R), 0)
    ImageDraw.Draw(img).polygon([(float(x) * R, float(y) * R) for x, y in points], fill=255)
    return np.asarray(img)[BENT] > 127


# ---------------------------------------------------------------- tower body

class Body:
    """
    Fire tower without its crystal, lava turned acid green. What the crystal and its glow covered (the back
    battlement, the wall under it, the platform) comes from the plain tower all these sprites were painted over.
    """

    def __init__(self, name):
        t = fire.Tower(name, fire.TOWERS[name]["box"], today=False)
        yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
        rgb, alpha = t.rgb.copy(), t.alpha.copy()
        alpha[t.air] = 0

        # fire hue -> green, keeps the brightness steps
        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        v = rgb.max(axis=2)
        s = (v - rgb.min(axis=2)) / np.maximum(v, 1e-5)
        warm = (r >= g) & (g >= b * 0.8)
        hot = warm * smooth((s - 0.55) / 0.25) * smooth((v - 0.3) / 0.3)
        excess = np.clip(r - g * 1.18, 0, 1)
        cool = np.dstack([r - excess, g + excess * 0.42, b + excess * 0.05])
        lava = ramp(np.clip(0.42 * v + 0.62 * g, 0, 1))

        plain, kind, platform = self.plain_tower()
        back = (xx >= 35) & (xx <= 92) & (yy < 92)
        region = back | platform
        mix = np.clip(blur(region.astype(np.float32), 1.0) * 1.6 - 0.3, 0, 1)

        # every flat colour of the plain tower -> what it became on this one, measured where the stone is intact
        body = np.zeros_like(rgb)
        intact = ~dilate(region, 5) & (hot < 0.05) & (alpha > 0.95) & (yy > 50) & (yy < 135)
        glow = blur(hot.astype(np.float32), 3)
        for k in range(int(kind.max()) + 1):
            here = kind == k
            sample = here & intact & (glow < 0.12)
            if platform[here].mean() > 0.5:           # wood: under the glow everywhere, take the calm outer edge
                sample = here & (hot < 0.05) & (np.abs(xx - 63) > 24) & (alpha > 0.95)
            color = plain[here].mean(axis=0)
            if sample.sum() >= 12:
                color = np.median(cool[sample], axis=0)
            body[here] = color
        # the soft unevenness of the painted stone
        body *= (1 + 0.05 * np.sin(xx * 0.31 + yy * 0.17) + 0.04 * np.sin(yy * 0.43 - xx * 0.12 + 1))[..., None]
        cool = cool + (body - cool) * mix[..., None]

        # cracks: on the platform only the thin bright ones of the source, not the wide glow of the crystal
        lum = 0.4 * v + 0.6 * g
        thin = warm * smooth((s - 0.5) / 0.2) * smooth((lum - blur(lum, 4) - 0.03) / 0.07) * smooth((v - 0.48) / 0.12)
        thin = thin * platform * (yy > 91)
        hot = hot * (1 - mix) + thin * mix
        # the bright edge of a plain battlement is where the fire tower has its cracks
        teal = plain[..., 2] - plain[..., 0] > 0.17
        teal &= plain[..., 1] > 0.65
        ridge = teal & (xx > 48) & (xx < 80) & (yy < 60)
        drip = ((np.abs(xx - 56) < 0.6) & (yy >= 57) & (yy < 62)) | ((np.abs(xx - 66) < 0.6) & (yy >= 57) & (yy < 60))
        drip |= (np.abs(xx - 66 - (57 - yy) * 0.7) < 0.8) & (yy > 50) & (yy < 58)
        edge = ridge | drip
        hot = np.where(edge, 0.95, hot)
        shine = 0.62 + 0.16 * np.sin(xx * 0.9) - 0.22 * drip
        lava = np.where(edge[..., None], ramp(shine), lava)

        solid = plain_alpha = (kind >= 0).astype(np.float32)
        alpha = np.where(back, alpha * (1 - mix) + solid * mix, alpha)
        alpha[back & (plain_alpha < 0.5) & (mix > 0.5)] = 0
        alpha = self.clean(cool, alpha, kind >= 0)

        self.hot = np.zeros((FH, FW), dtype=np.float32)
        self.hot[OY:OY + SH, OX:OX + SW] = hot * (alpha > 0.3)
        self.rgb = np.zeros((FH, FW, 3), dtype=np.float32)
        self.rgb[OY:OY + SH, OX:OX + SW] = cool + (lava - cool) * hot[..., None]
        self.alpha = np.zeros((FH, FW), dtype=np.float32)
        self.alpha[OY:OY + SH, OX:OX + SW] = alpha

    def picture(self):
        """The body as it was drawn first, 128x256: what Tools/Repaint paints."""
        part = np.s_[OY:OY + SH, OX:OX + SW]
        return to_image(premul(np.clip(self.rgb[part], 0, 1), self.alpha[part]))

    def dress(self, name):
        """Puts the painted picture of the body on. From here on everything is as large as a frame that is being drawn."""
        art = fire.Drawing(os.path.join(HERE, "bodies", name + ".png"))
        assert art.k == K, name

        def place(a):
            out = np.zeros((FH * R, FW * R, *a.shape[2:]), dtype=np.float32)
            out[OY * R:(OY + SH) * R, OX * R:(OX + SW) * R] = a.repeat(R // K, 0).repeat(R // K, 1)
            return out
        # thin cracks fade in the paint: they get their own bright colours again, in a few flat tones
        part = np.s_[OY:OY + SH, OX:OX + SW]
        hot = art.lay(self.hot[part])
        own = np.dstack([art.lay(self.rgb[part][..., i] * self.hot[part]) for i in range(3)]) / np.maximum(hot, 0.02)[..., None]
        own = drawn.flatten(own, drawn.tones_of(own, hot > 0.4, 4), 1)
        rgb = art.rgb + (own - art.rgb) * np.clip((hot - 0.22) * 5, 0, 1)[..., None]
        self.rgb, self.alpha, self.hot = place(rgb), place(art.alpha), place(hot)
        self.glow = soft(self.hot, 4)
        return self

    @staticmethod
    def plain_tower():
        """rgb, index of the flat colour (-1 outside the tower), mask of the wooden platform."""
        src = (fire.first_drawing(PLAIN_TOWER) * 255 + 0.5).astype(int)
        solid = src[..., 3] > 200
        colors, kind = np.unique(src[solid][:, :3], axis=0, return_inverse=True)
        index = np.full((SH, SW), -1)
        index[solid] = kind.reshape(-1)
        yy, xx = np.mgrid[0:SH, 0:SW]
        oval = ((xx - 63) / 38) ** 2 + ((yy - 101) / 25) ** 2 < 1
        r, g, b = src[..., 0], src[..., 1], src[..., 2]
        wood = solid & oval & (g >= r) & (g >= b - 6) & (r > 40)
        platform = fire.fill_holes(dilate(wood, 3)) & oval & (yy < 118)
        return src[..., :3] / 255.0, index, platform

    @staticmethod
    def clean(rgb, alpha, plain):
        """Drops what floats around the tower (sparks and glow of the fire tower), keeps its ground shadow."""
        # crumbs stuck to the foot of the tower: outside the outline of the plain one
        foot = (np.mgrid[0:SH, 0:SW][0] > 165) & (~dilate(plain, 3) | (~plain & (rgb.max(axis=2) > 0.35)))
        labels, sizes = components((alpha > 0.6) & ~foot)
        tower = labels == int(np.argmax(sizes[1:]) + 1)
        near = dilate(tower, 3) & ~foot
        dark = (rgb.max(axis=2) < 0.08) & (alpha > 0.1) & (alpha < 0.4)
        ground = ~dilate(~dilate(dark | near, 5), 5) & ~near
        stray = ~near & ~dark
        rgb[stray] = 0
        alpha = np.where(stray, np.where(ground, 0.2, 0.0), alpha)
        alpha[~near & (np.mgrid[0:SH, 0:SW][0] < 150)] = 0
        return alpha

    def frame(self, pulse, light):
        """pulse -1..1 for the cracks, light: green light the skull throws on the stone."""
        k = (self.hot * pulse * 0.2)[..., None]
        rgb = self.rgb + np.where(k > 0, (1 - self.rgb) * k, self.rgb * k * 1.3)
        rgb = rgb + self.glow[..., None] * np.array([0.02, 0.16, 0.03]) * (1 + 0.5 * pulse)
        d = np.sqrt(((XX - CX) / 40) ** 2 + ((YY - FOOT - 4) / 20) ** 2)
        rgb = rgb + (np.clip(1 - d, 0, 1) * light)[..., None] * np.array([0.10, 0.36, 0.08])
        shade = np.clip(1.25 - np.sqrt(((XX - CX - 1) / 19) ** 2 + ((YY - FOOT) / 5) ** 2), 0, 1)
        rgb = rgb * (1 - 0.6 * shade[..., None])
        return premul(np.clip(rgb, 0, 1), self.alpha)


# ---------------------------------------------------------------- skull

def quantise(light, palette):
    idx = np.clip((light * len(palette)).astype(int), 0, len(palette) - 1)
    return (np.array(palette, dtype=np.float32) / 255)[idx]


LIGHT = np.array([-0.50, -0.68, 0.54])


def tube(points, r0, r1, ridges=0.0, power=1.0):
    """Tapered horn along a curve: mask and light."""
    c = curve(points, step=16)
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
    t = seg / seg[-1]
    rad = r0 + (r1 - r0) * t ** power
    part = around(*c.min(0), *c.max(0), margin=max(r0, r1) + 2)
    dx, dy = XX[part][..., None] - c[:, 0], YY[part][..., None] - c[:, 1]
    q = np.hypot(dx, dy) / rad
    k = q.argmin(axis=2)
    pick = lambda a: np.take_along_axis(a, k[..., None], 2)[..., 0]
    d = pick(q)
    nx, ny = pick(dx) / rad[k], pick(dy) / rad[k]
    nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    shine = 0.40 + 0.52 * (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2])
    if ridges:
        ph = (seg[k] / ridges) % 1.0
        shine = shine + np.where(ph < 0.3, -0.20, np.where(ph < 0.55, 0.07, 0.0))
    mask, light = np.zeros(XX.shape, dtype=bool), np.zeros(XX.shape, dtype=np.float32)
    mask[part], light[part] = d <= 1.0, shine + 0.12 * t[k]
    return mask, light


CREAM = (255, 239, 190)
TAN = (218, 183, 129)
BROWN = (152, 121, 98)
WHITE = (255, 255, 255)
SKULL = [(22, 28, 46), (239, 225, 171), (213, 181, 131), (151, 123, 107), (255, 255, 255)]     # as drawn first
PALETTE = [INK, CREAM, TAN, BROWN, WHITE]                                                       # as it is painted
HORN = [(51, 42, 54), (78, 66, 66), (125, 102, 92), (174, 145, 109)]

SCALE = 1.25                       # source skull px -> tower px
HINGE = np.array([14.0, 33.0])     # jaw joint, source px
MID, CHIN = 24.0, 47.5             # source px that land on the tower axis and on the platform

RAM_NEAR = ([(12, 10), (4, 3), (-6, 4), (-11, 13), (-8, 23), (0, 25), (3, 19), (-1, 15)], 6.8, 1.0, 4.5)
RAM_FAR = ([(34, 8), (41, 3), (48, 5), (51, 12), (48, 19), (43, 18)], 5.0, 0.9, 4.0)


class Pose:
    """Placement of a rigid part: turn about the hinge, then shift, frame px."""

    def __init__(self, turn=0.0, dx=0.0, dy=0.0):
        self.c, self.s = math.cos(turn), math.sin(turn)
        self.o = np.array([CX + (HINGE[0] - MID) * SCALE + dx, FOOT + (HINGE[1] - CHIN) * SCALE + dy])

    def __call__(self, pts):
        q = (np.array(pts, dtype=np.float32) - HINGE) * SCALE
        return np.stack([q[:, 0] * self.c - q[:, 1] * self.s, q[:, 0] * self.s + q[:, 1] * self.c], 1) + self.o

    def back(self, x, y):
        x, y = (x - self.o[0]) / SCALE, (y - self.o[1]) / SCALE
        return x * self.c + y * self.s + HINGE[0], -x * self.s + y * self.c + HINGE[1]


class Head:
    """Colour classes of the drawn skull as one map with smooth borders, so it stays flat and crisp at any angle."""
    FINE = 8                                          # map pixels per source pixel
    PAD = 6

    def __init__(self):
        sheet = fire.first_drawing(os.path.join(ROOT, "Assets", "Sources", "NotMy", "Dead", "Dead.png"))
        art = np.rint(sheet[56:100, 6 * 128 + 42:6 * 128 + 90] * 255).astype(int)
        solid = art[..., 3] > 200                     # drops the ground shadow
        dist = np.stack([np.abs(art[..., :3] - np.array(c)).sum(axis=2) for c in SKULL])
        kind = dist.argmin(axis=0)
        dark, sizes = components(solid & (kind == 0))
        order = np.argsort(sizes[1:])[::-1] + 1       # outline, near eye, nose
        yy, xx = np.mgrid[0:art.shape[0], 0:art.shape[1]]
        # the far socket touches the outline, so it is cut out by shape
        far = (((xx - 33.4) / 4.9) ** 2 + ((yy - 19.6) / 6.2) ** 2 < 1) & solid & (kind == 0)
        eyes = (dark == order[1]) | far
        index = np.where(eyes, len(SKULL) + 1, kind + 1) * solid
        self.size = art.shape[1], art.shape[0]
        self.kind = sheets.smooth_labels(np.pad(index, self.PAD), len(SKULL) + 2, self.FINE, soft=0.6)
        self.colors = np.array([INK] + PALETTE + [INK], dtype=np.float32) / 255

    def draw(self, pose):
        """Mask of the head, its colours, mask of the eye sockets."""
        w, h = self.size
        corners = pose([(0, 0), (w, 0), (0, h), (w, h)])
        part = around(*corners.min(0), *corners.max(0))
        x, y = pose.back(XX[part], YY[part])
        x, y = ((v + self.PAD) * self.FINE for v in (x, y))
        kind = np.zeros(XX.shape, dtype=int)
        kind[part] = self.kind[np.clip(y, 0, self.kind.shape[0] - 1).astype(int), np.clip(x, 0, self.kind.shape[1] - 1).astype(int)]
        return kind > 0, self.colors[kind], kind == len(SKULL) + 1


class ChaosTower:
    def __init__(self, body, head, level):
        self.body, self.head, self.level = body, head, level
        self.horns = level == 3
        self.puffs = self.seed_puffs()
        self.boost = 1.0

    # ---- fire: puffs born along the outline of the head that rise, shrink and tear off ----

    def seed_puffs(self):
        """(layer, x, y, radius, rise, phase, sway) around the middle of the head."""
        rng = np.random.default_rng(7)
        big = self.level == 3
        puffs = []
        count = 36 if big else 28
        for k in range(count):                         # behind: the whole outline, thicker on the crown
            a = 2 * math.pi * (k + rng.uniform(-0.3, 0.3)) / count
            up = 0.5 - 0.5 * math.sin(a)               # 1 at the crown, 0 at the chin
            puffs.append(("back", math.cos(a) * 27, math.sin(a) * 23, (6.4 + 2.4 * up) * (1.0 if big else 0.78),
                          (20 + 16 * up) * (1.0 if big else 0.72), (k * 0.618) % 1, rng.uniform(-2.5, 2.5)))
        count = 26 if big else 22
        for k in range(count):                         # on the platform: a ring the head sits in, it stays behind the jaw
            a = math.pi * (k + 0.5) / count
            side = abs(math.cos(a))
            puffs.append(("ring", math.cos(a) * 32, 13 + math.sin(a) * 20, (5.4 + 1.8 * side) * (1.0 if big else 0.8),
                          (7 + 21 * side ** 1.5) * (1.0 if big else 0.75), (k * 0.618 + 0.3) % 1, rng.uniform(-1.5, 1.5)))
        count = 5 if big else 4
        for side in (-1, 1):                           # over the head: licks along the edge of the cheeks only
            for k in range(count):
                puffs.append(("front", side * (29 - 1.2 * k), 20 - 4.5 * k, 4.6 if big else 3.8, 22 if big else 16,
                              (k * 0.618 + 0.25 * side) % 1, side * 1.5))
        return puffs

    def fire(self, t, layer):
        time = t / (2 * math.pi)
        cx, cy = CX, (FOOT - 27.6 if layer == "ring" else self.top + 28)
        field = np.zeros(XX.shape, dtype=np.float32)
        for kind, x, y, r, rise, ph, sway in self.puffs:
            if kind != layer:
                continue
            p = (time + ph) % 1.0
            r = r * self.boost ** 0.5 * min(p / 0.18, 1.0) * (1 - p) ** 0.6
            if r < 0.7:
                continue
            px = cx + x * (1 - (0.22 if layer == "back" else 0.05) * p) + sway * math.sin(p * 5 + ph * 6)
            py = cy + y - rise * self.boost * p
            part = around(px - 1.4 * r, py - 3.3 * r, px + 1.4 * r, py + 1.4 * r)
            yy = YY[part]
            # small ripple so the puffs never read as circles
            xx = XX[part] + 1.5 * np.sin(yy * 0.42 + t) + 0.4 * np.sin(yy * 0.9 + 2 * t + 1)
            dx, dy = (xx - px) / r, (yy - py) / r
            dy = np.where(dy < 0, dy / (1.5 + 0.9 * p), dy)      # drawn out upwards into a tip
            q = np.clip(1 - (dx * dx * (1 + 0.55 * np.clip(-dy, 0, 2)) + dy * dy) / 1.7, 0, 1)
            field[part] += q * q * (1.25 - 0.55 * p)
        out = np.zeros((*XX.shape, 4), dtype=np.float32)
        for limit, color in ((0.10, (16, 92, 44)), (0.24, (44, 176, 48)), (0.52, (132, 238, 62)), (0.95, (228, 255, 160))):
            if limit > 0.1 or layer != "front":           # no dark edge over the ring
                out = over(flat(color, field > limit), out)
        return out

    @staticmethod
    def specks(out, spots, color):
        """Small diamonds (x, y, radius)."""
        m = np.zeros(XX.shape, dtype=bool)
        for x, y, r in spots:
            part = around(x - r, y - r, x + r, y + r)
            m[part] |= np.abs(XX[part] - x) + np.abs(YY[part] - y) < r
        return over(flat(color, m), out)

    def embers(self, out, t):
        bright, dark = [], []
        for k in range(9 if self.level == 3 else 5):
            p = (t / (2 * math.pi) + k * 0.618) % 1.0
            x = CX + 0.5 + ((k * 23) % 54 - 27) * (1 - 0.2 * p) + 2 * math.sin(p * 6 + k)
            y = self.top + 14 - 34 * self.boost * p - (k % 3) * 5
            (bright if p < 0.6 else dark).append((x, y, 1.9 - 1.2 * p))
        return self.specks(self.specks(out, dark, (44, 176, 48)), bright, (150, 244, 80))

    def horn(self, out, spec, pose):
        pts, r0, r1, ridge = spec
        mask, light = tube([tuple(p) for p in pose(pts)], r0, r1, ridge)
        out = over(flat(INK, grown(mask, 1.7)), out)
        return over(premul(quantise(light, HORN), mask.astype(np.float32)), out)

    def jaw(self, out, pose, glow):
        top = [(17, 35), (22, 38.3), (28, 39), (34, 38), (39, 35.4)]
        low = [(41.5, 37), (40.5, 42), (36, 46), (29, 47), (21, 45), (14, 40), (11, 33)]
        shape = poly(np.vstack([pose(top), curve(pose(low))]))
        teeth = np.zeros_like(shape)
        for a, b in ((20.5, 24), (25, 29), (30, 34), (35, 38.4)):
            ya, yb = np.interp([a, b], [p[0] for p in top], [p[1] for p in top])
            teeth |= poly(pose([(a, ya + 1), (a + 0.4, ya - 3), (b - 0.4, yb - 3), (b, yb + 1)]))
        solid = shape | teeth
        out = over(flat(INK, grown(solid, 1.7)), out)
        rgb = np.broadcast_to(np.array(CREAM, dtype=np.float32) / 255, (*XX.shape, 3)).copy()
        shade = shape & poly(pose([(9, 30), (17, 35), (23, 42), (33, 44.6), (40, 43), (42, 50), (8, 50)]))
        deep = shape & poly(pose([(8, 34), (13, 37), (20, 43.4), (29, 46), (29, 50), (8, 50)]))
        rgb[shade] = np.array(TAN) / 255
        rgb[deep] = np.array(BROWN) / 255
        rgb[shape & poly(pose([(30, 40.4), (35, 39.6), (35, 41.4), (30, 42.2)]))] = 1.0
        # gum line under the teeth
        gum = shape & poly(pose([(20, 38), (28, 39.4), (38.6, 36.4), (38.6, 37.3), (28, 40.3), (20, 39)]))
        rgb[gum] = np.array(BROWN) / 255
        rgb = rgb + (teeth * glow * 0.5)[..., None] * (np.array([0.5, 1.0, 0.35]) - rgb)
        return over(premul(rgb, solid.astype(np.float32)), out)

    def frame(self, t, open_=0.0, eyes=1.0, cracks=0.0, boost=1.0, spark=1.0, squash=(1.0, 1.0),
              jaw_shake=0.0, paint_over=None):
        """open_: 0 shut .. 1 wide open; eyes / boost: 0 dead .. 1 as idle; cracks: -3 cold .. 1.5 charged."""
        self.boost = boost
        head = Pose(turn=-0.20 * open_, dy=-7.0 * open_)
        jaw = Pose(turn=0.36 * open_, dx=-1.0 * open_, dy=-3.0 * open_ + jaw_shake)
        self.top = float(head([(22, 3)])[0][1])

        light = np.clip(0.15 + 0.25 * eyes + 0.5 * open_ * min(eyes, 1.4), 0, 1.0)
        out = self.body.frame(cracks, light)
        mask, rgb, socket = self.head.draw(head)
        halo = np.clip(soft(mask, 8) * 1.5, 0, 1) * np.clip(0.10 + 0.08 * self.level, 0, 1) * eyes
        out = over(flat((86, 232, 70), np.clip(halo, 0, 0.6)), out)
        if self.level >= 2 and boost > 0.05:
            out = over(self.fire(t, "back"), out)
            out = over(self.fire(t, "ring"), out)
        if self.horns:
            out = self.horn(out, RAM_FAR, head)

        # mouth: from the upper teeth down to the jaw
        gap = np.vstack([head([(12, 31), (20, 34), (28, 34), (40, 31)]), jaw([(39, 36), (28, 40), (17, 36)])])
        if open_ > 0.12:
            hole = poly(gap)
            out = over(flat(INK, grown(hole, 1)), out)
            c = gap[[1, 2, 4, 5]].mean(axis=0)
            d = np.sqrt(((XX - c[0] - 2) / 15) ** 2 + ((YY - c[1]) / (3 + 9 * open_)) ** 2)
            heat = np.clip(1.15 - d, 0, 1) * np.clip(0.35 + 0.65 * open_, 0, 1) * min(eyes, 1.3)
            heat = np.floor(heat * 5) / 5
            out = over(premul(ramp(np.clip(heat, 0, 1)), (hole & (heat > 0.1)).astype(np.float32)), out)
        self.mouth = (gap[[1, 2, 4, 5]].mean(axis=0) + [3, 0])
        out = self.jaw(out, jaw, min(open_ * eyes, 1.0))

        rgb = rgb.copy()
        near = np.clip(soft(socket, 2.5) * 1.3, 0, 1) * 0.42 * min(eyes, 1.5) * ~socket
        bone = rgb.max(axis=2) > 0.3
        rgb = rgb + (near * bone)[..., None] * (np.array([0.42, 0.86, 0.30]) - rgb)
        if self.level >= 2 and boost > 0.3:           # fire light on the crown
            line, below = ~bone & mask & ~socket, np.zeros_like(mask)
            for step in range(1, 2 * R + 1):
                below[step:] |= line[:-step]
            rim = bone & below & (YY < self.top + 16)
            rgb[rim] = rgb[rim] * 0.35 + np.array([0.48, 0.95, 0.32]) * 0.65
        ys, xs = np.nonzero(socket)
        part = np.s_[ys.min() - 2:ys.max() + 3, xs.min() - 2:xs.max() + 3]
        depth, m = np.zeros(XX.shape, dtype=np.float32), socket[part]
        for k in range(9 * R):
            m = ~dilate(~m) if k % 2 else m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
            depth[part] += m
        # hot core around each eye's own centre
        core = depth / max(depth.max(), 1)
        level = np.floor(np.clip(0.30 + 0.75 * core, 0, 1) * 6) / 6
        lit = depth > 0
        color = ramp(np.clip(level * (0.25 + 0.75 * eyes), 0, 1))
        rgb[lit] = (np.array(INK) / 255 * (1 - min(eyes * 1.6, 1)) + color * min(eyes * 1.6, 1))[lit]
        out = over(premul(np.clip(rgb, 0, 1), mask.astype(np.float32)), out)
        bloom = np.clip(soft(socket, 3.5), 0, 1) * 0.36 * eyes * ~lit
        out = over(flat((130, 255, 90), np.clip(bloom, 0, 0.7)), out)

        if self.horns:
            out = self.horn(out, RAM_NEAR, head)
        if self.level >= 2 and boost > 0.05:
            out = over(self.fire(t, "front"), out)
            out = self.embers(out, t)
        elif spark > 0:
            out = self.sparks(out, self.level, t)
        out = scale_about(out, squash[0], squash[1], OX + SW / 2, OY + BASE_Y)
        if paint_over:
            p = Painter(R, 2)
            x, y = self.mouth
            paint_over(p, x, y - (squash[1] - 1) * (OY + BASE_Y - y))
            out = over(p.out, out)
        return finished(out)

    def sparks(self, body, level, t):
        phase = t / (2 * math.pi)
        spots = [(-27, 22, .1), (26, 12, .55), (-20, 2, .75), (30, 34, .3), (17, -6, .9), (-31, 40, .5), (3, -14, .2)]
        for x, y, ph in spots[:3 + 2 * (level - 1)]:
            p = (phase + ph) % 1.0
            px, py = CX + 0.5 + x + 1.5 * math.sin(p * 6.28), self.top + y - 11 * p
            glow = math.sin(p * math.pi)
            body = self.specks(body, [(px, py, 2.6 * glow)], (112, 236, 72))
            body = self.specks(body, [(px, py, 1.2 * glow)], (230, 255, 180))
        return body

    # ---- clips, same phases as the fire tower ------------------------------

    def idle(self, i, n):
        t = 2 * math.pi * i / n
        return self.frame(t, eyes=1 + 0.14 * math.sin(t - 0.9), cracks=math.sin(t),
                          jaw_shake=0.9 * max(math.sin(t), 0))

    def windup(self, i, n):
        q = (i + 1) / n

        def gather(p, x, y):
            places = []
            for k in range(6):
                a = k * math.pi / 3 + q * 1.4
                r = 10 + 24 * (1 - q)
                places.append((x + math.cos(a) * r, y + math.sin(a) * r * 0.8, a + math.pi, 6 + 1.5 * q, 1.4 + 0.7 * q))
            p.shards(places, (BEAM_COLORS[1], BEAM_COLORS[2]), BEAM_COLORS[0])
            p.flash(x, y, 4 + 4.5 * q, tuple(zip((1, 0.72, 0.42), BEAM_COLORS[1:])), seed=i, valley=0.7, ink=BEAM_COLORS[0], rays=7)

        return self.frame(i * math.pi / 3, open_=smooth(q), eyes=1 + 0.5 * q, cracks=0.4 + 1.0 * q,
                          boost=1 + 0.12 * q, squash=(1 + 0.03 * q, 1 - 0.045 * q), paint_over=gather)

    def shot(self, i, n):
        """The beam burns for the whole clip: wide open mouth, blazing eyes, a small tremble."""
        flick = (1.0, 0.72, 0.9, 0.66, 1.0, 0.76, 0.92, 0.7)[i % 8]
        return self.frame((4 + i) * math.pi / 3, open_=1.0, eyes=1.35 + 0.25 * flick, cracks=0.8 + 0.8 * flick,
                          boost=1.05 + 0.08 * flick, jaw_shake=(0.0, 1.0)[i % 2])

    def recharge(self, i, n):
        p01 = i / (n - 1)
        warm = float(smooth((p01 - 0.3) / 0.7))
        # the jaw claps shut and bounces once
        open_ = (0.28, 0.0, 0.13, 0.0, 0, 0, 0, 0)[i]

        def smoke(p, x, y):
            size, apart, bite = ((0.72, 0.6, 0), (1, 0.85, 0), (0.98, 1.1, 0.32), (0.68, 1.4, 0.52))[i]
            p.puffs([(x + 10 + i * 3 + dx * apart, y - 1 - i * 6 + dy * apart, r * size) for dx, dy, r in ((-4, 2, 5.5), (5, -2, 6.5), (-1, -8, 5))],
                    SMOKE, seed=3, bite=bite)
        return self.frame(i * math.pi / 3, open_=open_, eyes=warm, cracks=-2.8 * (1 - p01), boost=warm,
                          spark=warm > 0.5, paint_over=smoke if i < 4 else None)

    def frames(self):
        """(phase, index, image) of every frame; mouth: where the beam leaves the head, frame px."""
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.shot, "Recharge": self.recharge}
        out = []
        for phase, n in PHASES:
            for i in range(n):
                out.append((phase, i, clips[phase](i, n)))
                if phase == "Shot" and i == 0:
                    self.shot_mouth = [float(v) for v in self.mouth]
        return out


# ---------------------------------------------------------------- beam

BEAM_W, BEAM_H = 64, 64
# edge, body, light, core
BEAM_COLORS = ((28, 84, 52), (62, 164, 62), (150, 224, 78), (240, 251, 200))
ICE_BEAM_COLORS = ((38, 92, 154), (72, 158, 216), (150, 216, 242), (243, 252, 255))
LIGHT_BEAM_COLORS = ((174, 106, 34), (246, 200, 92), (255, 238, 164), (255, 254, 240))
BEAM_STYLES = (BEAM_COLORS, ICE_BEAM_COLORS, LIGHT_BEAM_COLORS)     # BeamAttackProperty.Style, rows of the atlas from the bottom up
BEAM_WAVES = (1.0, 1.0, 0.25)           # chaos and ice crackle like lightning, light is a straight ray


def make_beam_atlas():
    atlas = Image.new("RGBA", (BEAM_W * K, BEAM_H * len(BEAM_STYLES) * K))
    for style, (colors, wave) in enumerate(zip(BEAM_STYLES, BEAM_WAVES)):
        top = BEAM_H * (len(BEAM_STYLES) - 1 - style) * K
        for frame in range(2):
            atlas.paste(beam_flash(colors, 10 * style + frame), (frame * BEAM_W // 2 * K, top))
        atlas.paste(beam_body(colors, wave, 2 + style), (0, top + BEAM_H // 2 * K))
    return atlas


def beam_flash(colors, seed):
    """One of the two 32x32 flashes at the muzzle and at the target."""
    painter, c = Painter(K, size=(BEAM_W // 2, BEAM_H // 2)), BEAM_H / 4

    def draw(brush):
        for share, up, color in zip((1, 0.8, 0.6, 0.38), (0, 0.4, 0.6, 0.7), colors):
            brush.polygon(fire.flare(c - up * 0.7, c - up, 15.4 * share, 0.54, seed), color)

    painter.picture(1, draw)
    return to_image(painter.out)


def beam_body(colors, wave, seed):
    """
    The beam itself, 64x32, seamless along U because the texture repeats: an uneven edge whose crests lean back against the flow,
    the light and the core are long strokes of a brush. wave: how high the crests are.
    """
    rng = np.random.RandomState(seed)
    edge, body, light, core = colors
    u = np.linspace(0, 3 * BEAM_W, 3 * 256 + 1)                       # three tiles, the one in the middle is cut out

    def sway(*waves):
        """A wavy line; (turns in a tile, height)."""
        return sum(height * np.sin(2 * math.pi * turns * u / BEAM_W + rng.uniform(0, 2 * math.pi)) for turns, height in waves)

    def crests():
        """(place, height, half width, lean) of the three waves of one side."""
        start = rng.uniform(0, BEAM_W / 3)
        return [(start + BEAM_W * (k + rng.uniform(-0.16, 0.16)) / 3, 5.2 * wave * rng.uniform(0.72, 1.1), 12 * rng.uniform(0.85, 1.2),
                 7 * wave * rng.uniform(0.8, 1.2)) for k in range(3)]

    def side(half, waves, share, late):
        """Line of one edge, `half` away from the middle, and its crests on top of that."""
        x, far = u.copy(), np.full_like(u, half)
        for at, height, width, lean in waves:
            near = np.clip(1 - np.abs((u - at - late + BEAM_W / 2) % BEAM_W - BEAM_W / 2) / width, 0, 1) ** 1.7
            x, far = x - lean * share * near, far + height * share * near
        return x, far

    def strokes(count, length, half, lift):
        start, out = rng.uniform(0, BEAM_W), []
        for k in range(count):
            t = np.linspace(0, 1, 40)
            x = start + BEAM_W * k / count + rng.uniform(-3, 3) + length * rng.uniform(0.85, 1.15) * t
            out.append((x, rng.uniform(-lift, lift) + 0.5 * np.sin(5 * t + k), half * fire.pressure(rng, 40, 0.08)))
        return out

    middle = BEAM_H / 4 - 0.3 + sway((1, 0.5 * wave), (2, 0.6 * wave))
    above, below = crests(), crests()
    rough = sway((2, 0.35), (5, 0.3)), sway((3, 0.35), (4, 0.3))
    plump = 1.2 - 0.2 * wave                                          # a straight ray is light almost to its edge
    shine, heart = strokes(3, 44, 5.7 * plump, 1.1), strokes(3 if wave < 0.5 else 2, 48, 3.5 * (2 * plump - 1), 0.6)

    def draw(brush):
        for top, low, share, late, color in ((8.0, 8.8, 1, 0, edge), (5.7, 5.5, 0.72, 1.2, body)):
            (x0, up), (x1, down) = side(top, above, share, late), side(low, below, share, late)
            brush.polygon(np.concatenate([np.stack([x0, middle - up - rough[0]], 1),
                                          np.stack([x1, middle + down + rough[1]], 1)[::-1]]), color)
        for lines, color in ((shine, light), (heart, core)):
            for x, lift, half in lines:
                y = np.interp(x % BEAM_W + BEAM_W, u, middle) - 0.6 + lift
                for tile in range(-2, 4):
                    brush.polygon(fire.ribbon(np.stack([x + tile * BEAM_W, y], 1), half), color)

    painter = Painter(K, size=(3 * BEAM_W, BEAM_H // 2))
    painter.picture(1, draw)
    return to_image(painter.out).crop((BEAM_W * K, 0, 2 * BEAM_W * K, BEAM_H // 2 * K))


def write_texture_meta(path, repeat_u=None):
    """Single sprite texture with the import settings of the fire tower sprites. repeat_u: size of a picture that repeats
    along U."""
    source = os.path.join(fire.SRC_DIR, "FireTowerLvl1.png.meta")
    if repeat_u:                                      # a texture for effects, not one of the enlarged sprites
        source = os.path.join(fire.REPAINT, "source", "My", "Towers", "FireTower", "FireTowerLvl1.png.meta.txt")
    with open(source, encoding="utf-8") as f:
        text = f.read()
    a = text.index("guid: ")
    text = text[:a] + "guid: " + stable_guid(os.path.basename(path)) + text[text.index("\n", a):]
    if repeat_u:
        assert "    wrapU: 1\n" in text
        text = scale_png_meta(text.replace("    wrapU: 1\n", "    wrapU: 0\n"), K, repeat_u)
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- main

def body_name(tower, level):
    return f"{tower}Lvl{level}_Body"


def write_first(body, name):
    """Keeps the first drawing of a body for Tools/Repaint."""
    path = os.path.join(fire.REPAINT, "source", "Tools", "TowerAnim", "bodies", name + ".png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body.picture().save(path)
    print(path)


def render(level):
    tower = ChaosTower(Body(BODIES[level - 1]).dress(body_name("ChaosTower", level)), Head(), level)
    return tower.frames(), tower.shot_mouth


def write_beam(preview_dir=None):
    beam = os.path.join(OUT_DIR, "chaos_beam.png")
    image = make_beam_atlas()
    image.save(beam)
    write_texture_meta(beam, image.size)
    if preview_dir:
        wide = Image.new("RGBA", (image.width * 2, image.height), (92, 122, 72, 255))
        wide.alpha_composite(image)
        wide.alpha_composite(image, (image.width, 0))
        wide.resize((wide.width * 8, wide.height * 8), Image.NEAREST).save(os.path.join(preview_dir, "beam.png"))


def main():
    if "--beam" in sys.argv:                  # only the beam atlas, the towers stay as they are
        write_beam()
        return
    if "--bodies" in sys.argv:
        for level in (1, 2, 3):
            write_first(Body(BODIES[level - 1]), body_name("ChaosTower", level))
        return
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = {}

    with ProcessPoolExecutor(min(3, max((os.cpu_count() or 2) - 1, 1))) as pool:
        towers = list(pool.map(render, (1, 2, 3)))

    for level, (frames, mouth) in enumerate(towers, 1):
        name = f"ChaosTowerLvl{level}"
        static = os.path.join(OUT_DIR, name + ".png")
        frames[0][2].crop((OX * K, OY * K, (OX + SW) * K, (OY + SH) * K)).save(static)
        write_texture_meta(static)

        sheet = Image.new("RGBA", (COLS * FW * K, math.ceil(len(frames) / COLS) * FH * K))
        sprites = []
        # mouth: world units from the sprite pivot (100 px per unit)
        entry = {"guid": stable_guid(name + "_Anim.png"), "static": stable_guid(name + ".png"),
                 "mouth": [round((mouth[0] - OX - SW / 2) / 100, 3), round((OY + SH / 2 - mouth[1]) / 100, 3)]}
        for index, (phase, i, image) in enumerate(frames):
            col, row = index % COLS, index // COLS
            sheet.paste(image, (col * FW * K, row * FH * K))
            sprite = f"{name}_{phase}_{i}"
            sprites.append((sprite, stable_id(sprite), (col, row)))
            entry.setdefault(phase, []).append(stable_id(sprite))
        path = os.path.join(OUT_DIR, name + "_Anim.png")
        sheet.save(path)
        write_meta(static + ".meta", path, sprites, sheet.height, K)
        manifest[name] = entry
        print(f"{name}: {len(frames)} frames, mouth {entry['mouth']}")

        if preview_dir:
            os.makedirs(preview_dir, exist_ok=True)
            bg = Image.new("RGBA", sheet.size, (92, 122, 72, 255))
            bg.alpha_composite(sheet)
            bg.save(os.path.join(preview_dir, name + "_contact.png"))

    write_beam(preview_dir)
    manifest["beam"] = {"guid": stable_guid("chaos_beam.png")}

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
