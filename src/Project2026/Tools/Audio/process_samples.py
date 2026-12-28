"""Builds the impact sound effects from recorded CC0 samples (Kenney, see Samples/License.txt).

Usage: python Tools/Audio/process_samples.py   (run from the Unity project root)
Needs numpy and soundfile (pip install soundfile) to decode the .ogg sources.
Writes Assets/Sources/My/Audio/Sfx/<name>.wav (16-bit mono 44.1 kHz) under the names AudioConfig already references.
To try another sample, change its entry in RECIPES (the packs hold 5 variants of each impact).
"""

import os
import sys
import wave
import zlib

import numpy as np
import soundfile as sf

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "Samples")
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
SFX_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Audio", "Sfx")

# name -> (sample, max length s, low-pass Hz or None, pitch factor)
RECIPES = {
    # Arrow hitting a body: dull punch.
    "hit_1": ("impactPunch_medium_000", 0.25, None, 1.0),
    "hit_2": ("impactPunch_medium_001", 0.25, None, 1.0),
    "hit_3": ("impactPunch_medium_002", 0.25, None, 1.0),
}

# Sword hit "tk" = layered, so it has no ringing tone (a single metal impact sounds like a bottle):
# the blade's chop, a 30 ms clank of a light plate cut short, and a dull body thud.
# name -> (chop sample, plate sample, thud sample, pitch factor)
SWORD_HITS = {
    "melee_hit_1": ("chop", "impactPlate_light_000", "impactSoft_medium_000", 1.00),
    "melee_hit_2": ("chop", "impactPlate_light_001", "impactSoft_medium_001", 0.95),
    "melee_hit_3": ("chop", "impactPlate_light_002", "impactSoft_medium_002", 1.07),
    "melee_hit_4": ("chop", "impactPlate_light_003", "impactSoft_medium_003", 1.12),
    "melee_hit_5": ("chop", "impactPlate_light_004", "impactSoft_medium_004", 0.90),
}

# Arrow shot = synthesized buzzing bowstring ("dz") + a quiet recorded air swish.
ARROW_SHOTS = {"arrow_shot_1": 0.93, "arrow_shot_2": 1.0, "arrow_shot_3": 1.07}
SWISH = "knifeSlice"

# Gold = a few coins spilling: a recorded coin jingle, single clinks landing after it at shrinking gaps
# (coins bouncing to rest) and a soft synthesized "ting" on the first one. Bright on purpose: no low-pass.
# name -> (pitch factor, clink count)
GOLD = {"gold_1": (1.12, 3), "gold_2": (1.19, 4), "gold_3": (1.26, 3)}
JINGLE = "handleCoins2"
CLINK = "handleCoins"

# Meal = pieces of meat slapping on the ground: soft thuds at shrinking gaps, like the coins of GOLD but dull.
# name -> (pitch factor, slap count, first sample variant)
MEAL = {"meal_1": (1.0, 3, 0), "meal_2": (1.08, 4, 1), "meal_3": (0.94, 3, 2)}


def load(name):
    x, sr = sf.read(os.path.join(SAMPLES, name + ".ogg"), dtype="float64")
    if x.ndim > 1:
        x = x.mean(axis=1)
    return resample(x, sr / SR)


def resample(x, factor):
    """factor > 1 shortens the sound (and raises pitch when used for pitch shifting)."""
    if abs(factor - 1.0) < 1e-6:
        return x
    n = int(round(len(x) / factor))
    return np.interp(np.arange(n) * factor, np.arange(len(x)), x)


def highpass(x, fc):
    L = len(x) + 4096
    f = np.fft.rfftfreq(L, 1 / SR)
    g = (f / fc) ** 2 / np.sqrt(1 + (f / fc) ** 4)
    return np.fft.irfft(np.fft.rfft(x, L) * g, L)[:len(x)]


def cut(x, length, fade):
    """First `length` s of x, faded out over the last `fade` s."""
    x = x[:int(length * SR)].copy()
    k = min(len(x), int(fade * SR))
    x[-k:] *= np.linspace(1, 0, k) ** 2
    return x


def sword_hit(chop, plate, thud, pitch):
    layers = (
        (cut(trim(load(chop), 1.0), 0.08, 0.05), 1.0),  # blade "tk"
        (cut(trim(load(plate), 1.0), 0.035, 0.02), 0.45),  # metal hint, cut before it can ring
        (highpass(cut(trim(load(thud), 1.0), 0.06, 0.04), 110), 0.35),  # dull body thud
    )
    out = np.zeros(int(0.12 * SR))
    for x, g in layers:
        x = normalize(resample(x, pitch), 1.0)[:len(out)]
        out[:len(x)] += x * g
    out = lowpass(out, 5000)
    return normalize(np.tanh(1.6 * out / np.max(np.abs(out))))


def lowpass(x, fc):
    L = len(x) + 4096
    f = np.fft.rfftfreq(L, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, L) / np.sqrt(1 + (f / fc) ** 4), L)[:len(x)]


def trim(x, max_len, fade=0.015):
    e = np.abs(x)
    onset = max(0, int(np.argmax(e > e.max() * 0.05)) - int(0.002 * SR))
    x = x[onset:onset + int(max_len * SR)].copy()
    k = min(len(x), int(fade * SR))
    x[-k:] *= np.linspace(1, 0, k)
    return x


