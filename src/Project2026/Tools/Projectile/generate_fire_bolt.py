"""
Draws the fire bolts and their flight trail in the style of the towers (100 PPU pixel art, dark outline, flat bands).

    python Tools/Projectile/generate_fire_bolt.py [preview_dir]

Writes to Assets/Sources/My/Projectiles/Bolts:
    FireBolt_Anim.png (+ .meta)    3 rows (FireBolt, FireBolt2, FireBolt2.1) x 6 looping frames of 48x32,
                                   the bolt flies towards +X, the pivot is the centre of its head
    FireBoltTrail.png (+ .meta)    8 frames of 16x16 (flame puff -> ember -> smoke) and a spark
and Tools/Projectile/fire_bolt_manifest.json (guid + sprite ids, used to fill the configs and prefabs).
With preview_dir also writes a contact sheet and a GIF.

Ids and guids are derived from names, so a re-run keeps every reference valid.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose FireBolt FireBoltTrail
    python Tools/Repaint/repaint.py install FireBolt FireBoltTrail
"""
import hashlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Projectiles", "Bolts")
# settings of the fire tower's sheet from before Tools/Repaint: 100 pixels per unit, no mipmaps
META_TEMPLATE = os.path.join(ROOT, "Tools", "Repaint", "source", "My", "Towers", "FireTower", "FireTowerLvl1_Anim.png.meta.txt")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fire_bolt_manifest.json")

FW, FH = 48, 32              # bolt frame
HX, HY = 35.5, 15.5          # head centre inside a frame
FRAMES = 6
TW = 16                      # trail frame
TRAIL_FRAMES = 8

# Picked from the crystals of the fire towers.
OUTLINE = (74, 20, 22)
DEEP = (160, 35, 20)
RED = (216, 47, 10)
ORANGE = (250, 111, 11)
AMBER = (245, 150, 22)
YELLOW = (247, 196, 58)
WHITE_HOT = (255, 244, 190)
ROCK_DARK = (45, 28, 33)
ROCK = (70, 44, 42)
ROCK_LIGHT = (104, 64, 52)
SMOKE_DARK = (58, 46, 50)
SMOKE = (96, 84, 88)

# radius of the head, length of the tail, flame bands (threshold of heat -> colour), hot spot shift
BOLTS = {
    "FireBolt": dict(radius=5.6, tail=17.0, wave=1.4, lobes=0.34, rock=False,
                     bands=((0.0, RED), (0.30, ORANGE), (0.56, AMBER), (0.78, YELLOW))),
    "FireBolt2": dict(radius=6.6, tail=27.0, wave=2.0, lobes=0.38, rock=False,
                      bands=((0.0, RED), (0.24, ORANGE), (0.44, AMBER), (0.62, YELLOW), (0.84, WHITE_HOT))),
    "FireBolt2.1": dict(radius=8.8, tail=22.0, wave=2.2, lobes=0.5, rock=True,
                        bands=((0.0, RED), (0.16, ORANGE), (0.40, AMBER), (0.80, YELLOW))),
}


# ---------------------------------------------------------------- drawing

def grid(w, h):
    ys, xs = np.mgrid[0:h, 0:w]
    return xs.astype(np.float32), ys.astype(np.float32)


def grow(mask):
    """4-neighbour dilation by one pixel."""
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def paint(heat, bands, outline=OUTLINE):
    """Flat colour bands over heat > 0 with a one pixel outline around them."""
    h, w = heat.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    body = heat > 0
    rgba[grow(body)] = (*outline, 255)
    for threshold, colour in bands:
        rgba[heat > threshold] = (*colour, 255)
    return rgba


