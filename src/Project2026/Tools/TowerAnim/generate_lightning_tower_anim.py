"""
Builds the lightning tower sprites: the fire tower body turned into dark blue stone with yellow cracks and a small
thundercloud floating over the platform. Level 2 has a larger, darker cloud with more bolts under it, level 3 also has
a ring of lightning circling the cloud.

    python Tools/TowerAnim/generate_lightning_tower_anim.py [preview_dir]
    python Tools/TowerAnim/generate_lightning_tower_anim.py --preview preview_dir    only the previews, no asset is written
    python Tools/TowerAnim/generate_lightning_tower_anim.py --bodies                 only the first drawings of the bodies

Writes to Assets/Sources/My/Towers/LightningTower, K times larger than the numbers here say:
    LightningTowerLvl1..3.png        128x256, first idle frame (icons, build menu)
    LightningTowerLvl1..3_Anim.png   8x4 grid of 160x288 frames, pivot on the static sprite centre
with their .meta files, and Tools/TowerAnim/lightning_tower_anim_manifest.json (guids, sprite ids, cloud position).

Frames, in sheet order: Idle x12, Windup x4, Shot x6, Recharge x8.
The bolt to the enemies is drawn by ChainArcRenderSystem from ChainLightningArc.png.
How the painted bodies are made is told in generate_chaos_tower_anim.py.
"""
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.dont_write_bytecode = True
import generate_chaos_tower_anim as chaos  # noqa: E402
import generate_light_tower_anim as light  # noqa: E402
from generate_chaos_tower_anim import (CX, FOOT, INK, K, R, X1, XX, Y1, YY, body_name, finished, flat, grown,  # noqa: E402
                                       poly, scale_about, write_first, write_texture_meta)
from generate_fire_tower_anim import (BASE_Y, COLS, FH, FW, OX, OY, ROOT, SH, SW, Painter, dilate, over, premul,  # noqa: E402
                                      smooth, stable_guid, stable_id, write_meta)
from generate_light_tower_anim import PHASES, sheet_of  # noqa: E402
from PIL import Image  # noqa: E402

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Towers", "LightningTower")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lightning_tower_anim_manifest.json")

# The body of the light tower in other colours: it reads these two ramps.
light.STONE = [(0.0, (16, 18, 38)), (0.13, (28, 32, 60)), (0.3, (42, 50, 88)), (0.5, (62, 76, 124)),
               (0.72, (90, 110, 160)), (1.0, (146, 170, 210))]
light.GOLD = [(0.0, (92, 48, 24)), (0.3, (206, 118, 26)), (0.55, (250, 190, 40)), (0.8, (255, 230, 96)), (1.0, (255, 253, 226))]

BOLT = ((110, 58, 30), (250, 190, 40), (255, 253, 226))      # edge, body, core
FLASH = ((1, BOLT[1]), (0.77, (255, 230, 96)), (0.48, BOLT[2]))       # share of the radius, colour
CLOUDS = [
    [(58, 66, 100), (88, 98, 138), (126, 138, 178), (170, 182, 214), (214, 222, 242)],
    [(38, 42, 74), (58, 64, 104), (84, 92, 138), (116, 126, 172), (162, 172, 210)],
    [(32, 28, 62), (48, 44, 88), (70, 66, 120), (100, 96, 156), (146, 144, 200)],
]
# puffs as (x, y up, radius), the back ones first; the lower ones hang at different heights, so the bottom is lumpy
PUFFS = [
    [(-8, 7, 11), (7, 9, 12), (-19, 1, 8), (19, 2, 8), (12, -3, 8), (-10, -3, 9), (1, -5, 9)],
    [(-11, 9, 12), (5, 13, 14), (18, 6, 11), (-25, 1, 9), (26, 2, 9), (0, 0, 12), (-15, -3, 10), (17, -4, 9), (-3, -7, 8), (7, -5, 9)],
    [(-14, 11, 13), (3, 17, 15), (19, 10, 12), (-29, 2, 10), (30, 3, 10), (2, 1, 14), (-19, -3, 11), (21, -3, 10), (-7, -7, 10), (9, -8, 9)],
]
SUN = np.array([-0.50, -0.68, 0.54])