def normalize(x, peak=0.89):
    return x * peak / max(1e-9, np.max(np.abs(x)))


def buzz(pitch):
    """Short buzzing bowstring: two detuned saws dropping in pitch, sharp attack."""
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    f0 = 200 * pitch
    out = np.zeros(n)
    rng = np.random.default_rng(int(pitch * 1000))
    for det in (-25, 25):
        k = 2 ** (det / 1200)
        f = f0 * k * (0.65 ** (t / t[-1]))
        ph = np.cumsum(f) / SR + rng.uniform()
        out += 2 * (ph % 1.0) - 1
    out = lowpass(out, 3500) * np.exp(-t / 0.03) * np.minimum(1, t / 0.001)
    return out / np.max(np.abs(out))


def ting(f0, vel):
    """Small bright bell: inharmonic partials with a short decay."""
    n = int(0.22 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for ratio, amp, dec in ((1.0, 1.0, 0.07), (2.41, 0.45, 0.04), (3.9, 0.2, 0.025)):
        if f0 * ratio < SR / 2.2:
            out += amp * np.sin(2 * np.pi * f0 * ratio * t) * np.exp(-t / dec)
    return out * np.minimum(1, t / 0.001) * vel


def gold(name, pitch, clinks):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    jingle = normalize(resample(trim(load(JINGLE), 0.3), pitch), 1.0)
    clink = trim(load(CLINK), 0.16, 0.06)
    out = np.zeros(int(0.62 * SR))

    def add(x, at, gain):
        i = int(at * SR)
        x = x[:len(out) - i]
        out[i:i + len(x)] += x * gain

    add(jingle, 0.0, 0.8)
    add(ting(2350 * pitch, 1.0), 0.0, 0.16)
    at, gap, gain = 0.07, 0.085, 0.75
    for k in range(clinks):
        p = pitch * rng.uniform(0.9, 1.22)
        add(normalize(resample(clink, p), 1.0), at, gain)
        if k == clinks - 1:
            add(ting(3100 * pitch, 1.0), at, 0.1)  # the last coin rings a little
        at += gap * rng.uniform(0.85, 1.15)
        gap *= 0.72
        gain *= 0.78
    out = highpass(out, 600)
    last = int(np.nonzero(np.abs(out) > 0.01 * np.max(np.abs(out)))[0][-1])
    out = cut(out, last / SR + 0.03, 0.08)
    return normalize(np.tanh(1.3 * out / np.max(np.abs(out))))


def slap(variant, pitch):
    """A piece of meat landing: a dull body (soft impact) with a short wet smack (punch) on top."""
    body = normalize(lowpass(trim(load(f"impactSoft_medium_{variant % 5:03d}"), 0.16, 0.08), 2500), 1.0)
    smack = trim(load(f"impactPunch_medium_{variant % 3:03d}"), 0.07, 0.05)
    # Without the lows the smack is audible on small speakers too.
    smack = normalize(lowpass(highpass(smack, 900), 5000), 1.0)
    out = body.copy()
    k = min(len(out), len(smack))
    out[:k] += smack[:k] * 0.7
    return normalize(resample(out, pitch), 1.0)


def meal(name, pitch, slaps, variant):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    out = np.zeros(int(0.62 * SR))
    at, gap, gain = 0.0, 0.11, 1.0
    for k in range(slaps):
        x = slap(variant + k, pitch * rng.uniform(0.94, 1.14))
        i = int(at * SR)
        x = x[:len(out) - i]
        out[i:i + len(x)] += x * gain
        at += gap * rng.uniform(0.85, 1.15)
        gap *= 0.75
        gain *= 0.68
    out = highpass(out, 260)
    last = int(np.nonzero(np.abs(out) > 0.01 * np.max(np.abs(out)))[0][-1])
    out = cut(out, last / SR + 0.03, 0.06)
    return normalize(np.tanh(1.3 * out / np.max(np.abs(out))))


def write(name, x):
    os.makedirs(SFX_DIR, exist_ok=True)
    peak = float(np.max(np.abs(x)))
    assert peak <= 0.95 and np.all(np.isfinite(x)), name
    with wave.open(os.path.join(SFX_DIR, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"{name:<14} {len(x) / SR:.3f}s peak {peak:.2f}")


def main():
    for name, (sample, max_len, lp, pitch) in RECIPES.items():
        x = resample(load(sample), pitch)
        if lp:
            x = lowpass(x, lp)
        write(name, normalize(trim(x, max_len)))

    for name, args in SWORD_HITS.items():
        write(name, cut(sword_hit(*args), 0.12, 0.03))

    swish = lowpass(trim(load(SWISH), 0.12), 6000)
    for name, pitch in ARROW_SHOTS.items():
        b = buzz(pitch)
        s = resample(swish, pitch)
        out = np.zeros(max(len(b), len(s) + int(0.005 * SR)))
        out[:len(b)] += b * 0.8
        out[int(0.005 * SR):int(0.005 * SR) + len(s)] += normalize(s, 1.0) * 0.35
        write(name, normalize(trim(out, 0.2)))

    for name, (pitch, clinks) in GOLD.items():
        write(name, gold(name, pitch, clinks))

    for name, (pitch, slaps, variant) in MEAL.items():
        write(name, meal(name, pitch, slaps, variant))


if __name__ == "__main__":
    main()
