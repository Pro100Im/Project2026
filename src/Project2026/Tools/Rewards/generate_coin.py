"""
Draws the gold coin, the piece of meat and the mana potion of the kill reward in the style of the towers (100 PPU pixel art, dark outline, flat bands).

    python Tools/Rewards/generate_coin.py [preview_dir]

Writes Assets/Sources/My/Rewards/Coin.png (+ .meta): one row of 20x20 cells, the art sits in the middle 16x16
(the 2 px margin keeps bilinear filtering from bleeding between cells):
    0..5   the coin spinning around its vertical axis (face, turned, edge, turned, ...)
    6..9   a sparkle (grows and fades)
    10     a soft ground shadow
    11..16 a steak turning in the plane of the screen (11 is how it lies at rest)
    17..22 a mana potion turning the same way (17 is how it lies at rest)
CoinBurstRenderSystem addresses the cells by index (BattleOverlayConfig.CoinAtlasColumns = 23).
With preview_dir also writes an enlarged contact sheet.

The guid is derived from the name, so a re-run keeps every reference valid.

What this script draws is only the shape: the game shows it redrawn by hand by Tools/Repaint. After a run copy the new .png
and its .meta (as .png.meta.txt) over the ones in Tools/Repaint/source, then run
    python Tools/Repaint/repaint.py compose Coin
    python Tools/Repaint/repaint.py install Coin
"""
import hashlib
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Sources", "My", "Rewards", "Coin.png")
# settings of the fire tower's sheet from before Tools/Repaint: 100 pixels per unit, no mipmaps
META_TEMPLATE = os.path.join(ROOT, "Tools", "Repaint", "source", "My", "Towers", "FireTower", "FireTowerLvl1_Anim.png.meta.txt")

CELL = 20
SPIN_FRAMES = 6
SPARK_FRAMES = 4
MEAT_FRAMES = 6
POTION_FRAMES = 6
COLUMNS = SPIN_FRAMES + SPARK_FRAMES + 1 + MEAT_FRAMES + POTION_FRAMES
C = (CELL - 1) / 2.0         # cell centre
R = 6.5                      # coin radius

OUTLINE = (74, 40, 18)
GOLD_DEEP = (166, 98, 22)
GOLD_DARK = (214, 150, 36)
GOLD = (242, 207, 85)        # the HUD gold
GOLD_LIGHT = (255, 232, 130)
SHINE = (255, 250, 214)

MEAT_OUTLINE = (62, 28, 40)
MEAT_DARK = (168, 52, 66)
MEAT = (222, 88, 92)
MEAT_LIGHT = (246, 146, 140)  # close to the HUD meal
FAT = (255, 226, 200)
FAT_DARK = (222, 170, 150)

POTION_OUTLINE = (24, 32, 72)   # the colours of the HUD icon (UI/Icons/ManaPotion.png)
GLASS = (190, 228, 250)
MANA_DARK = (34, 92, 190)
MANA = (58, 146, 236)
MANA_LIGHT = (128, 204, 255)
CORK = (190, 128, 72)
CORK_DARK = (136, 84, 48)

# Half width of the face per spin frame, and how far the visible edge (the coin's thickness) sticks out to the right.
SPIN = ((6.5, 0.0), (5.2, 1.4), (3.0, 2.0), (0.0, 1.5), (3.0, -2.0), (5.2, -1.4))


def grid():
    ys, xs = np.mgrid[0:CELL, 0:CELL]
    return xs - C, ys - C


def grow(mask):
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def ellipse(xs, ys, rx, ry, cx=0.0, cy=0.0):
    return ((xs - cx) / max(rx, 0.01)) ** 2 + ((ys - cy) / max(ry, 0.01)) ** 2 <= 1.0


def put(rgba, mask, color, alpha=255):
    rgba[mask] = (*color, alpha)


