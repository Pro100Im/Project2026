"""Synthesizes the game's sound effects and looping music in a cartoon-medieval, orchestral style
(in the spirit of classic fantasy tower defense games; everything is generated from scratch).

Usage: python Tools/Audio/generate_audio.py   (run from the Unity project root; needs numpy)
Output: Assets/Audio/Sfx/*.wav and Assets/Audio/Music/*.wav, 16-bit mono 44.1 kHz.
File names are stable (AudioConfigBuilder maps them to SoundId / MusicId), and the fixed seed makes reruns identical.
"""

import os
import sys
import time
import wave

import numpy as np

SR = 44100
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
SFX_DIR = os.path.join(ROOT, "Assets", "Audio", "Sfx")
MUSIC_DIR = os.path.join(ROOT, "Assets", "Audio", "Music")

rng = np.random.default_rng(2026)
TAU = 2 * np.pi


# =============================================================== DSP basics

def ns(dur):
    return max(1, int(round(dur * SR)))


def tt(n):
    return np.arange(n) / SR


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def white(n):
    return rng.standard_normal(n)


def fade_tail(x, ms=5):
    k = min(len(x), int(ms * SR / 1000))
    if k > 0:
        x[-k:] *= np.linspace(1, 0, k)
    return x


def expenv(n, tau, attack=0.002):
    t = tt(n)
    e = np.exp(-t / tau)
    if attack > 0:
        e *= np.minimum(1.0, t / attack)
    return fade_tail(e)


def adsr(n, a, d, s, hold, r):
    t = tt(n)
    e = np.where(t < a, t / a, s + (1 - s) * np.exp(-(t - a) / max(d, 1e-4)))
    rel = t > hold
    e[rel] *= np.clip(1 - (t[rel] - hold) / r, 0, 1)
    return fade_tail(e)


def spectral(x, fn):
    """Zero-phase filter defined by a magnitude response fn(freq_hz)."""
    n = len(x)
    L = n + min(n, 8192)
    f = np.fft.rfftfreq(L, 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, L) * fn(f), L)[:n]


def lowpass(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (f / fc) ** (2 * order)))


def highpass(x, fc, order=2):
    return spectral(x, lambda f: 1 / np.sqrt(1 + (fc / np.maximum(f, 1e-3)) ** (2 * order)))


def bandpass(x, fc, octaves=0.5):
    return spectral(x, lambda f: np.exp(-0.5 * (np.log2(np.maximum(f, 1.0) / fc) / octaves) ** 2))


def sweep_noise(dur, f_start, f_end, octaves=0.5):
    """Band-pass noise whose centre glides f_start -> f_end (STFT overlap-add)."""
    n = ns(dur)
    win, hop = 1024, 256
    x = white(n + win)
    out = np.zeros(n + win)
    w = np.hanning(win)
    f = np.fft.rfftfreq(win, 1 / SR)
    for start in range(0, n, hop):
        k = start / max(1, n)
        fc = f_start * (f_end / f_start) ** k
        mask = np.exp(-0.5 * (np.log2(np.maximum(f, 1.0) / fc) / octaves) ** 2)
        out[start:start + win] += np.fft.irfft(np.fft.rfft(x[start:start + win] * w) * mask, win) * w
    return out[:n]


def phase(n, f0, vib_rate=0.0, vib_depth=0.0, vib_delay=0.2, scoop_cents=0.0, glide_to=None):
    t = tt(n)
    f = np.full(n, float(f0))
    if glide_to is not None:
        f = f0 * (glide_to / f0) ** (t / max(t[-1], 1e-6))
    if scoop_cents:
        f *= 2 ** (scoop_cents * np.exp(-t / 0.04) / 1200)
    if vib_depth:
        f *= 1 + vib_depth * np.sin(TAU * vib_rate * t) * np.minimum(1, t / vib_delay)
    return TAU * np.cumsum(f) / SR


def mix(items, length=None):
    """items: (signal, offset_seconds, gain)."""
    end = max(ns(o) + len(s) for s, o, _ in items)
    out = np.zeros(max(end, length or 0))
    for s, o, g in items:
        i = int(round(o * SR))
        out[i:i + len(s)] += s * g
    return out