def flame_heat(xs, ys, t, radius, tail, wave, lobes):
    """1 in the hot centre of the head, 0 on the edge of the flame. t in [0, 1) loops."""
    tau = 2.0 * math.pi
    dx, dy = xs - HX, ys - HY

    # the head breathes a little
    r = radius * (1.0 + 0.04 * math.sin(tau * t))
    head = 1.0 - np.sqrt((dx * 0.94) ** 2 + dy ** 2) / r

    # the tail: a tapered tongue whose centre line and edges wave backwards
    u = np.clip(-dx / tail, 0.0, 1.0)
    centre = wave * u * np.sin(tau * (1.6 * u - t)) + 0.5 * wave * u * np.sin(tau * (3.1 * u - 2.0 * t) + 1.3)
    width = r * (1.0 - u) ** 1.15
    ramp = np.clip((u - 0.12) * 3.0, 0.0, 1.0)                   # no pinch right behind the head
    up = width * (1.0 + lobes * np.sin(tau * (2.4 * u - t) + 0.6) * ramp)
    down = width * (1.0 + lobes * np.sin(tau * (2.0 * u - t) + 3.4) * ramp)
    off = dy - centre
    half = np.where(off < 0, up, down)
    tongue = np.where((dx <= 0) & (-dx < tail), 1.0 - np.abs(off) / np.maximum(half, 0.35), -1.0)
    tongue = np.minimum(tongue, 1.0) * (1.0 - 0.72 * u)          # the tail cools towards its tip

    return np.maximum(head, tongue)


def flecks(rgba, t, radius, tail, seed):
    """Loose flame pixels that fall behind the bolt."""
    rng = np.random.RandomState(seed)
    for _ in range(5):
        phase, side, speed = rng.rand(), rng.uniform(-1.0, 1.0), rng.randint(1, 3)
        p = (phase + t * speed) % 1.0
        x = int(round(HX - radius * 0.6 - p * (tail + 2.0)))
        y = int(round(HY + side * (radius + 1.5) * (0.55 + 0.45 * p)))
        if p > 0.9 or not (0 <= x < FW and 0 <= y < FH) or rgba[y, x, 3]:
            continue
        rgba[y, x] = (*(YELLOW if p < 0.3 else ORANGE if p < 0.65 else RED), 255)


def rock_layer(xs, ys, t, radius):
    """Molten rock of the heavy bolt: an angular basalt chunk with glowing cracks."""
    dx, dy = xs - HX, ys - HY
    ang = np.arctan2(dy, dx)
    # angular silhouette: the radius snaps between a few facets
    facets = 0.80 + 0.10 * np.cos(3.0 * ang + 0.5) + 0.06 * np.cos(5.0 * ang - 1.1)
    rr = np.sqrt((dx - 1.0) ** 2 + dy ** 2) / (radius * 0.70 * facets)
    inside = rr < 1.0

    rgba = np.zeros((*xs.shape, 4), dtype=np.uint8)
    rgba[grow(inside)] = (*OUTLINE, 255)
    rgba[inside] = (*ROCK, 255)
    rgba[inside & (dy - 0.5 * dx > 1.2)] = (*ROCK_DARK, 255)             # shade away from the flight
    rgba[inside & (dy + 0.3 * dx < -1.6) & (rr < 0.86)] = (*ROCK_LIGHT, 255)

    # cracks: three veins from an off-centre knot, pulsing
    pulse = 0.5 + 0.5 * math.sin(2.0 * math.pi * t)
    knot = np.array([0.6, 0.4])
    for a in (0.45, 2.5, 4.3):
        d = np.array([math.cos(a), math.sin(a)])
        px, py = dx - knot[0], dy - knot[1]
        along = px * d[0] + py * d[1]
        across = np.abs(-px * d[1] + py * d[0] + 0.7 * np.sin(along * 1.1 + a))
        vein = inside & (along > -0.3) & (across < 0.62)
        rgba[vein] = (*ORANGE, 255)
        rgba[vein & (along < 2.6 + 1.4 * pulse)] = (*YELLOW, 255)
    core = inside & (np.sqrt((dx - knot[0]) ** 2 + (dy - knot[1]) ** 2) < 1.1 + 0.5 * pulse)
    rgba[core] = (*WHITE_HOT, 255)
    return rgba


def bolt_frame(name, index):
    p = BOLTS[name]
    t = index / FRAMES
    xs, ys = grid(FW, FH)
    heat = flame_heat(xs, ys, t, p["radius"], p["tail"], p["wave"], p["lobes"])
    rgba = paint(heat, p["bands"])
    if p["rock"]:
        rock = rock_layer(xs, ys, t, p["radius"])
        mask = rock[..., 3] > 0
        rgba[mask] = rock[mask]
    flecks(rgba, t, p["radius"], p["tail"], seed=sum(map(ord, name)))
    return Image.fromarray(rgba, "RGBA")


