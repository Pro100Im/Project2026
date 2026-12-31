"""Leaves only the new cell pictures of a scene or prefab after LevelRefresh.cs.

Unity writes the whole file anew: other foam speeds, newer versions of blocks it did not change. This puts every block back
as it is in git, except the tilemaps whose cells show another picture, and stops when a cell got another tile.

    python Tools/Repaint/unity/keep_cells.py Assets/Scenes/Town.unity Assets/Prefabs/Level/lvl_01/lvl_01.prefab
"""
import re
import subprocess
import sys

BLOCK, TILEMAP = r"(?m)^(?=--- !u!)", "--- !u!1839735485 "


def items(block, name):
    """Entries of a list in a tilemap block, as their values."""
    found = re.search(rf"(?m)^  {name}:\n((?:  - .*\n(?:    .*\n)*)*)", block)
    return [re.search(r"m_Data:((?:.*\n)(?:      .*\n)*)", part).group(1).strip()
            for part in re.split(r"(?m)^(?=  - )", found.group(1)) if part.strip()] if found else []


def cells(block):
    """{(x, y, z): (tile, colour, matrix), picture}, from the old form of the block and the one with chunks."""
    tiles, pictures, matrices, colours = (items(block, f"m_Tile{n}Array") for n in ("Asset", "Sprite", "Matrix", "Color"))

    def cell(text):
        i = {k: int(v) for k, v in re.findall(r"m_Tile(Index|SpriteIndex|MatrixIndex|ColorIndex): (\d+)", text)}
        tile = tiles[i["Index"]]
        look = (tile, colours[i["ColorIndex"]], matrices[i["MatrixIndex"]]) if "guid" in tile else (tile,)
        return look, pictures[i["SpriteIndex"]] if i["SpriteIndex"] < len(pictures) else None

    out = {}
    old = re.search(r"(?m)^  m_Tiles:\n((?:  - .*\n(?:    .*\n)*)*)", block)
    for part in re.split(r"(?m)^(?=  - first)", old.group(1)) if old else ():
        if part.strip():
            out[tuple(map(int, re.search(r"x: (-?\d+), y: (-?\d+), z: (-?\d+)", part).groups()))] = cell(part)
    new = re.search(r"(?m)^  m_TileChunks:\n((?:  - .*\n(?:    .*\n)*)*)", block)
    for chunk in re.split(r"(?m)^(?=  - m_Occupancy)", new.group(1)) if new else ():
        if chunk.strip():
            x, y, z = map(int, re.search(r"m_ChunkCoord: \{x: (-?\d+), y: (-?\d+), z: (-?\d+)", chunk).groups())
            for part in re.split(r"(?m)^(?=    - m_LocalIndex)", chunk)[1:]:
                i = int(re.search(r"m_LocalIndex: (\d+)", part).group(1))
                out[x * 16 + i % 16, y * 16 + i // 16, z] = cell(part)
    return out


def main():
    for path in sys.argv[1:]:
        old = subprocess.run(["git", "show", "HEAD:./" + path], capture_output=True, check=True).stdout.decode()
        with open(path, encoding="utf-8", newline="") as f:
            new = f.read()
        kept, blocks = {b.split("\n", 1)[0]: b for b in re.split(BLOCK, old)}, re.split(BLOCK, new)
        if set(kept) != {b.split("\n", 1)[0] for b in blocks}:
            sys.exit(f"STOP: {path} has other objects than in git")
        out, maps, pictures = [], 0, 0
        for block in blocks:
            was = kept[block.split("\n", 1)[0]]
            if block.startswith(TILEMAP):
                a, b = cells(was), cells(block)
                if a.keys() != b.keys() or any(a[p][0] != b[p][0] for p in a):
                    sys.exit(f"STOP: {path} has other tiles than in git")
                changed = sum(a[p][1] != b[p][1] for p in a)
                maps, pictures = maps + (changed > 0), pictures + changed
                was = block if changed else was
            out.append(was)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write("".join(out))
        print(f"{path}: {pictures} cells of {maps} tilemaps show another picture, the rest is as in git")


if __name__ == "__main__":
    main()
