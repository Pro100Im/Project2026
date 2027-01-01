"""
Draws the burning (combustion) of a unit set on fire by the fire towers: a few small and very small tongues of flame that
catch on the body, sway, climb, shrink and cool. They are small and few on purpose: the first version covered the unit and
looked coarse next to the blizzard of the chill (generate_chill.py).

    python Tools/Ability/generate_combustion.py [preview_dir]

Writes Assets/Sources/My/Debuffs/Combustion_Anim.png (+ .meta):
    Combustion_Grow_0..2    the first tongues catch, 48x84, pivot at the ground line
    Combustion_Hold_0..7    they stream upwards, loops
    Combustion_Break_0..2   no new ones catch, the rest burns out
and Tools/Ability/combustion_manifest.json (guid + sprite ids, used to fill the configs).
With preview_dir also writes a contact sheet and a GIF.

The tongues are only a few pixels large, so like the snow they are painted at their final size at once and do not pass
through Tools/Repaint.
"""
import sys

import numpy as np

from generate_chill import K, write_effect, write_preview
from generate_fire_tower_anim import Painter, smooth, to_image

W, H = 48, 84
BASE_Y = H - 3.0             # the ground line under the unit
GROW, HOLD, BREAK = 3, 8, 3

# when it catches and how long it burns (frames of the loop), x, height above the ground, climb, width, length, phase of the sway
TONGUES = (
    (0.0, 7.2, 15, 5.6, 20.0, 6.0, 11.0, 0.3),
    (2.7, 7.0, 32, 9.9, 19.2, 5.6, 10.0, 2.1),
    (5.3, 7.4, 23, 17.1, 20.0, 5.2, 9.5, 4.0),
    (1.2, 5.6, 38, 2.7, 19.2, 3.5, 6.3, 1.0),
    (3.6, 6.0, 10, 15.0, 20.8, 3.8, 6.3, 3.2),
    (4.6, 5.4, 27, 2.0, 19.2, 3.3, 5.8, 5.1),
    (6.4, 5.8, 36, 19.3, 19.2, 3.8, 6.3, 0.0),
    (7.3, 5.4, 19, 22.9, 19.2, 3.1, 5.6, 2.6),
)
LARGE = 5                    # from this width on a small tongue splits off at the side

EDGE = (74, 26, 24)
RED, AMBER, CORE = (238, 96, 28), (255, 164, 48), (255, 236, 142)
LINE = 0.75                  # thickness of the edge


def tongue(x, foot, width, length, lean, grow=0.0):
    """Outline: round at the foot, the body sways to one side and the thin tip to the other. grow: larger all around."""
    v = np.concatenate([np.linspace(0, 0.26, 7), np.linspace(0.32, 1, 12)])              # from the foot to the tip
    up = np.clip((v - 0.26) / 0.74, 0, 1)
    half = np.where(v < 0.26, np.sqrt(np.clip(1 - ((0.26 - v) / 0.26) ** 2, 0, 1)), (1 - up) ** 1.25 * (1 + 0.25 * up))
    half = half * (width / 2 + grow)
    xs = x + lean * (v ** 1.5 - 0.55 * np.sin(np.pi * np.minimum(v * 1.25, 1)))
    ys = foot + grow - (length + grow * 3.1) * v                                         # the tip is thin: its edge needs more room
    return [*zip(xs - half, ys), *zip((xs + half)[::-1], ys[::-1])]


def lick(painter, x, foot, width, length, sway, alpha, cool, split):
    """One tongue with its edge and tones. sway: -1..1; cool: 0 hot, 1 about to die; split: with a small one at its side."""
    way = 1 if sway >= 0 else -1
    lean = (0.22 + 0.3 * abs(sway)) * way * width
    parts = [(x, foot, width, length, lean)]
    if split:
        parts.append((x - way * width * 0.34, foot - length * 0.1, width * 0.5, length * (0.52 + 0.1 * abs(sway)), -lean * 0.75))

    def draw(brush):
        for part in parts:
            brush.polygon(tongue(*part, LINE * min(max(width / 5, 0.55), 1)), EDGE)
        for part in parts:
            brush.polygon(tongue(*part), RED)
        for px, pf, pw, pl, bend in parts:
            if pw > 2.2 and cool < 0.75:
                brush.polygon(tongue(px, pf - pl * 0.05, pw * 0.68, pl * 0.7, bend * 0.62), AMBER)
        if width > 2.6 and cool < 0.35:
            brush.polygon(tongue(x - lean * 0.1, foot - length * 0.09, width * 0.4, length * 0.42, lean * 0.35), CORE)

    painter.picture(alpha, draw)


def flames(t):
    """Frame of the loop; below 0 the fire starts, from HOLD on nothing new catches."""
    painter, alive = Painter(K, ss=6, size=(W, H)), []
    for i, (born, life, x, height, climb, width, length, phase) in enumerate(TONGUES):
        age = (t - born) % HOLD
        share = age / life
        if share >= 1 or t - age >= HOLD:
            continue
        strength = 1.0
        if t < 0:
            strength = min(max((t + 3.6 - i * 0.3) / 1.2, 0), 1)
        elif t >= HOLD:
            strength = 1 - (t - HOLD + 1) * 0.22
        size = smooth(share / 0.18) * (1 - 0.5 * smooth((share - 0.45) / 0.55)) * (0.6 + 0.4 * strength)
        alpha = smooth(share / 0.1) * (1 - smooth((share - 0.78) / 0.22)) * min(strength * 1.15, 1)
        if size > 0.12 and alpha > 0.05:
            alive.append((BASE_Y - height - climb * share, x + 1.6 * np.sin(share * 5 + phase), width * size,
                          length * size * (1 + 0.12 * np.sin(share * 9 + 2 * phase)), np.sin(share * 8 + phase), alpha,
                          smooth((share - 0.5) / 0.45), width > LARGE and share < 0.72))
    for foot, x, *rest in sorted(alive):
        lick(painter, x, foot, *rest)
    return to_image(painter.out)


def main():
    phases = {
        "Grow": [flames(i - GROW) for i in range(GROW)],
        "Hold": [flames(i) for i in range(HOLD)],
        "Break": [flames(HOLD + i) for i in range(BREAK)],
    }
    write_effect("Combustion_Anim.png", "combustion_manifest.json", "Combustion", phases, (W, H), BASE_Y)
    if len(sys.argv) > 1:
        write_preview(sys.argv[1], "combustion", phases, (W, H), BASE_Y, 100)


if __name__ == "__main__":
    main()
