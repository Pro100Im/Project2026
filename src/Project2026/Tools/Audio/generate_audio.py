"""Synthesizes the game's sound effects and looping music: dark-fantasy orchestral style,
muted (non-ringing) effects. Everything is generated from scratch.

Usage: python Tools/Audio/generate_audio.py   (run from the Unity project root; needs numpy)
Output: Assets/Audio/Sfx/*.wav and Assets/Audio/Music/*.wav, 16-bit mono 44.1 kHz.
File names are stable (AudioConfigBuilder maps them to SoundId / MusicId), and the fixed seed makes reruns identical.
"""

import os
import sys
import time
import wave
import zlib

import numpy as np

SR = 44100
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
SFX_DIR = os.path.join(ROOT, "Assets", "Audio", "Sfx")
MUSIC_DIR = os.path.join(ROOT, "Assets", "Audio", "Music")

rng = np.random.default_rng(2026)


def seed(name):
    """Every file gets its own RNG stream: changing one sound never changes the others."""
    global rng
    rng = np.random.default_rng(zlib.crc32(name.encode()))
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


def reverb_ir(rt60, predelay=0.015, damp=2800):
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


# =============================================================== dark instruments

VOWELS = {
    "a": ((700, 110, 1.0), (1150, 140, 0.6), (2600, 260, 0.18)),
    "o": ((450, 90, 1.0), (800, 120, 0.55), (2500, 260, 0.1)),
}


def saw_from_phase(ph):
    return 2 * ((ph / TAU) % 1.0) - 1


def choir(dur, m, vel=0.5, vowel="a", attack=0.35, release=0.6):
    """Dark choir pad: detuned saw ensemble through vowel formants."""
    f0 = hz(m)
    n = ns(dur + release)
    env = adsr(n, attack, 0.5, 0.9, dur, release)
    src = np.zeros(n)
    for det in (-9, 0, 8):
        src += saw_from_phase(phase(n, f0 * 2 ** (det / 1200), 4.8, 0.005, 0.4) + rng.uniform(0, TAU))
    forms = VOWELS[vowel]
    out = spectral(src, lambda f: sum(a * np.exp(-0.5 * ((f - fc) / bw) ** 2) for fc, bw, a in forms))
    out /= max(1e-9, np.max(np.abs(out)))
    return out * env * vel


def drone(dur, m, vel=0.5):
    """Bagpipe-like drone: root, fifth and octave saws, dark low-pass, slow breathing."""
    n = ns(dur + 0.5)
    t = tt(n)
    out = np.zeros(n)
    for mm, g in ((m, 1.0), (m + 7, 0.6), (m + 12, 0.3)):
        out += g * saw_from_phase(phase(n, hz(mm) * 2 ** (rng.uniform(-4, 4) / 1200)) + rng.uniform(0, TAU))
    out = lowpass(out, 650, 2)
    out *= 1 + 0.15 * np.sin(TAU * 0.25 * t + rng.uniform(0, TAU))
    out /= max(1e-9, np.max(np.abs(out)))
    return out * adsr(n, 0.25, 0.5, 0.9, dur, 0.5) * vel


def frame_drum(vel=0.6):
    n = ns(0.35)
    t = tt(n)
    ph = TAU * np.cumsum(110 * (1 + 0.3 * np.exp(-t / 0.02))) / SR
    s = np.sin(ph) * np.exp(-t / 0.12) + lowpass(white(n), 2000) * np.exp(-t / 0.02) * 0.5
    return fade_tail(s * np.minimum(1, t / 0.001) * vel)


def horn(dur, m, vel=0.8, attack=0.06):
    """Muted, dark horn (brass through a low-pass)."""
    return lowpass(brass(dur, m, vel * 0.8, attack=attack), 1800)


def dull_coin(f0, vel=0.5):
    return partials_tone(0.18, f0, [(1, 1, 0.05), (1.47, 0.6, 0.035), (2.09, 0.5, 0.03), (2.56, 0.3, 0.02)], vel)


def lute(dur, m, vel=0.6):
    """Plucked lute / guitar (Karplus-Strong, mid register, ~1 s ring)."""
    return pluck_hz(max(dur, 1.0), hz(m), vel, tau=0.5, bright=0.7, cutoff=10)


def war_drum(vel=0.8):
    """Big low drum: 120 -> 60 Hz drop and a skin slap."""
    n = ns(0.5)
    t = tt(n)
    ph = TAU * np.cumsum(60 + 60 * np.exp(-t / 0.05)) / SR
    s = np.sin(ph) * np.exp(-t / 0.35) + lowpass(white(n), 1500) * np.exp(-t / 0.015) * 0.6
    return fade_tail(s * np.minimum(1, t / 0.001) * vel)


