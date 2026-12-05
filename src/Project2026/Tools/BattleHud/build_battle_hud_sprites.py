"""Builds the battle HUD art out of the town and main menu art, so the level shares their look.

Output: Assets/Sources/My/UI/Game/Hud/
  HudBottomBar.png      the town action bar (TownActionBar.png), widened to span the screen
  HudResourceBoard.png  the town resource board (TownResourceBar.png), narrowed to three cells
  HudWavePlate.png      the same board, narrower: the wave title and progress bar
  HudCard.png           the build window's frame (BuildPanel.png), cut down to a small card: the tower menu
  HudSquarePlate.png    the main menu's stone plate (MenuPlateStone.png), cut down to a square: pause and speed

Nothing is stretched: columns and rows are removed with a cross-fade, or repeated mirrored so the seams match.
Captions, numbers and glyphs are never baked in: they are live labels in the UXML.
Slots, plates, the lock, the title ribbon and the cards are used straight from the town and main menu art.
Run: python Tools/BattleHud/build_battle_hud_sprites.py
"""
import uuid
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / "Assets" / "Sources" / "My" / "UI"
OUT = UI / "Game" / "Hud"
META_TEMPLATE = UI / "Town" / "BuildPanel.png.meta"

# TownActionBar.png is 786x120. The planks between the two top brackets carry no detail but the grain.
BAR_REPEAT_START = 290
BAR_REPEAT_END = 436
BAR_REPEATS = 2

# TownResourceBar.png is 1040x137. The carved ornament sits in the middle; both dropped spans avoid it,
# the corner plates and the moss.
BOARD_FADE = 24
RESOURCE_BOARD_DROPS = ((620, 870), (180, 430))
WAVE_PLATE_DROPS = ((615, 915), (180, 480))

# BuildPanel.png is 1052x530. The same rows the equipment menu keeps (Tools/EquipMenu): a gap in the ivy.
CARD_ROWS_TOP_END = 195
CARD_ROWS_BOTTOM_START = 427
CARD_ROW_FADE = 3
CARD_COLUMN_FADE = 24
CARD_WIDTH = 470

# MenuPlateStone.png is 247x77.
PLATE_SIDE = 46
PLATE_FADE = 6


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


def repeat_columns(image, start, end, repeats):
    """Inserts columns [start, end) mirrored then straight, `repeats` times: every seam meets its own pixels."""
    width, height = image.size
    span = end - start
    straight = image.crop((start, 0, end, height))
    mirrored = straight.transpose(Image.FLIP_LEFT_RIGHT)

    result = Image.new("RGBA", (width + 2 * span * repeats, height), (0, 0, 0, 0))
    result.paste(image.crop((0, 0, end, height)), (0, 0))

    at = end
    for _ in range(repeats):
        result.paste(mirrored, (at, 0))
        result.paste(straight, (at + span, 0))
        at += 2 * span

    result.paste(image.crop((end, 0, width, height)), (at, 0))
    return result


def bottom_bar():
    bar = Image.open(UI / "Town" / "TownActionBar.png").convert("RGBA")
    return repeat_columns(bar, BAR_REPEAT_START, BAR_REPEAT_END, BAR_REPEATS)


def board(drops):
    image = Image.open(UI / "Town" / "TownResourceBar.png").convert("RGBA")

    # Right span first, so the left span's columns keep their numbers.
    for keep, resume in drops:
        image = drop_middle(image, keep, resume, BOARD_FADE, vertical=False)

    return image


def card():
    build = Image.open(UI / "Town" / "BuildPanel.png").convert("RGBA")
    image = drop_middle(build, CARD_ROWS_TOP_END, CARD_ROWS_BOTTOM_START, CARD_ROW_FADE, vertical=True)
    removed = image.size[0] - CARD_WIDTH
    keep = (image.size[0] - removed) // 2
    return drop_middle(image, keep, keep + removed, CARD_COLUMN_FADE, vertical=False)


def square_plate():
    plate = Image.open(UI / "MainMenu" / "MenuPlateStone.png").convert("RGBA")
    return drop_middle(plate, PLATE_SIDE, plate.size[0] - PLATE_SIDE, PLATE_FADE, vertical=False)


def write_meta(path, size):
    """A new sprite gets the import settings of the town art; an existing .meta keeps its guid."""
    meta = path.with_name(path.name + ".meta")
    name = path.stem

    if meta.exists():
        guid = next(line.split(": ")[1] for line in meta.read_text().splitlines() if line.startswith("guid: "))
    else:
        guid = uuid.uuid4().hex

    out = []
    for line in META_TEMPLATE.read_text().splitlines():
        if line.startswith("guid: "):
            line = f"guid: {guid}"
        elif line.startswith("        width: "):
            line = f"        width: {size[0]}"
        elif line.startswith("        height: "):
            line = f"        height: {size[1]}"
        else:
            line = line.replace("BuildPanel_0", f"{name}_0")
        out.append(line)

    meta.write_text("\n".join(out) + "\n", newline="\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    sprites = {
        "HudBottomBar.png": bottom_bar(),
        "HudResourceBoard.png": board(RESOURCE_BOARD_DROPS),
        "HudWavePlate.png": board(WAVE_PLATE_DROPS),
        "HudCard.png": card(),
        "HudSquarePlate.png": square_plate(),
    }

    for name, image in sprites.items():
        path = OUT / name
        image.save(path)
        write_meta(path, image.size)
        print(f"{name}: {image.size[0]}x{image.size[1]}")


if __name__ == "__main__":
    main()
