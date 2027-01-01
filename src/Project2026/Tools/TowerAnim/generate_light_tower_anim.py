"""
Builds the light tower sprites: the fire tower body turned into pale stone with golden cracks and a floating golden
eye over the platform with sparks of light rising around it. Level 2 adds a crown of sparks, level 3 two streams of them
that hint at wings and a halo of sparks circling over the eye. A shot blows all the sparks away.

    python Tools/TowerAnim/generate_light_tower_anim.py [preview_dir]
    python Tools/TowerAnim/generate_light_tower_anim.py --preview preview_dir    only the previews, no asset is written
    python Tools/TowerAnim/generate_light_tower_anim.py --bodies                 only the first drawings of the bodies

Writes to Assets/Sources/My/Towers/LightTower, K times larger than the numbers here say:
    LightTowerLvl1..3.png        128x256, first idle frame (icons, build menu)
    LightTowerLvl1..3_Anim.png   8x4 grid of 160x288 frames, pivot on the static sprite centre
with their .meta files, and Tools/TowerAnim/light_tower_anim_manifest.json (guids, sprite ids, pupil position).

Frames, in sheet order: Idle x12, Windup x4, Shot x6 (at 15 fps as long as the ray: BeamAttackProperty.Duration), Recharge x8.
The ray itself is a row of chaos_beam.png, see BEAM_STYLES in generate_chaos_tower_anim.py.
How the painted bodies are made is told there too.
"""
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
import generate_chaos_tower_anim as chaos  # noqa: E402
from generate_chaos_tower_anim import (CX, FOOT, INK, K, R, X1, XX, Y1, YY, around, body_name, finished, flat,  # noqa: E402
                                       grown, scale_about, write_first, write_texture_meta)
from generate_fire_tower_anim import (BASE_Y, COLS, FH, FW, OX, OY, ROOT, SH, SW, Painter, blur, dilate, over,  # noqa: E402
                                      premul, smooth, stable_guid, stable_id, write_meta)

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Towers", "LightTower")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "light_tower_anim_manifest.json")
PHASES = (("Idle", 12), ("Windup", 4), ("Shot", 6), ("Recharge", 8))

GOLD = [(0.0, (74, 48, 30)), (0.3, (176, 120, 44)), (0.55, (242, 196, 84)), (0.8, (255, 236, 160)), (1.0, (255, 253, 236))]
STONE = [(0.0, (30, 28, 44)), (0.13, (58, 54, 74)), (0.3, (122, 114, 128)), (0.5, (186, 176, 172)), (0.72, (232, 222, 202)),
         (1.0, (255, 250, 236))]
METAL = [(122, 76, 40), (186, 128, 50), (236, 188, 80), (255, 232, 146)]
WING_LANES = 5                     # streams of sparks per wing
HALO_SPARKS = 12
IDLE_LIDS = (0.12,) * 8 + (0.5, 0.9, 0.45, 0.2)      # one blink per loop
FLASH = ((1, (250, 204, 96)), (0.78, (255, 238, 168)), (0.46, (255, 254, 240)))       # share of the radius, colour
FLASH_INK = (96, 60, 34)           # the same as around the hit of the ray, Tools/Ability/generate_blind.py
LIGHT_STEPS = ((0.0, (240, 184, 76)), (0.24, (255, 230, 138)), (0.55, (255, 253, 232)))


def ramp(t, stops):
    xs = [k for k, _ in stops]
    return np.dstack([np.interp(t, xs, [c[i] / 255 for _, c in stops]) for i in range(3)])