def tom(vel=0.6):
    n = ns(0.35)
    t = tt(n)
    ph = TAU * np.cumsum(110 + 70 * np.exp(-t / 0.04)) / SR
    s = np.sin(ph) * np.exp(-t / 0.22) + lowpass(white(n), 2500) * np.exp(-t / 0.01) * 0.4
    return fade_tail(s * np.minimum(1, t / 0.001) * vel)


# =============================================================== sound effects

def arrow_shot(j):
    # "Dz": a short buzzing bowstring (two detuned saws dropping in pitch), an air zip and a release click.
    n = ns(0.09)
    t = tt(n)
    f0 = 200 * j
    buzz = np.zeros(n)
    for det in (-25, 25):
        k = 2 ** (det / 1200)
        buzz += saw_from_phase(phase(n, f0 * k, glide_to=f0 * 0.65 * k) + rng.uniform(0, TAU))
    buzz = lowpass(buzz, 3500, 2) * np.exp(-t / 0.03) * np.minimum(1, t / 0.001)
    zip_ = sweep_noise(0.07, 2000 * j, 1200 * j, 0.5) * expenv(ns(0.07), 0.02, 0.003)
    click = highpass(white(ns(0.004)), 1500)
    return reverb(lowpass(mix([(buzz, 0, 0.8), (zip_, 0.005, 0.3), (click, 0, 0.4)]), 5000), 0.12, 0.04)


def magic_shot(j):
    n = ns(0.5)
    t = tt(n)
    whoosh = sweep_noise(0.5, 500 * j, 2500 * j, 0.6) * expenv(n, 0.18, 0.05)
    hum = (np.sin(phase(n, 220 * j, glide_to=160 * j))
           + 0.6 * np.sin(phase(n, 330 * j, glide_to=240 * j))
           + 0.3 * np.sin(phase(n, 110 * j, glide_to=80 * j)))
    hum *= (0.7 + 0.3 * np.sin(TAU * 9 * t)) * expenv(n, 0.2, 0.03)
    return reverb(mix([(whoosh, 0, 0.8), (hum, 0, 0.6)]), 0.5, 0.2)


def hit(j):
    n = ns(0.2)
    t = tt(n)
    thud = lowpass(white(n), 700 * j) * np.exp(-t / 0.025)
    body = np.sin(phase(n, 150 * j, glide_to=70 * j)) * np.exp(-t / 0.04)
    return reverb(mix([(thud, 0, 1), (body, 0, 0.9)]), 0.3, 0.08)


def explosion(j):
    n = ns(1.3)
    t = tt(n)
    boom = lowpass(white(n), 500 * j) * np.exp(-t / 0.28) * np.minimum(1, t / 0.004)
    sub = np.sin(phase(ns(0.6), 70 * j, glide_to=30)) * expenv(ns(0.6), 0.18, 0.003)
    return reverb(mix([(boom, 0, 1.0), (sub, 0, 1.0), (crackle(1.0, 25, 0.4, 1500), 0.03, 1)]), 0.8, 0.25)


# Per variant: click centre (Hz), "tok" tone (Hz), click decay (s), tone decay (s). A crisp short "tk", no ring.
MELEE_VARIANTS = [(2200, 750, 0.006, 0.015), (2600, 850, 0.005, 0.012), (1900, 650, 0.007, 0.016),
                  (2900, 900, 0.005, 0.012), (2400, 700, 0.006, 0.014)]


def melee_hit(k):
    fc, tok_f, click_tau, tok_tau = MELEE_VARIANTS[k]
    n = ns(0.06)
    t = tt(n)
    click = bandpass(white(n), fc, 0.5) * np.exp(-t / click_tau)
    tok = np.sin(phase(n, tok_f, glide_to=tok_f * 0.8)) * np.exp(-t / tok_tau) * np.minimum(1, t / 0.0005)
    return mix([(click, 0, 0.9), (tok, 0, 0.7)])


