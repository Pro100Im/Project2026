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

IceTowerLvl3 has no drawn source: its sprite is composed from level 2 (compose_lvl3) and written too. It shoots
a beam, so its Shot has 8 frames (at 8 fps they last as long as the beam: BeamAttackProperty.Duration) and the
manifest also has "beam", the point the beam leaves from, in world units from the sprite pivot.

A sprite may be drawn larger than 128x256 (Tools/Repaint), see Drawing in generate_fire_tower_anim.py. All numbers below
are in the pixels of the 128x256 sprite.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_fire_tower_anim as base  # noqa: E402
from generate_fire_tower_anim import (  # noqa: E402
    BASE_Y, COLS, FH, FW, OX, OY, SH, SW,
    blur, components, dilate, fill_holes, over, premul, scale_about, smooth, to_image)

SRC_DIR = os.path.join(base.ROOT, "Assets", "Sources", "My", "Towers", "IceTower")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ice_tower_anim_manifest.json")

PHASES = (("Idle", 8), ("Windup", 4), ("Shot", 4), ("Recharge", 8))
BEAM_PHASES = (("Idle", 8), ("Windup", 4), ("Shot", 8), ("Recharge", 8))

# crystal search box (x0, y0, x1, y1) in source px. inked: the painted crystal has an outline without gaps
TOWERS = {
    "IceTowerLvl1": dict(box=(42, 44, 86, 100), inked=True),
    "IceTowerLvl2": dict(box=(38, 28, 90, 100), inked=True),
    "IceTowerLvl3": dict(box=(20, 4, 108, 108), beam=True),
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


# ---------------------------------------------------------------- level 3 sprite

# copies of the level 2 crystal: foot x, foot y, scale x, scale y, lean in degrees; from back to front
CRYSTALS = (
    (47, 92, 0.52, 0.74, 27),
    (81, 92, 0.52, 0.74, -27),
    (64, 98, 1.12, 1.28, 0),
    (50, 104, 0.34, 0.42, 16),
    (79, 104, 0.34, 0.42, -16),
)
# more icicles under the battlements: x, top y, length, half width
ICICLES = ((23, 134, 20, 2), (37, 148, 17, 2), (55, 153, 13, 2), (63, 154, 20, 2), (71, 153, 11, 2),
           (92, 148, 19, 2), (104, 134, 21, 2))
ICE_DARK, ICE_MID, ICE_LIGHT = (28, 74, 128), (52, 160, 222), (150, 232, 255)


def compose_lvl3():
    """Level 2 with a cluster of crystals instead of one, frozen walls and more icicles."""
    low = IceTower("IceTowerLvl2", TOWERS["IceTowerLvl2"]["box"])
    if low.k > 1:
        return                                          # repainted: level 3 has a picture of its own
    rgb = low.rgb.copy()

    # the warm wall between the battlements and the foot freezes over
    r, b = rgb[..., 0], rgb[..., 2]
    yy = np.mgrid[0:SH, 0:SW][0]
    warm = smooth((r - b - 0.02) / 0.12) * (yy > 138) * (yy < 190)
    frozen = low.lum[..., None] * np.array([0.72, 0.98, 1.2])
    rgb = np.clip(rgb + (frozen - rgb) * warm[..., None] * 0.85, 0, 1)
    out = premul(rgb, low.alpha)

    ice = Image.new("RGBA", (SW, SH))
    d = ImageDraw.Draw(ice)
    for x, y, length, half in ICICLES:
        d.polygon([(x - half - 1, y), (x + half + 1, y), (x, y + length + 2)], fill=ICE_DARK + (255,))
        d.polygon([(x - half, y), (x + half, y), (x, y + length)], fill=ICE_MID + (255,))
        d.line([(x - 1, y), (x - 1, y + length // 2)], fill=ICE_LIGHT + (255,))
    ice = np.asarray(ice, dtype=np.float32) / 255
    out = over(premul(ice[..., :3], ice[..., 3] * (low.alpha > 0.3)), out)

    crystal = to_image(premul(low.rgb, low.alpha * low.crystal))
    foot = (low.c_cx + 0.5, low.c_bottom + 0.5)
    for x, y, sx, sy, lean in CRYSTALS:
        a = math.radians(lean)
        ca, sa = math.cos(a), math.sin(a)
        # output pixel -> source pixel: move to the foot, undo the lean, undo the scale
        m = (ca / sx, -sa / sx, foot[0] - (ca * x - sa * y) / sx,
             sa / sy, ca / sy, foot[1] - (sa * x + ca * y) / sy)
        big = crystal.transform((SW * 4, SH * 4), Image.AFFINE,
                                (m[0] / 4, m[1] / 4, m[2], m[3] / 4, m[4] / 4, m[5]), Image.NEAREST)
        layer = np.asarray(big, dtype=np.float32) / 255
        layer = premul(layer[..., :3], layer[..., 3]).reshape(SH, 4, SW, 4, 4).mean(axis=(1, 3))
        solid = layer[..., 3] > 0.45
        # a dark rim keeps the crystals apart
        rim = dilate(solid) & ~solid
        out = over(premul(np.broadcast_to(np.array([0.07, 0.13, 0.29]), (SH, SW, 3)), rim * 0.9), out)
        out = over(premul(layer[..., :3] / np.maximum(layer[..., 3:4], 1e-4), solid.astype(np.float32)), out)

    to_image(np.clip(out, 0, 1)).save(os.path.join(SRC_DIR, "IceTowerLvl3.png"))
    write_static_meta("IceTowerLvl3")


def write_static_meta(name):
    """Import settings of the level 2 sprite, own guid."""
    with open(os.path.join(SRC_DIR, "IceTowerLvl2.png.meta"), encoding="utf-8") as f:
        text = f.read()
    a = text.index("guid: ")
    text = text[:a] + "guid: " + base.stable_guid(name + ".png") + text[text.index("\n", a):]
    with open(os.path.join(SRC_DIR, name + ".png.meta"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


class IceTower:
    def __init__(self, name, box, inked=False, beam=False):
        self.name = name
        self.beam = beam
        art = base.Drawing(os.path.join(SRC_DIR, name + ".png"))
        k = self.k = art.k
        rgb, alpha = art.first[..., :3], art.first[..., 3]

        r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
        v = rgb.max(axis=2)
        s = np.where(v > 0, (v - rgb.min(axis=2)) / np.maximum(v, 1e-5), 0)
        # crystal ice: clearly blue-cyan; the snow caps are nearly white and fall out on saturation
        ice = ((b >= g * 0.95) & (g > r * 1.12)) * smooth((s - 0.38) / 0.15) * smooth((v - 0.5) / 0.2) \
            * (alpha > 0.6)

        x0, y0, x1, y1 = box
        in_box = np.zeros((SH, SW), dtype=bool)
        in_box[y0:y1, x0:x1] = True

        labels, sizes = components(dilate((ice > 0.5) & in_box))
        crystal = fill_holes(labels == int(np.argmax(sizes[1:]) + 1))
        crystal = dilate(crystal) & in_box & (alpha > 0.3)

        ys, xs = np.nonzero(crystal)
        self.c_top, self.c_bottom = ys.min(), ys.max()
        self.c_cx, self.c_cy = float(xs.mean()), float(ys.mean())
        self.c_half_w = (xs.max() - xs.min()) / 2.0

        # from here on everything is as large as the picture of today
        self.rgb, self.alpha = art.rgb, art.alpha
        self.lum = self.rgb @ np.array([0.3, 0.59, 0.11], dtype=np.float32)
        self.crystal = art.inside_ink(art.lay(crystal)) if inked else art.lay(crystal)
        yy, xx = (np.mgrid[0:SH * k, 0:SW * k].astype(np.float32) + 0.5) / k - 0.5
        dist = np.hypot(xx - self.c_cx, (yy - self.c_cy) * 0.75)
        self.radial = dist / dist[self.crystal].max()                    # 0 centre .. 1 crystal edge
        self.crystal_w = self.crystal * smooth((self.lum - 0.15) / 0.2)  # keeps the dark outline dark
        self.crystal = art.with_ink(self.crystal)

    # ---- one frame --------------------------------------------------------

    def frame(self, crystal=1.0, front=None, crystal_scale=(1.0, 1.0), body_scale=(1.0, 1.0),
              halo=0.0, paint_back=None, paint_front=None):
        """
        crystal: 0 = dull, 1 = as drawn, up to 2 = white.
        front: 0..1, the crystal lights up from the centre outwards as it grows (overrides crystal when set).
        paint_back is drawn behind the crystal, paint_front over everything.
        """
        k = self.k
        inside = np.s_[OY * k:(OY + SH) * k, OX * k:(OX + SW) * k]
        if front is None:
            level = np.full(self.lum.shape, crystal, dtype=np.float32)
        else:
            level = (0.04 + 0.96 * smooth((front * 1.35 - self.radial) / 0.35)).astype(np.float32)

        # the tower itself carries the crystal at its drawn size, never brighter than drawn
        body = np.zeros((FH * k, FW * k, 4), dtype=np.float32)
        body[inside] = premul(self._light(np.minimum(level, 1.0)), self.alpha)

        cx, cy = OX + self.c_cx, OY + self.c_cy

        if halo > 0:
            glow = np.zeros(body.shape[:2], dtype=np.float32)
            glow[inside] = self.crystal
            glow = np.clip(blur(glow, 7 * k) * 1.6, 0, 1) * halo
            body = over(premul(np.broadcast_to(GLOW, (*glow.shape, 3)), glow * 0.75), body)

        if paint_back:
            p = SnowPainter(k)
            paint_back(p, cx, cy)
            body = over(p.out, body)

        # crystal layer, scaled around its lower tip so it always covers the drawn one
        layer = np.zeros_like(body)
        layer[inside] = premul(self._light(level), self.alpha * self.crystal)
        layer = scale_about(layer, crystal_scale[0], crystal_scale[1], cx * k, (OY + self.c_bottom) * k)
        body = over(layer, body)

        body = scale_about(body, body_scale[0], body_scale[1], (OX + SW / 2) * k, (OY + BASE_Y) * k)

        if paint_front:
            p = SnowPainter(k)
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
        rx = min(self.c_half_w, 24) + 15                  # the wide cluster of level 3 would throw it out of the frame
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

    def beam_shot(self, i, n):
        """The crystal stays white hot while the beam burns and fades at the very end."""
        end = smooth((i - (n - 3)) / 2)                       # 0 .. 1 over the last frames
        pulse = 1 if i % 2 == 0 else 0
        _, snow = self.blizzard(2.4 + i * 0.35, pull=0.58 + 0.3 * i / n, alpha=1 - 0.6 * end, tail=2.2)

        def flare(p, cx, cy):
            k = 1 - end
            if k > 0.05:
                p.star(cx, cy, (24 + 5 * pulse) * k, 5, 6, FROST, 0.75 * k, rot=i * 0.26)
                p.star(cx, cy, (17 + 3 * pulse) * k, 4, 6, (255, 255, 255), k, rot=i * 0.26)
            if i < 3:
                p.ring(cx, cy, 24 + i * 9, 3 - i * 0.8, FROST, 0.8 - i * 0.25)
            snow(p, cx, cy)

        return self.frame(
            crystal=1.9 - 1.86 * end,
            crystal_scale=(1 + 0.05 * (1 - end), 1 + (0.06 + 0.03 * pulse) * (1 - end)),
            body_scale=(0.97, 1.04) if i == 0 else (1.0, 1.0),
            halo=(0.85 + 0.15 * pulse) * (1 - end), paint_front=flare)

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
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.beam_shot if self.beam else self.shot,
                 "Recharge": self.recharge}
        phases = BEAM_PHASES if self.beam else PHASES
        return [(phase, i, clips[phase](i, n)) for phase, n in phases for i in range(n)]


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    manifest = {}
    compose_lvl3()

    for name, params in TOWERS.items():
        tower = IceTower(name, **params)
        frames = tower.frames()
        fw, fh = FW * tower.k, FH * tower.k
        sheet = Image.new("RGBA", (COLS * fw, math.ceil(len(frames) / COLS) * fh), (0, 0, 0, 0))
        sprites = []
        entry = {"guid": base.stable_guid(name + "_Anim.png")}
        if tower.beam:
            # 100 px per unit, the pivot is the centre of the static sprite
            entry["static"] = base.stable_guid(name + ".png")
            entry["beam"] = [round((tower.c_cx - SW / 2) / 100, 3), round((SH / 2 - tower.c_cy) / 100, 3)]

        for index, (phase, i, image) in enumerate(frames):
            col, row = index % COLS, index // COLS
            sheet.paste(image, (col * fw, row * fh))
            sprite_name = f"{name}_{phase}_{i}"
            sprites.append((sprite_name, base.stable_id(sprite_name), (col, row)))
            entry.setdefault(phase, []).append(base.stable_id(sprite_name))

        sheet_path = os.path.join(SRC_DIR, name + "_Anim.png")
        sheet.save(sheet_path)
        base.write_meta(os.path.join(SRC_DIR, name + ".png.meta"), sheet_path, sprites, sheet.height, tower.k)
        manifest[name] = entry
        print(f"{name}: {len(frames)} frames -> {sheet_path}")

        if preview_dir:
            os.makedirs(preview_dir, exist_ok=True)
            bg = Image.new("RGBA", sheet.size, (92, 122, 72, 255))
            bg.alpha_composite(sheet)
            bg.save(os.path.join(preview_dir, name + "_contact.png"))

            # idle x2, then the attack cycle at roughly game timing (0.6 s windup, 2.5 s cooldown)
            timeline = [("Idle", 125)] * 16 + [("Windup", 150)] * 4 + [("Shot", 125 if tower.beam else 70)] * (8 if tower.beam else 4) + [("Recharge", 200)] * 8
            by_phase = {}
            for phase, i, image in frames:
                by_phase.setdefault(phase, []).append(image)
            counters, gif, durations = {}, [], []
            for phase, ms in timeline:
                k = counters.get(phase, 0)
                counters[phase] = k + 1
                canvas = Image.new("RGBA", (fw, fh), (92, 122, 72, 255))
                canvas.alpha_composite(by_phase[phase][k % len(by_phase[phase])])
                gif.append(canvas.convert("RGB").resize((FW * 2, FH * 2), Image.NEAREST))
                durations.append(ms)
            gif[0].save(os.path.join(preview_dir, name + ".gif"), save_all=True,
                        append_images=gif[1:], duration=durations, loop=0)

            debug = np.zeros((*tower.lum.shape, 3), dtype=np.float32)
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
