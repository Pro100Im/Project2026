# Builds the motion mask for the animated main-menu backdrop (MenuBackdrop.shader).
# Output: Assets/Sources/My/UI/MenuBackMotion.png, same size as MenuBack.png, each channel 0..1:
#   R unused (trees stay still: a warp of a flat picture made them wobble like jelly), G water flow,
#   B cloth (stepped pixel-art frames, see MenuBackdrop.shader), A cloud drift.
# Regions are in MenuBack pixels (origin top-left). Re-run after changing them:  python make_mask.py [preview.png]
# The PNG can also be touched up by hand afterwards.
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent.parent / 'Assets' / 'Sources' / 'My' / 'UI'
SRC = ASSETS / 'MenuBack.png'
OUT = ASSETS / 'MenuBackMotion.png'

# River: blue pixels inside these polygons.
WATER = [
    [(540, 330), (720, 330), (720, 470), (540, 470)],
    [(720, 455), (1020, 470), (1020, 565), (730, 560)],
]

# Cloth: (pole x, top, free-end x, bottom). Only the cloth inside the box moves (its light/beige fill and dark outline,
# grown by CLOTH_GROW px so a step never leaves an edge behind). The strength ramps from 0 at the pole to 1 at the free end.
CLOTH = [
    (1123, 8, 1152, 32),
    (1058, 52, 1078, 68),
    (1197, 68, 1215, 84),
    (1290, 466, 1372, 548),
]
CLOTH_GROW = 3

# Clouds: cloud-coloured pixels inside these boxes; the drift also moves the sky right around them.
# The cloud behind the castle (1150..1290, 35..105) stays still: towers and the cliff hug it, a drift there leaves seams.
CLOUDS = [(280, 5, 515, 95), (705, 0, 1015, 100), (535, 100, 690, 170)]
# Never drift these (the mountain top next to the left cloud).
NO_CLOUD = [(230, 40, 300, 120)]


def poly_mask(size, polys, value=1.0):
    img = Image.new('F', size, 0.0)
    d = ImageDraw.Draw(img)
    for p in polys:
        d.polygon(p, fill=value)
    return np.asarray(img, dtype=np.float32)


def blur(a, r):
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'L').filter(ImageFilter.GaussianBlur(r))
    return np.asarray(img, dtype=np.float32) / 255.0


def dilate(a, px):
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), 'L').filter(ImageFilter.MaxFilter(px * 2 + 1))
    return np.asarray(img, dtype=np.float32) / 255.0


def largest_piece(a):
    """Keeps the largest 8-connected piece of a 0/1 mask (the cloth; drops dark leaves and specks near it)."""
    on = a > 0.5
    seen = np.zeros_like(on)
    best = []
    for y0, x0 in zip(*np.nonzero(on)):
        if seen[y0, x0]:
            continue
        piece, stack = [], [(y0, x0)]
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            piece.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < on.shape[0] and 0 <= nx < on.shape[1] and on[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if len(piece) > len(best):
            best = piece
    out = np.zeros(a.shape, np.float32)
    for y, x in best:
        out[y, x] = 1.0
    return out


def main():
    src = Image.open(SRC).convert('RGB')
    w, h = src.size
    hsv = np.asarray(src.convert('HSV'), dtype=np.float32) / 255.0
    hue, sat, val = hsv[..., 0] * 360.0, hsv[..., 1], hsv[..., 2]

    r = np.zeros((h, w), np.float32)

    # G: blue river pixels.
    blue = (hue > 180) & (hue < 235) & (sat > 0.18) & (val > 0.35)
    g = blur(poly_mask((w, h), WATER) * blue, 1.5)

    # B: cloth pixels in each box, grown a little, times the ramp from the pole. No blur: the shader steps it in whole pixels.
    clothy = (val < 0.35) | ((sat < 0.3) & (val > 0.55)) | ((hue > 20) & (hue < 60) & (sat > 0.09) & (val > 0.45))
    b = np.zeros((h, w), np.float32)
    for pole, top, end, bottom in CLOTH:
        lo, hi = min(pole, end), max(pole, end)
        inbox = np.zeros((h, w), np.float32)
        inbox[top:bottom + 1, lo:hi + 1] = 1.0
        cloth = dilate(largest_piece(inbox * clothy), CLOTH_GROW) * inbox
        ramp = np.clip(np.abs(np.arange(w) - pole) / max(1, abs(end - pole)), 0, 1)[None, :]
        b = np.maximum(b, cloth * ramp)

    # A: cloud pixels, grown into the sky around them, never over the castle or the mountains.
    cloudy = (((hue > 240) & (hue < 340)) | ((hue > 8) & (hue < 50))) & (sat > 0.28)
    sky = (hue > 180) & (hue < 220) & (sat > 0.3) & (val > 0.65)
    boxes = poly_mask((w, h), [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, y0, x1, y1 in CLOUDS])
    keep = 1.0 - poly_mask((w, h), [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, y0, x1, y1 in NO_CLOUD])
    core = boxes * cloudy
    a = dilate(core, 6) * (cloudy | sky) * boxes * keep
    a = blur(a, 2.0) * keep

    rgba = np.stack([r, g, b, a], axis=-1)
    Image.fromarray((np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGBA').save(OUT)
    print('wrote', OUT)

    if len(sys.argv) > 1:
        base = np.asarray(src, dtype=np.float32) / 255.0 * 0.45
        tint = np.array([[0.2, 1, 0.2], [0.2, 0.5, 1], [1, 0.2, 0.2], [1, 1, 1]], np.float32)
        over = base.copy()
        for i in range(4):
            over = over * (1 - rgba[..., i:i + 1] * 0.7) + tint[i] * rgba[..., i:i + 1] * 0.7
        Image.fromarray((np.clip(over, 0, 1) * 255).astype(np.uint8), 'RGB').save(sys.argv[1])
        print('preview', sys.argv[1])


if __name__ == '__main__':
    main()