# What drips on the source body, boxes (x0, y0, x1, y1) in sprite px; only the lava inside a box is painted over with stone.
# The cracks that follow the edges of the stones stay as they are.
DRIPS = [
    (55, 57, 58, 63), (65, 57, 68, 61),                      # back battlement
    (32, 72, 37, 80), (94, 73, 99, 79), (106, 73, 111, 80),  # the ones beside it
    (116, 101, 127, 128), (0, 101, 20, 145),                 # hanging over the edge on both sides
    (65, 135, 71, 150), (38, 138, 45, 152), (86, 138, 95, 160), (100, 126, 104, 135), (18, 130, 23, 137),
    (15, 186, 113, 215),                                     # the foot of the tower
]


class Body(light.Body):
    """The body of the light tower without the hanging drops of lava."""

    def __init__(self, level):
        super().__init__(chaos.BODIES[level - 1])
        kind = np.full((FH, FW), -1)
        kind[OY:OY + SH, OX:OX + SW] = self.plain_tower()[1]
        box = np.zeros((FH, FW), dtype=bool)
        for x0, y0, x1, y1 in DRIPS:
            box[OY + y0:OY + y1, OX + x0:OX + x1] = True
        hot = self.hot > 0.04
        drip = dilate(hot & box, 3) & (box | ~hot)
        # what hung over the edge, and the crumbs beside the foot, which become a part of the shadow
        outside = ~dilate(kind >= 0, 3)
        crumbs = outside & (Y1 >= OY + 150) & (self.rgb.max(axis=2) > 0.2)
        self.alpha = np.where(outside & (Y1 < OY + 150), 0, np.where(crumbs, np.minimum(self.alpha, 0.2), self.alpha))
        self.rgb[crumbs] = 0
        # the facets and outlines under a drop come from the plain tower, in the colours its flat areas have right there
        hole = drip & (self.alpha > 0.6)
        clean = ~dilate(hot, 3) & (self.alpha > 0.9)
        for x0, y0, x1, y1 in DRIPS:
            spot = (X1 > OX + x0 - 2) & (X1 < OX + x1 + 2) & (Y1 > OY + y0 - 2) & (Y1 < OY + y1 + 2)
            around = (X1 > OX + x0 - 9) & (X1 < OX + x1 + 9) & (Y1 > OY + y0 - 6) & (Y1 < OY + y1 + 6)
            for k in range(kind.max() + 1):
                sample = (kind == k) & around & clean
                here = (kind == k) & spot & hole
                if sample.sum() >= 4 and here.any():
                    self.rgb[here] = np.median(self.rgb[sample], axis=0)
                    hole &= ~here
        self.fill(hole)
        self.hot = np.where(drip, 0, self.hot)

    def fill(self, hole):
        """Grows the colours around into the hole, pixel by pixel."""
        known = ~hole & (self.alpha > 0.6)
        while (hole & ~known).any():
            total, count = np.zeros_like(self.rgb), np.zeros((FH, FW), dtype=np.float32)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                near = np.roll(known, (dy, dx), (0, 1))
                total += np.roll(self.rgb, (dy, dx), (0, 1)) * near[..., None]
                count += near
            edge = hole & ~known & (count > 0)
            if not edge.any():
                break
            self.rgb[edge] = total[edge] / count[edge][:, None]
            known |= edge

    def frame(self, pulse, glow):
        k = (self.hot * pulse * 0.22)[..., None]
        rgb = self.rgb + np.where(k > 0, (1 - self.rgb) * k, self.rgb * k * 1.3)
        rgb = rgb + self.glow[..., None] * np.array([0.12, 0.09, 0.02]) * (1 + 0.5 * pulse)
        d = np.sqrt(((XX - CX) / 42) ** 2 + ((YY - FOOT + 4) / 22) ** 2)
        rgb = rgb + (np.clip(1 - d, 0, 1) * glow)[..., None] * np.array([0.42, 0.34, 0.12])
        # shadow of the cloud
        shade = np.clip(1.25 - np.sqrt(((XX - CX) / 25) ** 2 + ((YY - FOOT + 2) / 7) ** 2), 0, 1)
        return premul(np.clip(rgb * (1 - 0.45 * shade[..., None]), 0, 1), self.alpha)


