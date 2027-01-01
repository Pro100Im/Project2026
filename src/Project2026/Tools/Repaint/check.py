"""Compares repainted files with the ones they replaced, taken from git.

    python Tools/Repaint/check.py [--base HEAD]                       every changed picture under Assets
    python Tools/Repaint/check.py --again [--base HEAD]               pictures that were repainted there already
    python Tools/Repaint/check.py --snapshots before.tsv after.tsv    what Unity made of them (unity/SpriteSnapshot.cs)

For every sprite: same name and id, rect and pixels per unit exactly twice, same pivot, the silhouette of the pack, no
rubbish in empty places, the same shade of every colour in neighbouring frames, no ink line that jumps from place to
place. For .aseprite also frames, durations and tags. For tile assets: only the script and the pattern may differ. In Unity: the same sprites, world sizes, pivots
and clips, no new broken reference, no picture cut by the size limit. The kept first drawings (source/) are the files of the
base commit. A picture whose shape figures.py draws anew is compared with that shape.

--again: the same sprites with the same ids, pivots and sizes in the world (to a pixel), whatever is drawn in them now. It
prints how much of the area of the old drawing the new one covers: on the whole and in the frame that lost the most.
"""
import argparse
import importlib
import io
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageFilter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import aseprite_io as A                                                                 # noqa: E402
import repaint as R                                                                     # noqa: E402
from compose import blur                                                                # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SPRITE = re.compile(r"^      name: (.*)\n      rect:\n        serializedVersion: 2\n        x: (.*)\n        y: (.*)\n"
                    r"        width: (.*)\n        height: (.*)\n((?:      .*\n)*?)      internalID: (-?\d+)$", re.M)
# Limits for standing clips and for QUICK ones: in those the pack itself redraws hands, faces and tools.
FLICKER = 0.12, 0.2                                                                     # looks steady; of the full range
JUMP = 9, 100                                                                           # pixels; cracks drawn anew in each frame gave 10 and 16
QUICK = re.compile("run|walk|attack|interact|shoot|throw|heal|wind-up|recovery|dead|cl[iu]b", re.I)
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


def scale_of(path):
    """How many times larger the new picture is: effects may have a "scale" of their own, small icons are enlarged first."""
    roots, entries = R.manifest()
    for e in entries.values():
        if "fx" in e and path in [target for _, target in R.clip_files(e, roots)]:
            return e.get("scale", 2)
        if "enlarge" in e and R.expand(e["target"], roots) == path:
            return 2 * e["enlarge"]
    return 2


def figure_of(path):
    """Entry of a picture whose shape is drawn by figures.py, None for a picture with the shape of the pack."""
    roots, entries = R.manifest()
    return next((e for e in entries.values() if "figure" in e and "target" in e and R.expand(e["target"], roots) == path), None)


def half(rgba):
    """Picture averaged 2 x 2, premultiplied floats."""
    a = rgba.astype(np.float32) / 255
    a[..., :3] *= a[..., 3:]
    h, w = a.shape[0] // 2, a.shape[1] // 2
    return a.reshape(h, 2, w, 2, 4).mean((1, 3))


def shrink(rgba, scale):
    """The new picture at twice the size of the old one, whatever its own scale is."""
    if scale == 1:
        return rgba.repeat(2, 0).repeat(2, 1)
    n = scale // 2
    return rgba if n == 1 else R.S.unpremultiply(R.S.box_down(R.S.premultiply(rgba), n))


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
        first, files = 0, R.clip_files(entry, roots)
        if R.expand(entry.get("aseprite", ""), roots) == path:
            pictures = frames
        else:
            clip = next((i for i, (_, target) in enumerate(files) if target == path), None)
            if clip is None:
                continue
            sheets = [R.cells(R.S.load(R.original(shape)), *entry["frame"]) for shape, _ in files[:clip + 1]]
            pictures, first = sheets[-1], sum(len(s) for s in sheets[:-1])               # frames count through all clips
        return [R.effect_of(entry, f, first + i) for i, f in enumerate(pictures)]
    return None


