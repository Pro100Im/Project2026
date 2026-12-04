"""Cuts the battle HUD art out of the mockup (source/battle_hud_mockup.png, 1376x768).

Output: Assets/Sources/My/UI/Game/Hud/
  HudSlotBar.png           wooden bar with steel posts, emptied of its slots
  HudWavePlate.png         parchment plate in a dark frame, emptied of its text
  HudStartButton.png       red button without the bonus tag (left half mirrored), no caption
  HudStartButtonEarly.png  the same button with the gold bonus tag and its coin, no caption, no amount
  HudResourceBar.png       resource board, emptied of icons and amounts
  HudGear.png              settings button
  HudEnemyIcon.png         enemy head for the "enemies left" counter

Captions and numbers are never taken from the mockup: they are live labels in the UXML.
Slot frames are not cut here: the bar reuses Town/Equipment/Equip*Slot*.png.
Run: python Tools/BattleHud/cut_battle_hud_sprites.py
"""
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SOURCE = Path(__file__).resolve().parent / "source" / "battle_hud_mockup.png"
OUT = ROOT / "Assets" / "Sources" / "My" / "UI" / "Game" / "Hud"

CLEAR = (0, 0, 0, 0)


def luminance(color):
    return (color[0] * 299 + color[1] * 587 + color[2] * 114) // 1000


def is_water(color):
    """The teal sea behind the HUD, including its pale foam."""
    r, g, b = color[:3]
    return (g - r > 28 and b - r > 28) or (r > 150 and g > 185 and b > 170)


def clear_outside(image, is_background, sides="ltrb"):
    """Flood fill from the chosen borders: everything reachable through background pixels goes see-through."""
    pixels = image.load()
    width, height = image.size
    seen = [[False] * width for _ in range(height)]
    queue = deque()

    if "t" in sides:
        queue.extend((x, 0) for x in range(width))
    if "b" in sides:
        queue.extend((x, height - 1) for x in range(width))
    if "l" in sides:
        queue.extend((0, y) for y in range(height))
    if "r" in sides:
        queue.extend((width - 1, y) for y in range(height))

    while queue:
        x, y = queue.popleft()

        if x < 0 or y < 0 or x >= width or y >= height or seen[y][x]:
            continue

        seen[y][x] = True

        if pixels[x, y][3] == 0 or not is_background(pixels[x, y]):
            continue

        pixels[x, y] = CLEAR

        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            queue.append((x + dx, y + dy))

    return image