def reverb_ir(rt60, predelay=0.015, damp=5000):
    n = ns(rt60 * 1.1)
    t = tt(n)
    ir = white(n) * np.exp(-6.9 * t / rt60)
    ir = lowpass(ir, damp, 1)
    ir[:ns(predelay)] = 0
    return ir / np.sqrt(np.sum(ir ** 2))


def reverb(x, rt60, wet, circular=False):
    ir = reverb_ir(rt60)
    if circular:
        L = len(x)
        h = np.zeros(L)
        for i in range(0, len(ir), L):  # wrap the tail into the loop start
            chunk = ir[i:i + L]
            h[:len(chunk)] += chunk
        y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(h), L)
        return x + wet * y
    L = len(x) + len(ir)
    y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)
    return np.concatenate([x, np.zeros(len(ir))]) + wet * y


def master(x, peak=0.89, drive=1.4):
    x = x / max(1e-9, np.max(np.abs(x)))
    x = np.tanh(drive * x) / np.tanh(drive)
    return x * peak


def trim_silence(x, threshold=1e-3):
    idx = np.nonzero(np.abs(x) > threshold * np.max(np.abs(x)))[0]
    if len(idx):
        x = x[:min(len(x), idx[-1] + ns(0.02))]
    return fade_tail(x.copy(), 10)


# =============================================================== instruments

def brass(dur, m, vel=0.8, attack=None, release=0.12):
    """Additive brass: brightness follows the envelope (brassy attack), slight pitch scoop and vibrato."""
    f0 = hz(m)
    n = ns(dur + release)
    a = attack if attack is not None else 0.025 + 0.04 * (1 - vel)
    env = adsr(n, a, 0.18, 0.78, dur, release)
    ph = phase(n, f0, 5.2, 0.004, 0.25, scoop_cents=-35)
    bright = (0.3 + 0.5 * vel) * np.clip(env * 1.1, 0, 1)
    out = np.zeros(n)
    for k in range(1, int(min(20, 11000 / f0)) + 1):
        out += k ** -0.7 * bright ** (k - 1) * np.sin(k * ph)
    return out * env * vel


def strings(dur, m, vel=0.6, attack=0.12, release=0.3, voices=3):
    f0 = hz(m)
    n = ns(dur + release)
    env = adsr(n, attack, 0.3, 0.85, dur, release)
    out = np.zeros(n)
    detunes = (-7, 0, 6)[:voices]
    for det in detunes:
        ph = phase(n, f0 * 2 ** (det / 1200), 5.5, 0.0035, 0.3) + rng.uniform(0, TAU)
        for k in range(1, int(min(12, 9000 / f0)) + 1):
            out += np.sin(k * ph) / k * 0.82 ** (k - 1)
    return out * env * vel / len(detunes)


def flute(dur, m, vel=0.6):
    f0 = hz(m)
    n = ns(dur + 0.1)
    env = adsr(n, 0.05, 0.2, 0.8, dur, 0.1)
    ph = phase(n, f0, 5.0, 0.006, 0.2)
    tone = np.sin(ph) + 0.22 * np.sin(2 * ph) + 0.07 * np.sin(3 * ph)
    breath = bandpass(white(n), f0 * 2, 0.8) * 0.06
    return (tone + breath) * env * vel


def pluck_hz(dur, f0, vel=0.8, tau=0.4, bright=0.6, cutoff=None):
    """Karplus-Strong plucked string."""
    P = max(2, int(SR / f0))
    n = ns(dur)
    total = n + P + 1
    y = np.zeros(total)
    init = white(P + 1)
    init = bright * init + (1 - bright) * np.convolve(init, [0.5, 0.5], "same")
    y[:P + 1] = init - init.mean()
    g = np.exp(-1.0 / (tau * f0))
    for start in range(P + 1, total, P):
        end = min(start + P, total)
        y[start:end] = g * 0.5 * (y[start - P:end - P] + y[start - P - 1:end - P - 1])
    out = y[P + 1:]
    # The two-tap loop filter barely damps the upper partials of long (low) strings: tame them explicitly.
    if cutoff is not None:
        out = lowpass(out, f0 * cutoff, 2)
        out /= max(1e-9, np.max(np.abs(out)))
    return fade_tail(out * vel, 8)


def pizz(dur, m, vel=0.7):
    f0 = hz(m)
    s = pluck_hz(max(dur, 0.5), f0, 1.0, tau=0.25, bright=0.45, cutoff=2.5)
    t = tt(len(s))
    body = np.sin(TAU * f0 * t) * np.exp(-t / 0.22) * np.minimum(1, t / 0.003)  # solid fundamental
    return fade_tail((0.6 * s + 0.7 * body) * vel, 8)