def coin_frame(index):
    xs, ys = grid()
    rgba = np.zeros((CELL, CELL, 4), np.uint8)
    half, side = SPIN[index]

    if half < 0.5:  # edge on: a thin bar
        body = (np.abs(xs) <= side) & (np.abs(ys) <= R - 0.3)
        put(rgba, grow(body), OUTLINE)
        put(rgba, body, GOLD_DARK)
        put(rgba, body & (xs < -0.2), GOLD)
        put(rgba, body & (xs < -0.2) & (ys < -3.0), GOLD_LIGHT)
        put(rgba, body & (ys > 4.0), GOLD_DEEP)
        return rgba

    face = ellipse(xs, ys, half, R)
    rim = ellipse(xs, ys, half, R, cx=side)   # the thickness, seen behind the face
    put(rgba, grow(face | rim), OUTLINE)
    put(rgba, rim, GOLD_DEEP)

    put(rgba, face, GOLD_DARK)                                     # outer ring
    inner = ellipse(xs, ys, half - 1.4, R - 1.4)
    put(rgba, inner, GOLD)
    put(rgba, inner & (ys > 2.4), GOLD_DARK)                       # flat shade band at the bottom
    put(rgba, face & ~inner & (ys < -1.0) & (xs < half * 0.3), GOLD_LIGHT)   # lit top-left of the ring

    # Embossed mark: a small diamond, squeezed with the face.
    k = half / R
    mark = (np.abs(xs / max(k, 0.01)) + np.abs(ys)) <= 2.3
    put(rgba, mark & inner, GOLD_DARK)
    put(rgba, mark & inner & (ys < -0.4), GOLD_DEEP)

    # Highlight on the upper left; the frontal frame gets the brightest one.
    glint = ellipse(xs, ys, max(0.9, 1.5 * k), 1.6, cx=-half * 0.45, cy=-3.2)
    put(rgba, glint & inner, SHINE if index == 0 else GOLD_LIGHT)
    return rgba


def spark_frame(index):
    xs, ys = grid()
    rgba = np.zeros((CELL, CELL, 4), np.uint8)
    arm = (2.0, 5.0, 7.0, 4.0)[index]
    alpha = (255, 255, 235, 150)[index]
    ax, ay = np.abs(xs), np.abs(ys)
    star = ((ax <= 0.6) & (ay <= arm)) | ((ay <= 0.6) & (ax <= arm))
    core = (ax + ay) <= (1.2, 2.4, 2.4, 1.2)[index]
    put(rgba, star, GOLD_LIGHT, alpha)
    put(rgba, core, SHINE, alpha)
    put(rgba, (ax <= 0.6) & (ay <= 0.6), (255, 255, 255), alpha)
    return rgba


def shadow_frame():
    xs, ys = grid()
    rgba = np.zeros((CELL, CELL, 4), np.uint8)
    put(rgba, ellipse(xs, ys, 7.0, 3.0), (20, 12, 10), 60)
    put(rgba, ellipse(xs, ys, 5.5, 2.0), (20, 12, 10), 110)
    return rgba


def meat_frame(index):
    """The steak is turned as geometry, the light stays on the upper left, so every frame is clean pixel art."""
    xs, ys = grid()
    rgba = np.zeros((CELL, CELL, 4), np.uint8)
    a = 2.0 * np.pi * index / MEAT_FRAMES - 0.35
    u = xs * np.cos(a) + ys * np.sin(a)
    v = -xs * np.sin(a) + ys * np.cos(a)

    def steak(inset):
        return (ellipse(u, v, 4.9 - inset, 4.5 - inset, cx=-1.7)
                | ellipse(u, v, 3.7 - inset, 3.0 - inset, cx=2.9, cy=1.1))

    body = steak(0.0)
    inner = steak(1.2)
    put(rgba, grow(body), MEAT_OUTLINE)
    put(rgba, body, FAT)                                    # the rim of fat
    put(rgba, body & (xs + ys > 3.5), FAT_DARK)
    put(rgba, inner, MEAT)
    put(rgba, inner & (xs + ys > 3.0), MEAT_DARK)
    put(rgba, inner & (xs + ys < -4.0), MEAT_LIGHT)
    put(rgba, ellipse(u, v, 1.9, 1.9, cx=-2.2, cy=-0.3), MEAT_DARK)   # the bone
    put(rgba, ellipse(u, v, 1.3, 1.3, cx=-2.2, cy=-0.3), FAT)
    return rgba