def flicker(old, new, last, effect=None):
    """Largest change of the mean shade of one pack colour against the frame before, and this frame for the next call. Not
    the median: with flat tones it jumps from one tone to the next while the patch looks the same. A building stands still
    and only its windows light up: there only pixels that the pack shows alike in both frames count."""
    def shades(rgba, key, mask):
        values, counts = np.unique(key[mask], return_counts=True)
        return {int(v): np.mean(rgba[mask & (key == v)][:, :3], 0) for v in values[counts >= 40]}

    key = old.astype(np.uint32)
    key = key[..., 0] << 16 | key[..., 1] << 8 | key[..., 2]
    deep = around(old[..., 3] == 255)
    if effect is not None:
        deep &= ~effect
    now, before = shades(new, key, deep), {}
    if last is not None:
        old0, new0, key0, deep0, before = last
        same = deep & deep0 & (old == old0).all(-1) if old.shape == old0.shape else np.zeros(1, bool)
        if same.sum() > 0.9 * deep.sum():
            both = shades(new, key, same), shades(new0, key0, same)
            return max((float(np.abs(both[0][v] - both[1][v]).max()) for v in both[0]), default=0.0), (old, new, key, deep, now)
    common = [float(np.abs(now[v] - before[v]).max()) for v in now if v in before]
    return max(common, default=0.0), (old, new, key, deep, now)


def grow(mask, r):
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * r + 1))) > 0


def own_ink(old, new, effect):
    """Thin dark lines of the new picture (at its full size) that the pack has not got: cracks, strokes, folds."""
    solid = old[..., 3] == 255
    pack = grow(~solid, 1) | grow(solid & (old[..., :3].max(-1) < 80), 1)
    if effect is not None:
        pack |= grow(effect, 2)
    light = new[..., :3].astype(np.float32).mean(-1)
    body = (new[..., 3] > 230).astype(np.float32)
    mean = blur(light * body, 5) / np.maximum(blur(body, 5), 1e-3)
    return (body > 0) & (light < 0.68 * mean) & ~pack.repeat(2, 0).repeat(2, 1)


def jump(old, ink, before):
    """Pixels of ink with none near them in the frame before, after both bodies are laid on each other. Only where the
    pack shows the same in both frames: a bent arm brings folds of its own."""
    if before is None or not ink.any() or before[0].shape != old.shape:                  # other size: not one animation
        return 0
    a, b = (np.fft.rfft2((f[..., 3] == 255) * (1 + f[..., 1] / 255.0)) for f in (old, before[0]))
    m = np.fft.irfft2(a * np.conj(b), s=old.shape[:2])
    dy, dx = np.unravel_index(np.argmax(m), m.shape)
    moved = grow((old != np.roll(before[0], (dy, dx), (0, 1))).any(-1), 1).repeat(2, 0).repeat(2, 1)
    return int((ink & ~moved & ~grow(np.roll(before[1], (2 * dy, 2 * dx), (0, 1)), 7)).sum())


def check_frames(old, new, effects):
    """old, new: lists of frames of one clip or one picture each."""
    lost = extra = jumps = 0
    worst, before, last = 0.0, None, None
    for o, n, effect in zip(old, new, effects or [None] * len(old)):
        ink, n = own_ink(o, n, effect), half(n)
        a, b = silhouette(o, n)
        lost, extra = lost + a, extra + b
        change, before = flicker(o, n, before, effect)
        worst, jumps, last = max(worst, change), max(jumps, jump(o, ink, last)), (o, ink)
    return lost, extra, worst, jumps


def check_meta(old, new, size, scale=2, slack=0):
    """Problems of a sheet's .meta and its sprites: {name: (old rect, new rect)}. slack: pixels a size may be off by."""
    bad = []
    if field(old, "guid") != field(new, "guid"):
        bad.append("guid")
    if float(field(new, "spritePixelsToUnits")) != scale * float(field(old, "spritePixelsToUnits")):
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
        if max(abs(v * scale - u) for v, u in zip(rect[2:], rect2[2:])) > slack:
            bad.append(f"{name}: size {rect[2:]} -> {rect2[2:]}")
        if rest != rest2:
            bad.append(f"{name}: pivot, border or shape")
        if scale != 1 and (re.search(r"border: \{(?!x: 0, y: 0, z: 0, w: 0\})", rest) or "- - {" in rest):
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
        names = [tag[0] for tag in old.tags] or [""]
        note = f"{len(old.frames)} frames, {len(old.tags)} tags"
    else:
        scale = scale_of(path)
        old, new = (np.asarray(Image.open(p).convert("RGBA")) for p in (io.BytesIO(data), os.path.join(ROOT, path)))
        anew = figure_of(path)
        bad, pairs, added = check_meta(old_meta, new_meta, (new.shape[1], new.shape[0]), scale)
        if anew:
            old = getattr(importlib.import_module("figures"), anew["figure"])()
        if not pairs and [v * scale for v in old.shape[:2]] != list(new.shape[:2]):
            bad.append(f"canvas {old.shape} -> {new.shape}")
        if "Tilemap_color" in path:                                                      # Water Foam draws that line now
            old = np.where((old[..., :3] == HALO).all(-1)[..., None], 0, old).astype(np.uint8)
        rects = list(pairs.values()) or [((0, 0, old.shape[1], old.shape[0]), (0, 0, new.shape[1], new.shape[0]))]
        groups = [([cut(old, a) for a, _ in rects], [shrink(cut(new, b), scale) for _, b in rects], effect_masks(path, None))]
        names = [os.path.basename(path)] * len(groups)
        note = f"{len(rects)} sprites" + (f", {added} new" if added else "")
        if added:                                                                        # tiles are no animation
            groups = [([a], [b], None) for a, b in zip(*groups[0][:2])]
            names *= len(groups)
    results = [check_frames(*g) for g in groups]
    lost, extra, worst, jumps = (f(v) for f, v in zip((sum, sum, max, max), zip(*results)))
    if lost or extra:
        note += f", silhouette: {lost} pixels lost, {extra} extra"
    for clip, (_, _, change, moved) in zip(names, results):
        quick = QUICK.search(clip) is not None
        if change > FLICKER[quick]:
            bad.append(f"{clip}: flicker {change:.2f}")
        if moved > JUMP[quick]:
            bad.append(f"{clip}: a line jumps, {moved} pixels")
    return path, bad, f"{note}, flicker {worst:.3f}, jump {jumps}"