def partials_tone(dur, f0, partials, vel=1.0, attack=0.001):
    """Inharmonic additive tone: partials = (ratio, amp, decay_seconds)."""
    n = ns(dur)
    t = tt(n)
    out = np.zeros(n)
    for ratio, amp, dec in partials:
        if f0 * ratio < SR / 2.2:
            out += amp * np.sin(TAU * f0 * ratio * t + rng.uniform(0, TAU)) * np.exp(-t / dec)
    out *= np.minimum(1, t / attack)
    return fade_tail(out * vel)


def glock(dur, m, vel=0.6):
    return partials_tone(max(dur, 0.9), hz(m), [(1, 1, 0.5), (2.76, 0.35, 0.18), (5.4, 0.15, 0.07), (8.9, 0.06, 0.03)], vel)


def bell_hz(dur, f0, vel=0.6):
    return partials_tone(dur, f0, [(1, 1, dur * 0.5), (2.0, 0.4, dur * 0.3), (2.76, 0.3, dur * 0.2), (5.4, 0.15, dur * 0.1)], vel)


def coin(f0, vel=0.5):
    return partials_tone(0.35, f0, [(1, 1, 0.12), (1.47, 0.6, 0.09), (2.09, 0.5, 0.07), (2.56, 0.4, 0.05), (3.2, 0.3, 0.04)], vel)


def fm(dur, fc, ratio, index, tau, index_tau):
    n = ns(dur)
    t = tt(n)
    I = index * np.exp(-t / index_tau)
    return np.sin(TAU * fc * t + I * np.sin(TAU * fc * ratio * t)) * expenv(n, tau, 0.0005)


def timpani(dur, m, vel=0.8):
    f0 = hz(m)
    n = ns(max(dur, 1.4))
    t = tt(n)
    ph = TAU * np.cumsum(f0 * (1 + 0.04 * np.exp(-t / 0.05))) / SR
    body = np.sin(ph) + 0.5 * np.sin(1.5 * ph) * np.exp(-t / 0.25) + 0.3 * np.sin(1.99 * ph) * np.exp(-t / 0.4)
    thump = lowpass(white(n), 350) * np.exp(-t / 0.025) * 0.8
    return fade_tail((body * np.exp(-t / 0.55) * np.minimum(1, t / 0.002) + thump) * vel, 20)


def bass_drum(vel=0.8):
    n = ns(0.6)
    t = tt(n)
    ph = TAU * np.cumsum(55 * (1 + 0.6 * np.exp(-t / 0.03))) / SR
    s = np.sin(ph) * np.exp(-t / 0.2) + lowpass(white(n), 250) * np.exp(-t / 0.02) * 0.6
    return fade_tail(s * vel)


def snare(vel=0.7):
    n = ns(0.25)
    t = tt(n)
    rattle = highpass(white(n), 1500) * np.exp(-t / 0.06)
    body = np.sin(TAU * 190 * t) * np.exp(-t / 0.03) * 0.8 + np.sin(TAU * 320 * t) * np.exp(-t / 0.02) * 0.4
    return fade_tail((rattle * 0.7 + body) * np.minimum(1, t / 0.0008) * vel)


def cymbal(vel=0.6, dur=2.2):
    n = ns(dur)
    t = tt(n)
    s = highpass(white(n), 3500) * 0.8 + bandpass(white(n), 7500, 0.6) * 0.6
    return fade_tail(s * np.exp(-t / 0.55) * np.minimum(1, t / 0.003) * vel, 30)


def tambourine(vel=0.4):
    n = ns(0.2)
    t = tt(n)
    s = highpass(white(n), 6000) * np.exp(-t / 0.04)
    jingle = partials_tone(0.2, 5200, [(1, 1, 0.05), (1.34, 0.8, 0.04), (1.71, 0.6, 0.03)], 0.5)
    return fade_tail((s + jingle) * vel)


def knock(f=1100, vel=0.8, metal=False):
    n = ns(0.12)
    t = tt(n)
    s = bandpass(white(n), f, 0.6) * np.exp(-t / 0.012) + np.sin(TAU * f * 0.5 * t) * np.exp(-t / 0.02) * 0.6
    if metal:
        s += fm(0.12, f * 2.3, 1.41, 3, 0.04, 0.01) * 0.5
    return fade_tail(s * vel)