def potion_frame(index):
    """A round flask, turned as geometry like the steak; the mana inside stays level and the light on the upper left."""
    xs, ys = grid()
    rgba = np.zeros((CELL, CELL, 4), np.uint8)
    a = 2.0 * np.pi * index / POTION_FRAMES + 0.35
    u = xs * np.cos(a) + ys * np.sin(a)
    v = -xs * np.sin(a) + ys * np.cos(a)
    belly_x, belly_y = -1.9 * np.sin(a), 1.9 * np.cos(a)    # centre of the flask on the screen

    belly = ellipse(u, v, 4.9, 4.9, cy=1.9)
    neck = (np.abs(u) <= 1.6) & (v >= -4.6) & (v <= -1.5)
    cork = (np.abs(u) <= 1.9) & (v >= -6.6) & (v <= -4.2)
    inner = ellipse(u, v, 4.0, 4.0, cy=1.9)
    dx, dy = xs - belly_x, ys - belly_y

    put(rgba, grow(belly | neck | cork), POTION_OUTLINE)
    put(rgba, belly | neck, GLASS)
    put(rgba, inner & (dy > -1.6), MANA)
    put(rgba, inner & (dy > -1.6) & (dy <= -0.6), MANA_LIGHT)                 # the surface
    put(rgba, belly & (dx + dy > 3.4), MANA_DARK)
    put(rgba, ellipse(dx, dy, 1.1, 1.1, cx=-1.8, cy=-1.6), (255, 255, 255))   # the glint
    put(rgba, cork, CORK)
    put(rgba, cork & (u > 0.4), CORK_DARK)
    return rgba


def write_meta():
    """Texture settings of the tower sheets, as a single uncompressed sprite (the system reads cells by uv)."""
    with open(META_TEMPLATE, encoding="utf-8") as f:
        text = f.read()

    def cut(text, start, end, replacement):
        a = text.index(start)
        b = text.index(end, a)
        return text[:a] + replacement + text[b:]

    guid = hashlib.md5(b"Project2026/Rewards/Coin.png").hexdigest()
    text = cut(text, "guid: ", "\n", "guid: " + guid)
    text = cut(text, "  internalIDToNameTable:", "  externalObjects:", "  internalIDToNameTable: []\n")
    assert "  spriteMode: 2\n" in text
    text = text.replace("  spriteMode: 2\n", "  spriteMode: 1\n")
    text = text.replace("    textureCompression: 1\n", "    textureCompression: 0\n")
    sheet = (
        "  spriteSheet:\n    serializedVersion: 2\n    sprites: []\n    outline: []\n    customData: \n"
        "    physicsShape: []\n    bones: []\n"
        f"    spriteID: {hashlib.md5(b'Coin.png').hexdigest()}\n"
        "    internalID: 0\n    vertices: []\n    indices: \n    edges: []\n    weights: []\n"
        "    secondaryTextures: []\n    spriteCustomMetadata:\n      entries: []\n    nameFileIdTable: {}\n")
    text = cut(text, "  spriteSheet:", "  mipmapLimitGroupName:", sheet)

    with open(OUT + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return guid


def main():
    cells = [coin_frame(i) for i in range(SPIN_FRAMES)]
    cells += [spark_frame(i) for i in range(SPARK_FRAMES)]
    cells.append(shadow_frame())
    cells += [meat_frame(i) for i in range(MEAT_FRAMES)]
    cells += [potion_frame(i) for i in range(POTION_FRAMES)]
    assert len(cells) == COLUMNS

    sheet = np.concatenate(cells, axis=1)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(sheet, "RGBA").save(OUT)
    guid = write_meta()
    print(f"{OUT}: {sheet.shape[1]}x{sheet.shape[0]}, {COLUMNS} cells, guid {guid}")

    if len(sys.argv) > 1:
        os.makedirs(sys.argv[1], exist_ok=True)
        back = Image.new("RGBA", (sheet.shape[1], sheet.shape[0]), (86, 122, 70, 255))
        back.alpha_composite(Image.fromarray(sheet, "RGBA"))
        path = os.path.join(sys.argv[1], "coin_sheet.png")
        back.resize((sheet.shape[1] * 8, sheet.shape[0] * 8), Image.NEAREST).save(path)
        print("preview:", path)


if __name__ == "__main__":
    main()
