"""
Builds the level 2 and 3 sprites of the town's mines and sawmill from their level 1 sprites.

    python Tools/TownMines/generate_mine_levels.py [preview_dir]

For every source sprite writes next to it <name>_Lvl2.png and <name>_Lvl3.png with their .meta files.
Canvas, foot line and import settings are the source's, so the building does not move when it is upgraded.
Guids are derived from names, so a re-run keeps every reference valid.
With preview_dir also writes an enlarged contact sheet.
"""
import hashlib
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MY = os.path.join(ROOT, "Assets", "Sources", "My")

GOLD = os.path.join(MY, "GoldMine", "GoldMine_Active.png")
STONE = os.path.join(MY, "Town", "RuneStoneMine.png")
CRYSTAL = os.path.join(MY, "Town", "CrystalMine.png")
SAWMILL = os.path.join(MY, "Town", "Sawmill.png")

INK = (24, 26, 44, 255)
WOOD = ((176, 116, 68, 255), (118, 72, 48, 255))
IRON = ((168, 176, 190, 255), (96, 104, 124, 255))
BRASS = ((248, 214, 96, 255), (186, 128, 48, 255))

# light, body, shade
GOLD_ORE = ((255, 250, 190, 255), (246, 214, 62, 255), (178, 116, 40, 255))
CRYSTAL_ORE = ((226, 252, 255, 255), (92, 208, 244, 255), (56, 152, 214, 255))
RUNE_BLUE = ((206, 246, 255, 255), (84, 186, 240, 255), (48, 92, 176, 255))
RUNE_VIOLET = ((246, 214, 255, 255), (196, 104, 236, 255), (108, 56, 168, 255))
ROCK = ((172, 174, 186, 255), (118, 120, 136, 255), (74, 76, 94, 255))


# ---------------------------------------------------------------- drawing

def load(path):
    return Image.open(path).convert("RGBA")