def enemy_death(j):
    dur = 0.45
    n = ns(dur)
    t = tt(n)
    ph = phase(n, 150 * j, glide_to=75 * j)
    voice = np.zeros(n)
    for k in range(1, 40):
        voice += np.sin(k * ph) / k
    forms = VOWELS["o"]
    voice = spectral(voice, lambda f: sum(a * np.exp(-0.5 * ((f - fc) / bw) ** 2) for fc, bw, a in forms))
    voice *= 1 + 0.4 * np.sin(TAU * 28 * t)  # growl
    voice *= adsr(n, 0.03, 0.15, 0.7, dur - 0.12, 0.12)
    voice /= max(1e-9, np.max(np.abs(voice)))
    rasp = bandpass(white(n), 700, 1.0) * expenv(n, 0.12, 0.02) * 0.25
    fall = lowpass(white(ns(0.2)), 400) * expenv(ns(0.2), 0.04)
    return reverb(mix([(voice, 0, 0.8), (rasp, 0, 1), (fall, 0.32, 0.8)]), 0.4, 0.12)


def castle_hit():
    n = ns(0.5)
    stone = lowpass(white(n), 1200) * np.exp(-tt(n) / 0.06)
    return reverb(mix([
        (stone, 0, 1.0), (timpani(1.2, 38, 0.9), 0, 0.9), (bass_drum(1.0), 0, 0.8), (crackle(0.6, 18, 0.4, 1500), 0.02, 1),
    ]), 0.9, 0.3)


def wood_thunk(fc, vel):
    n = ns(0.25)
    t = tt(n)
    s = bandpass(white(n), fc, 0.6) * np.exp(-t / 0.06) + np.sin(phase(n, fc * 0.45, glide_to=fc * 0.3)) * np.exp(-t / 0.07) * 0.8
    return fade_tail(s * np.minimum(1, t / 0.002) * vel)


def tower_build():
    # Heavy timber placed twice, then stones and earth settling, with a low rumble. No musical chord.
    n = ns(0.5)
    rubble = lowpass(white(n), 900) * expenv(n, 0.15, 0.04) * 0.5 + crackle(0.5, 10, 0.5, 700)
    rumble = np.sin(phase(ns(0.6), 55, glide_to=40)) * expenv(ns(0.6), 0.25, 0.05)
    return reverb(mix([
        (wood_thunk(220, 1.0), 0.0, 1), (wood_thunk(190, 0.9), 0.18, 1), (rubble, 0.32, 0.8), (rumble, 0.3, 0.5),
    ]), 0.5, 0.15)


def tower_upgrade():
    anvil = lowpass(fm(0.4, 600, 1.41, 5, 0.08, 0.02), 3000)
    return reverb(mix(
        [(anvil, 0, 0.7), (knock(500, 0.8), 0, 0.6), (timpani(1.0, 38, 0.8), 0, 0.7)]
        + [(horn(0.7, m, 0.8), 0.1, 0.4) for m in (45, 50, 53, 57)]), 0.8, 0.22)


def gold():
    items = []
    at = 0.0
    for _ in range(4):
        items.append((dull_coin(rng.uniform(1200, 2000), rng.uniform(0.4, 0.6)), at, 1))
        at += rng.uniform(0.04, 0.08)
    n = ns(0.25)
    items.append((lowpass(white(n), 2500) * expenv(n, 0.05, 0.01), 0, 0.3))
    return reverb(lowpass(mix(items), 4000), 0.3, 0.1)


def wave_start():
    roll = [(snare(0.15 + 0.85 * (k / 40) ** 1.5), k * 0.03, 0.45) for k in range(40)]
    return reverb(mix(roll + [
        (horn(0.3, 50, 0.8), 0.0, 0.8), (horn(0.3, 56, 0.7), 0.0, 0.6), (horn(0.3, 38, 0.7), 0.0, 0.6),
        (horn(1.0, 50, 0.95, attack=0.12), 0.45, 0.9), (horn(1.0, 57, 0.9, attack=0.12), 0.45, 0.7),
        (horn(1.0, 38, 0.8, attack=0.12), 0.45, 0.7),
        (timpani(1.2, 38, 1.0), 1.2, 0.9), (bass_drum(1.0), 1.2, 0.8),
    ]), 1.2, 0.3)


def ability_cast():
    sweep = sweep_noise(0.7, 300, 2000, 0.5) * expenv(ns(0.7), 0.3, 0.2)
    boom = np.sin(phase(ns(0.5), 70, glide_to=35)) * expenv(ns(0.5), 0.15, 0.005)
    return reverb(mix(
        [(sweep, 0, 0.5), (boom, 0, 0.9)]
        + [(choir(0.8, m, 0.6, "a", attack=0.3, release=0.5), 0.05, 0.4) for m in (50, 53, 57, 62)]), 0.9, 0.3)