def check_again(job):
    """A picture that was repainted at the base commit already: only the drawing and the layout of the sheet may differ."""
    base, path = job
    metas = old_file(base, path + ".meta").decode(), open(os.path.join(ROOT, path) + ".meta", encoding="utf-8").read()
    old, new = (np.asarray(Image.open(p).convert("RGBA")) for p in (io.BytesIO(old_file(base, path)), os.path.join(ROOT, path)))
    scale = float(field(metas[1], "spritePixelsToUnits")) / float(field(metas[0], "spritePixelsToUnits"))
    bad, pairs, added = check_meta(*metas, (new.shape[1], new.shape[0]), scale, slack=1)     # a pixel is 0.01 in the world
    if not pairs and [v * scale for v in old.shape[:2]] != list(new.shape[:2]):
        bad.append(f"canvas {old.shape} -> {new.shape}")
    places = pairs or {"the picture": ((0, 0, old.shape[1], old.shape[0]), (0, 0, new.shape[1], new.shape[0]))}
    area = {name: [(cut(p, r)[..., 3] / 255).sum() / k for p, r, k in zip((old, new), rects, (1, scale * scale))]
            for name, rects in places.items()}
    bad += [f"{name}: {'nothing' if a else 'something'} is drawn in it now" for name, (a, b) in area.items() if (a > 0) != (b > 0)]
    share = {name: b / a for name, (a, b) in area.items() if a > 0} or {"": 1}
    least = min(share, key=share.get)
    note = f"{len(places)} sprites" + (f", {added} new" if added else "") + (f", {scale:g} of the old resolution" if scale != 1 else "")
    whole = sum(b for _, b in area.values()) / max(sum(a for a, _ in area.values()), 1)
    return path, bad, f"{note}, covers {whole:.0%} of the old area, {least} {share[least]:.0%}"


def check_tile(base, path):
    old, new = old_file(base, path).decode(), open(os.path.join(ROOT, path), encoding="utf-8").read()
    skip = r"^  (m_Script|m_EditorClassIdentifier|m_Columns): .*\n|^  m_Pattern:\n(  - .*\n)*"
    return path, [] if re.sub(skip, "", old, flags=re.M) == re.sub(skip, "", new, flags=re.M) else ["other fields changed"], \
        f"{len(re.findall('^  - ', new, re.M))} pieces"


def check_kept(base):
    """First drawings that differ from the base commit: from the same drawing when it was already kept there, otherwise from
    the picture it was copied from. Those of Tools never were in it."""
    top = os.path.join(HERE, "source")
    files = [os.path.relpath(os.path.join(folder, f), top).replace("\\", "/") for folder, _, names in os.walk(top) for f in names]
    files = [f for f in files if not f.startswith("Tools/")]
    kept = subprocess.run(["git", "ls-tree", "-r", "-z", "--name-only", base, "Tools/Repaint/source/"], cwd=ROOT, capture_output=True,
                          check=True).stdout.decode().split("\0")
    ask = "".join(f"{base}:./" + (f"Tools/Repaint/source/{f}" if f"Tools/Repaint/source/{f}" in kept else
                                  f"Assets/Sources/{f[:-4] if f.endswith('.meta.txt') else f}") + "\n" for f in files)
    data = io.BytesIO(subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, input=ask.encode(), capture_output=True, check=True).stdout)
    bad = []
    for f in files:
        head = data.readline().split()
        if head[-1] == b"missing":
            bad.append(f + " (not in the base commit)")
            continue
        old, _ = data.read(int(head[-1])), data.read(1)
        new = open(os.path.join(top, f), "rb").read()
        if f.endswith(".txt"):
            old, new = old.replace(b"\r\n", b"\n"), new.replace(b"\r\n", b"\n")
        if old != new:
            bad.append(f)
    return len(files), bad


