"""
Draws the spell aiming marker: a magic circle and a wand tapping an open book in its centre.

    python Tools/Ability/generate_spell_aim.py [preview_dir]

Writes to Assets/Sources/My/Abilities:
    SpellAim.png (+ .meta)    SpellAimRing      rune ring, its rim is RIM pixels from the centre
                              SpellAimStar      hexagram and the faint fill of the area, same frame as the ring
                              SpellAimCast_0..7 the wand swings down on the book, 64x64, looping
and Tools/Ability/spell_aim_manifest.json (guid + sprite ids, used to fill the prefab).
With preview_dir also writes a contact sheet and a GIF.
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
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spell_aim_manifest.json")
SHEET = "SpellAim.png"

S = 164                      # ring and star frame
RIM = 80.0                   # radius of the rim: the edge of the spell area
CW = 64                      # cast frame
CAST_FRAMES = 8

# The purples of the magic slot socket (Sock116Purple).
OUTLINE = (28, 35, 56)
DEEP = (74, 49, 112)
BAND = (52, 36, 92)
MID = (89, 61, 129)
PURPLE = (125, 90, 168)
LIGHT = (176, 140, 224)
PALE = (226, 206, 255)
WHITE = (255, 250, 255)

PAGE = (247, 236, 205)
PAGE_SHADE = (214, 194, 160)
INK = (122, 100, 110)
WOOD = (150, 96, 58)
WOOD_DARK = (104, 62, 44)
GOLD = (250, 204, 76)

RUNES = (
    ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    ("..#..", ".###.", "#.#.#", "..#..", "..#..", "..#..", "..#.."),
    ("###..", "#.#..", "###..", "#....", "#.##.", "#..#.", "#.##."),
    ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    (".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."),
    ("..#..", ".#.#.", "#...#", "#.#.#", "#...#", ".#.#.", "..#.."),
)


def outlined(rgba):
    """One pixel dark outline around everything opaque."""
    solid = rgba[..., 3] == 255
    edge = grow(solid) & ~solid
    rgba[edge] = (*OUTLINE, 255)
    return rgba


def polar():
    xs, ys = grid(S, S)
    c = (S - 1) / 2.0
    dx, dy = xs - c, ys - c
    return dx, dy, np.sqrt(dx ** 2 + dy ** 2), np.arctan2(dy, dx)


def ring_frame():
    dx, dy, r, ang = polar()
    rgba = np.zeros((S, S, 4), dtype=np.uint8)

    rgba[(r <= RIM) & (r >= RIM - 15)] = (*BAND, 215)                 # rune band
    outer = (r <= RIM) & (r > RIM - 3.2)
    inner = (r < RIM - 12) & (r >= RIM - 15)
    lit = dx + dy < 0                                                 # light from the top left
    rgba[outer] = (*PURPLE, 255)
    rgba[outer & lit] = (*LIGHT, 255)
    rgba[outer & (r > RIM - 1.2) & lit] = (*PALE, 255)
    rgba[inner] = (*MID, 255)
    rgba[inner & lit] = (*PURPLE, 255)

    # runes: bitmaps bent around the band, a dot between each pair
    mid = RIM - 7.6
    count = 12
    for i in range(count):
        a = 2.0 * math.pi * i / count
        da = (ang - a + math.pi) % (2.0 * math.pi) - math.pi
        col = np.floor(da * mid + 2.5).astype(np.int32)
        row = np.floor(RIM - 4.0 - r).astype(np.int32)
        glyph = np.array([[ch == "#" for ch in line] for line in RUNES[i % len(RUNES)]])
        ok = (col >= 0) & (col < 5) & (row >= 0) & (row < 7)
        hit = np.zeros_like(ok)
        hit[ok] = glyph[row[ok], col[ok]]
        rgba[hit] = (*PALE, 255)

        b = a + math.pi / count
        db = (ang - b + math.pi) % (2.0 * math.pi) - math.pi
        rgba[(np.abs(db * mid) < 1.1) & (np.abs(r - mid) < 1.1)] = (*LIGHT, 255)

    rgba = outlined(rgba)
    return Image.fromarray(rgba, "RGBA")


def segment_distance(dx, dy, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = np.clip(((dx - ax) * vx + (dy - ay) * vy) / (vx * vx + vy * vy), 0.0, 1.0)
    return np.sqrt((dx - ax - t * vx) ** 2 + (dy - ay - t * vy) ** 2)


def star_frame():
    dx, dy, r, ang = polar()
    rgba = np.zeros((S, S, 4), dtype=np.uint8)
    rgba[r < RIM - 14] = (*PURPLE, 46)                                # faint fill of the area

    tip = RIM - 19.0
    points = [(tip * math.cos(math.radians(a)), tip * math.sin(math.radians(a))) for a in range(-90, 270, 60)]
    lines = np.zeros((S, S), dtype=bool)
    for start in (0, 1):
        tri = points[start::2]
        for k in range(3):
            (ax, ay), (bx, by) = tri[k], tri[(k + 1) % 3]
            lines |= segment_distance(dx, dy, ax, ay, bx, by) < 1.25
    lines |= np.abs(r - 27.0) < 1.25                                  # circle around the book
    rgba[lines] = (*PURPLE, 255)
    rgba[lines & (dx + dy < 0)] = (*LIGHT, 255)

    for px, py in points:                                             # a gem on every tip
        d = np.abs(dx - px) + np.abs(dy - py)
        rgba[d < 4.2] = (*LIGHT, 255)
        rgba[d < 2.2] = (*WHITE, 255)

    rgba = outlined(rgba)
    return Image.fromarray(rgba, "RGBA")


# wand angle (degrees, from the handle to the tip), spark age (None = no sparks)
CAST = (
    (186, None),
    (208, None),
    (214, None),
    (172, None),
    (131, 0),
    (136, 1),
    (148, 2),
    (166, 3),
)
HANDLE = (57.0, 21.0)
WAND = 29.0


def sparkle(draw, x, y, size, colour):
    x, y = int(round(x)), int(round(y))
    draw.line((x - size, y, x + size, y), fill=colour)
    draw.line((x, y - size, x, y + size), fill=colour)


def cast_frame(index):
    angle, age = CAST[index]
    image = Image.new("RGBA", (CW, CW), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    # open book seen from above: the spine is low, the outer edges are raised
    press = 1 if age == 0 else 0                                      # the page dips under the hit
    spine_top, spine_bottom = (30, 39 + press), (30, 55 + press)
    left_top, left_bottom = (7, 34), (7, 49)
    right_top, right_bottom = (53, 34 + press), (53, 49 + press)
    cover = [(5, 35), (30, 42 + press), (55, 35 + press), (55, 52 + press), (30, 59 + press), (5, 52)]
    draw.polygon(cover, fill=(*MID, 255))
    draw.line((5, 52, 30, 59 + press, 55, 52 + press), fill=(*DEEP, 255), width=2)
    draw.polygon([left_top, spine_top, spine_bottom, left_bottom], fill=(*PAGE_SHADE, 255))
    draw.polygon([spine_top, right_top, right_bottom, spine_bottom], fill=(*PAGE, 255))
    draw.line((*spine_top, *spine_bottom), fill=(*INK, 255))
    for k in range(3):                                                # lines of text
        y = 40 + k * 4
        draw.line((11, y - 3, 26, y + 1), fill=(*INK, 255))
        draw.line((34, y + 1 + press, 49, y - 3 + press), fill=(*INK, 255))

    # wand: wooden stick, golden cap, a star on the tip
    a = math.radians(angle)
    hx, hy = HANDLE
    tx, ty = hx + WAND * math.cos(a), hy + WAND * math.sin(a)
    draw.line((hx, hy, tx, ty), fill=(*WOOD, 255), width=4)
    draw.line((hx, hy + 1, (hx + tx) / 2, (hy + ty) / 2 + 1), fill=(*WOOD_DARK, 255), width=1)
    cx, cy = hx + (WAND - 5) * math.cos(a), hy + (WAND - 5) * math.sin(a)
    draw.line((cx, cy, tx, ty), fill=(*GOLD, 255), width=4)
    draw.ellipse((hx - 3, hy - 3, hx + 3, hy + 3), fill=(*WOOD_DARK, 255))
    sparkle(draw, tx, ty, 3, (*WHITE, 255))

    if age is not None:
        px, py = tx, ty if age == 0 else HANDLE[1] + WAND * math.sin(math.radians(CAST[4][0]))
        px = px if age == 0 else HANDLE[0] + WAND * math.cos(math.radians(CAST[4][0]))
        if age == 0:                                                  # flash of the hit
            draw.ellipse((px - 6, py - 6, px + 6, py + 6), fill=(*PALE, 255))
            draw.ellipse((px - 3, py - 3, px + 3, py + 3), fill=(*WHITE, 255))
            sparkle(draw, px, py, 9, (*WHITE, 255))
        # stars fly up and out of the page
        rng = np.random.RandomState(7)
        for _ in range(7):
            direction = math.radians(rng.uniform(200, 340))
            speed = rng.uniform(5.0, 8.0)
            dist = speed * (age + 0.6)
            x = px + dist * math.cos(direction)
            y = py + dist * math.sin(direction) + 0.5 * age * age
            size = (4, 3, 3, 2)[age]
            colour = (WHITE, PALE, LIGHT, PURPLE)[age] if rng.rand() < 0.6 else (GOLD, GOLD, GOLD, WOOD)[age]
            sparkle(draw, x, y, size, (*colour, 255))

    rgba = outlined(np.array(image))
    return Image.fromarray(rgba, "RGBA")


def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    os.makedirs(OUT_DIR, exist_ok=True)

    sheet = Image.new("RGBA", (CAST_FRAMES * CW, S + CW), (0, 0, 0, 0))
    sprites = []
    manifest = {SHEET: {"guid": stable_guid(SHEET), "Cast": []}}
    entry = manifest[SHEET]

    ring, star = ring_frame(), star_frame()
    for i, (name, image) in enumerate((("SpellAimRing", ring), ("SpellAimStar", star))):
        sheet.paste(image, (i * S, 0))
        sprites.append((name, stable_id(name), (i * S, 0, S, S), (0.5, 0.5)))
        entry[name] = stable_id(name)

    casts = [cast_frame(i) for i in range(CAST_FRAMES)]
    for i, image in enumerate(casts):
        sheet.paste(image, (i * CW, S))
        name = f"SpellAimCast_{i}"
        sprites.append((name, stable_id(name), (i * CW, S, CW, CW), (0.5, 0.5)))
        entry["Cast"].append(stable_id(name))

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
        contact = Image.new("RGBA", sheet.size, grass)
        contact.alpha_composite(sheet)
        contact.resize((contact.width * 3, contact.height * 3), Image.NEAREST).save(
            os.path.join(preview_dir, "spell_aim_contact.png"))

        gif = []
        steps = CAST_FRAMES * 3
        for i in range(steps):
            canvas = Image.new("RGBA", (S, S), grass)
            canvas.alpha_composite(star.rotate(-i * 2.5, Image.BICUBIC))
            canvas.alpha_composite(ring.rotate(i * 1.5, Image.BICUBIC))
            canvas.alpha_composite(casts[i % CAST_FRAMES], ((S - CW) // 2, (S - CW) // 2))
            gif.append(canvas.convert("RGB").resize((S * 3, S * 3), Image.NEAREST))
        gif[0].save(os.path.join(preview_dir, "spell_aim.gif"), save_all=True, append_images=gif[1:],
                    duration=100, loop=0)
        gif[4].save(os.path.join(preview_dir, "spell_aim_hit.png"))


if __name__ == "__main__":
    main()