def ui_click():
    n = ns(0.04)
    t = tt(n)
    return mix([
        (bandpass(white(n), 1200, 0.5) * np.exp(-t / 0.004), 0, 1),
        (np.sin(TAU * 800 * t) * np.exp(-t / 0.006), 0, 0.4),
    ])


def victory():
    items = []
    for m, at, d in [(62, 0.0, 0.18), (65, 0.2, 0.18), (69, 0.4, 0.4), (67, 0.85, 0.18), (69, 1.05, 0.18)]:
        items += [(horn(d, m, 0.9), at, 0.7), (horn(d, m - 12, 0.8), at, 0.5)]
    final = [50, 57, 62, 66, 69]  # D major: the Picardy third after the minor call
    items += [(horn(1.4, m, 0.85), 1.3, 0.35) for m in final]
    items += [(strings(1.4, m, 0.6, attack=0.08), 1.3, 0.5) for m in final]
    items += [(choir(1.4, m, 0.6, "a", attack=0.2), 1.3, 0.35) for m in (57, 62, 66)]
    items += [(timpani(0.5, 38, 0.8), 0, 0.7), (timpani(0.5, 45, 0.8), 0.4, 0.7),
              (timpani(1.6, 38, 1.0), 1.3, 0.9), (bass_drum(0.9), 1.3, 0.7)]
    return reverb(mix(items), 1.6, 0.3)


def defeat():
    items = []
    for k, m in enumerate([57, 56, 55, 54]):
        items += [(strings(0.42, m, 0.6, attack=0.06), k * 0.45, 0.7), (horn(0.42, m - 12, 0.5), k * 0.45, 0.4)]
    items += [(strings(1.8, m, 0.6, attack=0.1), 1.8, 0.6) for m in (38, 41, 45, 50)]
    items += [(choir(1.8, m, 0.6, "o", attack=0.3), 1.8, 0.4) for m in (50, 53, 57)]
    items += [(horn(1.6, 38, 0.6), 1.8, 0.5), (timpani(1.8, 38, 1.0), 1.8, 1.0)]
    return reverb(mix(items), 2.2, 0.35)


def sfx_builders():
    builders = {}
    for i in range(3):
        j = 1 + 0.07 * (i - 1)
        builders[f"arrow_shot_{i + 1}"] = lambda j=j: arrow_shot(j)
        builders[f"magic_shot_{i + 1}"] = lambda j=j: magic_shot(j)
        builders[f"hit_{i + 1}"] = lambda j=j: hit(j)
        builders[f"explosion_{i + 1}"] = lambda j=j: explosion(j)
        builders[f"enemy_death_{i + 1}"] = lambda j=j: enemy_death(j)
    for k in range(len(MELEE_VARIANTS)):
        builders[f"melee_hit_{k + 1}"] = lambda k=k: melee_hit(k)
    for fn in (castle_hit, tower_build, tower_upgrade, gold, wave_start, ability_cast, ui_click, victory, defeat):
        builders[fn.__name__] = fn
    return builders


def finish_sfx(x):
    return master(trim_silence(lowpass(x, 6000, 1)), 0.89, 1.2)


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
            s = pizz(dur, m, vel) * (1.5 if m < 55 else 1.0)  # bass a bit forward * (1.5 if m < 55 else 1.0)  # bass a bit forward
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
        elif name.startswith("choir_"):
            s = choir(dur, m, vel, name[-1])
        elif name == "drone":
            s = drone(dur, m, vel)
        elif name == "fdrum":
            s = frame_drum(vel)
        elif name == "lute":
            s = lute(dur, m, vel)
        elif name == "wdrum":
            s = war_drum(vel)
        elif name == "tom":
            s = tom(vel)
        else:
            raise ValueError(name)
        _cache[key] = s
    return _cache[key]


GAIN = {"brass": 0.55, "horn": 0.55, "strings": 0.32, "stacc": 0.3, "flute": 0.5, "pizz": 0.55, "glock": 0.3,
        "timp": 0.75, "kick": 0.6, "snare": 0.35, "cym": 0.3, "tamb": 0.25,
        "choir_a": 0.3, "choir_o": 0.3, "drone": 0.25, "fdrum": 0.45,
        "lute": 0.45, "wdrum": 0.7, "tom": 0.5}