def compare_snapshots(before, after):
    def load(path):
        rows = [line.rstrip("\n").split("\t") for line in open(path, encoding="utf-8")]
        # A texture has one row per path, a sprite or a clip one per id.
        return {(r[0], r[1], "" if r[0] == "texture" else r[2] if r[0] == "broken" else r[3]): r for r in rows}

    old, new, bad, moved = load(before), load(after), defaultdict(list), 0
    for key, a in old.items():
        b, kind = new.get(key), key[0]
        if b is None:
            if kind != "broken":
                bad[key[1]].append(f"{kind} {a[2]} is gone")
        elif kind == "sprite":
            shift = max(round(abs(float(u) - float(v)), 4) for u, v in zip(a[4:], b[4:]))
            moved += shift > 0
            if a[2] != b[2] or shift > 0.03:                                             # world units; a pixel is 0.01
                bad[key[1]].append(f"sprite {a[2]}: {a[4:]} -> {b[2]} {b[4:]}")
        elif kind == "clip" and a != b:
            bad[key[1]].append(f"clip {a[2]}: {a[4:]} -> {b[4:]}")
    for key, b in new.items():
        if key[0] == "broken" and key not in old:
            bad[key[1]].append(f"new broken reference {b[2]}")
        if key[0] == "texture" and b[6] and f"{b[4]}x{b[5]}" != b[6] and old.get(key, b)[4:7] != b[4:7]:
            bad[key[1]].append(f"picture {b[6]} is cut to {b[4]}x{b[5]}")
    added = sum(k[0] == "sprite" and k not in old for k in new)
    counts = {kind: sum(k[0] == kind for k in new) for kind in ("sprite", "clip", "texture", "broken")}
    print(f"{counts}, new sprites: {added}, sprites with another outline of at most 0.03 units: {moved}")
    for path, notes in bad.items():
        print(f"{path}: {len(notes)}", *notes[:3], sep="\n    ")
    print("FAILED" if bad else "all good")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="HEAD", help="commit with the untouched files")
    parser.add_argument("--again", action="store_true", help="the pictures were repainted at the base commit already")
    parser.add_argument("--snapshots", nargs=2)
    args = parser.parse_args()
    if args.snapshots:
        return compare_snapshots(*args.snapshots)
    base = args.base
    changed = [p for p in git("diff", "--name-only", "--relative", "--diff-filter=M", base, "--", "Assets").decode().splitlines()]
    pictures = [p for p in changed if p.endswith((".png", ".aseprite"))]
    tiles = [p for p in changed if p.endswith(".asset") and "m_ColliderType:" in open(os.path.join(ROOT, p), encoding="utf-8",
                                                                                      errors="replace").read()]
    metas = {p[:-5] for p in changed if p.endswith(".meta")} - set(pictures)
    with ProcessPoolExecutor(6) as pool:
        results = list(pool.map(check_again if args.again else check_picture, [(base, p) for p in pictures]))
    tile_results = [check_tile(base, p) for p in tiles]
    failed = 0
    for path, bad, note in results:
        failed += bool(bad)
        print("BAD " if bad else "ok  ", os.path.basename(path), "|", note, "|" if bad else "", "; ".join(bad[:6]))
    wrong = [r for r in tile_results if r[1]]
    print(f"tile assets: {len(tile_results)}, wrong: {len(wrong)}", *[os.path.basename(p) + " " + b[0] for p, b, _ in wrong[:5]])
    if metas:
        print("only the .meta changed:", *sorted(metas))
    others = [p for p in changed if not p.endswith((".png", ".aseprite", ".meta")) and p not in tiles]
    print(f"other changed files: {len(others)}", *others[:10])
    count, replaced = check_kept(base)
    print(f"first drawings: {count}, not the ones of the base commit: {len(replaced)}", *replaced[:10])
    print("FAILED" if failed or wrong or metas or replaced and not args.again else "all good")


if __name__ == "__main__":
    main()
