"""Cuts the paper out of the build window's frame, leaving the wood, the plates and the ivy.

Output: Assets/Sources/My/UI/Town/BuildFrameOverlay.png (same size as BuildPanel.png, 1052x530).
The research window draws it over its map, so the clouds run under the frame instead of ending in a box.
Run: python Tools/ResearchMenu/cut_research_frame.py
"""
from pathlib import Path

from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
TOWN = ROOT / "Assets" / "Sources" / "My" / "UI" / "Town"

# The hole: a rect that takes the paper and the dark inner border with it, up to a thin outline on the wood.
HOLE = (55, 43, 996, 486)
# Leaves hang over the paper and the corner plates reach into the border: they stay, with this much of their outline.
KEEP_MARGIN = 3


def main():
    image = Image.open(TOWN / "BuildPanel.png").convert("RGBA")
    pixels = image.load()
    width, height = image.size

    keep = Image.new("L", image.size, 0)
    keep_pixels = keep.load()

    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            leaf = g > r + 25 and g > b + 25
            metal = b >= r - 8 and max(r, g, b) > 70

            if a > 128 and (leaf or metal):
                keep_pixels[x, y] = 255

    # Drop lone grey specks of the paper before growing the mask.
    keep = keep.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3 + KEEP_MARGIN * 2))
    keep_pixels = keep.load()

    for y in range(HOLE[1], HOLE[3]):
        for x in range(HOLE[0], HOLE[2]):
            if not keep_pixels[x, y]:
                pixels[x, y] = (0, 0, 0, 0)

    image.save(TOWN / "BuildFrameOverlay.png")
    print("BuildFrameOverlay.png", image.size)


if __name__ == "__main__":
    main()