def bolt(out, points, width):
    """A jagged bolt with a pointed end, flat steps of colour."""
    p = np.array(points, dtype=np.float32)
    seg = np.diff(p, axis=0)
    n = np.stack([-seg[:, 1], seg[:, 0]], 1) / np.maximum(np.hypot(seg[:, 0], seg[:, 1]), 1e-3)[:, None]
    n = np.vstack([n[:1], (n[:-1] + n[1:]) / 2, n[-1:]])
    half = (width / 2 * np.linspace(1, 0.25, len(p)))[:, None]
    body = poly(np.vstack([p + n * half, (p - n * half)[::-1]]))
    core = poly(np.vstack([p + n * half * 0.4, (p - n * half * 0.4)[::-1]]))
    out = over(flat(BOLT[0], grown(body, 1.2)), out)
    out = over(flat(BOLT[1], body), out)
    return over(flat(BOLT[2], core & body), out)


def zigzag(x0, y0, x1, y1, seed, kinks=4, swing=4.0):
    rng = np.random.default_rng(seed)
    q = np.linspace(0, 1, kinks + 1)
    side = np.where(np.arange(kinks + 1) % 2 == 0, 1, -1) * swing * rng.uniform(0.6, 1.1, kinks + 1)
    side[0] = side[-1] = 0
    length = math.hypot(x1 - x0, y1 - y0) or 1
    nx, ny = -(y1 - y0) / length, (x1 - x0) / length
    return [(x0 + (x1 - x0) * k + nx * s, y0 + (y1 - y0) * k + ny * s) for k, s in zip(q, side)]