class Body(chaos.Body):
    """The body of the chaos tower (no crystal, cracks known) in other colours."""

    def __init__(self, name):
        super().__init__(name)
        lum = self.rgb @ np.array([0.35, 0.45, 0.2])
        solid = (self.alpha > 0.9) & (self.hot < 0.1)
        # level 1 is drawn on pale stone, the others on burnt one: bring both to the same brightness
        high = np.percentile(lum[solid], 92)
        tone = np.clip(lum / high, 0, 1.1) ** 0.95 * 0.84
        stone = ramp(tone, STONE)
        warm = self.rgb[..., 0] - self.rgb[..., 2]
        wood = ((np.hypot((X1 - CX) / 38, (Y1 - OY - 101) / 25) < 0.92) & (Y1 - OY < 118))
        door = (np.abs(X1 - CX) < 14) & (Y1 - OY > 198) & (Y1 - OY < 215) | (np.hypot(X1 - CX, Y1 - OY - 198) < 14)
        oak = ramp(np.clip(tone * 1.05, 0, 1), [(0, (36, 26, 36)), (0.3, (96, 66, 54)), (0.6, (164, 118, 80)), (1, (226, 184, 128))])
        mix = np.clip(blur((wood | door).astype(np.float32), 1.0), 0, 1)[..., None] * 0.75
        stone = stone + (oak - stone) * mix
        stone = np.clip(stone + 0.10 * warm[..., None] * np.array([1, 0.5, -0.4]), 0, 1)
        gold = ramp(np.clip(self.rgb[..., 1] * 0.95 + 0.08, 0, 1), GOLD)
        # the same dark outline as the other towers
        solid = self.alpha > 0.6
        rim = solid & dilate(~solid, 3)
        stone = np.where(rim[..., None], np.array([52, 46, 64]) / 255, stone)
        self.hot = self.hot * ~rim
        shadow = self.alpha < 0.6
        self.rgb = np.where(shadow[..., None], self.rgb, stone + (gold - stone) * self.hot[..., None])

    def frame(self, pulse, light):
        k = (self.hot * pulse * 0.22)[..., None]
        rgb = self.rgb + np.where(k > 0, (1 - self.rgb) * k, self.rgb * k * 1.2)
        rgb = rgb + self.glow[..., None] * np.array([0.13, 0.09, 0.02]) * (1 + 0.5 * pulse)
        d = np.sqrt(((XX - CX) / 44) ** 2 + ((YY - FOOT + 6) / 24) ** 2)
        rgb = rgb + (np.clip(1 - d, 0, 1) * light)[..., None] * np.array([0.34, 0.27, 0.12])
        # shadow of the floating eye
        shade = np.clip(1.2 - np.sqrt(((XX - CX) / 17) ** 2 + ((YY - FOOT + 3) / 5) ** 2), 0, 1)
        rgb = rgb * (1 - 0.38 * shade[..., None])
        return premul(np.clip(rgb, 0, 1), self.alpha)


def outlined(out, mask, rgb, width=1.4):
    out = over(flat(INK, grown(mask, width)), out)
    return over(premul(rgb, mask.astype(np.float32)), out)


def pick(palette, light):
    idx = np.clip((light * len(palette)).astype(int), 0, len(palette) - 1)
    return (np.array(palette, dtype=np.float32) / 255)[idx]