def crackle(dur, count, vel=0.5, f=3000):
    out = np.zeros(ns(dur))
    for _ in range(count):
        at = rng.uniform(0, dur * 0.8)
        burst = bandpass(white(ns(0.006)), rng.uniform(f * 0.5, f * 1.5), 0.7) * np.exp(-tt(ns(0.006)) / 0.002)
        i = ns(at)
        seg = out[i:i + len(burst)]
        seg += burst[:len(seg)] * vel * (1 - at / dur) * rng.uniform(0.3, 1)
    return out


# =============================================================== sound effects

def sfx():
    out = {}

    for i in range(3):
        j = 1 + 0.07 * (i - 1)

        # Bow twang + arrow whoosh.
        twang = pluck_hz(0.25, 105 * j, 0.9, tau=0.05, bright=0.8, cutoff=18)
        whoosh = sweep_noise(0.3, 3200 * j, 900 * j, 0.45) * expenv(ns(0.3), 0.09, 0.025)
        out[f"arrow_shot_{i + 1}"] = reverb(mix([(twang, 0, 0.8), (whoosh, 0.012, 0.7)]), 0.35, 0.12)

        # Sparkling magic bolt.
        whoosh = sweep_noise(0.4, 600 * j, 4500 * j, 0.6) * expenv(ns(0.4), 0.15, 0.06)
        items = [(bell_hz(0.6, 1320 * j, 0.6), 0, 1), (whoosh, 0, 0.6)]
        for _ in range(6):
            items.append((bell_hz(0.12, rng.uniform(3000, 6500), 0.3), rng.uniform(0.02, 0.3), 1))
        out[f"magic_shot_{i + 1}"] = reverb(mix(items), 0.7, 0.3)

        # Arrow / bolt impact: dull thud.
        n = ns(0.2)
        t = tt(n)
        thud = lowpass(white(n), 700 * j) * np.exp(-t / 0.025)
        body = np.sin(phase(n, 150 * j, glide_to=70 * j)) * np.exp(-t / 0.04)
        click = highpass(white(n), 3000) * np.exp(-t / 0.003)
        out[f"hit_{i + 1}"] = reverb(mix([(thud, 0, 1), (body, 0, 0.9), (click, 0, 0.3)]), 0.3, 0.08)

        # Explosion: boom, sub, debris.
        n = ns(1.3)
        t = tt(n)
        boom = lowpass(white(n), 550 * j) * np.exp(-t / 0.28) * np.minimum(1, t / 0.004)
        sub = np.sin(phase(ns(0.6), 75 * j, glide_to=30)) * expenv(ns(0.6), 0.18, 0.003)
        out[f"explosion_{i + 1}"] = reverb(
            mix([(boom, 0, 1.0), (sub, 0, 1.0), (crackle(1.0, 40, 0.5), 0.03, 1)]), 1.0, 0.25)

        # Sword clang.
        n = ns(0.12)
        impact = highpass(white(n), 2000) * np.exp(-tt(n) / 0.008)
        out[f"melee_hit_{i + 1}"] = reverb(mix([
            (fm(0.6, 1750 * j, 1.41, 6, 0.13, 0.03), 0, 0.55),
            (fm(0.45, 2630 * j, 1.73, 3, 0.09, 0.02), 0, 0.35),
            (impact, 0, 0.8),
            (knock(400, 0.5), 0, 0.5),
        ]), 0.45, 0.15)

        # Cartoon grunt ("hwuh") + body falling.
        dur = 0.38
        n = ns(dur)
        ph = phase(n, 230 * j, glide_to=120 * j)
        voice = np.zeros(n)
        for k in range(1, 40):
            voice += np.sin(k * ph) / k
        voice = spectral(voice, lambda f: np.exp(-0.5 * ((f - 650) / 130) ** 2)
                         + 0.7 * np.exp(-0.5 * ((f - 1100) / 160) ** 2)
                         + 0.25 * np.exp(-0.5 * ((f - 2500) / 300) ** 2))
        voice *= adsr(n, 0.02, 0.1, 0.7, dur - 0.1, 0.1)
        breath = bandpass(white(n), 1200, 1.0) * expenv(n, 0.1, 0.01) * 0.15
        fall = lowpass(white(ns(0.2)), 500) * expenv(ns(0.2), 0.04)
        out[f"enemy_death_{i + 1}"] = reverb(
            mix([(voice / max(1e-9, np.max(np.abs(voice))), 0, 0.8), (breath, 0, 1), (fall, 0.3, 0.7)]), 0.4, 0.12)

    # Heavy blow on the castle gate.
    n = ns(0.5)
    t = tt(n)
    stone = lowpass(white(n), 1400) * np.exp(-t / 0.06)
    out["castle_hit"] = reverb(mix([
        (stone, 0, 1.0), (timpani(1.2, 38, 0.9), 0, 0.9), (bass_drum(1.0), 0, 0.8), (crackle(0.6, 25, 0.5, 2000), 0.02, 1),
    ]), 1.0, 0.3)

    # Hammering, then a short fanfare.
    out["tower_build"] = reverb(mix([
        (knock(1100, 0.9), 0.0, 1), (knock(1000, 0.8), 0.15, 1), (knock(1200, 0.9, metal=True), 0.30, 1),
        (brass(0.09, 67, 0.75), 0.48, 0.6), (brass(0.09, 71, 0.75), 0.58, 0.6), (brass(0.4, 74, 0.85), 0.68, 0.7),
        (brass(0.4, 62, 0.7), 0.68, 0.5),
    ]), 0.8, 0.22)

    out["tower_upgrade"] = reverb(mix(
        [(glock(0.6, m, 0.6), k * 0.06, 1) for k, m in enumerate([72, 76, 79, 84, 88])]
        + [(brass(0.5, m, 0.8), 0.32, 0.45) for m in (60, 64, 67, 72)]
        + [(cymbal(0.25, 1.2), 0.32, 1)]), 1.0, 0.25)

    coins = []
    at = 0.0
    for _ in range(5):
        coins.append((coin(rng.uniform(2600, 4300), rng.uniform(0.35, 0.6)), at, 1))
        at += rng.uniform(0.03, 0.07)
    out["gold"] = reverb(mix(coins), 0.4, 0.15)

    # War horn over a snare roll.
    roll = [(snare(0.15 + 0.85 * (k / 40) ** 1.5), k * 0.03, 0.5) for k in range(40)]
    out["wave_start"] = reverb(mix(
        roll + [
            (brass(0.3, 50, 0.7, attack=0.06), 0.0, 0.8), (brass(0.3, 38, 0.6, attack=0.06), 0.0, 0.5),
            (brass(0.12, 50, 0.7), 0.38, 0.8), (brass(0.12, 38, 0.6), 0.38, 0.5),
            (brass(0.9, 57, 0.95, attack=0.12), 0.56, 0.9), (brass(0.9, 45, 0.8, attack=0.12), 0.56, 0.6),
            (timpani(1.2, 38, 0.9), 1.2, 0.8), (cymbal(0.5), 1.2, 1),
        ]), 1.4, 0.3)

    # Magic burst.
    sweep = sweep_noise(0.7, 300, 5000, 0.5) * expenv(ns(0.7), 0.3, 0.2)
    boom = np.sin(phase(ns(0.5), 85, glide_to=40)) * expenv(ns(0.5), 0.15, 0.005)
    out["ability_cast"] = reverb(mix(
        [(sweep, 0, 0.6), (boom, 0.0, 0.8)]
        + [(bell_hz(1.0, hz(m), 0.5), 0.15 + k * 0.035, 1) for k, m in enumerate([84, 88, 91, 96])]), 1.2, 0.35)

    # Wooden UI tick.
    n = ns(0.06)
    t = tt(n)
    out["ui_click"] = mix([
        (bandpass(white(n), 2600, 0.5) * np.exp(-t / 0.005), 0, 1),
        (np.sin(TAU * 1500 * t) * np.exp(-t / 0.008), 0, 0.4),
    ])

    # Victory fanfare, D major.
    fan = [(62, 0.0, 0.14), (66, 0.15, 0.14), (69, 0.30, 0.14), (74, 0.45, 0.28), (69, 0.75, 0.14), (74, 0.9, 1.1)]
    items = []
    for m, at, d in fan:
        items.append((brass(d, m, 0.9), at, 0.7))
        items.append((brass(d, m - 12, 0.75), at, 0.45))
    items += [(timpani(0.5, 38, 0.8), 0, 0.7), (timpani(0.5, 45, 0.8), 0.45, 0.7), (timpani(1.4, 38, 1.0), 0.9, 0.9),
              (cymbal(0.6), 0.9, 1)]
    items += [(strings(1.2, m, 0.6, attack=0.05), 0.9, 0.6) for m in (50, 57, 62, 66, 69)]
    out["victory"] = reverb(mix(items), 1.6, 0.3)

    # Defeat: descending lament, D minor.
    items = []
    for k, m in enumerate([69, 68, 67, 66]):
        items.append((strings(0.42, m, 0.6, attack=0.06), k * 0.45, 0.7))
        items.append((brass(0.42, m - 12, 0.5), k * 0.45, 0.4))
    items += [(strings(1.6, m, 0.6, attack=0.1), 1.8, 0.6) for m in (50, 53, 57, 62)]
    items += [(brass(1.4, 38, 0.6), 1.8, 0.5), (timpani(1.6, 38, 1.0), 1.8, 1.0)]
    out["defeat"] = reverb(mix(items), 1.8, 0.3)

    return {k: master(trim_silence(v), 0.89, 1.2) for k, v in out.items()}


