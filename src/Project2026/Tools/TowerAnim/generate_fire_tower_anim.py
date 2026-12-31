"""
Builds the fire tower animation sheets from the static tower sprites.

    python Tools/TowerAnim/generate_fire_tower_anim.py [preview_dir]

For every source sprite (128x256) writes next to it:
    <name>_Anim.png        8x3 grid of 160x288 frames
    <name>_Anim.png.meta   sliced as 21 sprites, pivot on the old sprite centre
and Tools/TowerAnim/fire_tower_anim_manifest.json (guid + sprite ids per phase, used to fill the tower configs).
With preview_dir also writes a contact sheet and a GIF per tower.

Frames, in sheet order: Idle x6, Windup x4, Shot x3, Recharge x8.
Ids and guids are derived from names, so a re-run keeps every reference valid.
"""
import hashlib
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
SRC_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Towers", "FireTower")
MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fire_tower_anim_manifest.json")

SW, SH = 128, 256            # source sprite
FW, FH = 160, 288            # frame: room for the burst and the stretch
OX, OY = 16, 32              # source position inside a frame
COLS = 8
BASE_Y = 228                 # squash / stretch anchor (tower foot), source px

PHASES = (("Idle", 6), ("Windup", 4), ("Shot", 3), ("Recharge", 8))

# crystal search box (x0, y0, x1, y1) in source px
TOWERS = {
    "FireTowerLvl1": dict(box=(40, 18, 86, 92)),
    "FireTowerLvl2": dict(box=(40, 18, 86, 92)),
    "FireTowerLvl2.1": dict(box=(34, 12, 92, 92)),
}

LAVA_COLD = np.array([0.50, 0.36, 0.38])
CRYSTAL_COLD = np.array([0.56, 0.52, 0.66])
WHITE_HOT = np.array([1.0, 0.97, 0.72])
GLOW = np.array([1.0, 0.55, 0.12])


# ---------------------------------------------------------------- helpers

def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def blur(a, radius):
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L")
    return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0


def dilate(mask, size=3):
    img = Image.fromarray(mask.astype(np.uint8) * 255, "L")
    return np.asarray(img.filter(ImageFilter.MaxFilter(size))) > 127


def components(mask):
    """8-connected labels, 0 = background."""
    h, w = mask.shape
    labels = np.zeros((h, w), dtype=np.int32)
    sizes = [0]
    for y0, x0 in zip(*np.nonzero(mask)):
        if labels[y0, x0]:
            continue
        label = len(sizes)
        stack = [(y0, x0)]
        labels[y0, x0] = label
        count = 0
        while stack:
            y, x = stack.pop()
            count += 1
            for ny in (y - 1, y, y + 1):
                for nx in (x - 1, x, x + 1):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not labels[ny, nx]:
                        labels[ny, nx] = label
                        stack.append((ny, nx))
        sizes.append(count)
    return labels, sizes


def fill_holes(mask):
    h, w = mask.shape
    padded = np.zeros((h + 2, w + 2), dtype=bool)
    padded[1:-1, 1:-1] = mask
    labels, _ = components(~padded)
    return ~(labels == labels[0, 0])[1:-1, 1:-1]


def over(top, bottom):
    """Premultiplied 'over'."""
    return top + bottom * (1.0 - top[..., 3:4])


def premul(rgb, alpha):
    return np.dstack([rgb * alpha[..., None], alpha]).astype(np.float32)


