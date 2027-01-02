# Builds the motion mask for the animated main-menu backdrop (MenuBackdrop.shader).
# Output: Assets/Sources/My/UI/MenuBackMotion.png, one pixel per pixel of the old art (MenuBack.png is SCALE times larger,
# see redraw.py), each channel 0..1:
#   R unused (trees stay still: a warp of a flat picture made them wobble like jelly), G water flow, B cloth, A cloud drift.
# The regions are found on the old art: redraw.py leaves everything in its place, and the old art has no outlines around
# the clouds that would fall out of their colours.
# Regions are in pixels of the old art (origin top-left). Re-run after changing them:  python make_mask.py [preview.png]
# The PNG can also be touched up by hand afterwards.
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import add_chimney
import flag

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent.parent / 'Assets' / 'Sources' / 'My' / 'UI'
OUT = ASSETS / 'MenuBackMotion.png'

# River: blue pixels inside these polygons.
WATER = [
    [(540, 330), (720, 330), (720, 470), (540, 470)],
    [(720, 455), (1020, 470), (1020, 565), (730, 560)],
]
# The bridge with the shade under its arch: its stones are as blue as the water.
BRIDGE = [(670, 468), (672, 459), (693, 446), (722, 441), (748, 445), (782, 459), (783, 468), (774, 478), (762, 483),
          (755, 482), (742, 476), (737, 475), (733, 485), (700, 485), (690, 471), (678, 472)]

# Cloth: the flags of flag.py. Their shape is grown by CLOTH_GROW px: the wave must not leave an edge behind. The strength
# ramps from 0 at the pole to the `motion` of the flag at RAMP_FULL of the way to the free end. The shader multiplies it by
# its amplitude (2 px).
CLOTH_GROW = 5
RAMP_FULL = 0.6

# Clouds: cloud-coloured pixels inside these boxes; the drift also moves the sky right around them.
# The cloud behind the castle (1150..1290, 35..105) stays still: towers and the cliff hug it, a drift there leaves seams.
CLOUDS = [(280, 5, 515, 95), (705, 0, 1015, 100), (535, 100, 690, 170)]
# The left cloud touches the mountain: nothing drifts up to the first x, everything from the second one on. A short way
# between them would fold the outline of the cloud.
CLOUD_RAMP = 298, 330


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


def main():
    src = add_chimney.with_chimney()
    w, h = src.size
    hsv = np.asarray(src.convert('HSV'), dtype=np.float32) / 255.0
    hue, sat, val = hsv[..., 0] * 360.0, hsv[..., 1], hsv[..., 2]

    r = np.zeros((h, w), np.float32)

    # G: blue river pixels.
    blue = (hue > 180) & (hue < 235) & (sat > 0.18) & (val > 0.35)
    g = blur(poly_mask((w, h), WATER) * blue * (1 - poly_mask((w, h), [BRIDGE])), 1.5)

    # B: each cloth, grown a little, times the ramp from the pole. The soft edge lets the sky beside it follow.
    b = np.zeros((h, w), np.float32)
    for f in flag.MENU:
        drawn, x0, y0 = flag.place(f, 2, pole=False)
        shape = flag.shrink(drawn[..., 3:], 2)[..., 0]
        x0, y0 = x0 // 2, y0 // 2
        cloth = np.zeros((h, w), np.float32)
        shape, y0 = shape[max(-y0, 0):, :w - x0], max(y0, 0)  # the flag of the main tower starts above the picture
        cloth[y0:y0 + shape.shape[0], x0:x0 + shape.shape[1]] = shape
        cloth = blur(dilate(cloth, CLOTH_GROW), 1.0)
        (tx, ty), (fx, fy) = f['tip'], f['foot']
        pole = tx + (np.arange(h) - ty) * (fx - tx) / (fy - ty)
        ramp = np.clip((np.arange(w)[None, :] - pole[:, None] - 2) / (f['length'] * RAMP_FULL), 0, 1)
        b = np.maximum(b, cloth * ramp * f['motion'])

    # A: cloud pixels, grown into the sky around them, never over the castle or the mountains.
    cloudy = (((hue > 240) & (hue < 340)) | ((hue > 8) & (hue < 50))) & (sat > 0.28)
    sky = (hue > 180) & (hue < 220) & (sat > 0.3) & (val > 0.65)
    boxes = poly_mask((w, h), [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, y0, x1, y1 in CLOUDS])
    keep = np.clip((np.arange(w) - CLOUD_RAMP[0]) / (CLOUD_RAMP[1] - CLOUD_RAMP[0]), 0, 1).astype(np.float32)[None, :]
    core = boxes * cloudy
    a = dilate(core, 6) * (cloudy | sky) * boxes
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