# =============================================================== music

_cache = {}


def instrument(name, m, dur, vel):
    key = (name, m, round(dur, 3), round(vel, 2))
    if key not in _cache:
        if name == "brass":
            s = brass(dur, m, vel)
        elif name == "horn":
            s = lowpass(brass(dur, m, vel * 0.8, attack=0.06), 1800)
        elif name == "strings":
            s = strings(dur, m, vel)
        elif name == "stacc":
            s = strings(dur * 0.6, m, vel, attack=0.012, release=0.08, voices=2)
        elif name == "flute":
            s = flute(dur, m, vel)
        elif name == "pizz":
            s = pizz(dur, m, vel) * (1.5 if m < 55 else 1.0)  # bass a bit forward
        elif name == "glock":
            s = glock(dur, m, vel)
        elif name == "timp":
            s = timpani(dur, m, vel)
        elif name == "kick":
            s = bass_drum(vel)
        elif name == "snare":
            s = snare(vel)
        elif name == "cym":
            s = cymbal(vel)
        elif name == "tamb":
            s = tambourine(vel)
        else:
            raise ValueError(name)
        _cache[key] = s
    return _cache[key]


GAIN = {"brass": 0.55, "horn": 0.55, "strings": 0.32, "stacc": 0.3, "flute": 0.5, "pizz": 0.55, "glock": 0.3,
        "timp": 0.75, "kick": 0.6, "snare": 0.35, "cym": 0.3, "tamb": 0.25}


