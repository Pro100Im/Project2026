"""
Builds the ice tower animation sheets from the static tower sprites.

    python Tools/TowerAnim/generate_ice_tower_anim.py [preview_dir]

Same layout and conventions as generate_fire_tower_anim.py (shared helpers are imported from it):
    <name>_Anim.png / .meta   8x3 grid of 160x288 frames, pivot on the old sprite centre
    Tools/TowerAnim/ice_tower_anim_manifest.json

Frames, in sheet order: Idle x8, Windup x4, Shot x4, Recharge x8.
    Idle      a blizzard circles the crystal
    Windup    the blizzard pulls in and speeds up, the crystal goes white
    Shot      frost flash, the snow is thrown outwards, the crystal goes dull
    Recharge  the crystal lights up from its centre to its edges, the snow gathers again
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fire_tower_anim as base  # noqa: E402
from generate_fire_tower_anim import (  # noqa: E402
    BASE_Y, COLS, FH, FW, OX, OY, SH, SW,
    blur, components, dilate, fill_holes, over, premul, scale_about, smooth, to_image)

SRC_DIR = os.path.join(base.ROOT, "Assets", "Sources", "My", "Towers", "IceTower")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ice_tower_anim_manifest.json")

PHASES = (("Idle", 8), ("Windup", 4), ("Shot", 4), ("Recharge", 8))

# crystal search box (x0, y0, x1, y1) in source px
TOWERS = {
    "IceTowerLvl1": dict(box=(42, 44, 86, 100)),
    "IceTowerLvl2": dict(box=(38, 28, 90, 100)),
}

DULL = np.array([0.50, 0.56, 0.70])
WHITE_COLD = np.array([0.93, 0.99, 1.0])
GLOW = np.array([0.55, 0.86, 1.0])

SNOW = (246, 252, 255)
SNOW_TAIL = (176, 224, 255)
FROST = (120, 200, 255)

SYMMETRY = 3                      # the swirl repeats every 120 degrees, so a third of a turn is a loop
SECTOR = 2 * math.pi / SYMMETRY


class SnowPainter(base.Painter):
    def dots(self, dots, color, alpha=1.0):
        """Many circles (x, y, r) in one layer."""
        if not dots:
            return

        def draw(d, s):
            for x, y, r in dots:
                r = max(r, 0.35)
                d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=255)
        self._layer(color, alpha, draw)


def make_flakes():
    """One sector of the swirl: (angle, radius factor, height, size, turns per loop, tail length)."""
    rng = np.random.RandomState(7)
    flakes = []
    for j in range(9):
        flakes.append((
            (j + rng.uniform(0.1, 0.9)) / 9 * SECTOR,
            rng.uniform(0.78, 1.28),
            rng.uniform(-17, 15),
            rng.uniform(1.5, 2.9),
            1 if j % 3 else 2,
            10 if j % 4 == 0 else 4))
    return flakes


FLAKES = make_flakes()


class IceTower:
    def __init__(self, name, box):
        self.name = name
        src = np.asarray(Image.open(os.path.join(SRC_DIR, name + ".png")).convert("RGBA"),
                         dtype=np.float32) / 255.0
        assert src.shape[:2] == (SH, SW), src.shape
        self.rgb = src[..., :3]
        self.alpha = src[..., 3]

        r, g, b = self.rgb[..., 0], self.rgb[..., 1], self.rgb[..., 2]
        v = self.rgb.max(axis=2)
        s = np.where(v > 0, (v - self.rgb.min(axis=2)) / np.maximum(v, 1e-5), 0)
        self.lum = 0.3 * r + 0.59 * g + 0.11 * b
        # crystal ice: clearly blue-cyan; the snow caps are nearly white and fall out on saturation
        ice = ((b >= g * 0.95) & (g > r * 1.12)) * smooth((s - 0.38) / 0.15) * smooth((v - 0.5) / 0.2) \
            * (self.alpha > 0.6)

        x0, y0, x1, y1 = box
        in_box = np.zeros((SH, SW), dtype=bool)
        in_box[y0:y1, x0:x1] = True

        labels, sizes = components(dilate((ice > 0.5) & in_box))
        crystal = fill_holes(labels == int(np.argmax(sizes[1:]) + 1))
        self.crystal = dilate(crystal) & in_box & (self.alpha > 0.3)

        ys, xs = np.nonzero(self.crystal)
        self.c_top, self.c_bottom = ys.min(), ys.max()
        self.c_cx, self.c_cy = float(xs.mean()), float(ys.mean())
        self.c_half_w = (xs.max() - xs.min()) / 2.0

        yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
        dist = np.hypot(xx - self.c_cx, (yy - self.c_cy) * 0.75)
        self.radial = dist / dist[self.crystal].max()                    # 0 centre .. 1 crystal edge
        self.crystal_w = self.crystal * smooth((self.lum - 0.15) / 0.2)  # keeps the dark outline dark

    # ---- one frame --------------------------------------------------------

    def frame(self, crystal=1.0, front=None, crystal_scale=(1.0, 1.0), body_scale=(1.0, 1.0),
              halo=0.0, paint_back=None, paint_front=None):
        """
        crystal: 0 = dull, 1 = as drawn, up to 2 = white.
        front: 0..1, the crystal lights up from the centre outwards as it grows (overrides crystal when set).
        paint_back is drawn behind the crystal, paint_front over everything.
        """
        if front is None:
            level = np.full((SH, SW), crystal, dtype=np.float32)
        else:
            level = (0.04 + 0.96 * smooth((front * 1.35 - self.radial) / 0.35)).astype(np.float32)

        # the tower itself carries the crystal at its drawn size, never brighter than drawn
        body = np.zeros((FH, FW, 4), dtype=np.float32)
        body[OY:OY + SH, OX:OX + SW] = premul(self._light(np.minimum(level, 1.0)), self.alpha)

        cx, cy = OX + self.c_cx, OY + self.c_cy

        if halo > 0:
            glow = np.zeros((FH, FW), dtype=np.float32)
            glow[OY:OY + SH, OX:OX + SW] = self.crystal
            glow = np.clip(blur(glow, 7) * 1.6, 0, 1) * halo
            body = over(premul(np.broadcast_to(GLOW, (FH, FW, 3)), glow * 0.75), body)

        if paint_back:
            p = SnowPainter()
            paint_back(p, cx, cy)
            body = over(p.out, body)

        # crystal layer, scaled around its lower tip so it always covers the drawn one
        layer = np.zeros((FH, FW, 4), dtype=np.float32)
        layer[OY:OY + SH, OX:OX + SW] = premul(self._light(level), self.alpha * self.crystal)
        layer = scale_about(layer, crystal_scale[0], crystal_scale[1], cx, OY + self.c_bottom)
        body = over(layer, body)

        body = scale_about(body, body_scale[0], body_scale[1], OX + SW / 2, OY + BASE_Y)

        if paint_front:
            p = SnowPainter()
            paint_front(p, cx, cy - (body_scale[1] - 1) * (BASE_Y - self.c_cy))
            body = over(p.out, body)

        return to_image(np.clip(body, 0, 1))

    def _light(self, level):
        rgb = self.rgb
        level = level[..., None]
        dull = self.lum[..., None] * DULL * 0.9 + 0.03
        white = rgb + (WHITE_COLD - rgb) * 0.82
        out = np.where(level < 1.0,
                       dull + (rgb - dull) * np.clip(level, 0, 1),
                       rgb + (white - rgb) * np.clip(level - 1.0, 0, 1))
        return rgb + (out - rgb) * self.crystal_w[..., None]

    # ---- the blizzard -----------------------------------------------------

    def blizzard(self, phase, pull=1.0, alpha=1.0, gathered=1.0, tail=1.0, burst=0.0):
        """
        Returns (paint_back, paint_front).
        phase: rotation, one SECTOR is a seamless loop. pull: orbit radius factor.
        gathered: 0..1, how much of the snow is there. burst: 0..1, thrown outwards from the orbit.
        """
        rx = self.c_half_w + 15
        ry = 9.0
        back = {"head": [], "tail": [], "far": []}
        front = {"head": [], "tail": [], "far": []}

        for sector in range(SYMMETRY):
            for j, (a0, rf, h, size, turns, tail_len) in enumerate(FLAKES):
                appear = ((j * 5 + sector * 3) % (len(FLAKES) * SYMMETRY)) / (len(FLAKES) * SYMMETRY)
                k = np.clip((gathered - appear * 0.8) / 0.2, 0, 1)
                if k <= 0:
                    continue

                a = a0 + sector * SECTOR + phase * turns
                target = front if math.sin(a) > 0 else back

                if burst > 0:
                    # thrown out: the flat orbit opens into a circle, tails point back at the crystal
                    reach = min(rx * rf * pull + burst * 62, 70)
                    flat = ry / rx + (0.85 - ry / rx) * min(burst * 1.5, 1)
                    dx, dy = math.cos(a) * reach, math.sin(a) * reach * flat + h * (1 - burst * 0.5)
                    norm = math.hypot(dx, dy) or 1
                    for t in range(int(tail_len * 1.6)):
                        d = t * 2.6
                        bucket = "head" if t == 0 else ("tail" if t < 3 else "far")
                        front[bucket].append((dx - dx / norm * d, dy - dy / norm * d, size * k * (1 - t * 0.09)))
                    continue

                for t in range(int(round(tail_len * tail))):
                    at = a - t * 0.1 * turns
                    x = math.cos(at) * rx * rf * pull
                    y = math.sin(at) * ry * rf * pull + h * (0.35 + 0.65 * pull)
                    depth = 1.0 if math.sin(at) > 0 else 0.8          # the far side is a little smaller
                    bucket = "head" if t == 0 else ("tail" if t < 3 else "far")
                    target[bucket].append((x, y, size * k * depth * (1 - t * 0.085)))

        def painter(groups, dim):
            def paint(p, cx, cy):
                p.dots([(cx + x, cy + y, r) for x, y, r in groups["far"]], SNOW_TAIL, 0.3 * alpha * dim)
                p.dots([(cx + x, cy + y, r) for x, y, r in groups["tail"]], SNOW_TAIL, 0.6 * alpha * dim)
                p.dots([(cx + x, cy + y, r) for x, y, r in groups["head"]], SNOW, alpha * dim)
            return paint

        return painter(back, 0.8), painter(front, 1.0)

    # ---- the clips --------------------------------------------------------

    def idle(self, i, n):
        t = 2 * math.pi * i / n
        back, front = self.blizzard(SECTOR * i / n)
        return self.frame(
            crystal=1 + 0.14 * math.sin(t),
            crystal_scale=(1.0, 1.0 + 0.02 * (1 - math.cos(t))),
            halo=0.22 + 0.1 * math.sin(t),
            paint_back=back, paint_front=front)

    def windup(self, i, n):
        q = (i + 1) / n
        back, front = self.blizzard(q * q * 2.4, pull=1 - 0.42 * q, tail=1 + 1.2 * q)
        return self.frame(
            crystal=1 + 0.9 * q,
            crystal_scale=(1 + 0.09 * q, 1 + 0.13 * q),
            body_scale=(1 + 0.045 * q, 1 - 0.065 * q),
            halo=0.3 + 0.7 * q,
            paint_back=back, paint_front=front)

    def shot(self, i, n):
        burst = (0.22, 0.5, 0.78, 1.0)[i]
        fade = (1.0, 0.85, 0.55, 0.25)[i]
        _, snow = self.blizzard(2.4 + i * 0.12, pull=0.58, alpha=fade, burst=burst)

        if i == 0:
            def flash(p, cx, cy):
                p.star(cx, cy, 38, 7, 6, FROST, 1.0)
                p.star(cx, cy, 30, 9, 6, (214, 242, 255), 1.0, rot=math.pi / 6)
                p.star(cx, cy, 24, 5, 6, (255, 255, 255), 1.0)
                p.circle(cx, cy, 9, (255, 255, 255))
                snow(p, cx, cy)
            return self.frame(crystal=1.9, crystal_scale=(1.1, 1.18), body_scale=(0.95, 1.08),
                              halo=1.0, paint_front=flash)
        if i == 1:
            def ring(p, cx, cy):
                p.ring(cx, cy, 30, 5, FROST, 0.8)
                p.ring(cx, cy, 27, 2, (236, 250, 255), 0.9)
                snow(p, cx, cy)
            return self.frame(crystal=0.5, body_scale=(1.025, 0.965), halo=0.25, paint_front=ring)
        if i == 2:
            def fading(p, cx, cy):
                p.ring(cx, cy, 40, 2, FROST, 0.4)
                snow(p, cx, cy)
            return self.frame(crystal=0.12, paint_front=fading)

        return self.frame(crystal=0.04, paint_front=snow)

    def recharge(self, i, n):
        p01 = i / (n - 1)
        # the snow comes back from wide out and settles on the orbit exactly at the idle pose
        back, front = self.blizzard(-(1 - p01) * 2 * SECTOR, pull=1.75 - 0.75 * p01,
                                    alpha=smooth(p01 * 1.4), gathered=p01)
        return self.frame(front=p01, halo=0.22 * smooth((p01 - 0.4) / 0.6),
                          paint_back=back, paint_front=front)

    def frames(self):
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.shot, "Recharge": self.recharge}
        return [(phase, i, clips[phase](i, n)) for phase, n in PHASES for i in range(n)]


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    manifest = {}

    for name, params in TOWERS.items():
        tower = IceTower(name, params["box"])
        frames = tower.frames()
        rows = math.ceil(len(frames) / COLS)
        sheet = Image.new("RGBA", (COLS * FW, rows * FH), (0, 0, 0, 0))
        sprites = []
        entry = {"guid": base.stable_guid(name + "_Anim.png")}

        for index, (phase, i, image) in enumerate(frames):
            col, row = index % COLS, index // COLS
            sheet.paste(image, (col * FW, row * FH))
            sprite_name = f"{name}_{phase}_{i}"
            sprites.append((sprite_name, base.stable_id(sprite_name), (col, row)))
            entry.setdefault(phase, []).append(base.stable_id(sprite_name))

        sheet_path = os.path.join(SRC_DIR, name + "_Anim.png")
        sheet.save(sheet_path)
        base.write_meta(os.path.join(SRC_DIR, name + ".png.meta"), sheet_path, sprites, sheet.height)
        manifest[name] = entry
        print(f"{name}: {len(frames)} frames -> {sheet_path}")

        if preview_dir:
            os.makedirs(preview_dir, exist_ok=True)
            bg = Image.new("RGBA", sheet.size, (92, 122, 72, 255))
            bg.alpha_composite(sheet)
            bg.save(os.path.join(preview_dir, name + "_contact.png"))

            # idle x2, then the attack cycle at roughly game timing (0.6 s windup, 2.5 s cooldown)
            timeline = [("Idle", 125)] * 16 + [("Windup", 150)] * 4 + [("Shot", 70)] * 4 + [("Recharge", 200)] * 8
            by_phase = {}
            for phase, i, image in frames:
                by_phase.setdefault(phase, []).append(image)
            counters, gif, durations = {}, [], []
            for phase, ms in timeline:
                k = counters.get(phase, 0)
                counters[phase] = k + 1
                canvas = Image.new("RGBA", (FW, FH), (92, 122, 72, 255))
                canvas.alpha_composite(by_phase[phase][k % len(by_phase[phase])])
                gif.append(canvas.convert("RGB").resize((FW * 2, FH * 2), Image.NEAREST))
                durations.append(ms)
            gif[0].save(os.path.join(preview_dir, name + ".gif"), save_all=True,
                        append_images=gif[1:], duration=durations, loop=0)

            debug = np.zeros((SH, SW, 3), dtype=np.float32)
            debug[..., 1] = tower.crystal
            debug[..., 2] = tower.crystal_w
            debug[..., 0] = tower.lum * 0.5
            Image.fromarray((debug * 255).astype(np.uint8)).resize((SW * 3, SH * 3), Image.NEAREST).save(
                os.path.join(preview_dir, name + "_masks.png"))

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