class LightTower:
    def __init__(self, body, level):
        self.body, self.level = body, level
        self.w = (24.0, 25.0, 26.0)[level - 1]       # half width of the eye with its frame
        self.h = (16.5, 17.0, 18.0)[level - 1]
        self.base = FOOT - (31, 32, 37)[level - 1]

    @staticmethod
    def almond(dx, dy, w, h):
        """> 0 inside: two arcs that meet in the corners."""
        return 1 - np.abs(dy) / h - (np.abs(dx) / w) ** 2.0 * (1 - 0.0)

    # ---- parts -------------------------------------------------------------

    # Everything made of light is sparks, drawn like the flames and the beams: flat steps of colour, no outline, no blur.
    # A spark does not fade, it shrinks. Its place depends only on its phase, so the idle clip loops without a jump.

    @staticmethod
    def toon(out, field):
        for limit, color in LIGHT_STEPS:
            out = over(flat(color, field > limit), out)
        return out

    @staticmethod
    def life(p, born=0.12, dies=0.45):
        """Size of a spark over its way 0..1: it pops up, flies and shrinks to nothing."""
        return min(p / born, 1) * min((1 - p) / dies, 1) ** 0.7

    def sparks(self, t, grow):
        """All sparks as (x, y up from the eye, size, behind the eye). grow < 1: the streams have only risen that far."""
        turn = t / (2 * math.pi)
        out = []
        motes = [(-31, -14, .1), (30, -6, .55), (-24, 8, .75), (34, -24, .3), (20, 14, .9)]
        for x, y, ph in motes[:3 + 2 * (self.level > 1)]:
            p = (turn + ph) % 1
            out.append((x + 1.5 * math.sin(p * 6.28), y + 15 * p, 3.2 * math.sin(p * math.pi) * grow, False))
        if self.level == 2:
            for k in range(14):
                a = 2 * math.pi * (k + 0.5) / 14
                p = (turn + k * 0.382) % 1
                if p > grow:
                    continue
                far = 1.08 + 0.50 * p
                out.append((math.cos(a) * self.w * far, math.sin(a) * self.h * far + 26 * p * p, 5.8 * self.life(p, 0.15, 0.6), True))
        if self.level == 3:
            for side in (-1, 1):
                for lane in range(WING_LANES):
                    q = lane / (WING_LANES - 1)                 # 0 the lowest stream .. 1 the highest one
                    a, reach = math.radians(8 + 62 * q), 41 + 30 * q ** 0.7
                    for k in range(4):
                        p = (turn + (k + 0.38 * lane + 0.17 * (side > 0)) / 4) % 1
                        if p > grow:
                            continue
                        # out along the feather, then more and more straight up
                        x = 19 - 5 * q + math.cos(a) * reach * 0.93 * (1 - (1 - p) ** 1.4)
                        y = -4 + 13 * q + math.sin(a) * reach * p + 13 * p * p
                        out.append((side * x, y, (6.6 if (k + lane) % 2 else 5.2) * self.life(p, 0.3, 0.5), True))
            for k in range(HALO_SPARKS):
                a = 2 * math.pi * (k + 4 * turn) / HALO_SPARKS  # four places per loop, so it closes
                near = 0.5 - 0.5 * math.sin(a)                  # 1 in front
                out.append((17 * math.cos(a), self.h + 16 + 5.6 * math.sin(a) - 12 * (1 - grow),
                            (2.9 + 1.7 * near) * min(grow * 1.2, 1), near < 0.5))
        return out

    def draw_sparks(self, out, sparks, cy, behind, scale=1.0):
        field = np.full(XX.shape, -1, dtype=np.float32)
        for x, y, size, back in sparks:
            size *= scale
            if back != behind or size < 0.7:
                continue
            x, y = CX + x, cy - y
            part = around(x - size, y - size, x + size, y + size)
            dx, dy = np.abs(XX[part] - x), np.abs(YY[part] - y)
            # a four-pointed star, small ones are plain diamonds
            pinch = np.minimum(dx, dy) * (0.9 if size > 3 else 0.0)
            field[part] = np.maximum(field[part], 1 - (dx + dy + pinch) / size)
        return self.toon(out, field)

    def burst(self, q):
        """The sparks of a shot, q 0..1: they were drawn into the pupil, now they fly apart, fast at first."""
        count = (16, 26, 40)[self.level - 1]
        out = []
        for k in range(count):
            a = k * 2.39996 + 0.3
            far = 0.15 + 0.85 * ((k * 0.7549 + 0.2) % 1)
            d = far * (1 - (1 - q) ** 2.2)
            out.append((math.cos(a) * (14 + 58 * d), math.sin(a) * (10 + 66 * d) + 8 * d,
                        (7.4 - 1.3 * (k % 3)) * max(1 - q, 0) ** 0.6, False))
        return out

    def eye(self, out, cy, lid, power, look, pupil):
        """lid 0 wide open .. 1 shut; power 0 dead .. 1 idle .. 2 blazing."""
        dx, dy = XX - CX, YY - cy
        frame = self.almond(dx, dy, self.w, self.h) > 0
        inside = self.almond(dx, dy, self.w - 6.5, self.h - 4.6) > 0
        # golden frame, lit from the upper left, a dark line along the inner edge
        light = np.clip(0.50 - 0.030 * dy - 0.012 * dx, 0, 0.99)
        light = np.where(np.abs(dy) < 1.2, light * 0.8, light)
        out = outlined(out, frame, pick(METAL, light))
        out = over(flat(INK, grown(inside, 1.2)), out)

        # white of the eye
        edge = self.almond(dx, dy, self.w - 6.5, self.h - 4.6)
        white = np.where((edge < 0.22)[..., None], np.array([206, 186, 172]) / 255, np.array([255, 249, 232]) / 255)
        white = np.where(((dy < -self.h * 0.32) & inside)[..., None], np.array([214, 194, 178]) / 255, white)
        out = over(premul(white * (0.62 + 0.38 * min(power, 1)), inside.astype(np.float32)), out)

        # iris and the pupil the ray leaves from
        r = np.hypot(dx - look[0], dy - look[1])
        big = 9.2 if self.level < 3 else 9.8
        iris = (r < big) & inside
        a = np.arctan2(dy - look[1], dx - look[0])
        t = np.clip(1.05 - r / big, 0, 1) * 0.55 + 0.26 + 0.07 * np.cos(a * 9)
        t = np.floor(np.clip(t * (0.35 + 0.65 * power), 0, 1) * 7) / 7
        out = over(flat((112, 62, 34), (r < big + 1.2) & inside), out)
        out = over(premul(ramp(t, GOLD), iris.astype(np.float32)), out)
        core = (np.hypot((dx - look[0]) / 0.62, dy - look[1]) < 5.4 * pupil) & inside
        hot = np.clip((power - 1.12) * 2.5, 0, 1)
        dark = np.array([70, 34, 30]) / 255
        out = over(premul(np.broadcast_to(dark + (np.array([1, 1, 0.94]) - dark) * hot, (*XX.shape, 3)), core.astype(np.float32)), out)
        spark = (np.abs(dx - look[0] + 4) < 1.1) & (np.abs(dy - look[1] + 4.2) < 1.1) & inside
        out = over(flat((255, 255, 255), spark * min(power, 1)), out)

        # lids: the open part shrinks towards the middle line
        if lid > 0.02:
            gap = (self.h - 4.6) * (1 - lid)
            open_ = self.almond(dx, dy - 1.0, self.w - 6.5, max(gap, 0.01)) > 0
            cover = inside & ~open_
            tone = np.clip(np.where(dy < 0, 0.62 + 0.02 * dy, 0.36), 0, 0.99)
            out = over(premul(pick(METAL, tone), cover.astype(np.float32)), out)
            line = cover & grown(open_, 1.2) if gap > 1 else inside & (np.abs(dy - 1 + 0.004 * dx * dx) < 1.0)
            out = over(flat(INK, line), out)
        if power > 1.1:                               # the pupil blazes over everything
            k = min(power - 1, 1)
            bloom = np.exp(-(np.hypot(dx - look[0], dy - look[1]) / (6 + 7 * k)) ** 2) * k
            out = over(flat((255, 252, 224), np.clip(bloom, 0, 0.95)), out)
        return out

    # ---- one frame -----------------------------------------------------------

    def frame(self, t, lid=0.0, power=1.0, cracks=0.0, lift=0.0, pupil=1.0, squash=(1, 1), paint=None,
              grow=1.0, gather=0.0, burst=None):
        cy = self.base + 1.6 * math.sin(t) - lift
        out = self.body.frame(cracks, np.clip(0.55 * power, 0, 1.1))
        if burst is None:
            pull = 1 - gather
            sparks = [(x * pull, y * pull, size, back) for x, y, size, back in self.sparks(t, grow)] if grow > 0 else []
        else:
            sparks = self.burst(burst)
        scale = 1 - 0.25 * lid if burst is None else 1
        out = self.draw_sparks(out, sparks, cy, True, scale)
        out = self.eye(out, cy, lid, power, (0.0, 0.0), pupil)
        out = self.draw_sparks(out, sparks, cy, False, scale)
        self.pupil = (CX, cy)
        out = scale_about(out, squash[0], squash[1], OX + SW / 2, OY + BASE_Y)
        if paint:
            p = Painter(R, 2)
            paint(p, CX, cy - (squash[1] - 1) * (OY + BASE_Y - cy))
            out = over(p.out, out)
        return finished(out)

    # ---- clips -----------------------------------------------------------------

    def idle(self, i, n):
        t = 2 * math.pi * i / n
        return self.frame(t, lid=IDLE_LIDS[i], power=1 + 0.10 * math.sin(t),
                          cracks=math.sin(t))

    def windup(self, i, n):
        q = (i + 1) / n
        return self.frame(i * math.pi / 6, lid=0.15 + 0.45 * q, power=1 + 0.45 * q, cracks=0.4 + q,
                          pupil=1 - 0.35 * q, lift=-1.5 * q, squash=(1 + 0.03 * q, 1 - 0.045 * q), gather=0.85 * q ** 1.4)

    def shot(self, i, n):
        """Wide open, the flash goes out over the clip together with the ray."""
        fade = 1 - i / (n - 1)

        def flash(p, x, y):
            if i > 3:
                return
            p.flash(x, y, (32, 27, 20, 13)[i], FLASH, seed=7 + i, valley=0.34, ink=FLASH_INK if i < 2 else None, rays=8, turn=-math.pi / 2, short=0.66)
        return self.frame((4 + i) * math.pi / 3, power=1.0 + 1.0 * fade, cracks=1.6 * fade, burst=(0.08, 0.3, 0.5, 0.68, 0.84, 0.95)[i],
                          lift=2.5 * fade, pupil=1.25, squash=(1 - 0.02 * fade, 1 + 0.03 * fade), paint=flash)

    def recharge(self, i, n):
        p01 = i / (n - 1)
        warm = float(smooth((p01 - 0.25) / 0.75))
        lid = (0.6, 1.0, 1.0, 1.0, 0.9, 0.7, 0.45, 0.2)[i]
        # the last frame hands over to the first one of the idle clip
        return self.frame((i - n) * math.pi / 6, lid=lid, power=0.12 + 0.88 * warm, cracks=-2.4 * (1 - p01),
                          grow=(0, 0, 0, 0, 0.2, 0.45, 0.7, 0.92)[i])

    def frames(self):
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.shot, "Recharge": self.recharge}
        out = []
        for phase, n in PHASES:
            for i in range(n):
                out.append((phase, i, clips[phase](i, n)))
                if phase == "Shot" and i == 0:
                    self.shot_pupil = self.pupil
        return out