def row_median(pixels, y, band):
    samples = [pixels[x, y] for x in range(band[0], band[1])]
    return tuple(sorted(sample[i] for sample in samples)[len(samples) // 2] for i in range(3)) + (255,)


def erase(image, origin, rect, band):
    """Paints over a rect with each row's own colour, sampled from a clean band of columns in that row."""
    pixels = image.load()
    ox, oy = origin
    x0, y0, x1, y1 = rect[0] - ox, rect[1] - oy, rect[2] - ox, rect[3] - oy
    b0, b1 = band[0] - ox, band[1] - ox

    for y in range(y0, y1):
        color = row_median(pixels, y, (b0, b1))

        for x in range(x0, x1):
            pixels[x, y] = color


def mirrored(left):
    """A symmetric piece out of its left half."""
    width, height = left.size
    image = Image.new("RGBA", (width * 2, height), CLEAR)
    image.paste(left, (0, 0))
    image.paste(left.transpose(Image.FLIP_LEFT_RIGHT), (width, 0))
    return image


# ---- Slot bar: left post + plank rows stretched across + the post mirrored ----
BAR_BOX = (157, 652, 742, 768)
BAR_END_WIDTH = 30          # steel post and the plank's shaded start
BAR_BAND = (668, 690)       # columns right of the last slot: bare planks, clear of the ivy


def slot_bar(source):
    left, top, right, bottom = BAR_BOX
    width, height = right - left, bottom - top
    end = source.crop((left, top, left + BAR_END_WIDTH, bottom)).convert("RGBA")
    rgb = source.load()

    image = Image.new("RGBA", (width, height), CLEAR)
    pixels = image.load()

    for y in range(height):
        samples = [rgb[x, top + y] for x in range(*BAR_BAND)]
        color = tuple(sorted(sample[i] for sample in samples)[len(samples) // 2] for i in range(3)) + (255,)

        for x in range(BAR_END_WIDTH, width - BAR_END_WIDTH):
            pixels[x, y] = color

    image.paste(end, (0, 0))
    image.paste(end.transpose(Image.FLIP_LEFT_RIGHT), (width - BAR_END_WIDTH, 0))

    return clear_outside(image, is_water, sides="ltr")


# ---- Wave plate ----
PLATE_BOX = (766, 656, 1000, 766)
PLATE_TEXT = (800, 684, 948, 754)   # "WAVE 1/6", the enemy head and the counter
PLATE_BAND = (783, 797)             # bare parchment left of the caption


def wave_plate(source):
    image = source.crop(PLATE_BOX).convert("RGBA")
    erase(image, PLATE_BOX[:2], PLATE_TEXT, PLATE_BAND)
    return clear_outside(image, is_water)


ENEMY_BOX = (831, 714, 871, 751)


def enemy_icon(source):
    image = source.crop(ENEMY_BOX).convert("RGBA")
    paper = image.getpixel((0, 0))

    def is_paper(color):
        return sum(abs(color[i] - paper[i]) for i in range(3)) < 110 and color[0] > 170

    return clear_outside(image, is_paper)


# ---- Start button ----
BUTTON_BOX = (1012, 656, 1344, 766)
BUTTON_TEXT = (1070, 692, 1279, 721)
BUTTON_BAND = (1056, 1067)          # plain maroon between the left ornament and the caption
BUTTON_HALF = 166

# The bonus tag is a diagonal gold band across the right corner.
TAG_EDGE_A = (1334, 661)            # two points on the band's upper-left edge
TAG_EDGE_B = (1244, 757)
TAG_WIDTH = 43
TAG_MARGIN = 6                      # keep clear of the band's dashed outline
TAG_COIN = (1320, 707, 17)          # centre and radius: the coin stays


def is_scenery(color):
    """What lies behind the button: the sea, its foam and the grass. The gold frame is never greener than red."""
    r, g, b = color[:3]
    return is_water(color) or g > r + 8


def start_button(source, early):
    image = source.crop(BUTTON_BOX).convert("RGBA")
    origin = BUTTON_BOX[:2]
    erase(image, origin, BUTTON_TEXT, BUTTON_BAND)

    if not early:
        left = image.crop((0, 0, BUTTON_HALF, image.size[1]))
        return clear_outside(mirrored(clear_outside(left, is_scenery, sides="ltb")), is_scenery, sides="")

    erase_tag_amount(image, origin)
    return clear_outside(image, is_scenery)


def erase_tag_amount(image, origin):
    pixels = image.load()
    width, height = image.size
    ax, ay = TAG_EDGE_A[0] - origin[0], TAG_EDGE_A[1] - origin[1]
    bx, by = TAG_EDGE_B[0] - origin[0], TAG_EDGE_B[1] - origin[1]
    length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
    # Unit normal pointing to the lower right, into the band.
    nx, ny = (by - ay) / length, -(bx - ax) / length
    cx, cy, radius = TAG_COIN[0] - origin[0], TAG_COIN[1] - origin[1], TAG_COIN[2]

    inside = []

    for y in range(height):
        for x in range(width):
            depth = (x - ax) * nx + (y - ay) * ny

            if depth < TAG_MARGIN or depth > TAG_WIDTH - TAG_MARGIN:
                continue

            if (x - cx) ** 2 + (y - cy) ** 2 < radius ** 2:
                continue

            inside.append((x, y))

    gold = [pixels[x, y] for x, y in inside if luminance(pixels[x, y]) > 150]
    fill = tuple(sorted(color[i] for color in gold)[len(gold) // 2] for i in range(3)) + (255,)

    # The band is flat gold, and the blurred digits have no clean edge to key on: repaint all of it.
    for x, y in inside:
        pixels[x, y] = fill


# ---- Resource board ----
BOARD_BOX = (1113, 10, 1364, 95)
BOARD_CONTENT = (1128, 24, 1352, 82)
BOARD_BAND = (1270, 1290)           # bare wood between the crystal and the coin columns


def resource_bar(source):
    image = source.crop(BOARD_BOX).convert("RGBA")
    erase(image, BOARD_BOX[:2], BOARD_CONTENT, BOARD_BAND)
    return clear_outside(image, is_water)


GEAR_BOX = (15, 10, 104, 100)


def gear(source):
    return clear_outside(source.crop(GEAR_BOX).convert("RGBA"), is_water)


def main():
    source = Image.open(SOURCE).convert("RGB")
    OUT.mkdir(parents=True, exist_ok=True)

    slot_bar(source).save(OUT / "HudSlotBar.png")
    wave_plate(source).save(OUT / "HudWavePlate.png")
    enemy_icon(source).save(OUT / "HudEnemyIcon.png")
    start_button(source, early=False).save(OUT / "HudStartButton.png")
    start_button(source, early=True).save(OUT / "HudStartButtonEarly.png")
    resource_bar(source).save(OUT / "HudResourceBar.png")
    gear(source).save(OUT / "HudGear.png")

    for path in sorted(OUT.glob("*.png")):
        print(path.name, Image.open(path).size)


if __name__ == "__main__":
    main()