def render(bpm, beats, events, rt60=1.7, wet=0.3, lp=None, drive=1.3):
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
    if lp:  # circular (loop-safe) low-pass
        f = np.fft.rfftfreq(L, 1 / SR)
        out = np.fft.irfft(np.fft.rfft(out) / np.sqrt(1 + (f / lp) ** 4), L)
    out -= out.mean()
    return master(out, 0.85, drive)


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
    """Dark tavern (Tristram-like): A minor, 84 bpm. Lute arpeggios, quiet drone, soft frame drum;
    a low flute carries the theme in the second half. No choir."""
    bpm = 84
    am, f, g, em, dm, e = [57, 60, 64], [53, 57, 60], [55, 59, 62], [52, 55, 59], [50, 53, 57], [52, 56, 59]
    bars = [(am, 45), (f, 41), (g, 43), (em, 40), (am, 45), (f, 41), (dm, 38), (e, 40)] * 2
    mel = [(64, 1.5), (62, 0.5), (60, 1), (64, 1), (65, 2), (64, 1), (60, 1), (62, 1.5), (59, 0.5), (62, 1), (67, 1), (64, 3), (None, 1),
           (69, 1.5), (67, 0.5), (64, 1), (60, 1), (65, 1), (64, 1), (60, 2), (62, 1), (65, 1), (64, 1), (62, 1), (64, 2), (68, 1), (64, 1)]
    ev = []
    for i, (chord, bass) in enumerate(bars):
        b = i * 4
        arp = [bass, chord[0], chord[1], chord[2], chord[0] + 12, chord[2], chord[1], chord[0]]
        ev += [(b + k * 0.5, "lute", arp[k], 1, 0.7 if k == 0 else (0.55 if k == 4 else 0.45)) for k in range(8)]
        ev.append((b, "drone", 45, 4, 0.25))
        if i % 4 == 0:
            ev += [(b, "strings", m, 4, 0.2) for m in chord]
        ev += [(b, "fdrum", 0, 1, 0.5), (b + 2, "fdrum", 0, 1, 0.35)]
    ev += melody(mel, "flute", 0.6, start=32)
    return render(bpm, 64, ev, rt60=1.8, wet=0.3)


def town_theme():
    """Dark village: D dorian, drone, low flute, pizzicato, frame drum."""
    bpm = 92
    dm, c, g, am, f = [50, 53, 57], [48, 52, 55], [47, 50, 55], [45, 48, 52], [48, 53, 57]
    bars = [(dm, 38), (c, 36), (dm, 38), (g, 43),
            (dm, 38), (c, 36), (am, 45), (dm, 38),
            (f, 41), (c, 36), (g, 43), (dm, 38),
            (f, 41), (c, 36), (am, 45), (dm, 38)]
    mel = [(62, 1), (65, 1), (69, 1.5), (67, 0.5), (64, 2), (60, 2), (62, 1), (65, 0.5), (67, 0.5), (69, 1), (71, 1), (67, 3), (None, 1),
           (69, 1), (72, 1), (74, 1.5), (72, 0.5), (71, 1), (69, 1), (67, 2), (69, 1), (67, 1), (64, 2), (62, 3), (None, 1),
           (65, 1), (69, 1), (72, 1), (69, 1), (67, 1.5), (64, 0.5), (60, 2), (62, 1), (67, 1), (71, 1), (69, 1), (69, 3), (None, 1),
           (72, 1), (74, 1), (72, 1), (69, 1), (67, 1), (64, 1), (67, 1), (69, 1), (64, 2), (60, 1), (64, 1), (62, 3), (None, 1)]
    ev = []
    for i, (chord, bass) in enumerate(bars):
        b = i * 4
        ev.append((b, "drone", 38, 4, 0.5))
        ev += [(b, "strings", m, 4, 0.25) for m in chord]
        ev += [(b, "pizz", bass, 1, 0.85), (b + 2, "pizz", bass + 7, 1, 0.6)]
        ev += [(b + 1, "pizz", chord[1] + 12, 1, 0.35), (b + 3, "pizz", chord[2] + 12, 1, 0.35)]
        ev += [(b, "fdrum", 0, 1, 0.7), (b + 2.5, "fdrum", 0, 1, 0.35), (b + 3, "fdrum", 0, 1, 0.5)]
    ev += melody(mel, "flute", 0.75)
    return render(bpm, 64, ev, rt60=1.5, wet=0.28)


