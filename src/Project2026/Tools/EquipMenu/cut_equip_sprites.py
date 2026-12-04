"""Builds the equipment menu art.

Output: Assets/Sources/My/UI/Town/Equipment/
  EquipPanel.png      the build window's frame (BuildPanel.png), shortened: same wood, plates, ivy and paper
  EquipPicker.png     the same frame, narrower: the drawer that slides out from under the panel
  EquipUnitSlot.png / EquipUnitSlotEmpty.png      steel slot frame, clean / with the "no item" sign
  EquipMagicSlot.png / EquipMagicSlotEmpty.png    purple arch frame, clean / with the "no item" sign

The frames are cut down from the build window's art, never stretched, so both windows share one look.
The slots come from the mockup (source/equip_mockup.png, 1376x768).
Captions are never taken from the mockup: they are live labels in the UXML.
Run: python Tools/EquipMenu/cut_equip_sprites.py
"""
from collections import deque
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).resolve().parent / "source" / "equip_mockup.png"
BUILD_PANEL = ROOT / "Assets" / "Sources" / "My" / "UI" / "Town" / "BuildPanel.png"
OUT = ROOT / "Assets" / "Sources" / "My" / "UI" / "Town" / "Equipment"

# BuildPanel.png is 1052x530. Rows kept: the top down to a gap in the ivy on both posts, then from below
# the left post's lower ivy to the bottom. Short fade: anything longer would ghost the leaves.
ROWS_TOP_END = 195
ROWS_BOTTOM_START = 427
ROW_FADE = 3
# Columns are dropped around the centre, where the paper is one flat colour; the fade hides the wood grain's seam.
COLUMN_FADE = 24


def drop_middle(image, keep, resume, fade, vertical):
    """Removes [keep, resume) along one axis and cross-fades the last `fade` lines before the seam."""
    width, height = image.size
    length = height if vertical else width

    def lines(start, end):
        return image.crop((0, start, width, end) if vertical else (start, 0, end, height))

    size = (width, keep + length - resume) if vertical else (keep + length - resume, height)
    result = Image.new("RGBA", size, (0, 0, 0, 0))

    def put(piece, at):
        result.paste(piece, (0, at) if vertical else (at, 0))

    put(lines(0, keep - fade), 0)
    put(lines(resume, length), keep)

    for i in range(fade):
        before = lines(keep - fade + i, keep - fade + i + 1)
        after = lines(resume - fade + i, resume - fade + i + 1)
        put(Image.blend(before, after, (i + 1) / (fade + 1)), keep - fade + i)

    return result


def panel(build, width):
    image = drop_middle(build, ROWS_TOP_END, ROWS_BOTTOM_START, ROW_FADE, vertical=True)
    removed = image.size[0] - width
    keep = (image.size[0] - removed) // 2
    return drop_middle(image, keep, keep + removed, COLUMN_FADE, vertical=False)


def cut_out(source, box, tolerance=38):
    """Crops a slot frame and clears the paper around it (flood fill from the crop's border)."""
    image = source.crop(box).convert("RGBA")
    pixels = image.load()
    width, height = image.size
    seen = [[False] * width for _ in range(height)]
    queue = deque()

    for x in range(width):
        queue.append((x, 0))
        queue.append((x, height - 1))

    for y in range(height):
        queue.append((0, y))
        queue.append((width - 1, y))

    paper = pixels[0, height // 2]

    def is_paper(color, slack=1.0):
        return (
            sum(abs(color[i] - paper[i]) for i in range(3)) < tolerance * 3 * slack
            and color[0] > 170 / slack
            and color[2] < 190)

    while queue:
        x, y = queue.popleft()

        if x < 0 or y < 0 or x >= width or y >= height or seen[y][x]:
            continue

        seen[y][x] = True

        if not is_paper(pixels[x, y]):
            continue

        pixels[x, y] = (0, 0, 0, 0)

        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            queue.append((x + dx, y + dy))

    def on_edge(x, y):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if nx < 0 or ny < 0 or nx >= width or ny >= height or pixels[nx, ny][3] == 0:
                return True
        return False

    # The frame's outline is anti-aliased into the paper in the mockup: peel that light rim off.
    for _ in range(2):
        rim = [
            (x, y)
            for y in range(height)
            for x in range(width)
            if pixels[x, y][3] and on_edge(x, y) and is_paper(pixels[x, y], slack=1.6)
        ]

        for x, y in rim:
            pixels[x, y] = (0, 0, 0, 0)

    # A hard 0/255 edge shows as a staircase once scaled: soften the outline inwards only.
    alpha = image.getchannel("A")
    soft = alpha.filter(ImageFilter.GaussianBlur(0.7))
    image.putalpha(Image.composite(soft, alpha, alpha))
    return image


def erase(image, origin, rect):
    """Paints over a rect, each column fading from the pixel above the rect to the pixel below it."""
    pixels = image.load()
    ox, oy = origin
    x0, y0, x1, y1 = rect[0] - ox, rect[1] - oy, rect[2] - ox, rect[3] - oy

    # One colour per end, averaged along the edge: the slot's inside is flat, single pixels are noise.
    def edge(y):
        row = [pixels[x, y] for x in range(x0, x1)]
        return [sorted(c[i] for c in row)[len(row) // 2] for i in range(3)]

    top, bottom = edge(y0 - 2), edge(y1 + 1)

    for y in range(y0, y1):
        t = (y - y0 + 1) / (y1 - y0 + 1)
        color = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,)

        for x in range(x0, x1):
            pixels[x, y] = color


def slot(source, box, icon, caption):
    origin = box[:2]
    empty = cut_out(source, box)
    erase(empty, origin, caption)
    clean = empty.copy()
    erase(clean, origin, icon)
    return clean, empty


def main():
    source = Image.open(SOURCE).convert("RGB")
    build = Image.open(BUILD_PANEL).convert("RGBA")
    OUT.mkdir(parents=True, exist_ok=True)

    panel(build, 954).save(OUT / "EquipPanel.png")
    panel(build, 868).save(OUT / "EquipPicker.png")

    unit, unit_empty = slot(
        source,
        box=(561, 338, 657, 453),
        icon=(584, 359, 632, 410),
        caption=(583, 424, 633, 438))
    unit.save(OUT / "EquipUnitSlot.png")
    unit_empty.save(OUT / "EquipUnitSlotEmpty.png")

    magic, magic_empty = slot(
        source,
        box=(940, 329, 1036, 454),
        icon=(964, 361, 1012, 409),
        caption=(963, 423, 1012, 438))
    magic.save(OUT / "EquipMagicSlot.png")
    magic_empty.save(OUT / "EquipMagicSlotEmpty.png")

    for path in sorted(OUT.glob("*.png")):
        print(path.name, Image.open(path).size)


if __name__ == "__main__":
    main()
