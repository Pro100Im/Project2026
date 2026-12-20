"""
Draws the Freeze spell in the style of the ice towers: its icon, the ice that grows on a frozen unit and the
burst over the spell area.

    python Tools/Ability/generate_freeze.py [preview_dir]

Writes to Assets/Sources/My/Abilities:
    FreezeIcon.png (+ .meta)     64x64 snowflake, one sprite
    Freeze_Anim.png (+ .meta)    FreezeIce_Grow_0..3    gems like the one on the ice towers rise around the unit, 48x56, pivot at the base
                                 FreezeIce_Hold_0..5    the finished ice, a glint runs over it
                                 FreezeIce_Break_0..3   it cracks and the shards fly off
                                 FreezeBurst_0..7       frost ring spreading over the area, 164x164,
                                                        the rim ends RIM pixels from the centre
and Tools/Ability/freeze_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
With preview_dir also writes a contact sheet and GIFs.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Projectile"))
from generate_fire_bolt import ROOT, grid, grow, stable_guid, stable_id, write_meta

OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Abilities")
ICON_META_TEMPLATE = os.path.join(ROOT, "Assets", "Sources", "My", "UI", "Icons", "ManaPotion.png.meta")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "freeze_manifest.json")
ICON = "FreezeIcon.png"
SHEET = "Freeze_Anim.png"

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


def outlined(rgba):
    """One pixel dark outline around everything opaque."""
    solid = rgba[..., 3] == 255
    edge = grow(solid) & ~solid
    rgba[edge] = (*OUTLINE, 255)
    return rgba


def segment_distance(dx, dy, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = np.clip(((dx - ax) * vx + (dy - ay) * vy) / (vx * vx + vy * vy), 0.0, 1.0)
    return np.sqrt((dx - ax - t * vx) ** 2 + (dy - ay - t * vy) ** 2)


# ---------------------------------------------------------------- snowflake

def snowflake(rgba, cx, cy, size, core=True):
    """Six-armed snowflake with twigs; size is the length of an arm in pixels."""
    h, w = rgba.shape[:2]
    xs, ys = grid(w, h)
    dx, dy = xs - cx, ys - cy
    thick = max(0.8, size * 0.09)
    arms = np.full((h, w), 1e9, dtype=np.float32)
    for k in range(6):
        a = math.radians(90 + 60 * k)
        ca, sa = math.cos(a), -math.sin(a)
        arms = np.minimum(arms, segment_distance(dx, dy, 0, 0, ca * size, sa * size))
        for at, length in ((0.48, 0.34), (0.74, 0.22)):               # two pairs of twigs
            for side in (-1, 1):
                b = a + side * math.radians(55)
                ox, oy = ca * size * at, sa * size * at
                arms = np.minimum(arms, segment_distance(
                    dx, dy, ox, oy, ox + math.cos(b) * size * length, oy - math.sin(b) * size * length))
    body = arms < thick
    rgba[body] = (*CYAN, 255)
    rgba[body & (dx + dy > 0)] = (*MID, 255)                          # light from the top left
    rgba[arms < thick * 0.45] = (*PALE, 255)
    rgba[(arms < thick * 0.45) & (dx + dy < 0)] = (*WHITE, 255)
    if core:                                                          # faceted crystal in the middle
        r = size * 0.24
        hexagon = np.maximum(np.abs(dy), np.abs(dy) * 0.5 + np.abs(dx) * 0.866)
        rgba[hexagon < r] = (*MID, 255)
        rgba[(hexagon < r) & (dx + dy < 0)] = (*CYAN, 255)
        rgba[hexagon < r * 0.55] = (*WHITE, 255)


def spark(rgba, x, y, size):
    for d in range(-size, size + 1):
        rgba[y, x + d] = (*WHITE, 255)
        rgba[y + d, x] = (*WHITE, 255)


def icon_frame():
    rgba = np.zeros((IS, IS, 4), dtype=np.uint8)
    snowflake(rgba, (IS - 1) / 2.0, (IS - 1) / 2.0, 26.0)
    spark(rgba, 10, 12, 2)
    spark(rgba, 54, 50, 2)
    spark(rgba, 52, 9, 1)
    return Image.fromarray(outlined(rgba), "RGBA")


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

# small snowflakes that settle inside the ring: angle (degrees), distance (0..1 of the rim), size
FLAKES = ((20, 0.55, 9), (95, 0.62, 11), (160, 0.5, 8), (215, 0.68, 10), (285, 0.58, 9), (335, 0.3, 7), (130, 0.22, 7))


def burst_frame(index):
    xs, ys = grid(BS, BS)
    c = (BS - 1) / 2.0
    dx, dy = xs - c, ys - c
    r = np.sqrt(dx ** 2 + dy ** 2)
    ang = np.arctan2(dy, dx)
    rgba = np.zeros((BS, BS, 4), dtype=np.uint8)

    spread = (0.3, 0.58, 0.8, 0.93, 1.0, 1.0, 1.0, 1.0)[index]        # the ring runs out to the rim and stays
    fade = (1.0, 1.0, 1.0, 1.0, 1.0, 0.8, 0.5, 0.22)[index]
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

    if index >= 2:                                                    # snowflakes settle behind the ring
        grown = min(1.0, (index - 1) / 3.0)
        for a, dist, size in FLAKES:
            if dist > spread - 0.12:
                continue
            fx = c + math.cos(math.radians(a)) * dist * RIM
            fy = c - math.sin(math.radians(a)) * dist * RIM
            snowflake(rgba, fx, fy, size * grown, core=False)

    rng = np.random.RandomState(11)                                   # glitter
    for _ in range(26):
        a, d = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.02, 1.0)) * 0.95
        twinkle = rng.randint(0, 3)
        if d < spread and (index + twinkle) % 3 != 0:
            x, y = int(c + math.cos(a) * d * RIM), int(c + math.sin(a) * d * RIM)
            rgba[y, x] = (*WHITE, 255)

    rgba[..., 3] = (rgba[..., 3] * fade).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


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

    icon = icon_frame()
    path = os.path.join(OUT_DIR, ICON)
    icon.save(path)
    write_icon_meta(path)

    ice = {
        "Grow": [grow_frame(i) for i in range(GROW)],
        "Hold": [hold_frame(i) for i in range(HOLD)],
        "Break": [break_frame(i) for i in range(BREAK)],
    }
    bursts = [burst_frame(i) for i in range(BURST)]

    ice_count = GROW + HOLD + BREAK
    burst_cols = 4
    sheet = Image.new("RGBA", (max(ice_count * IW, burst_cols * BS), IH + 2 * BS), (0, 0, 0, 0))
    sprites = []
    manifest = {ICON: {"guid": stable_guid(ICON)}, SHEET: {"guid": stable_guid(SHEET)}}
    entry = manifest[SHEET]

    column = 0
    ice_pivot = (0.5, (IH - BASE_Y - 0.5) / IH)                       # the ground line under the crystals
    for phase, frames in ice.items():
        for i, image in enumerate(frames):
            sheet.paste(image, (column * IW, 0))
            name = f"FreezeIce_{phase}_{i}"
            sprites.append((name, stable_id(name), (column * IW, 0, IW, IH), ice_pivot))
            entry.setdefault(phase, []).append(stable_id(name))
            column += 1

    for i, image in enumerate(bursts):
        x, y = (i % burst_cols) * BS, IH + (i // burst_cols) * BS
        sheet.paste(image, (x, y))
        name = f"FreezeBurst_{i}"
        sprites.append((name, stable_id(name), (x, y, BS, BS), (0.5, 0.5)))
        entry.setdefault("Burst", []).append(stable_id(name))

    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        grass = (92, 152, 112, 255)
        slot = (38, 43, 66, 255)

        contact = Image.new("RGBA", (ice_count * IW, IH + IS + 8), grass)
        contact.alpha_composite(sheet.crop((0, 0, ice_count * IW, IH)))
        contact.paste(slot, (0, IH + 4, IS + 8, IH + IS + 8))
        contact.alpha_composite(icon, (4, IH + 6))
        contact.alpha_composite(icon, (IS + 20, IH + 6))
        contact.resize((contact.width * 3, contact.height * 3), Image.NEAREST).save(
            os.path.join(preview_dir, "freeze_contact.png"))

        strip = Image.new("RGBA", (burst_cols * BS, 2 * BS), grass)
        strip.alpha_composite(sheet.crop((0, IH, burst_cols * BS, IH + 2 * BS)))
        strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST).save(
            os.path.join(preview_dir, "freeze_burst.png"))

        order = ice["Grow"] + ice["Hold"] * 2 + ice["Break"]
        gif = []
        for i, image in enumerate(order):
            canvas = Image.new("RGBA", (BS, BS), grass)
            canvas.alpha_composite(bursts[min(i, BURST - 1)] if i < BURST else Image.new("RGBA", (BS, BS)))
            canvas.alpha_composite(image, ((BS - IW) // 2, (BS - IH) // 2))
            gif.append(canvas.convert("RGB").resize((BS * 3, BS * 3), Image.NEAREST))
        gif[0].save(os.path.join(preview_dir, "freeze.gif"), save_all=True, append_images=gif[1:],
                    duration=110, loop=0)


if __name__ == "__main__":
    main()