def to_image(pm):
    a = pm[..., 3:4]
    rgb = np.where(a > 1e-4, pm[..., :3] / np.maximum(a, 1e-4), 0.0)
    out = np.dstack([rgb, a[..., 0]])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def scale_about(pm, sx, sy, ax, ay):
    """Scale a premultiplied layer around (ax, ay)."""
    if abs(sx - 1) < 1e-4 and abs(sy - 1) < 1e-4:
        return pm
    h, w = pm.shape[:2]
    img = Image.fromarray((np.clip(pm, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    img = img.transform((w, h), Image.AFFINE,
                        (1 / sx, 0, ax - ax / sx, 0, 1 / sy, ay - ay / sy), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


class Painter:
    """Flat cartoon shapes, 4x supersampled, one colour per layer. Coordinates are those of a 160x288 frame;
    k: how many times larger the frame really is."""
    SS = 4

    def __init__(self, k=1):
        self.k = k
        self.out = np.zeros((FH * k, FW * k, 4), dtype=np.float32)

    def _layer(self, color, alpha, draw_fn):
        h, w = self.out.shape[:2]
        img = Image.new("L", (w * self.SS, h * self.SS), 0)
        draw_fn(ImageDraw.Draw(img), self.SS * self.k)
        cov = np.asarray(img.resize((w, h), Image.BOX), dtype=np.float32) / 255.0 * alpha
        self.out = over(premul(np.broadcast_to(np.array(color) / 255.0, (h, w, 3)), cov), self.out)

    def circle(self, x, y, r, color, alpha=1.0):
        self._layer(color, alpha, lambda d, s: d.ellipse(
            [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=255))

    def ring(self, x, y, r, width, color, alpha=1.0):
        self._layer(color, alpha, lambda d, s: d.ellipse(
            [(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], outline=255, width=int(width * s)))

    def star(self, x, y, r_out, r_in, points, color, alpha=1.0, rot=0.0):
        pts = []
        for i in range(points * 2):
            r = r_out if i % 2 == 0 else r_in
            a = rot + math.pi * i / points - math.pi / 2
            pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
        self._layer(color, alpha, lambda d, s: d.polygon([(px * s, py * s) for px, py in pts], fill=255))


def as_drawn(path, k):
    """RGBA 0..1 of the sprite as it was before Tools/Repaint, k times enlarged. Windows, crystals and flames are found
    by their colours, and those are certain only in the first drawing."""
    first = os.path.join(ROOT, "Tools", "Repaint", "source", os.path.relpath(path, os.path.join(ROOT, "Assets", "Sources")))
    img = Image.open(first if k > 1 else path).convert("RGBA")
    if k > 1:
        img = img.resize((img.width * k, img.height * k), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


# ---------------------------------------------------------------- tower analysis

class Tower:
    def __init__(self, name, box):
        self.name = name
        src = np.asarray(Image.open(os.path.join(SRC_DIR, name + ".png")).convert("RGBA"),
                         dtype=np.float32) / 255.0
        assert src.shape[:2] == (SH, SW), src.shape
        self.rgb = src[..., :3]
        self.alpha = src[..., 3]

        r, g, b = self.rgb[..., 0], self.rgb[..., 1], self.rgb[..., 2]
        v = self.rgb.max(axis=2)
        s = np.where(v > 0, (v - self.rgb.min(axis=2)) / np.maximum(v, 1e-5), 0)
        # fire hues: red is the top channel, blue the bottom one, green anywhere between
        fire_hue = (r >= g) & (g >= b * 0.9)
        self.lum = 0.3 * r + 0.59 * g + 0.11 * b
        self.hot = (fire_hue * smooth((s - 0.5) / 0.2) * smooth((v - 0.5) / 0.25)
                    * smooth((r - b - 0.25) / 0.2) * (self.alpha > 0.6)).astype(np.float32)

        hot_bin = self.hot > 0.5
        x0, y0, x1, y1 = box
        in_box = np.zeros_like(hot_bin)
        in_box[y0:y1, x0:x1] = True

        # crystal: biggest hot blob in the box, holes (dark facets) filled, plus its outline
        labels, sizes = components(dilate(hot_bin & in_box))
        crystal = fill_holes(labels == int(np.argmax(sizes[1:]) + 1))
        self.crystal = dilate(crystal) & in_box & (self.alpha > 0.3)
        # a crystal that runs into the lava under it has no lower edge of its own: fade the layer out there
        self.crystal_fade = np.clip((y1 - np.arange(SH, dtype=np.float32)) / 8.0, 0, 1)[:, None]
        ys, xs = np.nonzero(self.crystal)
        self.c_top, self.c_bottom = ys.min(), ys.max()
        self.c_cx = float(xs.mean())
        self.c_cy = float(ys.mean())

        # sparks hanging in the air: small hot blobs with mostly nothing around them
        labels, sizes = components(hot_bin & ~self.crystal)
        self.sparks = []
        air = np.zeros_like(hot_bin)
        for label in range(1, len(sizes)):
            if sizes[label] > 30:
                continue
            blob = labels == label
            ring = dilate(blob, 7) & ~dilate(blob, 3)
            if self.alpha[ring].mean() < 0.45:
                air |= dilate(blob, 3)
                self.sparks.append(dilate(blob, 3))
        self.air = air

        self.lava = self.hot * ~self.crystal * ~air
        ly = np.nonzero(self.lava.max(axis=1) > 0.3)[0]
        self.lava_top, self.lava_bottom = ly.min(), ly.max()
        self.crystal_w = self.crystal * smooth((self.lum - 0.12) / 0.2)   # keeps the dark outline dark
        self.base_field = blur(np.maximum(self.lava, self.crystal_w), 5)

    # ---- one frame --------------------------------------------------------

    def frame(self, lava=1.0, crystal=1.0, front=None, crystal_scale=(1.0, 1.0), body_scale=(1.0, 1.0),
              halo=0.0, sparks=1.0, twinkle=None, paint_under=None, paint_over=None):
        """
        lava / crystal: heat, 0 = cold stone, 1 = as drawn, up to 2 = white hot.
        front: 0..1, the lava heats up from the foot to the rim as it grows (overrides lava when set).
        """
        height = np.clip((self.lava_bottom - np.arange(SH, dtype=np.float32))
                         / max(self.lava_bottom - self.lava_top, 1), 0, 1)[:, None]
        if front is None:
            lava_level = np.full((SH, SW), lava, dtype=np.float32)
        else:
            lava_level = 0.08 + 0.92 * smooth((front * 1.3 - height) / 0.3) * np.ones((1, SW), dtype=np.float32)

        rgb = self.rgb.copy()
        rgb = self._heat(rgb, self.lava, lava_level, LAVA_COLD)
        body_rgb = self._ambient(rgb, np.maximum(self.lava * lava_level, self.crystal_w * crystal))

        # body without air sparks and without the crystal's own heat (the crystal is a separate layer)
        body_alpha = self.alpha * ~self.air
        body = np.zeros((FH, FW, 4), dtype=np.float32)
        crystal_rgb = self._heat(body_rgb.copy(), self.crystal_w, np.full((SH, SW), min(crystal, 1.0)), CRYSTAL_COLD)
        body[OY:OY + SH, OX:OX + SW] = premul(crystal_rgb, body_alpha)

        # air sparks
        for i, blob in enumerate(self.sparks):
            k = sparks * (twinkle(i) if twinkle else 1.0)
            layer = np.zeros((FH, FW, 4), dtype=np.float32)
            layer[OY:OY + SH, OX:OX + SW] = premul(self.rgb, self.alpha * blob * np.clip(k, 0, 1))
            body = over(layer, body)

        cx, cy = OX + self.c_cx, OY + self.c_cy

        if halo > 0:
            glow = np.zeros((FH, FW), dtype=np.float32)
            glow[OY:OY + SH, OX:OX + SW] = self.crystal
            glow = np.clip(blur(glow, 7) * 1.6, 0, 1) * halo
            body = over(premul(np.broadcast_to(GLOW, (FH, FW, 3)), glow * 0.8), body)

        if paint_under:
            p = Painter()
            paint_under(p, cx, cy)
            body = over(p.out, body)

        # crystal layer, scaled around its lower tip so it always covers the drawn one
        c_rgb = self._heat(body_rgb.copy(), self.crystal_w, np.full((SH, SW), crystal), CRYSTAL_COLD)
        layer = np.zeros((FH, FW, 4), dtype=np.float32)
        layer[OY:OY + SH, OX:OX + SW] = premul(c_rgb, self.alpha * self.crystal * self.crystal_fade)
        layer = scale_about(layer, crystal_scale[0], crystal_scale[1], cx, OY + self.c_bottom)
        body = over(layer, body)

        body = scale_about(body, body_scale[0], body_scale[1], OX + SW / 2, OY + BASE_Y)

        if paint_over:
            p = Painter()
            paint_over(p, cx, cy - (body_scale[1] - 1) * (BASE_Y - self.c_cy))
            body = over(p.out, body)

        return to_image(np.clip(body, 0, 1))

    def _heat(self, rgb, weight, level, cold_tint):
        lum = self.lum[..., None]
        level = level[..., None]
        cold = lum * cold_tint * 0.75 + 0.02
        hot = rgb + (WHITE_HOT - rgb) * 0.8
        out = np.where(level < 1.0,
                       cold + (rgb - cold) * np.clip(level, 0, 1),
                       rgb + (hot - rgb) * np.clip(level - 1.0, 0, 1))
        w = weight[..., None]
        return rgb + (out - rgb) * w

    def _ambient(self, rgb, heat):
        """The stone around the lava is drawn warm; cool it or warm it with the heat."""
        delta = np.clip(blur(heat / 2.0, 5) * 2.0 - self.base_field, -0.16, 0.6)[..., None]
        return np.clip(rgb + delta * np.array([0.60, 0.26, 0.02]) * 0.9, 0, 1)

    # ---- the clips --------------------------------------------------------

    def idle(self, i, n):
        t = 2 * math.pi * i / n
        s = math.sin(t)
        return self.frame(
            lava=1 + 0.12 * s,
            crystal=1 + 0.16 * math.sin(t - 0.9),
            crystal_scale=(1.0, 1.0 + 0.025 * (1 - math.cos(t))),
            halo=0.22 + 0.14 * s,
            twinkle=lambda k: 0.55 + 0.45 * math.sin(t + k * 2.4))

    def windup(self, i, n):
        q = (i + 1) / n

        def gather(p, cx, cy):
            for k in range(6):
                a = k * math.pi / 3 + q * 1.2
                r = 16 + 26 * (1 - q)
                p.circle(cx + math.cos(a) * r, cy + math.sin(a) * r * 0.9, 1.2 + 1.3 * q, (255, 214, 96), 0.9)

        return self.frame(
            lava=1 + 0.45 * q,
            crystal=1 + 0.85 * q,
            crystal_scale=(1 + 0.10 * q, 1 + 0.14 * q),
            body_scale=(1 + 0.045 * q, 1 - 0.065 * q),
            halo=0.35 + 0.65 * q,
            paint_over=gather)

    def shot(self, i, n):
        if i == 0:
            def burst(p, cx, cy):
                p.star(cx, cy, 36, 15, 8, (255, 122, 24), 1.0, rot=0.2)
                p.star(cx, cy, 27, 12, 8, (255, 214, 70), 1.0, rot=0.2)
                p.circle(cx, cy, 11, (255, 250, 224))
            return self.frame(lava=1.5, crystal=1.9, crystal_scale=(1.12, 1.2),
                              body_scale=(0.95, 1.08), halo=1.0, paint_over=burst)
        if i == 1:
            def ring(p, cx, cy):
                p.ring(cx, cy, 31, 5, (255, 150, 40), 0.85)
                for k in range(8):
                    a = k * math.pi / 4 + 0.4
                    p.circle(cx + math.cos(a) * 41, cy + math.sin(a) * 41, 2.4, (255, 214, 96), 0.95)
            return self.frame(lava=0.75, crystal=0.45, body_scale=(1.025, 0.965), sparks=0.4, paint_over=ring)

        def fade(p, cx, cy):
            p.ring(cx, cy, 39, 2, (255, 170, 70), 0.4)
            for k in range(8):
                a = k * math.pi / 4 + 0.4
                p.circle(cx + math.cos(a) * 48, cy + math.sin(a) * 48 + 2, 1.5, (255, 200, 110), 0.6)
            self._smoke(p, cx, 0)
        return self.frame(lava=0.3, crystal=0.08, sparks=0.0, paint_over=fade)

    def recharge(self, i, n):
        p01 = i / (n - 1)
        crystal = smooth((p01 - 0.35) / 0.65)

        def smoke(p, cx, cy):
            self._smoke(p, cx, i + 1)

        return self.frame(front=p01, crystal=crystal, sparks=crystal,
                          halo=0.22 * crystal,
                          paint_over=smoke if i < 4 else None)

    def _smoke(self, p, cx, step):
        """Grey puffs leaving the dead crystal, 5 steps."""
        fade = 1 - step / 5
        top = OY + self.c_top
        for dx, dy, r in ((-5, 0, 5), (4, -5, 6), (-1, -11, 4.5)):
            p.circle(cx + dx + math.sin(step * 0.9 + dx) * 2, top + dy - step * 5,
                     r + step * 0.6, (74, 68, 82), 0.55 * fade)
            p.circle(cx + dx + math.sin(step * 0.9 + dx) * 2 - 1, top + dy - step * 5 - 1,
                     (r + step * 0.6) * 0.6, (128, 120, 134), 0.5 * fade)

    def frames(self):
        clips = {"Idle": self.idle, "Windup": self.windup, "Shot": self.shot, "Recharge": self.recharge}
        return [(phase, i, clips[phase](i, n)) for phase, n in PHASES for i in range(n)]


# ---------------------------------------------------------------- Unity meta

def stable_guid(name):
    return hashlib.md5(("Project2026/TowerAnim/" + name).encode()).hexdigest()


def stable_id(name):
    return int(hashlib.md5(name.encode()).hexdigest()[:15], 16) + 1000   # positive, fits in int64


def write_meta(source_meta, sheet_path, sprites, sheet_h, k=1):
    """k: how many times larger than 160x288 a frame is. sheet_h is the real height of the sheet."""
    with open(source_meta, encoding="utf-8") as f:
        text = f.read()
    side = max(COLS * FW * k, sheet_h)
    limit = 2048
    while limit < side:
        limit *= 2
    text = re.sub(r"^( *maxTextureSize: )(\d+)$", lambda m: m.group(1) + str(max(limit, int(m.group(2)))), text, flags=re.M)

    def cut(text, start, end, replacement):
        a = text.index(start)
        b = text.index(end, a)
        return text[:a] + replacement + text[b:]

    name = os.path.basename(sheet_path)
    table = "  internalIDToNameTable:\n" + "".join(
        f"  - first:\n      213: {sid}\n    second: {sname}\n" for sname, sid, _ in sprites)
    text = cut(text, "  internalIDToNameTable:", "  externalObjects:", table)
    text = cut(text, "guid: ", "\n", "guid: " + stable_guid(name))
    text = text.replace("  spriteMode: 1\n", "  spriteMode: 2\n")
    assert "  spriteMode: 2\n" in text

    pivot_x = (OX + SW / 2) / FW
    pivot_y = (FH - (OY + SH / 2)) / FH
    sheet = "  spriteSheet:\n    serializedVersion: 2\n    sprites:\n"
    for sname, sid, (col, row) in sprites:
        sheet += (
            "    - serializedVersion: 2\n"
            f"      name: {sname}\n"
            "      rect:\n"
            "        serializedVersion: 2\n"
            f"        x: {col * FW * k}\n"
            f"        y: {sheet_h - (row + 1) * FH * k}\n"
            f"        width: {FW * k}\n"
            f"        height: {FH * k}\n"
            "      alignment: 9\n"
            f"      pivot: {{x: {pivot_x:.6g}, y: {pivot_y:.6g}}}\n"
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
        + "".join(f"      {sname}: {sid}\n" for sname, sid, _ in sprites))
    text = cut(text, "  spriteSheet:", "  mipmapLimitGroupName:", sheet)

    with open(sheet_path + ".meta", "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ---------------------------------------------------------------- main

def main():
    preview_dir = sys.argv[1] if len(sys.argv) > 1 else None
    manifest = {}

    for name, params in TOWERS.items():
        tower = Tower(name, params["box"])
        frames = tower.frames()
        rows = math.ceil(len(frames) / COLS)
        sheet = Image.new("RGBA", (COLS * FW, rows * FH), (0, 0, 0, 0))
        sprites = []
        entry = {"guid": stable_guid(name + "_Anim.png")}

        for index, (phase, i, image) in enumerate(frames):
            col, row = index % COLS, index // COLS
            sheet.paste(image, (col * FW, row * FH))
            sprite_name = f"{name}_{phase}_{i}"
            sprites.append((sprite_name, stable_id(sprite_name), (col, row)))
            entry.setdefault(phase, []).append(stable_id(sprite_name))

        sheet_path = os.path.join(SRC_DIR, name + "_Anim.png")
        sheet.save(sheet_path)
        write_meta(os.path.join(SRC_DIR, name + ".png.meta"), sheet_path, sprites, sheet.height)
        manifest[name] = entry
        print(f"{name}: {len(frames)} frames -> {sheet_path}")

        if preview_dir:
            os.makedirs(preview_dir, exist_ok=True)
            bg = Image.new("RGBA", sheet.size, (92, 122, 72, 255))
            bg.alpha_composite(sheet)
            bg.save(os.path.join(preview_dir, name + "_contact.png"))

            # idle x2, then the attack cycle at roughly game timing (0.6 s windup, 1.4 s cooldown)
            timeline = [("Idle", 125)] * 12 + [("Windup", 150)] * 4 + [("Shot", 70)] * 3 + [("Recharge", 150)] * 8
            by_phase = {}
            for phase, i, image in frames:
                by_phase.setdefault(phase, []).append(image)
            counters, gif, durations = {}, [], []
            for phase, ms in timeline:
                k = counters.get(phase, 0)
                counters[phase] = k + 1
                canvas = Image.new("RGBA", (FW, FH), (92, 122, 72, 255))
                canvas.alpha_composite(by_phase[phase][k % len(by_phase[phase])])
                gif.append(canvas.convert("RGB").resize((FW * 2, FH * 2), Image.NEAREST))
                durations.append(ms)
            gif[0].save(os.path.join(preview_dir, name + ".gif"), save_all=True,
                        append_images=gif[1:], duration=durations, loop=0)

            debug = np.zeros((SH, SW, 3), dtype=np.float32)
            debug[..., 0] = tower.lava
            debug[..., 1] = tower.crystal
            debug[..., 2] = tower.air
            Image.fromarray((debug * 255).astype(np.uint8)).resize((SW * 3, SH * 3), Image.NEAREST).save(
                os.path.join(preview_dir, name + "_masks.png"))

    with open(MANIFEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
