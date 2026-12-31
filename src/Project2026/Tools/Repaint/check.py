"""Compares repainted files with the ones they replaced, taken from git.

    python Tools/Repaint/check.py [--base HEAD]                       every changed picture under Assets
    python Tools/Repaint/check.py --snapshots before.tsv after.tsv    what Unity made of them (unity/SpriteSnapshot.cs)

For every sprite: same name and id, rect and pixels per unit exactly twice, same pivot, the silhouette of the pack, no
rubbish in empty places, the same shade of every colour in neighbouring frames. For .aseprite also frames, durations
and tags. For tile assets: only the script and the pattern may differ. In Unity: the same sprites, world sizes, pivots
and clips, no new broken reference, no picture cut by the size limit.
"""
import argparse
import io
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aseprite_io as A                                                                 # noqa: E402
import repaint as R                                                                     # noqa: E402
from shapes import effect_mask                                                          # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SPRITE = re.compile(r"^      name: (.*)\n      rect:\n        serializedVersion: 2\n        x: (.*)\n        y: (.*)\n"
                    r"        width: (.*)\n        height: (.*)\n((?:      .*\n)*?)      internalID: (-?\d+)$", re.M)
FLICKER = 0.12                                                                          # looks steady; of the full range
HALO = (198, 240, 219)                                                                  # foam line at the pack's cliffs


def git(*args):
    return subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=ROOT, capture_output=True, check=True).stdout


def old_file(base, path):
    data = git("show", f"{base}:./{path}")
    return data if path.endswith((".png", ".aseprite")) else data.replace(b"\r\n", b"\n")


def field(text, name):
    return re.search(rf"^ *{name}: (.*)$", text, re.M).group(1)


def sprites(meta):
    out = {}
    for name, x, y, w, h, rest, i in SPRITE.findall(meta):
        keep = re.sub(r"^      spriteID: .*\n", "", rest, flags=re.M)                    # alignment, pivot, border, outline
        out[name] = tuple(float(v) for v in (x, y, w, h)), int(i), keep
    return out


def half(rgba):
    """Picture averaged 2 x 2, premultiplied floats."""
    a = rgba.astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a.reshape(h, 2, w, 2, 4).mean((1, 3))