class LightningTower:
    # idle frames with a discharge: (bolt number, frames it is seen in)
    STRIKES = {1: ((0, (0, 1)), (1, (6, 7))),
               2: ((0, (0, 1)), (1, (4, 5)), (2, (8, 9))),
               3: ((0, (0, 1)), (1, (3, 4)), (2, (6, 7)), (3, (9, 10)))}

    def __init__(self, body, level):
        self.body, self.level = body, level
        self.base = FOOT - (30, 33, 36)[level - 1]
        self.wide = max(abs(x) + r for x, _, r in PUFFS[level - 1])

    def cloud(self, out, cy, t, power, scale, pale):
        """power 0..1: how much the cloud glows from inside; pale 0..1: spent after the shot."""
        depth = np.full(XX.shape, -1.0, dtype=np.float32)
        tone = np.zeros(XX.shape, dtype=np.float32)
        for k, (x, y, r) in enumerate(PUFFS[self.level - 1]):
            r = r * scale * (1 + 0.045 * math.sin(t + k * 2.1))
            dx, dy = (XX - CX - x * scale) / r, (YY - cy + y * scale) / r
            q = dx ** 2 + dy ** 2
            z = np.sqrt(np.clip(1 - q, 0, 1))
            front = (q < 1) & (z * 0.35 + k * 0.12 > depth)
            depth = np.where(front, z * 0.35 + k * 0.12, depth)
            tone = np.where(front, 0.40 + 0.55 * (dx * SUN[0] + dy * SUN[1] + z * SUN[2]), tone)
        mask = depth > -1
        tone = tone - 0.16 * smooth((YY - cy) / 10)
        palette = np.array(CLOUDS[self.level - 1], dtype=np.float32) / 255
        palette = palette + (np.array([0.66, 0.68, 0.74]) - palette) * 0.45 * pale
        rgb = palette[np.clip((tone * len(palette)).astype(int), 0, len(palette) - 1)]
        if power > 0:
            dx, dy = (XX - CX) / (self.wide * 0.95), (YY - cy + 1) / 19
            a = np.arctan2(dy, dx)
            heat = power * 1.25 - np.hypot(dx, dy) * (1 + 0.12 * np.sin(3 * a + 1 + t) + 0.09 * np.sin(7 * a + 2 - t))
            for limit, color, mix in ((0.0, BOLT[1], 0.35), (0.25, BOLT[1], 0.8), (0.55, (255, 230, 96), 0.95), (0.85, BOLT[2], 1)):
                rgb = np.where((heat > limit)[..., None], rgb + (np.array(color) / 255 - rgb) * mix, rgb)
        out = over(flat(INK, grown(mask, 1.4)), out)
        return over(premul(rgb, mask.astype(np.float32)), out)

    def ring(self, out, cy, turn, front, grow):
        """Four equal bolts on a tilted circle; a quarter of a turn closes the loop."""
        rx, ry = (self.wide + 9) * grow, 14 * grow
        for k in range(4):
            start = math.pi / 2 * (k + turn)
            pts = []
            for j in range(7):
                a = start + 1.2 * j / 6
                far = 1 + (0.07 if j % 2 else -0.05) * (0 < j < 6)
                pts.append((a, CX + rx * far * math.cos(a), cy + 3 + ry * far * math.sin(a) + (2.6 if j % 2 else -2.6)))
            run = []
            for a, x, y in pts + [(None, 0, 0)]:
                if a is not None and (math.sin(a) >= 0) == front:
                    run.append((x, y))
                    continue
                if len(run) > 1:
                    out = bolt(out, run, 5.6 if front else 4.0)
                run = []
        return out

    def strikes(self, out, cy, numbers, reach=1.0):
        spots = [(-9, -20), (13, 19), (0, 5), (-20, -27)]
        for n in numbers:
            x0, x1 = spots[n]
            y0, y1 = cy + 8, FOOT + (3, 1, 6, -3)[n]
            out = bolt(out, zigzag(CX + x0, y0, CX + x0 + (x1 - x0) * reach, y0 + (y1 - y0) * reach, 11 + n, 4, 4.0), 6.4)
        return out

    def frame(self, t, turn=0.0, power=0.0, cracks=0.0, lift=0.0, scale=1.0, pale=0.0, squash=(1, 1),
              strikes=(), ring=1.0, paint=None):
        cy = self.base + 1.6 * math.sin(t) - lift
        out = self.body.frame(cracks, 0.12 + 0.7 * power + 0.35 * bool(strikes))
        has_ring = self.level == 3 and ring > 0.3
        if has_ring:
            out = self.ring(out, cy, turn, False, ring)
        out = self.strikes(out, cy, strikes)
        out = self.cloud(out, cy, t, power, scale, pale)
        if has_ring:
            out = self.ring(out, cy, turn, True, ring)
        self.centre = (CX, cy)
        out = scale_about(out, squash[0], squash[1], OX + SW / 2, OY + BASE_Y)
        if paint:
            p = Painter(R, 2)
            paint(p, CX, cy - (squash[1] - 1) * (OY + BASE_Y - cy))
            out = over(p.out, out)
        return finished(out)

    def idle(self, i, n):
        t = 2 * math.pi * i / n
        now = [k for k, seen in self.STRIKES[self.level] if i in seen]
        return self.frame(t, turn=i / n, power=0.42 if now else 0.0, cracks=0.8 if now else 0.3 * math.sin(t), strikes=now)

    def windup(self, i, n):
        q = (i + 1) / n
        return self.frame(i * math.pi / 6, turn=q * 0.8, power=0.35 + 0.65 * q, cracks=0.4 + q, scale=1 - 0.16 * q, lift=-1.5 * q,
                          squash=(1 + 0.03 * q, 1 - 0.045 * q), ring=1 - 0.25 * q)

    def shot(self, i, n):
        fade = 1 - i / (n - 1)

        def flash(p, x, y):
            if i > 2:
                return
            r = ((30, 24, 14), (35, 28, 17), (42, 33, 20))[self.level - 1][i]
            p.flash(x, y, r + 1, FLASH, seed=12 + i, valley=0.45, rays=10)
        return self.frame((4 + i) * math.pi / 3, turn=0.3 * i, power=fade, cracks=1.6 * fade, scale=(1.16, 1.14, 1.08, 1.03, 1, 0.96)[i],
                          lift=2.5 * fade, pale=1 - fade, squash=(1 - 0.02 * fade, 1 + 0.03 * fade), paint=flash,
                          ring=(1.25, 1.35, 0, 0, 0, 0)[i])

    def recharge(self, i, n):
        p = i / (n - 1)
        # the last frame hands over to the first one of the idle clip
        return self.frame((i - n) * math.pi / 6, turn=(i - n) / 12, cracks=-2.2 * (1 - p), scale=0.88 + 0.12 * float(smooth(p)),
                          pale=1 - float(smooth(p)), power=0.3 if i == 6 else 0, ring=(0, 0, 0, 0, 0, 0.5, 0.75, 0.93)[i])

    def frames(self):
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.shot, "Recharge": self.recharge}
        out = []
        for phase, n in PHASES:
            for i in range(n):
                out.append((phase, i, clips[phase](i, n)))
                if phase == "Shot" and i == 0:
                    self.shot_centre = self.centre
        return out