# the puff of the trail while it burns, frame by frame: threshold of heat -> colour
BURNING = (((0.0, ORANGE), (0.32, AMBER), (0.6, YELLOW)),
           ((0.0, ORANGE), (0.32, AMBER), (0.6, YELLOW)),
           ((0.0, RED), (0.3, ORANGE), (0.62, AMBER)),
           ((0.0, DEEP), (0.3, RED), (0.62, ORANGE)),
           ((0.0, SMOKE_DARK), (0.34, DEEP), (0.7, RED)))


def trail_frame(index, burning=BURNING, smoke=(SMOKE_DARK, SMOKE), outline=OUTLINE):
    """Flame puff that shrinks, chars and ends as a wisp of smoke."""
    xs, ys = grid(TW, TW)
    c = (TW - 1) / 2.0
    dx, dy = xs - c, ys - c
    k = index / (TRAIL_FRAMES - 1)
    radius = 5.4 - 3.4 * k
    ang = np.arctan2(dy, dx)
    # a lumpy puff; the lumps drift so the frames do not look like one scaled blob
    lump = 1.0 + 0.16 * np.cos(3.0 * ang + 1.7 * index) + 0.08 * np.cos(5.0 * ang - 0.9 * index)
    heat = 1.0 - np.sqrt(dx ** 2 + dy ** 2) / (radius * lump)
    heat = heat + 0.12 * (dx - dy) / radius * (heat > 0)             # hot spot off centre

    if index < len(burning):
        return Image.fromarray(paint(heat, burning[index], outline), "RGBA")
    rgba = paint(heat, ((0.0, smoke[0]), (0.4, smoke[1])), outline=smoke[0])
    alpha = {5: 215, 6: 150, 7: 85}[index]
    rgba[..., 3] = (rgba[..., 3].astype(np.float32) * alpha / 255.0).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def spark_frame(rim=ORANGE, core=WHITE_HOT):
    rgba = np.zeros((TW, TW, 4), dtype=np.uint8)
    c = TW // 2
    for x, y in ((c, c - 1), (c - 1, c), (c + 1, c), (c, c + 1)):
        rgba[y, x] = (*rim, 255)
    rgba[c, c] = (*core, 255)
    return Image.fromarray(rgba, "RGBA")


# ---------------------------------------------------------------- unity meta

def stable_guid(name):
    return hashlib.md5(("Project2026/Projectile/" + name).encode()).hexdigest()


def stable_id(name):
    return int(hashlib.md5(name.encode()).hexdigest()[:15], 16) + 1000   # positive, fits in int64


