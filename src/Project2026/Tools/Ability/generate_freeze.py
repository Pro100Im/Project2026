"""
Draws the Freeze spell in the style of the ice towers: the ice that grows on a frozen unit and the
burst over the spell area.

    python Tools/Ability/generate_freeze.py [preview_dir]

Writes the finished picture, K times larger than the numbers here, to Assets/Sources/My/Abilities:
    Freeze_Anim.png (+ .meta)    FreezeIce_Grow_0..3    gems like the one on the ice towers rise around the unit, 48x56, pivot at the base
                                 FreezeIce_Hold_0..5    the finished ice, a glint runs over it
                                 FreezeIce_Break_0..3   it cracks and the shards fly off
                                 FreezeBurst_0..7       frost ring spreading over the area, 164x164,
                                                        the rim ends RIM pixels from the centre
and Tools/Ability/freeze_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
With preview_dir also writes a contact sheet and GIFs.

The ice and the frost are drawn in pixels and redrawn by hand like every effect (Tools/Repaint/effects.py). The snowflakes
on the frost are too fine for that, so they are painted at the final size at once.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", folder) for folder in ("Projectile", "TowerAnim", "Repaint")]
import effects
from generate_fire_bolt import ROOT, grid, grow, stable_guid, stable_id, write_meta
from generate_fire_tower_anim import Painter, over, ribbon, to_image
from palette import ICE
from unity_meta import scale_png_meta

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Abilities")
ICON_META_TEMPLATE = os.path.join(ROOT, "Assets", "Sources", "My", "UI", "Icons", "ManaPotion.png.meta")
MANIFEST = os.path.join(HERE, "freeze_manifest.json")
ICON = "FreezeIcon.png"
SHEET = "Freeze_Anim.png"

K = 2
IS = 64                      # icon
IW, IH = 48, 56              # ice frame
BS = 164                     # burst frame
RIM = 80.0                   # the burst ends here: the edge of the spell area
GROW, HOLD, BREAK, BURST = 4, 6, 4, 8

# The crystals of the ice towers (same as the frost bolts).
OUTLINE = (46, 57, 80)
SHADE = (61, 136, 181)
MID = (76, 174, 199)
CYAN = (94, 223, 225)
PALE = (189, 235, 245)
WHITE = (232, 250, 255)
FLAKE_EDGE, FLAKE_SHADE, FLAKE, FLAKE_LIT = (70, 124, 182), (150, 208, 240), (214, 240, 252), (255, 255, 255)

# how the ice is redrawn; the frost lies on the ground and has no outline
DRAWN = {"line": ["#2e3950"], "hand": {"out": 0.05, "inside": 0.85, "line": 0.02, "wobble": 0.5}, "soft": 0.45}
FROSTY = {**DRAWN, "line": [], "dense": 2, "soft": 0.3}


def outlined(rgba):
    """One pixel dark outline around everything opaque."""
    solid = rgba[..., 3] == 255
    edge = grow(solid) & ~solid
    rgba[edge] = (*OUTLINE, 255)
    return rgba


# ---------------------------------------------------------------- snowflake

def limb(start, angle, length, wide, tip):
    """Tapered branch of a snowflake: its points and half widths."""
    t = np.linspace(0, 1, 7)
    return np.array(start) + length * t[:, None] * np.array([math.cos(angle), math.sin(angle)]), wide + (tip - wide) * t


def snowflake(painter, cx, cy, size, turn, alpha=1.0):
    """Six-armed snowflake with twigs, no two arms are quite alike; size: length of an arm in pixels."""
    rng = np.random.RandomState(int(turn))
    wide, limbs = max(0.75, 0.13 * size), []
    for k in range(6):
        a, length = math.radians(turn + 60 * k + rng.uniform(-3, 3)), size * rng.uniform(0.92, 1.06)
        limbs.append(limb((cx, cy), a, length, wide * 1.15, wide * 0.8))
        if size > 5:
            fork = cx + math.cos(a) * length * 0.62, cy + math.sin(a) * length * 0.62
            for way in (-1, 1):
                limbs.append(limb(fork, a + way * math.radians(52), size * 0.34 * rng.uniform(0.9, 1.1), wide * 0.85, wide * 0.6))

    def core(radius):
        return [(cx + math.cos(math.radians(turn + 30 + 60 * k)) * radius, cy + math.sin(math.radians(turn + 30 + 60 * k)) * radius)
                for k in range(6)]

    def draw(brush):
        for extra, color in ((1.1, FLAKE_EDGE), (0, FLAKE)):
            for points, half in limbs:
                brush.polygon(ribbon(points, half + extra), color)
                brush.disc(*points[-1], half[-1] + extra, color)
            brush.polygon(core(0.27 * size + extra), color)
        for points, half in limbs:                                    # light from the top left
            brush.polygon(ribbon(points - half[0] * 0.3, half * 0.5), FLAKE_LIT)
        brush.polygon(core(0.27 * size), FLAKE_LIT)
        if size > 5:
            brush.polygon(core(0.14 * size), FLAKE_SHADE)

    painter.picture(alpha, draw)


# ---------------------------------------------------------------- ice on a unit

# root x, length, half width, tilt from the vertical (degrees), lift of the root above the ground line,
# delay of its growth (0..1); drawn back to front.
# No two are alike and no pair mirrors another: one tall leader on the left, a shorter, fatter one on the right,
# small ones scattered unevenly. The roots sit at different heights, the middle over the unit stays open.
CRYSTALS = (
    (14.0, 43.0, 8.0, -9.0, 4.0, 0.0),
    (33.0, 31.0, 9.0, 19.0, 3.0, 0.12),
    (12.0, 14.0, 4.0, -48.0, 1.0, 0.2),
    (37.0, 15.0, 4.0, 40.0, 0.0, 0.25),
    (20.0, 19.0, 4.5, 6.0, 0.0, 0.3),
    (27.0, 10.0, 3.5, -14.0, -1.5, 0.35),
    (5.0, 6.0, 2.5, -30.0, 0.0, 0.3),
    (43.0, 5.0, 2.5, 25.0, 1.0, 0.4),
    (31.0, 6.0, 2.5, -20.0, -2.0, 0.45),
)
BASE_Y = IH - 4.0

# Frost under the crystals, a ragged patch: centre x, y below the ground line, radii.
FROST = ((14.0, 1.2, 7.5, 2.6), (24.5, -1.6, 4.5, 1.6), (34.0, 0.2, 6.5, 2.3), (6.0, -2.8, 3.2, 1.5), (42.5, -2.0, 2.6, 1.3),
         (28.5, 1.8, 3.0, 1.3))


def crystal(draw, rx, length, half, tilt, base_y):
    """
    Gem of the ice towers: a long kite on its point (narrow root, widest below the middle, sharp tip) with four
    facets meeting in the middle and a pale core. Light comes from the top left.
    """
    a = math.radians(tilt)
    ax, ay = math.sin(a), -math.cos(a)                                # along the crystal, root -> tip
    px, py = -ay, ax                                                  # across it, to the right

    def at(along, across=0.0):
        return (rx + ax * length * along + px * half * across, base_y + ay * length * along + py * half * across)

    root, tip = at(0.0), at(1.0)
    left, right = at(0.42, -1.0), at(0.42, 1.0)
    hub = at(0.5, -0.12)
    draw.polygon([left, tip, hub], fill=(*CYAN, 255))                 # upper left, lit
    draw.polygon([root, left, hub], fill=(*MID, 255))
    draw.polygon([hub, tip, right], fill=(*MID, 255))
    draw.polygon([root, hub, right], fill=(*SHADE, 255))
    if length > 20.0:                                                 # the core only fits the large ones
        core = [at(0.8, -0.1), at(0.5, -0.5), at(0.3, -0.1), at(0.5, 0.3)]
        draw.polygon(core, fill=(*PALE, 255))
        draw.polygon([core[0], core[1], at(0.5, -0.1)], fill=(*WHITE, 255))
    draw.line((*tip, *hub), fill=(*PALE, 255))
    draw.line((*at(0.97), *at(0.86, -0.12)), fill=(*WHITE, 255))        # spark at the tip


def ice_image(scale=1.0, growth=None):
    """growth (0..1): the crystals rise one after another, each ends with a small overshoot."""
    image = Image.new("RGBA", (IW, IH), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    for rx, length, half, tilt, lift, delay in CRYSTALS:
        k = scale
        if growth is not None:
            raw = (growth - delay) / 0.62
            if raw <= 0.05:
                continue
            k = raw if raw < 1.0 else (1.08 if raw < 1.25 else 1.0)
        crystal(draw, rx, length * k, half * (0.6 + 0.4 * min(k, 1.0)), tilt, BASE_Y - lift)
    return image


def frost_base(rgba, amount):
    """Ragged patch of frost on the ground under the crystals."""
    xs, ys = grid(IW, IH)
    d = np.full((IH, IW), 1e9, dtype=np.float32)
    for cx, cy, rx, ry in FROST:
        d = np.minimum(d, ((xs - cx) / (rx * amount)) ** 2 + ((ys - BASE_Y - cy) / ry) ** 2)
    rgba[d < 1.0] = (*PALE, 255)
    rgba[d < 0.4] = (*WHITE, 255)


def grow_frame(index):
    growth = (0.25, 0.5, 0.75, 1.0)[index]
    rgba = np.zeros((IH, IW, 4), dtype=np.uint8)
    frost_base(rgba, min(1.0, 0.5 + 0.2 * index))
    image = Image.fromarray(rgba, "RGBA")
    image.alpha_composite(ice_image(growth=growth))
    return Image.fromarray(outlined(np.array(image)), "RGBA")


def hold_frame(index):
    rgba = np.zeros((IH, IW, 4), dtype=np.uint8)
    frost_base(rgba, 1.0)
    image = Image.fromarray(rgba, "RGBA")
    ice = ice_image()
    image.alpha_composite(ice)
    rgba = np.array(image)
    if index < 4:                                                     # a glint crosses the ice, then two calm frames
        xs, ys = grid(IW, IH)
        sweep = -6.0 + index * 22.0
        inside = np.array(ice)[..., 3] > 0
        rgba[inside & (np.abs(xs + (ys - IH) * 0.55 - sweep + 16.0) < 1.6)] = (*WHITE, 255)
    return Image.fromarray(outlined(rgba), "RGBA")


# shards of the broken ice: start x, start height above the base, direction (degrees), size
SHARDS = (
    (10, 36, 125, 4), (13, 22, 160, 3), (17, 12, 100, 3), (21, 16, 80, 2),
    (27, 6, 95, 2), (34, 14, 70, 3), (40, 26, 40, 4), (42, 12, 10, 3), (6, 8, 175, 2),
)


def break_frame(index):
    rgba = np.zeros((IH, IW, 4), dtype=np.uint8)
    if index == 0:                                                    # cracks run over the whole ice
        frost_base(rgba, 1.0)
        image = Image.fromarray(rgba, "RGBA")
        ice = ice_image()
        image.alpha_composite(ice)
        draw = ImageDraw.Draw(image)
        for points in (((11, 14), (15, 24), (12, 32), (16, 42)), ((40, 26), (37, 33), (39, 40), (35, 46)),
                       ((20, 36), (22, 42), (20, 47))):
            draw.line(points, fill=(*OUTLINE, 255))
        return Image.fromarray(outlined(np.array(image)), "RGBA")

    frost_base(rgba, (0.9, 0.7, 0.45)[index - 1])
    image = Image.fromarray(rgba, "RGBA")
    if index == 1:                                                    # the stumps are still standing
        image.alpha_composite(ice_image(0.45))
    draw = ImageDraw.Draw(image)
    age = index - 1
    for sx, sh, direction, size in SHARDS:
        d = math.radians(direction)
        dist = 5.0 + 6.5 * age
        x = sx + math.cos(d) * dist
        y = BASE_Y - sh - math.sin(d) * dist + 1.6 * age * age        # they fall back down
        s = max(1.0, size - age)
        colour = (CYAN, PALE, WHITE)[(sx + age) % 3]
        draw.polygon([(x, y - s), (x + s * 0.7, y), (x, y + s), (x - s * 0.7, y)], fill=(*colour, 255))
    rgba = outlined(np.array(image))
    if index == 3:                                                    # the last shards melt away
        rgba[..., 3] = (rgba[..., 3] * 0.55).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


# ---------------------------------------------------------------- burst over the area

# snowflakes that settle inside the ring: angle (degrees), distance (0..1 of the rim), size, how it is turned
FLAKES = ((20, 0.55, 9, 90), (95, 0.62, 11, 70), (160, 0.5, 8, 104), (215, 0.68, 10, 82), (285, 0.58, 9, 97), (335, 0.3, 7, 76),
          (130, 0.22, 7, 110))
SPREAD = (0.3, 0.58, 0.8, 0.93, 1.0, 1.0, 1.0, 1.0)                   # the ring runs out to the rim and stays
FADE = (1.0, 1.0, 1.0, 1.0, 1.0, 0.8, 0.5, 0.22)


def burst_frame(index):
    xs, ys = grid(BS, BS)
    c = (BS - 1) / 2.0
    dx, dy = xs - c, ys - c
    r = np.sqrt(dx ** 2 + dy ** 2)
    ang = np.arctan2(dy, dx)
    rgba = np.zeros((BS, BS, 4), dtype=np.uint8)

    spread = SPREAD[index]
    # jagged icy edge: long and short teeth around the ring
    teeth = 1.0 - 0.07 * np.abs(((ang * 18.0 / math.pi) % 2.0) - 1.0) - 0.03 * np.abs(((ang * 7.0 / math.pi) % 2.0) - 1.0)
    edge = (RIM - 1.0) * spread * teeth
    edge = np.minimum(edge, RIM - 1.0)
    width = (9.0, 8.0, 7.0, 6.0, 5.0, 4.0, 3.0, 2.0)[index]

    frost = r < edge                                                  # hoarfrost on the ground, thicker to the rim
    rgba[frost] = (*PALE, 55)
    rgba[frost & (r > edge * 0.62)] = (*PALE, 85)
    rgba[frost & (r > edge * 0.84)] = (*WHITE, 120)

    ring = frost & (r > edge - width)
    rgba[ring] = (*CYAN, 255)
    rgba[ring & (r > edge - width * 0.55)] = (*PALE, 255)
    rgba[ring & (r > edge - 1.6)] = (*WHITE, 255)
    rgba[frost & (r > edge - width - 1.5) & ~ring] = (*MID, 255)      # inner line of the ring

    rgba[..., 3] = (rgba[..., 3] * FADE[index]).astype(np.uint8)
    return rgba


def burst_picture(index):
    """The frost redrawn by hand, with the snowflakes that settle behind the ring and the glitter."""
    frost = effects.draw(burst_frame(index), ICE, FROSTY, K).astype(np.float32) / 255
    frost[..., :3] *= frost[..., 3:]
    painter = Painter(K, size=(BS, BS))

    def glitter(brush):
        rng = np.random.RandomState(11)
        for _ in range(26):
            a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.02, 1.0)) * 0.87
            twinkle = rng.randint(0, 3)
            if d < SPREAD[index] * 0.9 and (index + twinkle) % 3 != 0:
                x, y, r = BS / 2 + math.cos(a) * d * RIM, BS / 2 + math.sin(a) * d * RIM, 1.5 + 0.35 * twinkle
                brush.polygon([(x - r, y), (x - 0.4, y - 0.4), (x, y - r), (x + 0.4, y - 0.4), (x + r, y), (x + 0.4, y + 0.4),
                               (x, y + r), (x - 0.4, y + 0.4)], FLAKE_LIT)

    painter.picture(FADE[index], glitter)
    for a, distance, size, turn in FLAKES if index >= 2 else ():
        if distance <= SPREAD[index] - 0.12:
            snowflake(painter, BS / 2 + math.cos(math.radians(a)) * distance * RIM, BS / 2 - math.sin(math.radians(a)) * distance * RIM,
                      size * min(1.0, (index - 1) / 3.0), turn, FADE[index])
    return to_image(over(painter.out, frost))


# ---------------------------------------------------------------- unity meta

def write_icon_meta(path):
    """Single sprite: the import settings of the other HUD icons with our guid."""
    with open(ICON_META_TEMPLATE, encoding="utf-8") as f:
        text = f.read()
    a = text.index("guid: ")
    b = text.index("\n", a)
    text = text[:a] + "guid: " + stable_guid(os.path.basename(path)) + text[b:]
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- main

def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(OUT_DIR, exist_ok=True)

    def by_hand(image):
        return Image.fromarray(effects.draw(np.array(image), ICE, DRAWN, K), "RGBA")

    ice = {
        "Grow": [by_hand(grow_frame(i)) for i in range(GROW)],
        "Hold": [by_hand(hold_frame(i)) for i in range(HOLD)],
        "Break": [by_hand(break_frame(i)) for i in range(BREAK)],
    }
    bursts = [burst_picture(i) for i in range(BURST)]

    ice_count = GROW + HOLD + BREAK
    burst_cols = 4
    width, height = max(ice_count * IW, burst_cols * BS), IH + 2 * BS
    sheet = Image.new("RGBA", (width * K, height * K), (0, 0, 0, 0))
    sprites = []
    manifest = {ICON: {"guid": stable_guid(ICON)}, SHEET: {"guid": stable_guid(SHEET)}}
    entry = manifest[SHEET]

    column = 0
    ice_pivot = (0.5, (IH - BASE_Y - 0.5) / IH)                       # the ground line under the crystals
    for phase, frames in ice.items():
        for i, image in enumerate(frames):
            sheet.paste(image, (column * IW * K, 0))
            name = f"FreezeIce_{phase}_{i}"
            sprites.append((name, stable_id(name), (column * IW, 0, IW, IH), ice_pivot))
            entry.setdefault(phase, []).append(stable_id(name))
            column += 1

    for i, image in enumerate(bursts):
        x, y = (i % burst_cols) * BS, IH + (i // burst_cols) * BS
        sheet.paste(image, (x * K, y * K))
        name = f"FreezeBurst_{i}"
        sprites.append((name, stable_id(name), (x, y, BS, BS), (0.5, 0.5)))
        entry.setdefault("Burst", []).append(stable_id(name))

    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, sprites, height)
    with open(path + ".meta", encoding="utf-8") as f:
        text = scale_png_meta(f.read(), K, sheet.size)
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", path)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        grass = (126, 158, 62, 255)
        contact = Image.new("RGBA", sheet.size, grass)
        contact.alpha_composite(sheet)
        contact.save(os.path.join(preview_dir, "freeze_contact.png"))

        gif = []
        for i, image in enumerate(ice["Grow"] + ice["Hold"] * 2 + ice["Break"]):
            canvas = Image.new("RGBA", (BS * K, BS * K), grass)
            if i < BURST:
                canvas.alpha_composite(bursts[i])
            canvas.alpha_composite(image, ((BS - IW) * K // 2, (BS - IH) * K // 2))
            gif.append(canvas.convert("RGB"))
        gif[0].save(os.path.join(preview_dir, "freeze.gif"), save_all=True, append_images=gif[1:],
                    duration=110, loop=0)


if __name__ == "__main__":
    main()