def around(mask):
    """Pixels whose whole 3 x 3 neighbourhood is in the mask."""
    m = np.pad(mask, 1, constant_values=True)
    out = np.ones_like(mask)
    for dy in range(3):
        for dx in range(3):
            out &= m[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
    return out


def silhouette(old, new):
    """Count of pixels, away from the border, that lost their body or got one."""
    a = old[..., 3]
    lost = around(a == 255) & (new[..., 3] < 0.9)
    extra = around(a == 0) & (new[..., 3] > 0.05)
    return int(lost.sum()), int(extra.sum())


def effect_masks(path, frames):
    """Fire trails and arcs of the frames of a unit: they do change from frame to frame. None: the unit has none."""
    roots, entries = R.manifest()
    for entry in entries.values():
        if "effect" not in entry:
            continue
        file = R.expand(entry.get("aseprite", entry["target"] if "target" in entry else ""), roots)
        if "aseprite" in entry and file == path:
            pictures = frames
        else:
            clip = next((c for c in entry.get("clips", ()) if file.replace("{clip}", c) == path), None)
            if clip is None:
                continue
            strip = R.S.load(R.original(R.expand(entry["shape"], roots).replace("{clip}", clip)))
            w = entry["frame"][0]
            pictures = [strip[:, i * w:(i + 1) * w] for i in range(strip.shape[1] // w)]
        return [effect_mask(f, entry["effect"]["colors"], entry["effect"]["open"]) for f in pictures]
    return None


def flicker(old, new, before, effect=None):
    """Largest change of the shade of one pack colour against the frame before."""
    shades = {}
    key = old.astype(np.uint32)
    key = key[..., 0] << 16 | key[..., 1] << 8 | key[..., 2]
    deep = around(old[..., 3] == 255)
    if effect is not None:
        deep &= ~effect
    values, counts = np.unique(key[deep], return_counts=True)
    for v in values[counts >= 40]:
        shades[int(v)] = np.median(new[deep & (key == v)][:, :3], 0)
    common = [float(np.abs(shades[v] - before[v]).max()) for v in shades if v in before]
    return max(common, default=0.0), shades


def check_frames(old, new, effects):
    """old, new: lists of frames of one clip or one picture each."""
    lost = extra = 0
    worst, before = 0.0, {}
    for o, n, effect in zip(old, new, effects or [None] * len(old)):
        n = half(n)
        a, b = silhouette(o, n)
        lost, extra = lost + a, extra + b
        change, before = flicker(o, n, before, effect)
        worst = max(worst, change)
    return lost, extra, worst


def check_meta(old, new, size):
    """Problems of a sheet's .meta and its sprites: {name: (old rect, new rect)}."""
    bad = []
    if field(old, "guid") != field(new, "guid"):
        bad.append("guid")
    if float(field(new, "spritePixelsToUnits")) != 2 * float(field(old, "spritePixelsToUnits")):
        bad.append("pixels per unit")
    if min(int(v) for v in re.findall(r"maxTextureSize: (\d+)", new)) < max(size):
        bad.append(f"the size limit cuts the picture {size}")
    a, b = sprites(old), sprites(new)
    pairs = {}
    for name, (rect, i, rest) in a.items():
        if name not in b:
            bad.append(f"{name} is gone")
            continue
        rect2, i2, rest2 = b[name]
        if i != i2:
            bad.append(f"{name}: id")
        if [v * 2 for v in rect[2:]] != list(rect2[2:]):
            bad.append(f"{name}: size {rect[2:]} -> {rect2[2:]}")
        if rest != rest2:
            bad.append(f"{name}: pivot, border or shape")
        if re.search(r"border: \{(?!x: 0, y: 0, z: 0, w: 0\})", rest) or "- - {" in rest:
            bad.append(f"{name}: has a border or a shape in pixels, that has to be scaled by hand")
        pairs[name] = rect, rect2
    ids = [i for _, i, _ in b.values()]
    if len(set(ids)) != len(ids):
        bad.append("ids repeat")
    for name, i in re.findall(r"^      (.+): (-?\d+)$", new.split("nameFileIdTable:")[-1], re.M):
        if name in b and b[name][1] != int(i):
            bad.append(f"{name}: id table")
    return bad, pairs, len(b) - len(a)


def cut(picture, rect):
    x, y, w, h = (int(v) for v in rect)
    top = picture.shape[0] - y - h
    return picture[top:top + h, x:x + w]


def check_picture(job):
    base, path = job
    old_meta, new_meta = old_file(base, path + ".meta").decode(), open(os.path.join(ROOT, path) + ".meta", encoding="utf-8").read()
    data, note, bad = old_file(base, path), "", []
    if path.endswith(".aseprite"):
        with tempfile.NamedTemporaryFile(suffix=".aseprite", delete=False) as f:
            f.write(data)
        old, new = A.read(f.name), A.read(os.path.join(ROOT, path))
        os.remove(f.name)
        if field(old_meta, "guid") != field(new_meta, "guid"):
            bad.append("guid")
        if float(field(new_meta, "spritePixelsToUnits")) != 2 * float(field(old_meta, "spritePixelsToUnits")):
            bad.append("pixels per unit")
        for what in ("durations", "tags"):
            if getattr(old, what) != getattr(new, what):
                bad.append(what)
        if [v * 2 for v in old.size] != list(new.size):
            bad.append(f"canvas {old.size} -> {new.size}")
        clips = [(first, end + 1) for _, first, end in old.tags] or [(0, len(old.frames))]
        effects = effect_masks(path, old.frames)
        groups = [(old.frames[a:b], new.frames[a:b], effects and effects[a:b]) for a, b in clips]
        note = f"{len(old.frames)} frames, {len(old.tags)} tags"
    else:
        old, new = (np.asarray(Image.open(p).convert("RGBA")) for p in (io.BytesIO(data), os.path.join(ROOT, path)))
        bad, pairs, added = check_meta(old_meta, new_meta, (new.shape[1], new.shape[0]))
        if not pairs and [v * 2 for v in old.shape[:2]] != list(new.shape[:2]):
            bad.append(f"canvas {old.shape} -> {new.shape}")
        if "Tilemap_color" in path:                                                      # Water Foam draws that line now
            old = np.where((old[..., :3] == HALO).all(-1)[..., None], 0, old).astype(np.uint8)
        rects = list(pairs.values()) or [((0, 0, old.shape[1], old.shape[0]), (0, 0, new.shape[1], new.shape[0]))]
        groups = [([cut(old, a) for a, _ in rects], [cut(new, b) for _, b in rects], effect_masks(path, None))]
        note = f"{len(rects)} sprites" + (f", {added} new" if added else "")
        if added:                                                                        # tiles are no animation
            groups = [([a], [b], None) for a, b in zip(*groups[0][:2])]
    lost, extra, worst = (f(v) for f, v in zip((sum, sum, max), zip(*(check_frames(*g) for g in groups))))
    if lost or extra:
        note += f", silhouette: {lost} pixels lost, {extra} extra"
    if worst > FLICKER:
        bad.append(f"flicker {worst:.2f}")
    return path, bad, f"{note}, flicker {worst:.3f}"


def check_tile(base, path):
    old, new = old_file(base, path).decode(), open(os.path.join(ROOT, path), encoding="utf-8").read()
    skip = r"^  (m_Script|m_EditorClassIdentifier|m_Columns): .*\n|^  m_Pattern:\n(  - .*\n)*"
    return path, [] if re.sub(skip, "", old, flags=re.M) == re.sub(skip, "", new, flags=re.M) else ["other fields changed"], \
        f"{len(re.findall('^  - ', new, re.M))} pieces"


def compare_snapshots(before, after):
    def load(path):
        rows = [line.rstrip("\n").split("\t") for line in open(path, encoding="utf-8")]
        # A texture has one row per path, a sprite or a clip one per id.
        return {(r[0], r[1], "" if r[0] == "texture" else r[2] if r[0] == "broken" else r[3]): r for r in rows}

    old, new, bad, moved = load(before), load(after), [], 0
    for key, a in old.items():
        b = new.get(key)
        kind, name = key[0], f"{os.path.basename(key[1])} {a[2]}"
        if b is None:
            bad += [] if kind == "broken" else [f"{name}: the {kind} is gone"]
        elif kind == "sprite":
            shift = max(abs(float(u) - float(v)) for u, v in zip(a[4:], b[4:]))
            moved += shift > 0
            if a[2] != b[2] or shift > 0.03:                                             # world units; a pixel is 0.01
                bad.append(f"{name}: {a[4:]} -> {b[4:]}")
        elif kind == "clip" and a != b:
            bad.append(f"{name}: another clip")
    for key, b in new.items():
        if key[0] == "broken" and key not in old:
            bad.append(f"new broken reference {key[1]} {b[2]}")
        if key[0] == "texture" and b[6] and f"{b[4]}x{b[5]}" != b[6] and old.get(key, b)[4:7] != b[4:7]:
            bad.append(f"{os.path.basename(key[1])}: picture {b[6]} is cut to {b[4]}x{b[5]}")
    added = sum(k[0] == "sprite" and k not in old for k in new)
    counts = {kind: sum(k[0] == kind for k in new) for kind in ("sprite", "clip", "texture", "broken")}
    print(f"{counts}, new sprites: {added}, sprites with another outline of at most 0.03 units: {moved}")
    print(*bad[:20], "FAILED" if bad else "all good", sep="\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="HEAD", help="commit with the untouched files")
    parser.add_argument("--snapshots", nargs=2)
    args = parser.parse_args()
    if args.snapshots:
        return compare_snapshots(*args.snapshots)
    base = args.base
    changed = [p for p in git("diff", "--name-only", "--relative", "--diff-filter=M", base, "--", "Assets").decode().splitlines()]
    pictures = [p for p in changed if p.endswith((".png", ".aseprite"))]
    tiles = [p for p in changed if p.endswith(".asset")]
    metas = {p[:-5] for p in changed if p.endswith(".meta")} - set(pictures)
    with ProcessPoolExecutor(6) as pool:
        results = list(pool.map(check_picture, [(base, p) for p in pictures]))
    tile_results = [check_tile(base, p) for p in tiles]
    failed = 0
    for path, bad, note in results:
        failed += bool(bad)
        print("BAD " if bad else "ok  ", os.path.basename(path), "|", note, "|" if bad else "", "; ".join(bad[:6]))
    wrong = [r for r in tile_results if r[1]]
    print(f"tile assets: {len(tile_results)}, wrong: {len(wrong)}", *[os.path.basename(p) + " " + b[0] for p, b, _ in wrong[:5]])
    if metas:
        print("only the .meta changed:", *sorted(metas))
    others = [p for p in changed if not p.endswith((".png", ".aseprite", ".asset", ".meta"))]
    print(f"other changed files: {len(others)}", *others[:10])
    print("FAILED" if failed or wrong or metas else "all good")


if __name__ == "__main__":
    main()