def render(bpm, beats, events, rt60=1.7, wet=0.3):
    """events: (beat, instrument, midi, beats_long, velocity). Wraps around the loop end: seamless."""
    spb = 60.0 / bpm
    L = ns(beats * spb)
    out = np.zeros(L)
    for b, name, m, d, vel in events:
        vel = float(np.clip(vel * rng.uniform(0.92, 1.05), 0.05, 1.0))
        s = instrument(name, m, d * spb, round(vel, 2)) * GAIN[name]
        start = int(round((b * spb + rng.normal(0, 0.004)) * SR)) % L
        first = min(len(s), L - start)
        out[start:start + first] += s[:first]
        if first < len(s):
            out[:len(s) - first] += s[first:]
    out = reverb(out, rt60, wet, circular=True)
    out -= out.mean()
    return master(out, 0.85, 1.3)


def melody(notes, name, vel=0.8, shift=0, start=0.0):
    ev, t = [], start
    for m, d in notes:
        if m is not None:
            ev.append((t, name, m + shift, d, vel))
        t += d
    return ev


TIMP_D, TIMP_A = 38, 45


def timp_for(root):
    return TIMP_A if root % 12 in (9, 4, 11) else TIMP_D


def menu_theme():
    bpm = 96
    #        chord voicing (strings)   bass (pizz)
    bars = [([62, 66, 69], 50), ([62, 66, 71], 47), ([62, 67, 71], 43), ([61, 64, 69], 45),
            ([62, 66, 69], 50), ([62, 66, 71], 47), ([64, 67, 71], 52), ([61, 64, 69], 45),
            ([62, 67, 71], 43), ([62, 66, 69], 42), ([64, 67, 71], 52), ([61, 64, 69], 45),
            ([62, 66, 69], 50), ([62, 67, 71], 43), ([61, 64, 69], 45), ([62, 66, 69], 50)]
    mel = [(69, 1.5), (74, 0.5), (78, 1), (76, 1), (74, 2), (71, 2), (71, 1), (74, 1), (79, 1.5), (78, 0.5), (76, 3), (None, 1),
           (69, 1.5), (74, 0.5), (78, 1), (81, 1), (79, 1), (78, 1), (74, 2), (76, 1), (79, 1), (78, 1), (76, 1), (73, 2), (76, 1), (None, 1),
           (79, 1.5), (78, 0.5), (76, 1), (74, 1), (78, 2), (74, 2), (76, 1), (74, 1), (71, 1), (76, 1), (73, 3), (None, 1),
           (74, 1), (78, 1), (81, 1.5), (79, 0.5), (78, 1), (76, 1), (74, 2), (76, 1), (73, 1), (69, 1), (73, 1), (74, 3), (None, 1)]
    ev = []
    for i, (chord, bass) in enumerate(bars):
        b = i * 4
        ev += [(b, "strings", m, 4, 0.5) for m in chord]
        ev += [(b, "pizz", bass, 1, 0.8), (b + 1, "pizz", bass + 7, 1, 0.55), (b + 2, "pizz", bass + 12, 1, 0.65), (b + 3, "pizz", bass + 7, 1, 0.55)]
        ev.append((b, "timp", timp_for(bass), 1, 0.55 if i % 4 else 0.85))
        if i % 4 == 3:
            ev += [(b + 3 + k * 0.25, "timp", timp_for(bass), 0.25, 0.3 + 0.1 * k) for k in range(4)]
    first, second = mel[:26], mel[26:]
    ev += melody(first, "horn", 0.75, shift=-12)
    ev += melody(second, "brass", 0.85, start=32)
    ev += [(0, "cym", 0, 1, 0.5), (32, "cym", 0, 1, 0.6)]
    return render(bpm, 64, ev)