def glow(img, x, y, radius, color, strength):
    """Light on what is already drawn; the transparent background stays clean."""
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    k = np.clip(1 - np.hypot(xx - x, yy - y) / radius, 0, 1) ** 1.6 * strength
    k = (k * (a[..., 3] > 200))[..., None]
    a[..., :3] = a[..., :3] * (1 - k) + np.array(color[:3], np.float32) * k
    img.paste(Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA"))


def outlined(img, draw_fn):
    """Draws on a clean layer, adds a 1px ink outline and puts it on the image."""
    layer = Image.new("RGBA", img.size)
    draw_fn(ImageDraw.Draw(layer))
    alpha = np.asarray(layer)[..., 3] > 0
    grown = alpha.copy()
    grown[1:] |= alpha[:-1]
    grown[:-1] |= alpha[1:]
    grown[:, 1:] |= alpha[:, :-1]
    grown[:, :-1] |= alpha[:, 1:]
    ink = np.zeros((img.height, img.width, 4), np.uint8)
    ink[grown] = INK
    img.alpha_composite(Image.fromarray(ink, "RGBA"))
    img.alpha_composite(layer)


def prism(img, x, y, w, h, lean, ore):
    """A crystal standing on (x, y)."""
    light, body, shade = ore
    top = (x + lean, y - h)
    left, right = x - w // 2, x + w // 2
    neck = y - int(h * 0.68)
    shift = int(lean * 0.68)

    def draw(d):
        d.polygon([(left, y), (left + shift, neck), top, (right + shift, neck), (right, y)], fill=body)
        d.polygon([(x, y), (x + shift, neck), top, (right + shift, neck), (right, y)], fill=shade)
        d.line([(left + 1, y - 1), (left + 1 + shift, neck), top], fill=light)

    outlined(img, draw)


def nugget(img, x, y, r, ore):
    light, body, shade = ore

    def draw(d):
        d.ellipse([x - r, y - r, x + r, y + r], fill=shade)
        d.ellipse([x - r, y - r, x + r - 1, y + r - 1], fill=body)
        d.rectangle([x - r // 2, y - r // 2, x - r // 2 + max(0, r - 2), y - r // 2 + max(0, r - 3)], fill=light)

    outlined(img, draw)


def heap(img, x, y, ore):
    """Ore on the ground, back row first."""
    for dx, dy, r in ((-4, -5, 3), (4, -5, 3), (0, -9, 3), (-8, -1, 3), (0, -1, 4), (8, -1, 3)):
        nugget(img, x + dx, y + dy, r, ore)


def lantern(img, x, y):
    glow(img, x, y + 2, 15, (255, 214, 120), 0.55)

    def draw(d):
        d.rectangle([x - 2, y - 1, x + 2, y + 5], fill=(255, 196, 72, 255))
        d.rectangle([x - 1, y + 1, x + 1, y + 3], fill=(255, 250, 206, 255))
        d.line([(x - 2, y - 2), (x + 2, y - 2)], fill=IRON[1])
        d.point((x, y - 3), fill=IRON[0])
        d.line([(x - 2, y + 6), (x + 2, y + 6)], fill=IRON[1])

    outlined(img, draw)


def flag(img, x, foot, top, side, color):
    light, body, shade = color

    def draw(d):
        d.line([(x, foot), (x, top)], fill=WOOD[0])
        d.line([(x + 1, foot), (x + 1, top)], fill=WOOD[1])
        a = x + (2 if side > 0 else -1)
        d.polygon([(a, top + 1), (a + 13 * side, top + 3), (a + 9 * side, top + 6),
                   (a + 13 * side, top + 10), (a, top + 10)], fill=body)
        d.line([(a, top + 1), (a + 12 * side, top + 3)], fill=light)
        d.line([(a, top + 10), (a + 12 * side, top + 10)], fill=shade)
        d.point((x, top - 1), fill=BRASS[0])

    outlined(img, draw)


def monolith(img, x, y, w, h, rune):
    light, body, shade = ROCK
    left, right = x - w // 2, x + w // 2

    def draw(d):
        d.polygon([(left, y), (left + 1, y - h + 4), (x - 1, y - h), (right - 1, y - h + 3), (right, y)], fill=body)
        d.polygon([(right - 3, y), (right - 3, y - h + 2), (right - 1, y - h + 3), (right, y)], fill=shade)
        d.line([(left + 1, y - 1), (left + 1, y - h + 4), (x - 1, y - h)], fill=light)

    outlined(img, draw)
    glow(img, x - 1, y - h // 2, w, rune[1], 0.5)
    d = ImageDraw.Draw(img)
    cy = y - h // 2 - 1
    d.line([(x - 1, cy - 5), (x - 1, cy + 5)], fill=rune[0])
    d.line([(x - 1, cy - 4), (x + 2, cy - 1)], fill=rune[1])
    d.line([(x + 2, cy - 1), (x - 1, cy + 1)], fill=rune[1])


def gate(img, metal, gem):
    """Metal bands on the entrance's beam and posts, a gem over the middle."""
    d = ImageDraw.Draw(img)

    for x in (68, 80, 92, 104, 116):
        d.rectangle([x, 63, x + 7, 70], fill=metal[1])
        d.rectangle([x, 63, x + 7, 65], fill=metal[0])
        d.point((x + 3, 68), fill=INK)

    for x in (72, 112):
        for y in (80, 92):
            d.rectangle([x, y, x + 8, y + 2], fill=metal[1])
            d.line([(x, y), (x + 8, y)], fill=metal[0])

    light, body, shade = gem

    def draw(g):
        g.polygon([(96, 53), (102, 59), (96, 66), (90, 59)], fill=body)
        g.polygon([(96, 53), (102, 59), (96, 66)], fill=shade)
        g.line([(91, 59), (96, 54)], fill=light)

    outlined(img, draw)


def crates(img, ore, at):
    """The stone mine's crates, filled with another ore."""
    src = load(STONE)
    layer = Image.new("RGBA", src.size)
    yy = np.mgrid[0:src.height, 0:src.width][0]
    # Back crate first; the ore is in the upper part, below ore_y there is only wood.
    for shape, ore_y in (
            ([(157, 93), (166, 88), (176, 93), (175, 100), (166, 105), (157, 100)], 97),
            ([(142, 102), (153, 95), (163, 100), (163, 108), (153, 114), (143, 109)], 105)):
        mask = Image.new("L", src.size)
        ImageDraw.Draw(mask).polygon(shape, fill=255)
        a = np.asarray(src).copy()
        a[np.asarray(mask) == 0] = 0
        rgb = a[..., :3].astype(int)
        grey = (rgb.max(-1) - rgb.min(-1) < 34) & (rgb.max(-1) > 70) & (yy < ore_y)
        lum = rgb.mean(-1)
        for color, lo, hi in ((ore[2], 0, 90), (ore[1], 90, 140), (ore[0], 140, 256)):
            a[grey & (lum >= lo) & (lum < hi), :3] = color[:3]
        layer.alpha_composite(Image.fromarray(a, "RGBA"))
    img.alpha_composite(layer.crop((141, 87, 178, 116)), at)


def pile(img, box):
    """The biggest opaque piece inside the box, on a transparent canvas."""
    a = np.asarray(img).copy()
    mask = np.zeros(a.shape[:2], bool)
    mask[box[1]:box[3], box[0]:box[2]] = a[box[1]:box[3], box[0]:box[2], 3] > 100
    best, seen = [], np.zeros_like(mask)
    for start in zip(*np.nonzero(mask)):
        if seen[start]:
            continue
        seen[start] = True
        stack, piece = [start], []
        while stack:
            y, x = stack.pop()
            piece.append((y, x))
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < mask.shape[0] and 0 <= nx < mask.shape[1] and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        if len(piece) > len(best):
            best = piece
    keep = np.zeros_like(mask)
    for y, x in best:
        keep[y, x] = True
    a[~keep] = 0
    return Image.fromarray(a, "RGBA")


# ---------------------------------------------------------------- buildings

def ore_mine(source, level, ore, metal, pointed):
    img = load(source)

    # Veins in the dome.
    veins = [(82, 26, 3), (70, 57, 3), (133, 58, 3), (46, 48, 3), (148, 76, 3), (28, 84, 3)]
    if level == 3:
        veins += [(98, 15, 4), (90, 40, 4), (60, 22, 3), (148, 50, 4), (54, 84, 4), (134, 91, 4), (114, 56, 3)]
    for x, y, r in veins:
        glow(img, x, y, r * 3, ore[1], 0.45)
        if pointed:
            prism(img, x - 2, y + r, 4, r * 2 + 1, -2, ore)
            prism(img, x + 2, y + r, 5, r * 3, 1, ore)
        else:
            nugget(img, x, y, r, ore)

    if level == 3:
        gate(img, metal, ore)
        glow(img, 96, 88, 40, ore[1], 0.35)

    crates(img, ore, (134, 86))

    if pointed:
        prism(img, 36, 104, 7, 17, -4, ore)
        prism(img, 52, 104, 7, 15, 4, ore)
        prism(img, 44, 106, 9, 24 if level == 2 else 32, 0, ore)
        if level == 3:
            prism(img, 24, 104, 8, 22, -5, ore)
            prism(img, 30, 107, 6, 12, 0, ore)
    else:
        heap(img, 46, 104, ore)
        if level == 3:
            heap(img, 28, 103, ore)
            heap(img, 37, 97, ore)
            heap(img, 38, 108, ore)

    lantern(img, 69, 76)
    lantern(img, 123, 76)
    return img


def stone_mine(level):
    img = load(STONE)

    # Every rune burns brighter.
    a = np.asarray(img).astype(np.float32)
    rgb = a[..., :3]
    yy, xx = np.mgrid[0:img.height, 0:img.width]
    entrance = (xx > 78) & (xx < 112) & (yy > 70)
    lit = ~entrance & (rgb.max(-1) - rgb.min(-1) > 70) & (rgb[..., 2] > 130) & (rgb[..., 2] >= rgb.max(-1) - 1)
    halo = Image.fromarray((lit * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2 if level == 2 else 3))
    k = np.asarray(halo).astype(np.float32)[..., None] / 255 * (a[..., 3:] > 200) * (0.55 if level == 2 else 0.85) * ~lit[..., None]
    violet = (xx > 96)[..., None]
    tint = np.where(violet, np.array(RUNE_VIOLET[1][:3]), np.array(RUNE_BLUE[1][:3]))
    a[..., :3] = rgb * (1 - k) + tint * k
    a[lit, :3] = a[lit, :3] * 0.8 + 255 * 0.2
    img = Image.fromarray(a.round().clip(0, 255).astype(np.uint8), "RGBA")

    if level == 3:
        gate(img, IRON, RUNE_VIOLET)
        glow(img, 96, 92, 34, RUNE_VIOLET[1], 0.4)

    # More cut blocks on the stack: the top cube again, higher and next to it.
    cube = pile(load(STONE), (17, 80, 38, 99))
    img.alpha_composite(cube.transform(cube.size, Image.AFFINE, (1, 0, -15, 0, 1, 1)))
    img.alpha_composite(cube.transform(cube.size, Image.AFFINE, (1, 0, -7, 0, 1, 14)))

    if level == 3:
        monolith(img, 58, 107, 13, 34, RUNE_BLUE)
        monolith(img, 134, 107, 13, 34, RUNE_VIOLET)

    lantern(img, 71, 76)
    lantern(img, 121, 76)
    return img


def sawmill(level):
    src = load(SAWMILL)
    img = src.copy()

    if level == 3:
        # New copper tiles instead of the slate.
        a = np.asarray(img).astype(np.float32)
        yy, xx = np.mgrid[0:img.height, 0:img.width]
        roof = Image.new("L", img.size)
        ImageDraw.Draw(roof).polygon([(38, 47), (66, 34), (84, 46), (127, 66), (78, 92), (50, 76)], fill=255)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        slate = (np.asarray(roof) > 0) & (b > r + 8) & (a[..., 3] > 200)
        lum = a[..., :3].mean(-1)
        for channel, gain in enumerate((1.75, 0.95, 0.62)):
            a[..., channel] = np.where(slate & (lum > 42), np.minimum(lum * gain, 255), a[..., channel])
        img = Image.fromarray(a.round().astype(np.uint8), "RGBA")
        flag(img, 70, 22, 4, 1, ((255, 226, 150, 255), (226, 158, 62, 255), (160, 92, 40, 255)))

    logs = pile(src, (0, 126, 74, 180))
    planks = pile(src, (78, 130, 129, 174))

    for i in range(1, level):
        img.alpha_composite(planks.transform(planks.size, Image.AFFINE, (1, 0, 0, 0, 1, 9 * i)))
    if level == 3:
        img.alpha_composite(logs.transform(logs.size, Image.AFFINE, (1, 0, 0, 0, 1, 10)))
    else:
        img.alpha_composite(logs.transform(logs.size, Image.AFFINE, (1, 0, 0, 0, 1, 5)))

    lantern(img, 37, 84)
    if level == 3:
        lantern(img, 75, 103)
        lantern(img, 119, 84)
    return img


# ---------------------------------------------------------------- Unity meta

def stable_guid(name):
    return hashlib.md5(("Project2026/TownMines/" + name).encode()).hexdigest()


def save(img, source, level):
    path = source[:-len(".png")] + f"_Lvl{level}.png"
    img.save(path)
    old = os.path.basename(source)[:-len(".png")]
    new = os.path.basename(path)[:-len(".png")]
    with open(source + ".meta", encoding="utf-8") as f:
        text = f.read()
    text = re.sub(r"^guid: \w+", "guid: " + stable_guid(new), text, count=1, flags=re.M)
    text = text.replace(old + "_0", new + "_0")
    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(new, stable_guid(new))


def main():
    rows = []
    for source, build in (
            (GOLD, lambda n: ore_mine(GOLD, n, GOLD_ORE, BRASS, False)),
            (STONE, stone_mine),
            (CRYSTAL, lambda n: ore_mine(CRYSTAL, n, CRYSTAL_ORE, IRON, True)),
            (SAWMILL, sawmill)):
        images = [load(source), build(2), build(3)]
        save(images[1], source, 2)
        save(images[2], source, 3)
        rows.append(images)

    if len(sys.argv) > 1:
        sheet = Image.new("RGBA", (3 * 200, 3 * 134 + 196), (90, 140, 90, 255))
        for r, images in enumerate(rows):
            for c, im in enumerate(images):
                sheet.alpha_composite(im, (c * 200 + 4, r * 134 + 2))
        sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(
            os.path.join(sys.argv[1], "mine_levels.png"))


if __name__ == "__main__":
    main()
