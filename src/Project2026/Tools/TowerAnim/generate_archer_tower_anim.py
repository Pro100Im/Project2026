"""
Builds the archer tower animation sheets from the static tower sprites.

    python Tools/TowerAnim/generate_archer_tower_anim.py [preview_dir]

Same layout and conventions as generate_fire_tower_anim.py (shared helpers are imported from it):
    <name>_Anim.png / .meta   8x3 grid of 160x288 frames, pivot on the old sprite centre
    Tools/TowerAnim/archer_tower_anim_manifest.json

The tower has no crystal and no visible archer, so it acts with what it has: the roof is a lid,
the windows carry light and shadows, the whole thing can shake.

Frames, in sheet order: Idle x8, Windup x4, Shot x3, Recharge x9.
    Idle      window light flickers, the roof breathes by a pixel, the flag waves (Lvl2)
    Windup    the tower crouches, the windows light up, an arrow tip shows in the middle slit
    Shot      the tower snaps up, the roof jumps (a dark gap under it), flash at the slit, the roof lands
    Recharge  commotion inside, the tower itself stands still: shadows run between the windows, the light
              flickers, the roof lifts by a pixel, a little dust and rattle marks; settles into Idle 0

ArcherTowerLvl3 has no drawn source: its sprite is composed from level 2 (compose_lvl3) and written too.
It shoots volleys, so the arrow tips and the flashes are in all three windows.

A sprite may be drawn larger than 128x256 (Tools/Repaint makes them twice the size): the scale k is read from the
picture and the sheet gets it too. All numbers below are in the pixels of the 128x256 sprite.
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
    BASE_Y, COLS, FH, FW, OX, OY, SH, SW, blur, over, premul, scale_about, to_image)

SRC_DIR = os.path.join(base.ROOT, "Assets", "Sources", "My", "Towers", "ArcherTower")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "archer_tower_anim_manifest.json")

PHASES = (("Idle", 8), ("Windup", 4), ("Shot", 3), ("Recharge", 9))

# lower rim of the roof, source px: everything opaque above it is the roof (with the spire and the flag)
ROOF_EDGE = ((13, 64), (15, 77), (19, 87), (26, 93), (40, 99), (64, 103), (88, 99), (102, 93), (109, 87),
             (113, 77), (115, 64))
ROOF_PIVOT = (64, 100)
# window search boxes (x0, y0, x1, y1): left, middle slit, right
WINDOWS = ((23, 94, 38, 111), (58, 103, 70, 120), (90, 94, 105, 111))
# the same windows in a painted sprite: the opening inside its frame
OPENINGS = (((28.5, 98), (35, 100.5), (35, 111), (28.5, 107)), ((61.5, 105), (67, 105), (67.5, 116), (61, 116)),
            ((99.5, 98), (93, 100.5), (93, 111), (99.5, 107)))

TOWERS = {
    "ArcherTowerLvl1": dict(flag=None),
    "ArcherTowerLvl2": dict(flag=(69, 2, 110, 34)),     # flag box, the pole is on its left side
    "ArcherTowerLvl3": dict(flag=(69, 2, 110, 34), volley=True),
}
AXIS = 128                                              # x -> AXIS - x mirrors the tower
SLITS = ((64, 112), (30, 106), (98, 106))               # where arrows leave: middle, left, right

WARM = np.array([1.0, 0.80, 0.38])
GAP = np.array([0.07, 0.06, 0.11])
DUST = ((150, 142, 148), (206, 200, 190), (250, 245, 232))      # shade, body, light
FLASH = ((1, (255, 176, 52)), (0.78, (255, 240, 172)), (0.46, (255, 255, 255)))     # share of the radius, colour
MARK = (255, 244, 214)
WOOD, STEEL = (120, 92, 60), (226, 236, 244)


class ActionPainter(base.Painter):
    def dashes(self, lines, half):
        """Marks of a comic around something that shakes: short strokes of a brush with an outline. lines: x0, y0, x1, y1."""
        def draw(brush):
            for x0, y0, x1, y1 in lines:
                points = base.stroke(np.linspace((x1, y1), (x0, y0), 12), half)
                brush.outline(points, 0.7)
                brush.polygon(points, MARK)
        self.picture(1, draw)

    def dust(self, x, y, r, way, step):
        """A small cloud from under the roof in three steps: it swells, then it falls apart. way: -1 to the left, 1 to the right."""
        lumps = (((-0.3, 0, 0.6), (0.45, 0.1, 0.72), (0, 0.55, 0.5)), ((-0.45, 0, 0.55), (0.45, 0.15, 0.66), (-0.05, 0.75, 0.46)),
                 ((-0.75, 0, 0.42), (0.7, 0.55, 0.52)))[step]
        self.puffs([(x + way * far * r, y - up * r, r * share) for far, up, share in lumps], DUST, seed=4, bite=(0, 0, 0.5)[step])


def move(pm, dx=0.0, dy=0.0, angle=0.0, cx=0.0, cy=0.0):
    """Shift and rotate (degrees, counter-clockwise) a premultiplied layer around (cx, cy)."""
    if angle == 0 and float(dx).is_integer() and float(dy).is_integer():
        dx, dy = int(dx), int(dy)
        if dx == 0 and dy == 0:
            return pm
        out = np.zeros_like(pm)
        h, w = pm.shape[:2]
        out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
            pm[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
        return out
    img = Image.fromarray((np.clip(pm, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    img = img.rotate(angle, resample=Image.BICUBIC, center=(cx, cy), translate=(dx, dy))
    return np.asarray(img, dtype=np.float32) / 255.0


# ---------------------------------------------------------------- level 3 sprite

GOLD = ((0.0, (30, 18, 34)), (0.25, (104, 62, 36)), (0.45, (190, 126, 44)), (0.62, (246, 200, 86)),
        (1.0, (255, 246, 190)))
CRIMSON = ((0.0, (24, 12, 32)), (0.2, (84, 24, 42)), (0.38, (150, 40, 48)), (0.6, (206, 72, 58)),
           (1.0, (255, 214, 170)))
# the middle shield and the left one (repeated on the right), source px
SHIELDS = (((55, 139), (64, 137), (73, 139), (72, 149), (64, 156), (56, 149)),
           ((16, 123), (28, 127), (27, 140), (23, 141), (17, 134)))
# stakes on the left edge of the belt, repeated higher: x0, y0, x1, y1, how far up
STAKES = (5, 124, 14, 133, 13)


def ramp(lum, stops):
    xs = [p for p, _ in stops]
    return np.stack([np.interp(lum, xs, [c[k] / 255 for _, c in stops]) for k in range(3)], axis=-1)


def compose_lvl3():
    """Level 2 with gilded roof ribs and shields, a crimson flag, one more shield and more stakes."""
    low = ArcherTower("ArcherTowerLvl2", None)
    if low.k > 1:
        return                                          # repainted: level 3 has a picture of its own
    rgb, alpha, lum = low.rgb.copy(), low.alpha.copy(), low.lum
    yy, xx = np.mgrid[0:SH, 0:SW]

    flag = (xx >= 68) & (yy < 31) & (alpha > 0.02)
    # grey metal on the roof against brown boards
    metal = low.roof & ~flag & (rgb[..., 0] - rgb[..., 2] < -0.02) & (lum > 0.25)
    boards = low.roof & ~flag & ~metal & (yy > 44)
    rgb[metal] = ramp(np.clip(lum * 1.12, 0, 1), GOLD)[metal]
    rgb[boards] = ramp(lum * 0.92, CRIMSON)[boards]
    rgb[flag] = ramp(np.clip(lum * 0.95, 0, 1), CRIMSON)[flag]

    for k, points in enumerate(SHIELDS):
        img = Image.new("L", (SW, SH))
        ImageDraw.Draw(img).polygon(points, fill=255)
        shield = np.asarray(img) > 0
        rgb[shield] = ramp(np.clip(lum * 1.15, 0, 1), GOLD)[shield]
        if k == 1:
            ys, xs = np.nonzero(shield)
            rim = np.zeros_like(shield)
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                rim[ys + dy, AXIS - xs + dx] = True
            rgb[rim] = GAP
            rgb[ys, AXIS - xs] = rgb[ys, xs]

    # stakes stick out into the empty space only
    x0, y0, x1, y1, up = STAKES
    for y in range(y0, y1):
        for x in range(x0, x1):
            for m in (x, AXIS - x):
                if alpha[y, x] > 0.5 and alpha[y - up, m] < 0.5:
                    rgb[y - up, m] = rgb[y, x]
                    alpha[y - up, m] = 1

    out = to_image(premul(rgb, alpha))
    out.save(os.path.join(SRC_DIR, "ArcherTowerLvl3.png"))
    write_static_meta("ArcherTowerLvl3")


def write_static_meta(name):
    """Import settings of the level 2 sprite, own guid."""
    with open(os.path.join(SRC_DIR, "ArcherTowerLvl2.png.meta"), encoding="utf-8") as f:
        text = f.read()
    a = text.index("guid: ")
    text = text[:a] + "guid: " + base.stable_guid(name + ".png") + text[text.index("\n", a):]
    with open(os.path.join(SRC_DIR, name + ".png.meta"), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


class ArcherTower:
    def __init__(self, name, flag, volley=False):
        self.name = name
        self.slits = SLITS if volley else SLITS[:1]
        self.flag = flag
        art = base.Drawing(os.path.join(SRC_DIR, name + ".png"))
        self.k, self.rgb, self.alpha = art.k, art.rgb, art.alpha
        gray = np.array([0.3, 0.59, 0.11], dtype=np.float32)
        self.lum = self.rgb @ gray

        # the parts are found in the first drawing
        yy, xs = np.arange(SH, dtype=np.float32)[:, None], np.arange(SW, dtype=np.float32)
        edge = np.interp(xs, [p[0] for p in ROOF_EDGE], [p[1] for p in ROOF_EDGE], left=-1, right=-1)
        self.roof = art.lay(yy < edge[None, :]) & (self.alpha > 0.02)
        # what shows when the roof lifts: the dark inside of the tower right under the rim
        self.gap = self.roof & art.lay((yy >= edge[None, :] - 9) & (xs[None, :] > 21) & (xs[None, :] < 107))

        dark = art.first[..., :3] @ gray < 0.2
        self.windows = []
        for (x0, y0, x1, y1), points in zip(WINDOWS, OPENINGS):
            if self.k > 1:
                img = Image.new("L", (SW * 8, SH * 8))
                ImageDraw.Draw(img).polygon([(x * 8, y * 8) for x, y in points], fill=255)
                mask = np.asarray(img.resize((SW, SH), Image.BOX), dtype=np.float32) / 255
            else:
                mask = np.zeros((SH, SW), dtype=bool)
                mask[y0:y1, x0:x1] = dark[y0:y1, x0:x1]
            self.windows.append(art.lay(mask) * ((self.alpha > 0.6) & ~self.roof))

    # ---- one frame --------------------------------------------------------

    def frame(self, light=(0.45, 0.45, 0.45), shadow=(None, None, None), flag_phase=0.0,
              roof_dy=0.0, roof_tilt=0.0, body_scale=(1.0, 1.0), sway=0.0, shift=0,
              paint_slit=None, paint_over=None):
        """
        light: window light per window, 0 dark .. 1 bright. shadow: per window, None or 0..1 —
        where across the window somebody's shadow is. roof_dy < 0 lifts the roof.
        paint_slit is drawn on the tower (moves with it), paint_over on top of everything.
        """
        k = self.k
        rgb = self.rgb.copy()
        yy, xx = (np.mgrid[0:SH * k, 0:SW * k].astype(np.float32) + 0.5) / k - 0.5
        spill = np.zeros((SH * k, SW * k), dtype=np.float32)
        inside = np.s_[OY * k:(OY + SH) * k, OX * k:(OX + SW) * k]

        for mask, level, sh, (x0, y0, x1, y1) in zip(self.windows, light, shadow, WINDOWS):
            lit = mask * float(level)
            if sh is not None:
                sx = x0 - 3 + (x1 - x0 + 6) * sh
                lit = lit * np.clip(np.hypot((xx - sx) / 3.6, (yy - (y0 + y1) / 2 - 2) / 6.5) - 0.55, 0, 1)
            rgb += (WARM - rgb) * (lit * 0.85)[..., None]
            spill += lit

        # a little of the light falls on the stone around the windows
        rgb = np.clip(rgb + (blur(spill, 3 * k) * 0.3 * ~self.roof)[..., None] * WARM * 0.6, 0, 1)

        body_rgb = np.where(self.gap[..., None], GAP, rgb)
        body_alpha = np.where(self.gap, 1.0, self.alpha * ~self.roof)
        body = np.zeros((FH * k, FW * k, 4), dtype=np.float32)
        body[inside] = premul(body_rgb, body_alpha)

        if paint_slit:
            p = ActionPainter(k)
            paint_slit(p)
            body = over(p.out, body)

        roof_rgb, roof_alpha = self._wave_flag(flag_phase)
        roof = np.zeros((FH * k, FW * k, 4), dtype=np.float32)
        roof[inside] = premul(roof_rgb, roof_alpha)
        roof = move(roof, 0, roof_dy * k, roof_tilt, (OX + ROOF_PIVOT[0]) * k, (OY + ROOF_PIVOT[1]) * k)
        body = over(roof, body)

        foot = (OX + SW / 2) * k, (OY + BASE_Y) * k
        body = scale_about(body, body_scale[0], body_scale[1], *foot)
        body = move(body, shift * k, 0, sway, *foot)

        if paint_over:
            p = ActionPainter(k)
            paint_over(p)
            body = over(p.out, body)

        return to_image(np.clip(body, 0, 1))

    def _wave_flag(self, phase):
        rgb = self.rgb
        alpha = self.alpha * self.roof
        if not self.flag:
            return rgb, alpha
        x0, y0, x1, y1 = (v * self.k for v in self.flag)
        rgb, alpha = rgb.copy(), alpha.copy()
        for x in range(x0, x1):
            far = (x - x0) / (x1 - x0)
            dy = int(round(2.6 * self.k * far * math.sin(phase - far * 4.2)))
            if dy:
                rgb[y0:y1, x] = np.roll(rgb[y0:y1, x], dy, axis=0)
                alpha[y0:y1, x] = np.roll(alpha[y0:y1, x], dy, axis=0)
        return rgb, alpha

    # ---- the clips --------------------------------------------------------

    @staticmethod
    def _idle_light(t):
        return tuple(0.45 + 0.12 * math.sin(t * (2 if k == 1 else 1) + k * 2.1) for k in range(3))

    def idle(self, i, n):
        t = 2 * math.pi * i / n
        return self.frame(light=self._idle_light(t), flag_phase=t,
                          roof_dy=-1 if 2 <= i <= 4 else 0)

    def windup(self, i, n):
        q = (i + 1) / n

        def arrow(p):
            # an arrow tip coming out of every slit that shoots
            def draw(brush):
                for slit_x, slit_y in self.slits:
                    x, y = OX + slit_x, OY + slit_y + 5 * q
                    brush.polygon(base.ribbon([(x, y - 7), (x, y)], 0.9), WOOD)
                    head = [(x, y + 6), (x + 2.5, y + 0.5), (x, y - 3), (x - 2.5, y + 0.5)]
                    brush.outline(head, 0.75)
                    brush.polygon(head, STEEL)
                    brush.polygon([head[0], head[1], head[2]], (150, 172, 190))
            p.picture(1, draw)

        return self.frame(light=tuple(0.5 + 0.5 * q for _ in range(3)),
                          flag_phase=q * 1.2, roof_dy=0,
                          body_scale=(1 + 0.05 * q, 1 - 0.07 * q), paint_slit=arrow)

    def shot(self, i, n):
        sx, sy = OX + 64, OY + 112

        if i == 0:
            def flash(p):
                p.flash(sx, sy - 6, 20, FLASH, seed=2, valley=0.42, rays=8)
                for k, (slit_x, slit_y) in enumerate(self.slits[1:]):
                    p.flash(OX + slit_x, OY + slit_y - 5, 15, FLASH, seed=5 + k, valley=0.44, rays=7)
                p.dashes([(OX + 64 + math.cos(a) * 54, OY + 62 + math.sin(a) * 50,
                           OX + 64 + math.cos(a) * (64 + more), OY + 62 + math.sin(a) * (60 + more))
                          for a, more in ((-2.5, 1), (-1.9, 3), (-1.2, 0), (-0.65, 2))], 1.7)
            return self.frame(light=(1, 1, 1), flag_phase=1.6, roof_dy=-6,
                              body_scale=(0.95, 1.08), paint_over=flash)
        if i == 1:
            def land(p):
                p.dust(OX + 18, OY + 90, 8, -1, 1)
                p.dust(OX + 110, OY + 90, 7.5, 1, 1)
                p.loop(sx, sy, 11, 1.3, (255, 238, 176), (206, 140, 52), seed=3, alpha=0.9, strokes=4, overlap=-0.75)
            return self.frame(light=(0.8, 0.9, 0.8), flag_phase=2.2, roof_dy=1, roof_tilt=1.6,
                              body_scale=(1.03, 0.96), paint_over=land)

        def settle(p):
            p.dust(OX + 12, OY + 86, 8, -1, 2)
            p.dust(OX + 116, OY + 86, 7.5, 1, 2)
        return self.frame(light=(0.6, 0.3, 0.6), flag_phase=2.8, roof_dy=-2, roof_tilt=-1.0, paint_over=settle)

    def recharge(self, i, n):
        last = n - 1
        amp = min(1.0, (last - i) / 2.0)                 # full commotion, then two frames to settle
        t = 2 * math.pi * i / last

        if amp <= 0:
            return self.frame(light=self._idle_light(0.0), flag_phase=0.0)

        # somebody runs left -> middle -> right -> back, a shadow crosses one window per frame
        runner = (0, 1, 2, 1, 0, 2, 1, 0)[i % 8]
        shadow = tuple(((i * 0.37) % 1.0) if k == runner else None for k in range(3))
        light = tuple((0.5 + 0.35 * abs(math.sin(i * 1.9 + k * 1.3))) * amp
                      + self._idle_light(0.0)[k] * (1 - amp) for k in range(3))

        def fuss(p):
            # one small puff of dust from under the roof on each side, three frames each
            for born, side in ((0, -1), (3, 1)):
                age = i - born
                if 0 <= age < 3:
                    p.dust(OX + 64 + side * (46 + 3.5 * age), OY + 90 - 2.5 * age, (4.5, 6.5, 6.5)[age], side, age)
            # rattle marks around the roof
            marks, cx, cy = [], OX + 64, OY + 62
            for k in range(3):
                a = -math.pi / 2 + (k - 1) * 0.95 + math.sin(i * 2.3 + k) * 0.3
                r0, r1 = (50 + ((i + k) % 2) * 4 + far for far in (0, 4 + 5 * amp))
                marks.append((cx + math.cos(a) * r0, cy + math.sin(a) * r0 * 0.95, cx + math.cos(a) * r1, cy + math.sin(a) * r1 * 0.95))
            p.dashes(marks, 1.7)
            side = 1 if i % 2 == 0 else -1
            p.flash(OX + 64 + side * 44, OY + 44 + (i % 3) * 5, 3 + 4 * amp, ((1, MARK), (0.5, (255, 255, 255))), seed=i, valley=0.36, rays=5)

        return self.frame(
            light=light, shadow=shadow, flag_phase=t,
            # the tower itself stands still: the roof only lifts by a pixel now and then
            roof_dy=-1 if i in (1, 4, 6) else 0,
            paint_over=fuss)

    def frames(self):
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.shot, "Recharge": self.recharge}
        return [(phase, i, clips[phase](i, n)) for phase, n in PHASES for i in range(n)]


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    manifest = {}
    compose_lvl3()

    for name, params in TOWERS.items():
        tower = ArcherTower(name, **params)
        frames = tower.frames()
        rows = math.ceil(len(frames) / COLS)
        fw, fh = FW * tower.k, FH * tower.k
        sheet = Image.new("RGBA", (COLS * fw, rows * fh), (0, 0, 0, 0))
        sprites = []
        entry = {"guid": base.stable_guid(name + "_Anim.png")}
        if name == "ArcherTowerLvl3":
            entry["static"] = base.stable_guid(name + ".png")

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

            # idle x2, then the attack cycle at roughly game timing (0.6 s windup, 1.5 s cooldown)
            timeline = [("Idle", 125)] * 16 + [("Windup", 150)] * 4 + [("Shot", 70)] * 3 + [("Recharge", 76)] * 9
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
            debug[..., 0] = tower.lum
            debug[..., 1] = tower.lum * (1 - 0.6 * tower.roof) + 0.5 * tower.gap
            debug[..., 2] = np.maximum(tower.lum, sum(tower.windows))
            Image.fromarray((np.clip(debug, 0, 1) * 255).astype(np.uint8)).resize(
                (SW * 4, SH * 4), Image.NEAREST).crop((0, 0, SW * 4, 600)).save(
                os.path.join(preview_dir, name + "_masks.png"))

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
