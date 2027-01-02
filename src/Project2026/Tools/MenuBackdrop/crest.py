"""Draws the crest of the main menu: a shield in a golden frame, a cloth ribbon for the name of the game, the frames of its flag.

    python Tools/MenuBackdrop/crest.py draw    [--ribbon light|red] [--out folder]    only looks
    python Tools/MenuBackdrop/crest.py install [--ribbon light|red]                   into Assets/Sources/My/UI/Paper

It replaces Crest, CrestSmall and CrestFlagBlue0..7 of Tools/UiBake, same sizes and margins. Baking the whole interface
again brings the old flat ones back: run `install` after it. The right flag is the same picture mirrored in GlobalStyle.uss.

Lengths are units of the crest: 1/300 of its height, x from its middle, y from its top.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE]
import flag as F                                                                        # noqa: E402

GAME = os.path.join(HERE, "..", "..", "Assets", "Sources", "My", "UI", "Paper")
PAD = 32                                                                                # transparent margin of all baked pictures
SIZES = {"Crest": (1100, 520, 8.0), "CrestSmall": (600, 300, 5.4)}                      # w, h, width of the ink
FRAMES, FLAG_HEIGHT, FLAG_BOX, FLAG_SIZE = 8, 520, (-268, 0), (394, 352)                # left and top of the flag's picture, its size
RED, BRONZE = F.rgb("a83f3a"), F.rgb("8a5424")


def emboss(shape, soft):
    """How much every side of a raised shape looks to the light (above, left), -1..1."""
    gy, gx = np.gradient(F.M.blur(shape, soft))
    return np.clip((gx * 0.55 + gy * 0.85) * soft * 2.5, -1, 1)


def shield(at, H, W, k, u):
    """A golden frame with rivets around the four fields of the knight's shield."""
    outline = np.concatenate([F.curve(p) for p in (
        [(-106, 42, 1), (-58, 30), (0, 14, 1)], [(0, 14, 1), (58, 30), (106, 42, 1)],
        [(106, 42, 1), (107, 90), (101, 150), (70, 212), (0, 264, 1)], [(0, 264, 1), (-70, 212), (-101, 150), (-107, 90), (-106, 42, 1)])])
    middle = np.array([0, 134])
    scaled = lambda f: F.area(H, W, at((outline - middle) * f + middle))
    face, field = scaled(1.0), scaled(0.755)
    none = np.zeros((H, W), np.float32)
    deep = F.paint(F.area(H, W, at(outline + [0, 10])), np.broadcast_to(BRONZE * 0.7, (H, W, 3)), none, k, 21, tones=3, strokes=0)

    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    ox, oy = at([(0, 0)])[0]
    x, y = (x - ox) / u, (y - oy) / u
    light = emboss(scaled(0.885), 4.5 * u) * 1.0 + emboss(face, 2.2 * u) * 0.5 - emboss(field, 2.0 * u) * 0.5
    gold = np.broadcast_to(F.GOLD, (H, W, 3)) * (1.06 - 0.0009 * y)[..., None]
    gold = F.mix(gold, F.rgb("ffe08a"), np.clip(light, 0, 1) ** 0.8 * 0.95)
    gold = F.mix(gold, BRONZE, np.clip(-light, 0, 1) ** 0.8 * 0.9)

    blue = ((x < 0) & (y < 134)) | ((x > 0) & (y > 134))
    paint = np.where(blue[..., None], F.rgb("3d73ad"), F.rgb("f0e2b8"))
    bulge = np.clip(1 - np.hypot((x + 34) / 95, (y - 88) / 120), 0, 1)                   # a round front, lit from above and left
    paint = paint * (0.84 + 0.42 * bulge - 0.10 * np.clip(x / 75, 0, 1))[..., None]
    beam = np.abs((x + 1.0 * (y - 84)) + 42) < 11                                       # a stripe of light on the blue
    paint = F.mix(paint, paint * 1.2, (beam & blue & (y < 134)).astype(np.float32))
    under = np.clip(F.M.blur(1 - field, 3.2 * u) * 2 - 0.15, 0, 1) * np.clip(0.75 - x / 150 - (y - 90) / 170, 0.1, 1)
    paint = F.mix(paint, paint * [0.50, 0.54, 0.66], under)                             # shade of the frame
    tone = F.mix(gold, paint, field)
    lines = lambda p, width: F.stroke(H, W, at(p), width * u)
    edge = np.concatenate([(outline - middle) * 0.755 + middle])
    line = np.clip(lines(edge, 4.2) + lines([(0, 30), (0, 250)], 2.6) * field + lines([(-100, 134), (100, 134)], 2.6) * field, 0, 1)
    out = F.over(deep, F.paint(face, tone, line, k, 22, tones=18, strokes=0.35))
    for px, py in ((0, 30), (-52, 42.5), (52, 42.5), (-93, 55), (93, 55), (-95, 112), (95, 112), (-68, 196), (68, 196), (0, 247)):
        r = lambda f, dx=0, dy=0: F.area(H, W, at([(px + dx + f * np.cos(q), py + dy + f * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 24)]))
        head = F.mix(np.broadcast_to(F.rgb("d8a24a"), (H, W, 3)).copy(), F.rgb("ffeeb0"), r(5.0, -1.4, -1.6))
        out = F.over(out, F.paint(r(7.2), head, none, k * 0.55, 40, tones=3, strokes=0, wobble=0.3))
    return out