def render(level):
    tower = LightTower(Body(chaos.BODIES[level - 1]).dress(body_name("LightTower", level)), level)
    return tower.frames(), tower.shot_pupil


def sheet_of(frames):
    sheet = Image.new("RGBA", (COLS * FW * K, math.ceil(len(frames) / COLS) * FH * K))
    for index, (_, _, image) in enumerate(frames):
        sheet.paste(image, (index % COLS * FW * K, index // COLS * FH * K))
    return sheet


def write(level, frames, pupil):
    name = f"LightTowerLvl{level}"
    static = os.path.join(OUT_DIR, name + ".png")
    frames[0][2].crop((OX * K, OY * K, (OX + SW) * K, (OY + SH) * K)).save(static)
    write_texture_meta(static)
    # pupil: world units from the sprite pivot (100 px per unit)
    entry = {"guid": stable_guid(name + "_Anim.png"), "static": stable_guid(name + ".png"),
             "pupil": [round((pupil[0] - OX - SW / 2) / 100, 3), round((OY + SH / 2 - pupil[1]) / 100, 3)]}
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
            write_first(Body(chaos.BODIES[level - 1]), body_name("LightTower", level))
        return
    dry = "--preview" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--preview"]
    preview_dir = args[0] if args else None

    with ProcessPoolExecutor(min(3, max((os.cpu_count() or 2) - 1, 1))) as pool:
        towers = list(pool.map(render, (1, 2, 3)))

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        for level, (frames, _) in enumerate(towers, 1):
            sheet = sheet_of(frames)
            bg = Image.new("RGBA", sheet.size, (96, 140, 90, 255))
            bg.alpha_composite(sheet)
            bg.save(os.path.join(preview_dir, f"LightTowerLvl{level}_contact.png"))
    if dry:
        return

    os.makedirs(OUT_DIR, exist_ok=True)
    manifest = dict(write(level, frames, pupil) for level, (frames, pupil) in enumerate(towers, 1))
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
