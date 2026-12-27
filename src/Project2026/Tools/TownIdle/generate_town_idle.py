"""
Builds the rare idle animations of the town's buildings from their static sprites.

    python Tools/TownIdle/generate_town_idle.py [preview_dir]

    Assets/Sources/My/Town/Idle/<name>_Idle.png / .meta   4x2 grid, a cell is the whole source texture
    Tools/TownIdle/town_idle_manifest.json                guid and sprite ids for TownBuildingConfig.RestIdles

The pivot, scale and import settings are the source's. The game shows the static sprite between the plays, so the
effects start and end near zero. Except for the arrows and the mage's crystals only opaque pixels change
and alpha stays: the town's walk map is built from the sprites' outlines.
With preview_dir also writes the enlarged frames of every building.
"""
import hashlib
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MY = os.path.join(ROOT, "Assets", "Sources", "My")
PACK = os.path.join(ROOT, "Assets", "Sources", "NotMy", "Tiny Swords (Free Pack)", "Tiny Swords (Free Pack)",
                    "Buildings", "Black Buildings")
OUT = os.path.join(MY, "Town", "Idle")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "town_idle_manifest.json")

FRAMES = 8
COLS = 4

WARM = (255, 196, 92)
FIRE = (255, 142, 48)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- effects

def swell(i, start=0.0, end=1.0):
    """0..1..0 over a part of the animation."""
    t = ((i + 0.5) / FRAMES - start) / (end - start)
    return math.sin(math.pi * t) if 0 < t < 1 else 0.0