def ribbon(at, H, W, k, u, kind):
    """Cloth with a golden border: a calm middle for the name, its ends folded back. Returns it and its shape."""
    main = F.rgb("f1e3bb") if kind == "light" else RED
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    ox, oy = at([(0, 0)])[0]
    x, y = (x - ox) / u, (y - oy) / u
    none = np.zeros((H, W), np.float32)
    droop = lambda x: 11 * (np.abs(x) / 190) ** 2
    out = np.zeros((H, W, 4), np.float32)

    def cloth(shape, shade, sides=None):
        tone = F.mix(np.broadcast_to(main, (H, W, 3)).copy(), F.GOLD, F.hem(shape, 5.5 * u) if sides is None else sides)
        tint = np.array([0.80, 0.76, 0.90], np.float32)                                 # shade is cooler, not only darker
        return np.clip(np.where(shade[..., None] < 1, tone * (1 - (1 - shade[..., None]) * (2 - tint) * 1.1), tone * shade[..., None]), 0, 1)
    for m in (-1, 1):
        end = np.concatenate([F.curve([(140, 134), (182, 142), (212, 138), (244, 126, 1)]), [(221, 166)], F.curve([(246, 204, 1), (212, 214), (182, 214), (140, 204)])])
        shape = F.area(H, W, at(end * [m, 1]))
        far = x * m
        shade = 0.84 - 0.30 * np.clip((206 - far) / 22, 0, 1) + 0.20 * np.exp(-((far - 224 + 0.1 * (y - 166)) / 7) ** 2) - 0.14 * np.exp(-((far - 238) / 5) ** 2)
        out = F.over(out, F.paint(shape, cloth(shape, shade), none, k, 31 + m, tones=12, strokes=0.25))
        fold = np.array([(150, 184), (196, 193), (152, 212)], float)                     # where it turns back: the dark inside
        out = F.over(out, F.paint(F.area(H, W, at(fold * [m, 1])), np.broadcast_to(main * [0.42, 0.36, 0.44], (H, W, 3)), none, k * 0.85, 35, tones=3, strokes=0))
    xs = np.linspace(-196, 196, 80)
    band = np.concatenate([np.stack([xs, 105 + droop(xs)], 1), np.stack([xs, 181 + droop(xs)], 1)[::-1]])
    v = (y - 105 - droop(x)) / 76
    far = np.abs(x) + 7 * (2 * v - 1) ** 2
    wave = lambda p, width: np.exp(-((far - p) / width) ** 2)
    shade = 1.05 - 0.14 * np.clip((v - 0.55) * 2.2, 0, 1) - 0.34 * wave(168, 8) + 0.16 * wave(184, 6) - 0.2 * wave(197, 5) + 0.12 * wave(151, 6) - 0.10 * wave(138, 5)
    shape = F.area(H, W, at(band))
    sides = np.clip((np.abs(v - 0.5) - 0.395) * 76 * u / 2 + 0.5, 0, 1)
    line = np.zeros_like(none)
    for m in (-1, 1):
        for p, a, b, width in ((166, 118, 152, 2.2), (163, 168, 190, 2.2)):
            line = np.maximum(line, F.stroke(H, W, at(F.curve([(m * p, a), (m * (p - 4), (a + b) / 2), (m * (p - 3), b)])), width * u) * 0.9)
    return F.over(out, F.paint(shape, cloth(shape, shade, sides), line * shape, k, 36, tones=16, strokes=0.3)), shape


def draw_crest(name, kind):
    w, h, ink = SIZES[name]
    u, k = h / 300 * F.SS, ink * F.SS / 2.3
    W, H = (w + 2 * PAD) * F.SS, (h + 2 * PAD) * F.SS
    at = lambda p: np.asarray(p, float)[:, :2] * u + [W / 2, PAD * F.SS]
    plate = shield(at, H, W, k, u)
    cloth, _ = ribbon(at, H, W, k, u, kind)
    drop = int(6 * u)                                                                   # the shade of the ribbon on the shield
    shade = np.zeros((H, W), np.float32)
    shade[drop:] = F.M.blur(cloth[..., 3], 1.2 * k)[:-drop]
    plate[..., :3] *= 1 - 0.42 * shade[..., None]
    return F.picture(F.shrink(F.over(plate, cloth)))


def draw_flag(frame):
    """The left flag: drawn flying to the right, then mirrored."""
    u = FLAG_HEIGHT / 300
    w, h = FLAG_SIZE
    place = lambda x, y: (w - 1 - ((x - FLAG_BOX[0]) * u + PAD), (y - FLAG_BOX[1]) * u + PAD)
    a = F.flag(w, h, place(-152, 20), place(-90, 156), 13 * u, 80 * u, 104 * u, SIZES["Crest"][2], frame / FRAMES, wave=0.075)
    return F.picture(a[:, ::-1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["draw", "install"])
    ap.add_argument("--ribbon", choices=["light", "red"], default="light")
    ap.add_argument("--out", default=os.path.join(os.environ.get("REPAINT_WORK", "E:/AI/repaint"), "crest"))
    args = ap.parse_args()
    folder = GAME if args.what == "install" else args.out
    os.makedirs(folder, exist_ok=True)
    with ProcessPoolExecutor(10) as pool:
        jobs = {n: pool.submit(draw_crest, n, args.ribbon) for n in SIZES}
        jobs.update({f"CrestFlagBlue{i}": pool.submit(draw_flag, i) for i in range(FRAMES)})
        for name, job in jobs.items():
            job.result().save(os.path.join(folder, name + ".png"), optimize=True)
    print(f"{len(jobs)} pictures in {os.path.normpath(folder)}")


if __name__ == "__main__":
    main()
