"""
Builds the first drawing of the second mage tower (the church's third level) from that of the first one.

    python Tools/TownMage/generate_mage_tower_level.py [preview_dir]

Writes MonasteryMageTower_Lvl2.png with its .meta.txt next to the source, in Tools/Repaint/source; the game shows what
Tools/Repaint paints from it (repaint.py key, compose, install).
Canvas, height and import settings are the source's: a taller tower would go under the town's resource bar,
and the building does not move when it is upgraded.
The guid is derived from the name, so a re-run keeps every reference valid.
With preview_dir also writes an enlarged sheet: the source and the result.
"""
import hashlib
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SOURCE = os.path.join(ROOT, "Tools", "Repaint", "source", "My", "Town", "MonasteryMageTower.png")
NAME = "MonasteryMageTower_Lvl2"

INK = (22, 28, 46, 255)
GOLD = ((255, 236, 150, 255), (232, 180, 72, 255), (160, 104, 48, 255))
CRYSTAL = ((250, 232, 255, 255), (206, 132, 246, 255), (126, 72, 190, 255))
RUNE = ((196, 128, 240), (112, 56, 172))  # glow, line

ROOF_RIGHT = 112  # the roof hangs over, the church is lower
ROOF_BOTTOM = 139
AXIS = 64


def glow(img, x, y, radius, color, strength):
    """Light on what is already drawn; the transparent background stays clean."""
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    k = np.clip(1 - np.hypot(xx - x, yy - y) / radius, 0, 1) ** 1.6 * strength
    k = (k * (a[..., 3] > 200))[..., None]
    a[..., :3] = a[..., :3] * (1 - k) + np.array(color[:3], np.float32) * k
    img.paste(Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA"))


def outlined(img, draw_fn, width=2):
    layer = Image.new("RGBA", img.size)
    draw_fn(ImageDraw.Draw(layer))
    grown = np.asarray(layer)[..., 3] > 0
    for _ in range(width):
        g = grown.copy()
        g[1:] |= grown[:-1]
        g[:-1] |= grown[1:]
        g[:, 1:] |= grown[:, :-1]
        g[:, :-1] |= grown[:, 1:]
        grown = g
    ink = np.zeros((img.height, img.width, 4), np.uint8)
    ink[grown] = INK
    img.alpha_composite(Image.fromarray(ink, "RGBA"))
    img.alpha_composite(layer)


def recolor_roof(img):
    a = np.asarray(img).copy()
    part = a[:ROOF_BOTTOM, :ROOF_RIGHT]
    for old, new in (
            ((112, 137, 159), (190, 142, 222)),
            ((84, 102, 126), (138, 92, 178)),
            ((65, 62, 82), (88, 58, 126))):
        part[(part[..., :3] == old).all(-1) & (part[..., 3] == 255)] = new + (255,)
    return Image.fromarray(a, "RGBA")


def trim(img):
    """A gold rim along the lower edge of the roof."""
    a = np.asarray(img).copy()
    for x in range(20, ROOF_RIGHT):
        column = a[118:ROOF_BOTTOM + 1, x]
        tiles = np.nonzero((column[:, 2] > column[:, 1] + 20) & (column[:, 2] > 100) & (column[:, 3] == 255))[0]
        if len(tiles) == 0:
            continue
        bottom = 118 + tiles[-1]
        light, body, shade = GOLD
        tone = light if x < 50 else body if x < 80 else shade
        a[bottom - 3:bottom + 1, x] = tone
        a[bottom - 4, x] = INK
        a[bottom, x] = body if x < 50 else shade
    return Image.fromarray(a, "RGBA")


def crystal(img):
    """A floating gem in a gold cup instead of the ball on the spire."""
    a = np.asarray(img).copy()
    a[:43, :ROOF_RIGHT] = 0
    img = Image.fromarray(a, "RGBA")
    light, body, shade = CRYSTAL

    def cup(d):
        d.polygon([(AXIS - 2, 44), (AXIS + 2, 44), (AXIS + 2, 37), (AXIS + 7, 30), (AXIS + 3, 33),
                   (AXIS - 3, 33), (AXIS - 7, 30), (AXIS - 2, 37)], fill=GOLD[1])
        d.line([(AXIS - 2, 43), (AXIS - 2, 37), (AXIS - 7, 30)], fill=GOLD[0])
        d.line([(AXIS + 2, 43), (AXIS + 2, 37), (AXIS + 7, 30)], fill=GOLD[2])

    def gem(d):
        d.polygon([(AXIS, 4), (AXIS + 7, 14), (AXIS + 5, 24), (AXIS, 31), (AXIS - 5, 24), (AXIS - 7, 14)], fill=body)
        d.polygon([(AXIS, 4), (AXIS + 7, 14), (AXIS + 5, 24), (AXIS, 31), (AXIS + 2, 15)], fill=shade)
        d.polygon([(AXIS, 4), (AXIS - 7, 14), (AXIS - 2, 15)], fill=light)
        d.line([(AXIS - 4, 17), (AXIS - 3, 23)], fill=light)

    outlined(img, cup)
    outlined(img, gem)
    return img


def shard(img, x, y, w, h):
    """A small crystal floating beside the roof."""
    light, body, shade = CRYSTAL

    def draw(d):
        d.polygon([(x, y - h), (x + w, y), (x, y + h), (x - w, y)], fill=body)
        d.polygon([(x, y - h), (x + w, y), (x, y + h)], fill=shade)
        d.polygon([(x, y - h), (x - w, y), (x - 1, y)], fill=light)

    outlined(img, draw)


def gild(img):
    """Gold on the frame of the top floor, on the balcony and on the band around the foot."""
    a = np.asarray(img).copy()
    for top, bottom, left, right, tones in (
            (ROOF_BOTTOM, 178, 30, 98, (((75, 89, 90), 1), ((51, 61, 65), 2), ((97, 91, 89), 2))),
            (376, 394, 25, 91, (((84, 102, 126), 1), ((65, 62, 82), 2)))):
        part = a[top:bottom, left:right]
        for old, tone in tones:
            part[(part[..., :3] == old).all(-1) & (part[..., 3] == 255)] = GOLD[tone]
    return Image.fromarray(a, "RGBA")


def light_windows(img):
    """Warm magic light in the tower's windows."""
    a = np.asarray(img).copy()
    part = a[ROOF_BOTTOM:, :92]
    glass = (part[..., :3] == (138, 190, 198)).all(-1)
    shine = (part[..., :3] == (180, 245, 191)).all(-1)
    part[glass] = (226, 164, 250, 255)
    part[shine] = (255, 244, 255, 255)
    img = Image.fromarray(a, "RGBA")
    return img


def rune(img, x, y, shape):
    glow(img, x, y, 10, RUNE[0], 0.6)
    px = img.load()
    for dx, dy in shape:
        px[x + dx, y + dy] = RUNE[1] + (255,)


RING = [(0, -4), (-1, -3), (1, -3), (-2, -2), (2, -2), (-3, -1), (3, -1), (-3, 0), (3, 0), (-3, 1), (3, 1),
        (-2, 2), (2, 2), (-1, 3), (1, 3), (0, 4), (0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)]
FORK = [(0, d) for d in range(-4, 5)] + [(-3, -4), (-3, -3), (-2, -2), (-1, -1), (3, -4), (3, -3), (2, -2), (1, -1)]


def build(src):
    img = recolor_roof(src)
    img = trim(img)
    img = gild(img)
    img = crystal(img)
    # Inside the source's outline: the town blocks walking by the sprite's width.
    shard(img, 32, 66, 5, 9)
    shard(img, 98, 58, 5, 9)
    img = light_windows(img)
    for x, y, shape in RUNES:
        rune(img, x, y, shape)
    return img


RUNES = ((45, 238, FORK), (79, 236, RING), (43, 300, RING), (80, 298, FORK))


def save(img, src):
    path = os.path.join(os.path.dirname(SOURCE), NAME + ".png")
    img.save(path)
    guid = hashlib.md5(("Project2026/TownMage/" + NAME).encode()).hexdigest()
    with open(SOURCE + ".meta.txt", encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"^guid: \w+", "guid: " + guid, text, count=1, flags=re.M)
    text = text.replace("MonasteryMageTower_0", NAME + "_0")
    with open(path + ".meta.txt", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(NAME, img.size, guid)


def main():
    src = Image.open(SOURCE).convert("RGBA")
    img = build(src)
    save(img, src)

    if len(sys.argv) > 1:
        sheet = Image.new("RGBA", (src.width + img.width, img.height), (90, 140, 90, 255))
        sheet.alpha_composite(src, (0, img.height - src.height))
        sheet.alpha_composite(img, (src.width, 0))
        sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(
            os.path.join(sys.argv[1], "mage_tower_levels.png"))


if __name__ == "__main__":
    main()