def town_theme():
    bpm = 100
    bars = [([65, 69, 72], 41), ([64, 67, 72], 48), ([62, 65, 69], 50), ([62, 65, 70], 46),
            ([65, 69, 72], 41), ([62, 65, 70], 46), ([64, 67, 72], 48), ([64, 67, 70], 48),
            ([62, 65, 69], 50), ([62, 65, 70], 46), ([65, 69, 72], 41), ([64, 67, 72], 48),
            ([62, 65, 70], 46), ([64, 67, 70], 48), ([65, 69, 72], 41), ([65, 69, 72], 41)]
    mel = [(72, 1), (77, 1), (76, 0.5), (74, 0.5), (72, 1), (76, 2), (72, 2), (74, 1), (77, 1), (81, 1), (79, 1), (77, 3), (None, 1),
           (72, 1), (77, 1), (79, 1), (81, 1), (82, 1.5), (81, 0.5), (79, 2), (79, 1), (76, 1), (72, 1), (76, 1), (79, 3), (None, 1),
           (81, 1), (79, 0.5), (77, 0.5), (74, 2), (77, 1), (74, 1), (70, 2), (72, 1), (77, 1), (81, 1), (77, 1), (79, 2), (76, 2),
           (74, 1), (77, 1), (82, 1), (81, 1), (79, 1), (77, 1), (76, 1), (79, 1), (77, 3), (None, 1), (None, 4)]
    ev = []
    for i, (chord, bass) in enumerate(bars):
        b = i * 4
        ev += [(b, "strings", m, 4, 0.3) for m in chord]
        ev.append((b, "pizz", bass, 1, 0.85))
        ev += [(b + k, "pizz", chord[(k - 1) % 3], 1, 0.45) for k in (1, 2, 3)]
        ev += [(b + 1, "tamb", 0, 0.5, 0.35), (b + 3, "tamb", 0, 0.5, 0.35), (b + 3.5, "tamb", 0, 0.5, 0.2)]
        if i % 2 == 1:
            ev += [(b + 2 + k * 0.5, "glock", chord[k % 3] + 12 * (1 + k // 3), 0.5, 0.45) for k in range(4)]
    ev += melody(mel, "flute", 0.75)
    return render(bpm, 64, ev, rt60=1.4, wet=0.28)


def battle_theme():
    bpm = 132
    roots = [50, 50, 46, 48, 50, 50, 43, 45, 50, 46, 41, 48, 43, 46, 45, 45]
    minor = {50: [50, 53, 57], 46: [46, 50, 53], 48: [48, 52, 55], 43: [43, 46, 50], 45: [45, 49, 52], 41: [41, 45, 48]}
    ev = []
    for i, r in enumerate(roots):
        b = i * 4
        # String ostinato in eighths: root, fifth, octave, fifth.
        pattern = [r, r + 7, r + 12, r + 7]
        ev += [(b + k * 0.5, "stacc", pattern[k % 4], 0.5, 0.75 if k % 2 == 0 else 0.55) for k in range(8)]
        # Low brass stab on the downbeat.
        ev += [(b, "horn", m, 0.5, 0.8) for m in minor[r]]
        ev.append((b, "timp", timp_for(r), 1, 0.9))
        ev.append((b + 2, "timp", timp_for(r), 1, 0.6))
        # Marching snare and bass drum.
        ev += [(b, "kick", 0, 1, 0.9), (b + 2, "kick", 0, 1, 0.75)]
        hits = [(0, 0.9), (1, 0.6), (1.5, 0.45), (2, 0.8), (3, 0.6), (3.25, 0.4), (3.5, 0.5), (3.75, 0.4)]
        if i % 4 == 3:
            hits = [(0, 0.9), (1, 0.6)] + [(2 + k * 0.125, 0.25 + 0.6 * k / 16) for k in range(16)]
        ev += [(b + at, "snare", 0, 0.25, v) for at, v in hits]
        if i % 4 == 0:
            ev.append((b, "cym", 0, 1, 0.55))
    ev += [(b, "strings", m + 12, 4, 0.35) for i, r in enumerate(roots) for b in [i * 4] for m in minor[r]]
    mel_a = [(74, 1.5), (72, 0.5), (74, 1), (77, 1), (76, 1), (74, 1), (69, 2), (70, 1.5), (72, 0.5), (74, 1), (70, 1), (73, 3), (None, 1)]
    mel_b = [(69, 2), (74, 2), (77, 2), (74, 1), (70, 1), (72, 2), (77, 2), (76, 3), (None, 1)]
    mel_c = [(74, 1.5), (77, 0.5), (79, 1), (77, 1), (77, 1), (74, 1), (70, 2), (73, 1), (76, 1), (79, 1), (76, 1), (73, 2), (69, 2)]
    ev += melody(mel_a, "brass", 0.85, start=16)
    ev += melody(mel_b, "brass", 0.8, start=32)
    ev += melody(mel_c, "brass", 0.95, start=48)
    ev += melody(mel_c, "horn", 0.7, shift=-12, start=48)
    return render(bpm, 64, ev, rt60=1.5, wet=0.25)


# =============================================================== output

def write(path, samples):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = (np.clip(samples, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def check(name, s, loop=False):
    peak = float(np.max(np.abs(s)))
    assert peak <= 0.95, f"{name}: peak {peak:.3f} clips"
    assert np.all(np.isfinite(s)), f"{name}: NaN/inf"
    if loop:
        seam = abs(float(s[-1] - s[0]))
        step = float(np.percentile(np.abs(np.diff(s)), 99.9))
        assert seam <= step * 1.5 + 1e-3, f"{name}: loop seam jump {seam:.4f} (typical step {step:.4f})"
    return f"{name:<18} {len(s) / SR:6.2f}s peak {peak:.2f}"


def main():
    started = time.time()
    existing = {f for d in (SFX_DIR, MUSIC_DIR) if os.path.isdir(d) for f in os.listdir(d) if f.endswith(".wav")}
    produced = set()

    for name, s in sfx().items():
        print(check(name, s))
        write(os.path.join(SFX_DIR, name + ".wav"), s)
        produced.add(name + ".wav")

    for name, fn in (("menu_theme", menu_theme), ("town_theme", town_theme), ("battle_theme", battle_theme)):
        s = fn()
        print(check(name, s, loop=True))
        write(os.path.join(MUSIC_DIR, name + ".wav"), s)
        produced.add(name + ".wav")

    stale = existing - produced
    if stale:
        print("WARNING: files no longer generated:", ", ".join(sorted(stale)))
    print(f"{len(produced)} files in {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()