class Canvas:
    def __init__(self, src):
        self.a = np.asarray(src).astype(np.float32)
        self.yy, self.xx = np.mgrid[0:src.height, 0:src.width]
        self.solid = self.a[..., 3] > 200

    def image(self):
        return Image.fromarray(self.a.round().clip(0, 255).astype(np.uint8), "RGBA")

    def blend(self, weight, color):
        k = (np.clip(weight, 0, 1) * self.solid)[..., None]
        self.a[..., :3] = self.a[..., :3] * (1 - k) + np.array(color, np.float32) * k

    def box(self, x0, y0, x1, y1):
        return (self.xx >= x0) & (self.xx <= x1) & (self.yy >= y0) & (self.yy <= y1)

    def disc(self, x, y, r):
        return np.clip(1 - np.hypot(self.xx - x, self.yy - y) / r, 0, 1)

    def glow(self, x, y, r, color, strength):
        self.blend(self.disc(x, y, r) ** 1.5 * strength, color)

    def near(self, color, tolerance=30):
        return np.abs(self.a[..., :3] - np.array(color)).max(-1) < tolerance

    def saturated(self, least=60):
        rgb = self.a[..., :3]
        return rgb.max(-1) - rgb.min(-1) > least

    def star(self, x, y, k, color):
        """A pixel glint: a white heart with four arms; k is its size, 0..1."""
        arm = round(4 * k)
        if k < 0.2:
            return
        for d in range(1, arm + 1):
            for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                self._dot(x + dx, y + dy, color, 1 - 0.2 * d)
        self._dot(x, y, WHITE, 1)

    def _dot(self, x, y, color, k):
        if 0 <= y < self.a.shape[0] and 0 <= x < self.a.shape[1] and self.solid[y, x]:
            self.a[y, x, :3] = self.a[y, x, :3] * (1 - k) + np.array(color, np.float32) * k

    def shift(self, x0, y0, x1, y1, dx=0, dy=0):
        """Moves what is inside the box; what comes in from outside is transparent."""
        part = self.a[y0:y1, x0:x1].copy()
        moved = np.zeros_like(part)
        h, w = part.shape[:2]
        moved[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = \
            part[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
        self.a[y0:y1, x0:x1] = moved


# ---------------------------------------------------------------- buildings

def house_door(c, i):
    k = swell(i)
    # Light through the gaps: strongest along the threshold and the frame, the door itself keeps its colour.
    gap = np.maximum(np.abs(c.xx - 64) / 13, (c.yy - 126) / 34) ** 4
    c.blend(c.box(51, 126, 77, 160) * np.clip(gap, 0, 1) * 0.7 * k, WARM)
    c.glow(64, 152, 26, WARM, 0.22 * k)


def house_windows(*windows):
    def paint(c, i):
        # The second window follows the first.
        for n, (x, y, r) in enumerate(windows):
            k = swell(i, 0.15 * n, 0.85 + 0.15 * n)
            c.blend((c.disc(x, y, r) > 0) * (c.a[..., 0] > 170) * 0.8 * k, (255, 176, 56))
            c.glow(x, y, r * 2.4, WARM, 0.5 * k)
    return paint


def barracks(c, i):
    flicker = (0.15, 0.45, 0.35, 0.65, 0.5, 0.6, 0.4, 0.15)[i]
    for x in (43, 148):
        slit = c.box(x - 5, 180, x + 5, 208) & c.near((22, 28, 46), 14)
        c.blend(slit * np.clip((c.yy - 172) / 34, 0, 1) * flicker, FIRE)
    # The glint runs over the shield from left to right.
    edge = np.abs(c.xx - 96) * 1.05 + (c.yy - 170)
    shield = (c.yy >= 164) & (edge <= 17) & ~c.near((22, 28, 46), 14)
    line = c.xx + (c.yy - 164) * 0.6
    c.blend(shield * np.clip(1 - np.abs(line - (76 + i * 6.5)) / 5, 0, 1) * 0.75, WHITE)


def archery(c, i):
    # One arrow trembles, then the other.
    for box, moves in (((49, 159, 63, 172), (1, -1, 1, 0, 0, 0, 0, 0)), ((75, 159, 89, 172), (0, 0, 0, 1, -1, 1, 0, 0))):
        c.shift(*box, dx=moves[i])


def rosette(x, y, r):
    def paint(c, i):
        angle = np.arctan2(c.yy - y, c.xx - x)
        turn = -math.pi / 2 + 2 * math.pi * (i + 0.5) / FRAMES
        away = np.abs((angle - turn + math.pi) % (2 * math.pi) - math.pi)
        glass = (np.hypot(c.xx - x, c.yy - y) < r) & (c.a[..., 2] > 90)
        c.blend(glass * np.clip(1 - away / 1.1, 0, 1) * 0.75, (226, 255, 250))
        c.glow(x, y, r * 1.5, (138, 220, 230), 0.25 * swell(i))
    return paint


def windows(glass, light, centers):
    def paint(c, i):
        panes = c.near(glass, 4)
        for n, (x, y, r) in enumerate(centers):
            k = swell(i, 0.1 * n, 0.6 + 0.1 * n)
            c.blend((c.disc(x, y, r) > 0) * panes * 0.8 * k, light)
    return paint


TOWER_WINDOWS = ((42, 153, 12), (64, 154, 13), (85, 153, 12), (61, 235, 11), (61, 298, 11))


def mage_tower(c, i):
    windows((138, 190, 198), (255, 236, 176), TOWER_WINDOWS)(c, i)
    k = swell(i, 0.1, 0.9)
    c.blend(c.box(58, 4, 70, 14) * c.near((138, 190, 198), 4) * 0.6 * k, WHITE)
    c.star(64, 9, k, (190, 246, 255))


def mage_tower_2(c, i):
    windows((226, 164, 250), (255, 240, 255), TOWER_WINDOWS)(c, i)
    k = swell(i)
    c.glow(64, 17, 16, (250, 226, 255), 0.6 * k)
    c.star(63, 14, swell(i, 0.2, 0.8), (255, 240, 255))
    bob = (0, 1, 1, 2, 2, 1, 1, 0)[i]
    c.shift(25, 50, 40, 80, dy=-bob)
    c.shift(91, 44, 106, 72, dy=bob)


def mine(color, spots):
    def paint(c, i):
        breath = c.box(81, 73, 111, 101) & c.saturated()
        c.blend(breath * 0.3 * swell(i), WHITE)
        c.glow(96, 88, 34, color, 0.22 * swell(i))
        for n, (x, y) in enumerate(spots):
            start = 0.2 * n
            c.star(x, y, swell(i, start, start + 0.6), color)
    return paint


GOLD_LIGHT = (255, 246, 150)
CRYSTAL_LIGHT = (190, 250, 255)

RUNES = ((49, 55), (63, 40), (81, 45), (115, 41), (139, 40), (111, 56), (129, 99), (68, 102), (55, 102))


def stone_mine(c, i):
    lit = c.saturated(80) & (c.a[..., 2] > 130)
    bright = np.minimum(c.a[..., :3] * 1.35 + 30, 255)
    for n, (x, y) in enumerate(RUNES):
        start = 0.07 * n
        k = swell(i, start, start + 0.44)
        c.glow(x, y, 13, (140, 130, 255) if x > 100 else (90, 170, 255), 0.3 * k)
        c.blend((c.disc(x, y, 10) > 0) * lit * k, bright)


def sawmill(lanterns=()):
    def paint(c, i):
        # The glint slides along the saw's blade.
        c.star(*((85, 104), (86, 102), (88, 100), (90, 99), (92, 99), (94, 100), (95, 101), (95, 102))[i],
               swell(i, 0.0, 0.8), (232, 244, 255))
        for n, (x, y) in enumerate(lanterns):
            k = (0.15, 0.5, 0.25, 0.6, 0.35, 0.55, 0.3, 0.1)[i] * (1 - 0.2 * n)
            c.glow(x, y, 15, (255, 224, 140), k)
    return paint


GOLD_SPOTS = ((63, 40), (128, 45), (41, 71))
CRYSTAL_SPOTS = ((114, 27), (62, 40), (139, 67))

BUILDINGS = {
    "House1": (os.path.join(PACK, "House1.png"), house_door),
    "House2": (os.path.join(PACK, "House2.png"), house_windows((80, 124, 5), (91, 120, 5))),
    "House3": (os.path.join(PACK, "House3.png"), house_windows((56, 129, 6), (73, 129, 6))),
    "Barracks": (os.path.join(PACK, "Barracks.png"), barracks),
    "Archery": (os.path.join(PACK, "Archery.png"), archery),
    "Monastery": (os.path.join(PACK, "Monastery.png"), rosette(96, 214, 17)),
    "MonasteryMageTower": (os.path.join(MY, "Town", "MonasteryMageTower.png"), mage_tower),
    "MonasteryMageTower_Lvl2": (os.path.join(MY, "Town", "MonasteryMageTower_Lvl2.png"), mage_tower_2),
}

for _suffix, _lanterns in (("", ()), ("_Lvl2", ((37, 86),)),
                                  ("_Lvl3", ((37, 86), (75, 105), (119, 86)))):
    BUILDINGS["GoldMine_Active" + _suffix] = (
        os.path.join(MY, "GoldMine", f"GoldMine_Active{_suffix}.png"), mine(GOLD_LIGHT, GOLD_SPOTS))
    BUILDINGS["CrystalMine" + _suffix] = (
        os.path.join(MY, "Town", f"CrystalMine{_suffix}.png"), mine(CRYSTAL_LIGHT, CRYSTAL_SPOTS))
    BUILDINGS["RuneStoneMine" + _suffix] = (os.path.join(MY, "Town", f"RuneStoneMine{_suffix}.png"), stone_mine)
    BUILDINGS["Sawmill" + _suffix] = (os.path.join(MY, "Town", f"Sawmill{_suffix}.png"), sawmill(_lanterns))


# ---------------------------------------------------------------- Unity meta

def stable_guid(name):
    return hashlib.md5(("Project2026/TownIdle/" + name).encode()).hexdigest()


def stable_id(name):
    return int(hashlib.md5(("TownIdle/" + name).encode()).hexdigest()[:15], 16) + 1000


def source_pivot(text, size):
    """The pivot of the source's sprite as a part of the whole texture."""
    centers = {0: (0.5, 0.5), 7: (0.5, 0.0)}
    if "  spriteMode: 1\n" in text:
        align = int(re.search(r"^  alignment: (\d+)", text, re.M)[1])
        custom = re.search(r"^  spritePivot: \{x: ([\d.]+), y: ([\d.]+)\}", text, re.M)
        return centers[align] if align != 9 else (float(custom[1]), float(custom[2]))
    entries = re.findall(
        r"rect:\n\s+serializedVersion: 2\n\s+x: ([\d.]+)\n\s+y: ([\d.]+)\n\s+width: ([\d.]+)\n\s+height: ([\d.]+)\n"
        r"\s+alignment: (\d+)\n\s+pivot: \{x: ([\d.]+), y: ([\d.]+)\}", text)
    assert len(entries) == 1, "one sprite per source texture"
    x, y, w, h, align, px, py = map(float, entries[0])
    if align != 9:
        px, py = centers[int(align)]
    return (x + px * w) / size[0], (y + py * h) / size[1]


def write_meta(source, path, names, size):
    with open(source + ".meta", encoding="utf-8") as f:
        text = f.read()

    def cut(value, start, end, replacement):
        a = value.index(start)
        b = value.index(end, a)
        return value[:a] + replacement + value[b:]

    pivot = source_pivot(text, size)
    w, h = size
    rows = math.ceil(len(names) / COLS)
    text = cut(text, "guid: ", "\n", "guid: " + stable_guid(os.path.basename(path)))
    text = cut(text, "  internalIDToNameTable:", "  externalObjects:", "  internalIDToNameTable:\n" + "".join(
        f"  - first:\n      213: {stable_id(n)}\n    second: {n}\n" for n in names))
    text = text.replace("  spriteMode: 1\n", "  spriteMode: 2\n")
    if w % 4 or h % 4:
        # Unity cannot compress such a source; its frames have to look the same.
        text = re.sub(r"textureCompression: \d", "textureCompression: 0", text)

    sheet = "  spriteSheet:\n    serializedVersion: 2\n    sprites:\n"
    for index, n in enumerate(names):
        col, row = index % COLS, index // COLS
        sheet += (
            f"    - serializedVersion: 2\n      name: {n}\n      rect:\n        serializedVersion: 2\n"
            f"        x: {col * w}\n        y: {(rows - 1 - row) * h}\n        width: {w}\n        height: {h}\n"
            f"      alignment: 9\n      pivot: {{x: {pivot[0]:.7g}, y: {pivot[1]:.7g}}}\n"
            "      border: {x: 0, y: 0, z: 0, w: 0}\n      customData: \n      outline: []\n      physicsShape: []\n"
            f"      tessellationDetail: -1\n      bones: []\n      spriteID: {hashlib.md5(n.encode()).hexdigest()}\n"
            f"      internalID: {stable_id(n)}\n      vertices: []\n      indices: \n      edges: []\n      weights: []\n")
    sheet += (
        "    outline: []\n    customData: \n    physicsShape: []\n    bones: []\n"
        f"    spriteID: {hashlib.md5(os.path.basename(path).encode()).hexdigest()}\n"
        "    internalID: 0\n    vertices: []\n    indices: \n    edges: []\n    weights: []\n"
        "    secondaryTextures: []\n    spriteCustomMetadata:\n      entries: []\n    nameFileIdTable:\n"
        + "".join(f"      {n}: {stable_id(n)}\n" for n in names))
    text = cut(text, "  spriteSheet:", "  mipmapLimitGroupName:", sheet)

    with open(path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- main

def main():
    os.makedirs(OUT, exist_ok=True)
    manifest = {}

    for name, (source, paint) in BUILDINGS.items():
        src = Image.open(source).convert("RGBA")
        frames = []
        for i in range(FRAMES):
            canvas = Canvas(src)
            paint(canvas, i)
            frames.append(canvas.image())

        sheet = Image.new("RGBA", (COLS * src.width, math.ceil(FRAMES / COLS) * src.height))
        for i, frame in enumerate(frames):
            sheet.paste(frame, (i % COLS * src.width, i // COLS * src.height))

        path = os.path.join(OUT, name + "_Idle.png")
        names = [f"{name}_Idle_{i}" for i in range(FRAMES)]
        sheet.save(path)
        write_meta(source, path, names, src.size)
        manifest[name] = {
            "source": os.path.relpath(source, ROOT).replace("\\", "/"),
            "guid": stable_guid(os.path.basename(path)),
            "frames": [stable_id(n) for n in names],
        }

        rest = np.asarray(src).astype(int)
        changed = [int((np.abs(np.asarray(f).astype(int) - rest).max(-1) > 8).sum()) for f in frames]
        alpha = [int((np.asarray(f)[..., 3] != rest[..., 3]).sum()) for f in frames]
        print(f"{name}: changed px {changed}, alpha px {max(alpha)}")

        if len(sys.argv) > 1:
            show = [src, frames[1], frames[3], frames[5]]
            box = src.getbbox()
            strip = Image.new("RGBA", (len(show) * (box[2] - box[0]), box[3] - box[1]), (90, 140, 90, 255))
            for n, frame in enumerate(show):
                strip.alpha_composite(frame.crop(box), (n * (box[2] - box[0]), 0))
            strip.resize((strip.width * 2, strip.height * 2), Image.NEAREST).save(
                os.path.join(sys.argv[1], name + ".png"))

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