def render(level):
    tower = LightningTower(Body(level).dress(body_name("LightningTower", level)), level)
    return tower.frames(), tower.shot_centre


def write(level, frames, centre):
    name = f"LightningTowerLvl{level}"
    static = os.path.join(OUT_DIR, name + ".png")
    frames[0][2].crop((OX * K, OY * K, (OX + SW) * K, (OY + SH) * K)).save(static)
    write_texture_meta(static)
    # cloud: world units from the sprite pivot (100 px per unit)
    entry = {"guid": stable_guid(name + "_Anim.png"), "static": stable_guid(name + ".png"),
             "cloud": [round((centre[0] - OX - SW / 2) / 100, 3), round((OY + SH / 2 - centre[1]) / 100, 3)]}
    sprites = []
    for index, (phase, i, _) in enumerate(frames):
        sprite = f"{name}_{phase}_{i}"
        sprites.append((sprite, stable_id(sprite), (index % COLS, index // COLS)))
        entry.setdefault(phase, []).append(stable_id(sprite))
    sheet = sheet_of(frames)
    path = os.path.join(OUT_DIR, name + "_Anim.png")
    sheet.save(path)
    write_meta(static + ".meta", path, sprites, sheet.height, K)
    return name, entry


def main():
    if "--bodies" in sys.argv:
        for level in (1, 2, 3):
            write_first(Body(level), body_name("LightningTower", level))
        return
    dry = "--preview" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--preview"]

    with ProcessPoolExecutor(min(3, max((os.cpu_count() or 2) - 1, 1))) as pool:
        towers = list(pool.map(render, (1, 2, 3)))

    if args:
        os.makedirs(args[0], exist_ok=True)
        for level, (frames, _) in enumerate(towers, 1):
            sheet = sheet_of(frames)
            bg = Image.new("RGBA", sheet.size, (96, 140, 90, 255))
            bg.alpha_composite(sheet)
            bg.save(os.path.join(args[0], f"LightningTowerLvl{level}_contact.png"))
    if dry:
        return

    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = dict(write(level, frames, centre) for level, (frames, centre) in enumerate(towers, 1))
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
