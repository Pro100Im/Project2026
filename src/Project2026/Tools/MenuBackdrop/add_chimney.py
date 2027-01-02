# Paints a stone chimney on the roof of the front house of the main-menu art, so the backdrop smoke
# (MenuBackdropSettings.SmokeAPoint = just inside the CAP opening) has something to come out of.
# The untouched art is kept next to this script as MenuBack.src.png, the chimney is painted over a copy of it in memory.
# redraw.py starts from that picture; the game gets only what redraw.py makes of it.
# Positions are art pixels (origin top-left). Look at it alone:  python add_chimney.py preview.png
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SRC = HERE / 'MenuBack.src.png'

SS = 4  # supersampling: the art has soft 2 px outlines, not hard pixels

BODY = (578, 590)        # left, right
BODY_TOP = 465
CAP = (576, 460, 592, 466)
# Top edge of the roof ridge beam the chimney stands behind: y = RIDGE_Y + (x - RIDGE_X) * RIDGE_SLOPE.
RIDGE_X, RIDGE_Y, RIDGE_SLOPE = 560, 478.5, 0.125

OUTLINE = (44, 24, 20)
STONE = (186, 178, 170)
STONE_LIGHT = (214, 208, 198)
STONE_SHADE = (132, 124, 126)
OUTLINE_W = 1.6


def ridge(x):
    return RIDGE_Y + (x - RIDGE_X) * RIDGE_SLOPE


def with_chimney():
    """The old art with the chimney, RGB, 1376 x 768."""
    art = Image.open(SRC).convert('RGB')
    x0, y0, x1, y1 = CAP[0] - 4, CAP[1] - 4, CAP[2] + 4, int(ridge(BODY[1])) + 4
    layer = Image.new('RGBA', ((x1 - x0) * SS, (y1 - y0) * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    def pt(x, y):
        return ((x - x0) * SS, (y - y0) * SS)

    def quad(l, t, r, bl, br, fill):
        d.polygon([pt(l, t), pt(r, t), pt(r, br), pt(l, bl)], fill=fill)

    l, r = BODY
    w = OUTLINE_W
    # Body: outline, stone, lit left edge, shaded right third, two mortar lines. The bottom follows the ridge beam.
    quad(l, BODY_TOP, r, ridge(l), ridge(r), OUTLINE)
    quad(l + w, BODY_TOP, r - w, ridge(l + w), ridge(r - w), STONE)
    quad(l + w, BODY_TOP, l + w + 2, ridge(l + w), ridge(l + w + 2), STONE_LIGHT)
    quad(r - w - 4, BODY_TOP, r - w, ridge(r - w - 4), ridge(r - w), STONE_SHADE)
    for i, y in enumerate((470.0, 475.0)):
        d.line([pt(l + w, y), pt(r - w, y + (r - l) * RIDGE_SLOPE)], fill=STONE_SHADE, width=SS // 2)
        mid = l + 4 + i * 3
        d.line([pt(mid, y - 4), pt(mid, y)], fill=STONE_SHADE, width=SS // 2)

    # Cap: a wider slab with a dark opening on top.
    cl, ct, cr, cb = CAP
    d.rectangle([pt(cl, ct), pt(cr, cb)], fill=OUTLINE)
    d.rectangle([pt(cl + w, ct + w), pt(cr - w, cb - w)], fill=STONE_LIGHT)
    d.rectangle([pt(cr - w - 4, ct + w), pt(cr - w, cb - w)], fill=STONE)
    d.rectangle([pt(cl + 4, ct + w), pt(cr - 5, ct + w + 1.2)], fill=OUTLINE)

    small = layer.resize((x1 - x0, y1 - y0), Image.LANCZOS)
    art.paste(small, (x0, y0), small)
    return art


if __name__ == '__main__':
    with_chimney().save(sys.argv[1])
    print('wrote', sys.argv[1], 'smoke point:', ((CAP[0] + CAP[2]) // 2, CAP[1] + 2))
