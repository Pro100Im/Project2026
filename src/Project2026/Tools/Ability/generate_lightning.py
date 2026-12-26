"""
Draws the Lightning Strike spell: its icon and the bolt that falls on one unit.
The look follows the Tiny Swords explosions: a few flat colours, no soft edges, fat shapes with sharp ends
that break up into dark drops.

    python Tools/Ability/generate_lightning.py [preview_dir]

Writes to Assets/Sources/My/Abilities:
    LightningIcon.png (+ .meta)     64x64 bolt hitting the ground, one sprite
    Lightning_Anim.png (+ .meta)    LightningStrike_0..8   the bolt hits, bursts and falls apart, 128x224,
                                                           pivot at the point it hits
and Tools/Ability/lightning_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
With preview_dir also writes a contact sheet next to the art of the game.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Projectile"))
from generate_fire_bolt import grow, stable_guid, stable_id, write_meta
from generate_freeze import OUT_DIR, write_icon_meta

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lightning_manifest.json")
ICON = "LightningIcon.png"
SHEET = "Lightning_Anim.png"

IS = 64                      # icon
W, H = 128, 224              # strike frame
CX, GROUND = 63.5, 192.0     # the point it hits
STRIKE = 9
SCALE = 4                    # shapes are cut out of a bigger picture, so the steps of the edges are even

# the colours of Explosion_01
WHITE = (255, 255, 255)
YELLOW = (255, 220, 0)
ORANGE = (207, 137, 53)
BROWN = (149, 92, 60)
SOOT = (72, 68, 68)
OUTLINE = (22, 28, 46)       # the outline of the icons


def cut(size, polygons):
    """Mask of the union of the polygons."""
    w, h = size
    image = Image.new("L", (w * SCALE, h * SCALE), 0)
    draw = ImageDraw.Draw(image)
    for polygon in polygons:
        draw.polygon([(x * SCALE, y * SCALE) for x, y in polygon], fill=255)
    return np.array(image.resize((w, h), Image.BOX)) >= 128


def shrink(mask, times=1):
    for _ in range(times):
        mask = ~grow(~mask)
    return mask


def move(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    out[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = \
        mask[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
    return out


def wedge(ax, ay, bx, by, wa, wb, over):
    """Shard from a to b, both ends run past the points and are sharp."""
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    dx, dy = dx / length, dy / length
    nx, ny = -dy, dx
    return [(ax - dx * over, ay - dy * over),
            (ax + nx * wa + dx * over * 0.3, ay + ny * wa + dy * over * 0.3),
            (bx + nx * wb - dx * over * 0.3, by + ny * wb - dy * over * 0.3),
            (bx + dx * over, by + dy * over),
            (bx - nx * wb - dx * over * 0.3, by - ny * wb - dy * over * 0.3),
            (ax - nx * wa + dx * over * 0.3, ay - ny * wa + dy * over * 0.3)]


def blade(ax, ay, bx, by, width, side):
    """One stroke of the bolt: a fat shoulder near the start on one side, then it narrows to a point past the end."""
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    dx, dy = dx / length, dy / length
    nx, ny = -dy * side, dx * side

    def at(along, across):
        return ax + dx * along * length + nx * across * width, ay + dy * along * length + ny * across * width

    return [at(-0.16, -0.25), at(0.02, 0.8), at(0.2, 1.25), at(0.52, 0.72), at(1.0, 0.55),
            at(1.0 + 0.9 * width / length, 0.0), at(0.97, -0.45), at(0.6, -0.5), at(0.3, -0.85), at(0.05, -0.8)]


def bolt(points, width, tip=0.6):
    """Chain of blades, thinner to the ground. The shoulders stick out at the kinks, so the outline is ragged."""
    n = len(points) - 1
    return [blade(ax, ay, bx, by, width * (1.0 + (tip - 1.0) * i / n), 1 if bx < ax else -1)
            for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:]))]


def glints(points, width, tip=0.6):
    """Separate white strokes inside the bolt, one per blade, on the lit side."""
    n = len(points) - 1
    out = []
    for i, ((ax, ay), (bx, by)) in enumerate(zip(points, points[1:])):
        w = width * (1.0 + (tip - 1.0) * i / n)
        x0, y0, x1, y1 = ax + (bx - ax) * 0.08, ay + (by - ay) * 0.08, ax + (bx - ax) * 0.72, ay + (by - ay) * 0.72
        out.append([(x0 - w * 0.55, y0), (x0 + w * 0.35, y0 - w * 0.2), (x1, y1), (x0 - w * 0.2, y0 + w * 1.1)])
    return out


def drop(x, y, angle, length, width):
    """Drop flying along the angle, the thin tail is behind."""
    dx, dy = math.cos(angle), math.sin(angle)
    points = [(x - dx * length * 0.65, y - dy * length * 0.65)]
    for k in range(9):
        a = angle - math.pi / 2 + math.pi * k / 8
        points.append((x + math.cos(a) * width, y + math.sin(a) * width))
    return points


def star(cx, cy, radius, inner, spikes, seed, flat):
    rng = np.random.RandomState(seed)
    points = []
    for k in range(spikes * 2):
        a = math.pi * (k + rng.uniform(-0.25, 0.25)) / spikes
        r = radius * rng.uniform(0.72, 1.0) if k % 2 == 0 else inner
        points.append((cx + math.cos(a) * r, cy + math.sin(a) * r * flat))
    return points


def paint(rgba, mask, colours, light=(-1, -1)):
    """Flat layers from the edge inwards: colours[0] is the rim. The inner ones lean to the light."""
    layer = mask
    for i, colour in enumerate(colours):
        rgba[layer] = (*colour, 255)
        if i + 1 < len(colours):
            layer = shrink(layer, 2 if i else 1)
            layer = layer & move(layer, *light)


# two shapes of the bolt, top to ground
SHAPE_A = [(80, 14), (57, 52), (76, 74), (49, 116), (71, 136), (CX, GROUND)]
SHAPE_B = [(74, 14), (86, 44), (54, 84), (78, 104), (55, 150), (CX, GROUND)]
BRANCHES_A = [((57, 52), (30, 84), 4.6), ((76, 74), (101, 108), 4.4), ((49, 116), (30, 146), 4.0)]
BRANCHES_B = [((86, 44), (108, 72), 4.0), ((54, 84), (32, 112), 4.0), ((78, 104), (99, 134), 3.4)]


def pieces(points, width, share, seed):
    """The bolt torn apart: a shard is left from every part of the line."""
    rng = np.random.RandomState(seed)
    out = []
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        parts = max(1, int(math.hypot(bx - ax, by - ay) / 24))
        for k in range(parts):
            mid = (k + 0.5 + rng.uniform(-0.12, 0.12)) / parts
            half = share * rng.uniform(0.7, 1.0) / parts / 2
            x0, y0 = ax + (bx - ax) * (mid - half), ay + (by - ay) * (mid - half)
            x1, y1 = ax + (bx - ax) * (mid + half), ay + (by - ay) * (mid + half)
            shift = rng.uniform(-3.0, 3.0)
            w = width * rng.uniform(0.7, 1.1)
            out.append(wedge(x0 + shift, y0, x1 + shift, y1, w * 0.8, w * 0.8, w * 1.2))
    return out


def ring_drops(distance, length, width, count, seed, flat=0.5, lift=0.0):
    """Drops thrown from the hit; the ground is seen from above, so the ring is flat."""
    rng = np.random.RandomState(seed)
    out = []
    for k in range(count):
        a = 2 * math.pi * (k + rng.uniform(-0.16, 0.16)) / count
        r = distance * rng.uniform(0.75, 1.05)
        x, y = CX + math.cos(a) * r, GROUND + math.sin(a) * r * flat - lift * rng.uniform(0.3, 1.0)
        out.append(drop(x, y, math.atan2(math.sin(a) * flat, math.cos(a)), length * rng.uniform(0.7, 1.1),
                        width * rng.uniform(0.7, 1.1)))
    return out


# burst: spikes as (angle, length), folds as (x, y, radius), all in shares of the burst radius
SPIKES = ((188, 1.0), (214, 0.92), (243, 0.78), (296, 0.82), (326, 0.98), (352, 1.0), (28, 0.86), (62, 0.7),
          (118, 0.74), (152, 0.9))
SHADES = ((0.3, 0.02, 0.26), (0.02, 0.16, 0.22), (-0.36, 0.06, 0.18))


def disc(x, y, radius, flat=1.0):
    return [(x + math.cos(t) * radius, y + math.sin(t) * radius * flat) for t in np.linspace(0, 2 * math.pi, 24)]


def burst(rgba, radius, turn):
    """Burst like in the explosions: one spiky mass, a white ragged core, folds on the dark side."""
    size = (W, H)
    shapes = [disc(CX, GROUND, radius * 0.56, 0.62)]
    for angle, length in SPIKES:
        a = math.radians(angle + turn)
        dx, dy = math.cos(a), math.sin(a) * 0.68
        tip = radius * length
        base = radius * 0.2
        shapes.append([(CX + dx * tip, GROUND + dy * tip),
                       (CX + dx * radius * 0.4 - math.sin(a) * base, GROUND + dy * radius * 0.4 + math.cos(a) * base),
                       (CX + dx * radius * 0.4 + math.sin(a) * base, GROUND + dy * radius * 0.4 - math.cos(a) * base)])
    paint(rgba, cut(size, shapes), (BROWN, ORANGE, YELLOW))
    for x, y, r in SHADES:                                            # folds of the mass on the dark side
        x, y, r = CX + x * radius, GROUND + y * radius, r * radius
        fold = cut(size, [disc(x, y, r, 0.8)]) & ~cut(size, [disc(x - r * 0.35, y - r * 0.4, r, 0.8)])
        rgba[fold] = (*ORANGE, 255)
    rgba[cut(size, [star(CX - radius * 0.05, GROUND - radius * 0.05, radius * 0.5, radius * 0.24, 7, 6, 0.6)])] = \
        (*WHITE, 255)


def strike_frame(index):
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    size = (W, H)
    cooling, burnt = (BROWN, ORANGE, YELLOW), (SOOT, BROWN)

    if index == 0:
        paint(rgba, cut(size, bolt(SHAPE_B, 6.0)), (YELLOW, WHITE))
        paint(rgba, cut(size, [star(CX, GROUND, 21, 12, 7, 1, 0.7)]), (YELLOW, WHITE))
    elif index in (1, 2):
        shape, branches = (SHAPE_A, BRANCHES_A) if index == 1 else (SHAPE_B, BRANCHES_B)
        width = 10.5 if index == 1 else 9.5
        shards = bolt(shape, width)
        for (ax, ay), (bx, by), w in branches:
            mx, my = ax + (bx - ax) * 0.7, ay + (by - ay) * 0.3
            shards += [blade(ax, ay, mx, my, w, 1), blade(mx, my, bx, by, w * 0.7, -1 if bx > ax else 1)]
        paint(rgba, cut(size, shards), cooling)
        white = cut(size, glints(shape, width)) & shrink(cut(size, shards), 2)
        rgba[white] = (*WHITE, 255)
        burst(rgba, 40 if index == 1 else 46, 0 if index == 1 else 9)
        if index == 2:
            paint(rgba, cut(size, ring_drops(45, 10, 2.8, 8, 5, lift=8)), (ORANGE, YELLOW))
    elif index == 3:
        paint(rgba, cut(size, pieces(SHAPE_A, 6.8, 0.95, 3)), cooling)
        paint(rgba, cut(size, ring_drops(27, 21, 7.4, 8, 7, 0.52)), (BROWN, ORANGE, YELLOW, WHITE))
        paint(rgba, cut(size, ring_drops(47, 10, 2.6, 8, 5, lift=14)), (ORANGE, YELLOW))
    elif index == 4:
        paint(rgba, cut(size, pieces(SHAPE_A, 5.6, 0.72, 4)), cooling)
        paint(rgba, cut(size, ring_drops(34, 17, 6.2, 9, 7, 0.52)), cooling)
        paint(rgba, cut(size, ring_drops(48, 8, 2.4, 8, 5, lift=16)), (BROWN, ORANGE))
    elif index == 5:
        paint(rgba, cut(size, pieces(SHAPE_A, 4.4, 0.5, 5)), (BROWN, ORANGE))
        paint(rgba, cut(size, ring_drops(38, 13, 4.8, 10, 7, 0.52)), (SOOT, BROWN, ORANGE))
    elif index == 6:
        paint(rgba, cut(size, pieces(SHAPE_A, 3.2, 0.34, 6)), (BROWN,))
        paint(rgba, cut(size, ring_drops(42, 10, 3.6, 10, 7, 0.52)), burnt)
    elif index == 7:
        paint(rgba, cut(size, pieces(SHAPE_A, 2.2, 0.2, 7)[::2]), (SOOT,))
        paint(rgba, cut(size, ring_drops(44, 7, 2.5, 10, 7, 0.52, 3)), (SOOT,))
    else:
        paint(rgba, cut(size, ring_drops(46, 5, 1.7, 10, 7, 0.52, 6)[::2]), (SOOT,))
    return Image.fromarray(rgba, "RGBA")


def icon_frame():
    size = (IS, IS)
    rgba = np.zeros((IS, IS, 4), dtype=np.uint8)
    burst = cut(size, [star(31, 48, 25, 12, 8, 11, 0.5)])
    body = cut(size, [[(30, 4), (47, 4), (39, 19), (50, 19), (30, 52), (31, 32), (18, 32)]])
    bits = cut(size, [drop(9, 35, math.radians(215), 9, 3.0), drop(54, 36, math.radians(-40), 9, 3.0),
                      drop(55, 24, math.radians(-60), 6, 2.0)])

    def solid(mask, base, shade, lit):
        rgba[grow(grow(mask))] = (*OUTLINE, 255)
        rgba[mask] = (*base, 255)
        rgba[mask & ~move(mask, -3, -2)] = (*shade, 255)              # shade at the bottom right
        rgba[mask & ~move(mask, 2, 2)] = (*lit, 255)                  # light from the top left

    solid(bits, YELLOW, ORANGE, YELLOW)
    solid(burst, ORANGE, BROWN, YELLOW)
    rgba[cut(size, [star(31, 48, 15, 8, 8, 11, 0.5)])] = (*YELLOW, 255)
    solid(body, YELLOW, ORANGE, WHITE)
    rgba[cut(size, [star(30, 49, 7, 4, 6, 3, 0.52)])] = (*WHITE, 255)
    return Image.fromarray(rgba, "RGBA")


def write_preview(preview_dir, sheet, icon):
    assets = os.path.join(OUT_DIR, "..", "..")
    pack = os.path.join(assets, "NotMy", *["Tiny Swords (Free Pack)"] * 2)
    explosion = Image.open(os.path.join(pack, "Particle FX", "Explosion_02.png")).convert("RGBA")
    contact = Image.new("RGBA", (sheet.width, sheet.height + 200 + 72), (92, 152, 112, 255))
    contact.alpha_composite(sheet)
    contact.alpha_composite(explosion.crop((0, 0, sheet.width, 192)), (0, sheet.height + 4))
    contact.paste((38, 43, 66, 255), (0, sheet.height + 200, sheet.width, contact.height))
    icons = [icon, Image.open(os.path.join(OUT_DIR, "FreezeIcon.png")).convert("RGBA")]
    icons += [Image.open(os.path.join(pack, "UI Elements", "UI Elements", "Icons", f"Icon_{i:02}.png")).convert("RGBA")
              for i in (1, 3, 4, 5, 6)]
    for i, image in enumerate(icons):
        contact.alpha_composite(image, (4 + i * 70, sheet.height + 204))
    os.makedirs(preview_dir, exist_ok=True)
    contact.save(os.path.join(preview_dir, "lightning_contact.png"))
    contact.crop((0, 0, 128 * 5, 224)).resize((128 * 15, 224 * 3), Image.NEAREST).save(
        os.path.join(preview_dir, "lightning_zoom.png"))
    contact.crop((0, sheet.height + 200, 500, contact.height)).resize((2000, 288), Image.NEAREST).save(
        os.path.join(preview_dir, "lightning_icons.png"))


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    icon = icon_frame()
    frames = [strike_frame(i) for i in range(STRIKE)]

    path = os.path.join(OUT_DIR, ICON)
    icon.save(path)
    write_icon_meta(path)

    sheet = Image.new("RGBA", (STRIKE * W, H), (0, 0, 0, 0))
    manifest = {ICON: {"guid": stable_guid(ICON)}, SHEET: {"guid": stable_guid(SHEET), "Strike": []}}
    sprites = []
    for i, image in enumerate(frames):
        sheet.paste(image, (i * W, 0))
        name = f"LightningStrike_{i}"
        sprites.append((name, stable_id(name), (i * W, 0, W, H), (0.5, (H - GROUND - 0.5) / H)))
        manifest[SHEET]["Strike"].append(stable_id(name))

    path = os.path.join(OUT_DIR, SHEET)
    sheet.save(path)
    write_meta(path, sprites, sheet.height)
    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        write_preview(preview_dir, sheet, icon)


if __name__ == "__main__":
    main()