def battle_theme():
    """Dynamic dark march: D minor, 138 bpm. War drums and string ostinato build up over the loop:
    bars 1-4 drums + eighths, 5-8 sixteenths + horn stabs + timpani, 9-14 full with a low horn theme and tom
    breaks, 15-16 a drop and a tom fill leading back to the start. No trumpet."""
    bpm = 138
    roots = [50, 50, 46, 48, 50, 50, 43, 45, 50, 46, 41, 48, 43, 46, 45, 45]
    minor = {50: [50, 53, 57], 46: [46, 50, 53], 48: [48, 52, 55], 43: [43, 46, 50], 45: [45, 49, 52], 41: [41, 45, 48]}
    mel_b = [(69, 2), (74, 2), (77, 2), (74, 1), (70, 1), (72, 2), (77, 2), (76, 3), (None, 1)]
    mel_c = [(74, 1.5), (77, 0.5), (79, 1), (77, 1), (77, 1), (74, 1), (70, 2)]
    ev = []
    for i, r in enumerate(roots):
        b = i * 4
        intro, build, full, drop = i < 4, 4 <= i < 8, 8 <= i < 14, i >= 14

        if intro or drop:
            pattern = [r, r + 7, r + 12, r + 7]
            ev += [(b + k * 0.5, "stacc", pattern[k % 4], 0.5, (0.5 if k % 2 == 0 else 0.4) * (0.9 if drop else 1)) for k in range(8)]
        else:
            pattern = [r, r + 12, r + 7, r + 12]
            ev += [(b + k * 0.25, "stacc", pattern[k % 4], 0.25, 0.6 if k % 4 == 0 else 0.4) for k in range(16)]

        if drop:
            ev.append((b, "wdrum", 0, 1, 0.8))
        else:
            ev += [(b, "wdrum", 0, 1, 0.85), (b + 1.5, "wdrum", 0, 1, 0.5), (b + 2, "wdrum", 0, 1, 0.75), (b + 3, "wdrum", 0, 1, 0.4)]

        if build or full:
            ev += [(b + 3, "tom", 0, 1, 0.5), (b + 3.5, "tom", 0, 1, 0.45)]
            ev += [(b + 1, "snare", 0, 0.25, 0.3), (b + 3, "snare", 0, 0.25, 0.3)]
            ev += [(b, "horn", m, 0.5, 0.7) for m in minor[r]]
            ev.append((b, "timp", timp_for(r), 1, 0.7))
        if full:
            ev += [(b + 2.5, "horn", m, 0.5, 0.55) for m in minor[r]]
            ev += [(b, "strings", m + 12, 4, 0.35) for m in minor[r]]
            if i % 2 == 1:
                ev += [(b + 3 + k * 0.25, "tom", 0, 0.25, 0.4 + 0.12 * k) for k in range(4)]
        if i == 15:
            ev += [(b + 1 + k * 0.5, "tom", 0, 0.5, 0.35 + 0.05 * k) for k in range(4)]
            ev += [(b + 3 + k * 0.25, "tom", 0, 0.25, 0.6 + 0.1 * k) for k in range(4)]
    ev.append((32, "cym", 0, 1, 0.45))
    ev += melody(mel_b, "horn", 0.75, shift=-12, start=32)
    ev += melody(mel_c, "horn", 0.8, shift=-12, start=48)
    return render(bpm, 64, ev, rt60=1.4, wet=0.22, lp=7000, drive=1.3)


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


# Sounds the user approved as they are: not regenerated while the file exists.
KEEP = {"enemy_death_1", "enemy_death_2", "enemy_death_3", "wave_start"}


def main():
    started = time.time()
    existing = {f for d in (SFX_DIR, MUSIC_DIR) if os.path.isdir(d) for f in os.listdir(d) if f.endswith(".wav")}
    produced = set()

    for name, build in sfx_builders().items():
        produced.add(name + ".wav")
        if name in KEEP and os.path.exists(os.path.join(SFX_DIR, name + ".wav")):
            print(f"{name:<18} kept")
            continue
        seed(name)
        s = finish_sfx(build())
        print(check(name, s))
        write(os.path.join(SFX_DIR, name + ".wav"), s)
        produced.add(name + ".wav")

    for name, fn in (("menu_theme", menu_theme), ("town_theme", town_theme), ("battle_theme", battle_theme)):
        path = os.path.join(MUSIC_DIR, name + ".wav")
        produced.add(name + ".wav")
        if name in KEEP and os.path.exists(path):
            print(f"{name:<18} kept")
            continue
        seed(name)
        _cache.clear()
        s = fn()
        print(check(name, s, loop=True))
        write(path, s)

    stale = existing - produced
    if stale:
        print("WARNING: files no longer generated:", ", ".join(sorted(stale)))
    print(f"{len(produced)} files in {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()