def write_meta(sheet_path, sprites, sheet_h):
    """sprites: (name, id, (x, y, w, h) from the top-left, (pivot_x, pivot_y))."""
    with open(META_TEMPLATE, encoding="utf-8") as f:
        text = f.read()

    def cut(text, start, end, replacement):
        a = text.index(start)
        b = text.index(end, a)
        return text[:a] + replacement + text[b:]

    name = os.path.basename(sheet_path)
    table = "  internalIDToNameTable:\n" + "".join(
        f"  - first:\n      213: {sid}\n    second: {sname}\n" for sname, sid, _, _ in sprites)
    text = cut(text, "  internalIDToNameTable:", "  externalObjects:", table)
    text = cut(text, "guid: ", "\n", "guid: " + stable_guid(name))
    assert "  spriteMode: 2\n" in text

    sheet = "  spriteSheet:\n    serializedVersion: 2\n    sprites:\n"
    for sname, sid, (x, y, w, h), (px, py) in sprites:
        sheet += (
            "    - serializedVersion: 2\n"
            f"      name: {sname}\n"
            "      rect:\n"
            "        serializedVersion: 2\n"
            f"        x: {x}\n"
            f"        y: {sheet_h - y - h}\n"
            f"        width: {w}\n"
            f"        height: {h}\n"
            "      alignment: 9\n"
            f"      pivot: {{x: {px:.6g}, y: {py:.6g}}}\n"
            "      border: {x: 0, y: 0, z: 0, w: 0}\n"
            "      customData: \n"
            "      outline: []\n"
            "      physicsShape: []\n"
            "      tessellationDetail: -1\n"
            "      bones: []\n"
            f"      spriteID: {hashlib.md5(sname.encode()).hexdigest()}\n"
            f"      internalID: {sid}\n"
            "      vertices: []\n"
            "      indices: \n"
            "      edges: []\n"
            "      weights: []\n")
    sheet += (
        "    outline: []\n"
        "    customData: \n"
        "    physicsShape: []\n"
        "    bones: []\n"
        f"    spriteID: {hashlib.md5(name.encode()).hexdigest()}\n"
        "    internalID: 0\n"
        "    vertices: []\n"
        "    indices: \n"
        "    edges: []\n"
        "    weights: []\n"
        "    secondaryTextures: []\n"
        "    spriteCustomMetadata:\n"
        "      entries: []\n"
        "    nameFileIdTable:\n"
        + "".join(f"      {sname}: {sid}\n" for sname, sid, _, _ in sprites))
    text = cut(text, "  spriteSheet:", "  mipmapLimitGroupName:", sheet)

    with open(sheet_path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- main

def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    manifest = {}

    # bolts
    sheet = Image.new("RGBA", (FRAMES * FW, len(BOLTS) * FH), (0, 0, 0, 0))
    sprites = []
    bolt_frames = {}
    pivot = ((HX + 0.5) / FW, (FH - HY - 0.5) / FH)
    manifest["FireBolt_Anim.png"] = entry = {"guid": stable_guid("FireBolt_Anim.png")}
    for row, name in enumerate(BOLTS):
        for i in range(FRAMES):
            image = bolt_frame(name, i)
            bolt_frames.setdefault(name, []).append(image)
            sheet.paste(image, (i * FW, row * FH))
            sprite_name = f"{name}_Fly_{i}"
            sprites.append((sprite_name, stable_id(sprite_name), (i * FW, row * FH, FW, FH), pivot))
            entry.setdefault(name, []).append(stable_id(sprite_name))
    path = os.path.join(OUT_DIR, "FireBolt_Anim.png")
    sheet.save(path)
    write_meta(path, sprites, sheet.height)
    bolt_sheet = sheet

    # trail
    sheet = Image.new("RGBA", ((TRAIL_FRAMES + 1) * TW, TW), (0, 0, 0, 0))
    sprites = []
    manifest["FireBoltTrail.png"] = entry = {"guid": stable_guid("FireBoltTrail.png"), "Trail": []}
    for i in range(TRAIL_FRAMES):
        sheet.paste(trail_frame(i), (i * TW, 0))
        sprite_name = f"FireBoltTrail_{i}"
        sprites.append((sprite_name, stable_id(sprite_name), (i * TW, 0, TW, TW), (0.5, 0.5)))
        entry["Trail"].append(stable_id(sprite_name))
    sheet.paste(spark_frame(), (TRAIL_FRAMES * TW, 0))
    sprites.append(("FireBoltSpark", stable_id("FireBoltSpark"), (TRAIL_FRAMES * TW, 0, TW, TW), (0.5, 0.5)))
    entry["Spark"] = stable_id("FireBoltSpark")
    path = os.path.join(OUT_DIR, "FireBoltTrail.png")
    sheet.save(path)
    write_meta(path, sprites, sheet.height)

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print("written", OUT_DIR)

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        grass = (92, 122, 72, 255)
        contact = Image.new("RGBA", (bolt_sheet.width, bolt_sheet.height + TW + 4), grass)
        contact.alpha_composite(bolt_sheet)
        contact.alpha_composite(sheet, (0, bolt_sheet.height + 2))
        contact.resize((contact.width * 5, contact.height * 5), Image.NEAREST).save(
            os.path.join(preview_dir, "fire_bolt_contact.png"))

        gif = []
        for i in range(FRAMES):
            canvas = Image.new("RGBA", (FW, FH * len(BOLTS)), grass)
            for row, name in enumerate(BOLTS):
                canvas.alpha_composite(bolt_frames[name][i], (0, row * FH))
            gif.append(canvas.convert("RGB").resize((FW * 6, FH * len(BOLTS) * 6), Image.NEAREST))
        gif[0].save(os.path.join(preview_dir, "fire_bolt.gif"), save_all=True, append_images=gif[1:],
                    duration=83, loop=0)


if __name__ == "__main__":
    main()
