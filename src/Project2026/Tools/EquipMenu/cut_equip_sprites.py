"""Cuts the equipment menu art out of the mockup (source/equip_mockup.png, 1376x768).

Output: Assets/Sources/My/UI/Town/Equipment/
  EquipPanel.png      wooden frame with metal corners and the paper, emptied of its content
  EquipPicker.png     the same frame, narrower: the drawer that slides out from under the panel
  EquipUnitSlot.png / EquipUnitSlotEmpty.png      steel slot frame, clean / with the "no item" sign
  EquipMagicSlot.png / EquipMagicSlotEmpty.png    purple arch frame, clean / with the "no item" sign

Captions are never taken from the mockup: they are live labels in the UXML.
Run: python Tools/EquipMenu/cut_equip_sprites.py
"""
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).resolve().parent / "source" / "equip_mockup.png"
OUT = ROOT / "Assets" / "Sources" / "My" / "UI" / "Town" / "Equipment"

# Panel in the mockup: metal corners reach (264, 265)-(1120, 500); the wood between them is inset.
PANEL_LEFT, PANEL_TOP, PANEL_BOTTOM = 264, 265, 500
SIDE_WIDTH = 71            # left end: corner plates, post, ivy, the paper's edge
SAMPLE = (342, 346)        # the only columns clear of both the corner plate and the first slot
WOOD_INSET_X = 4           # wood post starts this far right of the corner plates
WOOD_INSET_TOP = 5
WOOD_INSET_BOTTOM = 5
CORNER_ALONG_TOP = 74      # how far a corner plate runs along the horizontal edge
CORNER_ALONG_SIDE = (72, 68)  # ... and down / up the vertical edge (top plate, bottom plate)


def panel(source, width):
    height = PANEL_BOTTOM - PANEL_TOP
    left = source.crop((PANEL_LEFT, PANEL_TOP, PANEL_LEFT + SIDE_WIDTH, PANEL_BOTTOM)).convert("RGBA")

    image = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    pixels = image.load()

    # The frame and the paper do not change along the panel, so the middle is each row's own colour
    # stretched across: no slots, no captions and no repeating pattern.
    for y in range(height):
        samples = [source.getpixel((x, PANEL_TOP + y)) for x in range(SAMPLE[0], SAMPLE[1])]
        color = tuple(sorted(sample[i] for sample in samples)[len(samples) // 2] for i in range(3)) + (255,)

        for x in range(SIDE_WIDTH, width - SIDE_WIDTH):
            pixels[x, y] = color

    image.paste(left, (0, 0))
    image.paste(left.transpose(Image.FLIP_LEFT_RIGHT), (width - SIDE_WIDTH, 0))

    # Everything outside the wood and the corner plates is the town behind the mockup: make it see-through.
    top_plate, bottom_plate = CORNER_ALONG_SIDE

    for y in range(height):
        for x in range(width):
            edge_x = min(x, width - 1 - x)
            in_top_plate = y < top_plate and edge_x < CORNER_ALONG_TOP
            in_bottom_plate = y >= height - bottom_plate and edge_x < CORNER_ALONG_TOP
            outside_wood = (
                edge_x < WOOD_INSET_X
                or y < WOOD_INSET_TOP
                or y >= height - WOOD_INSET_BOTTOM
            )

            if outside_wood and not (in_top_plate or in_bottom_plate):
                pixels[x, y] = (0, 0, 0, 0)
            elif outside_wood:
                # Inside a plate's bounding box but past its ends.
                along_top = (y < WOOD_INSET_TOP or y >= height - WOOD_INSET_BOTTOM) and edge_x >= CORNER_ALONG_TOP
                if along_top:
                    pixels[x, y] = (0, 0, 0, 0)

    return image


def cut_out(source, box, tolerance=38):
    """Crops a slot frame and clears the paper around it (flood fill from the crop's border)."""
    image = source.crop(box).convert("RGBA")
    pixels = image.load()
    width, height = image.size
    seen = [[False] * width for _ in range(height)]
    queue = deque()

    for x in range(width):
        queue.append((x, 0, pixels[x, 0]))
        queue.append((x, height - 1, pixels[x, height - 1]))

    for y in range(height):
        queue.append((0, y, pixels[0, y]))
        queue.append((width - 1, y, pixels[width - 1, y]))

    paper = pixels[0, height // 2]

    def is_paper(color):
        return sum(abs(color[i] - paper[i]) for i in range(3)) < tolerance * 3 and color[0] > 170 and color[2] < 190

    while queue:
        x, y, _ = queue.popleft()

        if x < 0 or y < 0 or x >= width or y >= height or seen[y][x]:
            continue

        seen[y][x] = True

        if not is_paper(pixels[x, y]):
            continue

        pixels[x, y] = (0, 0, 0, 0)

        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            queue.append((x + dx, y + dy, None))

    return image


def erase(image, origin, rect, band):
    """Paints over a rect with each row's own colour, sampled from a clean band of columns in that row."""
    pixels = image.load()
    ox, oy = origin
    x0, y0, x1, y1 = rect[0] - ox, rect[1] - oy, rect[2] - ox, rect[3] - oy
    b0, b1 = band[0] - ox, band[1] - ox

    for y in range(y0, y1):
        samples = [pixels[x, y] for x in range(b0, b1)]
        color = tuple(sorted(sample[i] for sample in samples)[len(samples) // 2] for i in range(3)) + (255,)

        for x in range(x0, x1):
            pixels[x, y] = color


def slot(source, box, icon, caption, band):
    origin = box[:2]
    empty = cut_out(source, box)
    erase(empty, origin, caption, band)
    clean = empty.copy()
    erase(clean, origin, icon, band)
    return clean, empty


def main():
    source = Image.open(SOURCE).convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)

    panel(source, 856).save(OUT / "EquipPanel.png")
    panel(source, 770).save(OUT / "EquipPicker.png")

    unit, unit_empty = slot(
        source,
        box=(561, 338, 657, 453),
        icon=(584, 359, 632, 410),
        caption=(583, 424, 633, 438),
        band=(574, 582))
    unit.save(OUT / "EquipUnitSlot.png")
    unit_empty.save(OUT / "EquipUnitSlotEmpty.png")

    magic, magic_empty = slot(
        source,
        box=(940, 329, 1036, 454),
        icon=(964, 361, 1012, 409),
        caption=(963, 423, 1012, 438),
        band=(961, 964))
    magic.save(OUT / "EquipMagicSlot.png")
    magic_empty.save(OUT / "EquipMagicSlotEmpty.png")

    for path in sorted(OUT.glob("*.png")):
        print(path.name, Image.open(path).size)


if __name__ == "__main__":
    main()
