"""Builds the three looping music themes from recorded orchestra samples.

Samples: VSCO-2 Community Edition (Versilian Studios, CC0), https://github.com/sgossner/VSCO-2-CE
(upright piano sampled by Simon Dalzell of Ivy Audio).
They are not stored in the repo (~700 MB). Get only the folders listed in INSTRUMENTS:
    git clone --depth 1 --filter=blob:none --sparse https://github.com/sgossner/VSCO-2-CE <dir>
    cd <dir> && git sparse-checkout set --no-cone "/Keys/Upright Piano/" "/Strings/Violin Section/susVib/" ...
    (on Git Bash prefix with MSYS_NO_PATHCONV=1 so the paths are not rewritten)

Usage: python Tools/Audio/compose_music.py <VSCO-2-CE dir> [menu,town,battle]   (run from the Unity project root;
needs numpy and soundfile). Writes Assets/Sources/My/Audio/Music/{menu,town,battle}_theme.wav, 16-bit mono 44.1 kHz,
seamless loops (note tails and reverb wrap around into the start). The fixed seed makes reruns identical.

All three themes share one leitmotif (D F A G | F E D | C D E F | E), set as a waltz (menu),
a pizzicato march (battle) and a major-key song (town), so they sound like one game.
"""

import os
import re
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_audio as ga  # noqa: E402  reuse reverb, loop check and the wav writer

SR = 44100
ROOT = os.getcwd()
MUSIC_DIR = os.path.join(ROOT, "Assets", "Sources", "My", "Audio", "Music")
MAX_SAMPLE = 8.0  # seconds kept of each recording

PC = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7,
      "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
DYN = {"ppp": 0, "pp": 1, "p": 2, "mp": 3, "mf": 4, "f": 5, "ff": 6, "fff": 7}

# name -> folder, file regex (groups: note, oct, layer, rr), octave fix, kind, release s, pre-delay s, mix gain
# Octave fix: VSCO names its string/brass/wind files one octave below the sounding pitch (checked by pitch detection).
# kind: "sus" = held for the note length then released; "shot" = rings naturally up to `release` s after the note.
NOTE = r"(?P<note>[A-G]#?)(?P<oct>\d)"
INSTRUMENTS = {
    "piano": ("Keys/Upright Piano", r"Player_dyn(?P<layer>\d)_rr(?P<rr>\d)_(?P<key>\d{3})\.wav", 0, "sus", 0.35, 0.0, 1.0),
    "vln": ("Strings/Violin Section/susVib", r"VlnEns_susVib_" + NOTE + r"_v(?P<layer>\d)\.wav", 1, "sus", 0.3, 0.07, 0.6),
    "vln_pizz": ("Strings/Violin Section/Pizz", r"VlnEns_Pizz_" + NOTE + r"_v(?P<layer>\d)_rr(?P<rr>\d)\.wav", 1, "shot", 0.6, 0.0, 0.75),
    "vln_spic": ("Strings/Violin Section/Spic", r"VlnEns_Spic_" + NOTE + r"_v(?P<layer>\d)_rr(?P<rr>\d)\.wav", 1, "shot", 0.4, 0.0, 0.7),
    "vc": ("Strings/Cello Section/susvib", r"susvib_" + NOTE + r"_v(?P<layer>\d)_(?P<rr>\d)\.wav", 1, "sus", 0.3, 0.06, 1.1),
    "vc_pizz": ("Strings/Cello Section/pizzT", r"pizzT_" + NOTE + r"_v(?P<layer>\d)_RR(?P<rr>\d)\.wav", 1, "shot", 0.9, 0.0, 0.9),
    "vc_spic": ("Strings/Cello Section/spic", r"spic_" + NOTE + r"_v(?P<layer>\d)_RR(?P<rr>\d)\.wav", 1, "shot", 0.4, 0.0, 0.75),
    "harp": ("Strings/Harp", r"KSHarp_" + NOTE + r"_[a-z]+\.wav", 0, "shot", 2.5, 0.0, 0.7),
    "horn": ("Brass/F Horn/sus", r"MOHorn_sus_" + NOTE + r"_v(?P<layer>\d)_(?P<rr>\d)\.wav", 1, "sus", 0.25, 0.04, 0.7),
    "horn_stac": ("Brass/F Horn/stac", r"MOHorn_stac_" + NOTE + r"_v(?P<layer>\d)_rr(?P<rr>\d)\.wav", 1, "shot", 0.6, 0.0, 0.7),
    "glock": ("Percussion/Glock", r"glock_medium_" + NOTE + r"\.wav", 1, "shot", 2.0, 0.0, 0.3),
    "bassoon": ("Woodwinds/Bassoon/stac", r"PSBassoon_" + NOTE + r"_v(?P<layer>\d)_rr(?P<rr>\d)\.wav", 1, "shot", 0.4, 0.0, 0.8),
    "flute": ("Woodwinds/Flute/susvib", r"LDFlute_susvib_" + NOTE + r"_v(?P<layer>\d)_(?P<rr>\d)\.wav", 1, "sus", 0.2, 0.04, 0.2),
    "timp": ("Percussion/Timpani", r"Timpani(?P<drum>\d)_Hit_v(?P<layer>\d)_rr(?P<rr>\d)_Sum\.wav", 0, "shot", 2.5, 0.0, 0.8),
    "snare": ("Percussion", r"timp-?snare_?(?P<layer>[a-z]+)\.wav", 0, "shot", 0.6, 0.0, 0.35),
    "cymbal": ("Percussion", r"cymbal-crash1_(?P<layer>[a-z]+)_rr(?P<rr>\d)\.wav", 0, "shot", 3.0, 0.0, 0.35),
}
UNPITCHED = {"snare", "cymbal"}

# Optional tone shaping per instrument: attack = fade-in s (softens the bow bite), lowpass = high cut Hz
# (removes bow noise), max_layer = highest dynamic layer used (the loud violin layer is bright and scratchy).
TONE = {
    "vln": {"attack": 0.2, "lowpass": 5000, "max_layer": 0},
    "vc": {"attack": 0.12},
    "flute": {"attack": 0.08, "lowpass": 6000},  # an octave above the tune it doubles: keep it a soft halo
}


# =============================================================== sampler

def read_mono(path):
    x, sr = sf.read(path, dtype="float64", always_2d=True)
    x = x.mean(axis=1)
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    e = np.abs(x)
    onset = max(0, int(np.argmax(e > e.max() * 0.03)) - int(0.004 * SR))  # trim the silence before the attack
    return x[onset:onset + int(MAX_SAMPLE * SR)]


def timpani_f0(x):
    """Principal tone of a timpani hit: the lowest strong partial that has its 1.5x partial above it."""
    seg = x[int(0.15 * SR):int(1.5 * SR)]
    seg = seg * np.hanning(len(seg))
    L = 1 << 18
    X = np.abs(np.fft.rfft(seg, L))
    f = np.fft.rfftfreq(L, 1 / SR)
    band = (f > 40) & (f < 420)
    Xb, fb = X[band], f[band]
    peaks = [fb[i] for i in range(1, len(Xb) - 1)
             if Xb[i] > Xb[i - 1] and Xb[i] > Xb[i + 1] and Xb[i] > 0.15 * Xb.max()]
    for p in sorted(peaks):
        if any(abs(q / p - 1.5) < 0.05 for q in peaks):
            return p
    return fb[np.argmax(Xb)]


class Instrument:
    def __init__(self, name, base):
        folder, pattern, octfix, self.kind, self.release, self.predelay, self.mix = INSTRUMENTS[name]
        self.name = name
        tone = TONE.get(name, {})
        self.attack = tone.get("attack", 0.0)
        self.lowpass = tone.get("lowpass")
        self.max_layer = tone.get("max_layer")
        directory = os.path.join(base, folder)
        rx = re.compile(pattern)
        keymap = self._piano_keys(directory) if name == "piano" else None
        raw = []  # (midi, layer token, path)
        drums = {}
        for fn in sorted(os.listdir(directory)):
            m = rx.fullmatch(fn)
            if not m:
                continue
            g = m.groupdict()
            path = os.path.join(directory, fn)
            if keymap is not None:
                midi = keymap[g["key"]]
            elif "note" in g and g["note"]:
                midi = (int(g["oct"]) + 1 + octfix) * 12 + PC[g["note"]]
            elif name == "timp":  # tuning measured (on the drum's loudest hit), not named
                drum = g["drum"]
                if drum not in drums:
                    loudest = max(f for f in os.listdir(directory) if f.startswith(f"Timpani{drum}_Hit_"))
                    drums[drum] = 69 + 12 * np.log2(timpani_f0(read_mono(os.path.join(directory, loudest))) / 440)
                midi = drums[drum]
            else:
                midi = 60.0
            raw.append((midi, g.get("layer") or "1", path))
        assert raw, f"{name}: no samples matched in {directory}"
        order = sorted({t for _, t, _ in raw}, key=lambda t: DYN.get(t, int(t) if t.isdigit() else 0))
        self.layers = len(order)
        self.zones = {}  # layer -> list of (midi, [paths])
        for layer, token in enumerate(order):
            notes = {}
            for midi, t, path in raw:
                if t == token:
                    notes.setdefault(round(midi, 2), []).append(path)
            self.zones[layer] = sorted(notes.items())
        self.cache = {}
        self.rr = 0
        # Equal loudness across instruments (mid-range note, loudest layer). Softer layers keep their timbre
        # but only part of their level drop: the raw recordings differ by 10-15 dB, too much for a mix.
        refs = []
        for layer in range(self.layers):
            zone = min(self.zones[layer], key=lambda z: abs(z[0] - 64))
            ref = self.load(zone[1][0])[:int(0.6 * SR)]
            refs.append(max(1e-6, float(np.sqrt(np.mean(ref ** 2)))))
        self.gain = 0.1 / refs[-1]
        self.layer_gain = [(refs[-1] / r) ** 0.6 for r in refs]

    @staticmethod
    def _piano_keys(directory):
        keys = {}
        with open(os.path.join(directory, "MappingChart.txt"), encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = re.fullmatch(r"(\d{3})=(\d+)", line.strip())
                if m:
                    keys[m.group(1)] = int(m.group(2))
        return keys

    def load(self, path):
        if path not in self.cache:
            self.cache[path] = read_mono(path)
        return self.cache[path]

    def note(self, midi, dur_s, vel):
        want = min(self.layers - 1, int(vel * self.layers))
        if self.max_layer is not None:
            want = min(want, self.max_layer)
        if self.name in UNPITCHED:
            zmidi, paths = self.zones[want][0]
            ratio = 1.0
        else:
            # nearest recording in pitch, preferring the wanted dynamic layer (layers are sampled unevenly)
            _, layer, zmidi, paths = min(((abs(z[0] - midi) + 1.5 * abs(layer - want) + 0.01 * (z[0] < midi), layer, z[0], z[1])
                                          for layer, zones in self.zones.items() for z in zones
                                          if self.max_layer is None or layer <= self.max_layer), key=lambda c: c[0])
            want = layer
            ratio = 2 ** ((midi - zmidi) / 12)
        x = self.load(paths[self.rr % len(paths)])
        self.rr += 1
        if self.kind == "sus":
            n = int((dur_s + self.predelay + self.release) * SR)
        else:
            n = int((dur_s + self.release) * SR)
        n = min(n, int(len(x) / ratio) - 1)
        y = np.interp(np.arange(n) * ratio, np.arange(len(x)), x) if abs(ratio - 1) > 1e-4 else x[:n].copy()
        if self.lowpass:
            y = ga.lowpass(y, self.lowpass)
        a = min(n, int(self.attack * SR))
        if a > 0:
            y[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
        k = min(n, int(self.release * SR))
        if self.kind == "sus" and k > 0:
            y[-k:] *= np.linspace(1, 0, k) ** 2
        else:
            y[-min(n, int(0.02 * SR)):] *= np.linspace(1, 0, min(n, int(0.02 * SR)))
        return y * self.gain * self.layer_gain[want] * self.mix * (0.55 + 0.45 * vel)


# =============================================================== score helpers

class Score:
    """Collects notes in beats and renders them into one seamless loop."""

    def __init__(self, bpm, beats_per_bar, bars, seed):
        self.bpm, self.bpb, self.bars = bpm, beats_per_bar, bars
        self.events = []  # (beat, instrument, midi, dur beats, vel)
        self.rng = np.random.default_rng(seed)

    def add(self, beat, inst, midi, dur, vel):
        self.events.append((beat, inst, midi, dur, vel))

    def line(self, bar, inst, notes, vel, shift=0, beat=0.0, legato=1.0):
        """notes: [(midi or None for a rest, beats)] starting at `bar` (+`beat`)."""
        b = bar * self.bpb + beat
        for m, d in notes:
            if m is not None:
                self.add(b, inst, m + shift, d * legato, vel)
            b += d

    def render(self, insts, rt60, wet):
        spb = 60.0 / self.bpm
        L = int(round(self.bars * self.bpb * spb * SR))
        out = np.zeros(L + int((MAX_SAMPLE + 1) * SR))
        for beat, name, midi, dur, vel in self.events:
            inst = insts[name]
            jitter = 0.0 if name in ("timp", "snare", "cymbal") else self.rng.normal(0, 0.006)
            v = float(np.clip(vel + self.rng.normal(0, 0.03), 0.05, 1.0))
            y = inst.note(midi, dur * spb, v)
            start = int(round((beat * spb + jitter - inst.predelay) * SR)) % L
            out[start:start + len(y)] += y
        loop = out[:L].copy()
        for i in range(L, len(out), L):  # wrap the tails into the loop start
            chunk = out[i:i + L]
            loop[:len(chunk)] += chunk
        return ga.reverb(loop, rt60, wet, circular=True)


def finish(x, rms_db):
    x = ga.highpass(x, 35, 1)
    x = x * (10 ** (rms_db / 20) / np.sqrt(np.mean(x ** 2)))
    return 0.9 * np.tanh(x / 0.9)  # gentle ceiling for the few loudest peaks


CHORD = {"m": (0, 3, 7), "M": (0, 4, 7), "7": (0, 4, 7, 10), "dim": (0, 3, 6)}


def parse(sym):
    root = sym[:2] if len(sym) > 1 and sym[1] in "#b" else sym[:1]
    q = sym[len(root):]
    return PC[root], {"": "M", "m": "m", "7": "7", "dim": "dim"}[q]


def tones(sym, lo, hi):
    """All chord tones of `sym` between midi lo and hi (inclusive), ascending."""
    root, q = parse(sym)
    pcs = {(root + i) % 12 for i in CHORD[q]}
    return [m for m in range(lo, hi + 1) if m % 12 in pcs]


def bass(sym, lo=36):
    root, _ = parse(sym)
    return lo + (root - lo) % 12


# =============================================================== themes

# Leitmotif, D minor: D F A G | F E D | C D E F | E  (each theme re-rhythms it)

def menu_theme(I):
    """Fairy-tale waltz, 3/4: piano starts the tune, violins take it over, flute sparkle, harp glissandi."""
    s = Score(138, 3, 48, seed=1)
    intro = ["Dm", "Bb", "Gm", "A"]
    a = ["Dm", "Dm", "Gm", "A7", "Dm", "Bb", "Gm", "A7"]
    b = ["Bb", "F", "Gm", "Dm", "Bb", "F", "Gm", "A7"]
    coda = ["Gm", "A7", "Dm", "A7"]
    chords = intro + a + a + b + b + a + coda
    mel_a = [[(62, 1), (65, 1), (69, 1)], [(67, 2), (65, 1)], [(64, 1), (62, 1), (64, 1)], [(61, 3)],
             [(62, 1), (65, 1), (69, 1)], [(70, 2), (69, 1)], [(67, 1), (65, 1), (64, 1)], [(64, 2), (61, 1)]]
    mel_a_end = [(62, 3)]
    mel_b = [[(65, 1), (70, 1), (74, 1)], [(72, 2), (69, 1)], [(70, 1), (69, 1), (67, 1)], [(69, 3)],
             [(65, 1), (70, 1), (74, 1)], [(77, 2), (76, 1)], [(74, 1), (72, 1), (70, 1)], [(69, 2), (73, 1)]]

    def melody(bar0, phrase, inst, vel, shift=0, end=None, legato=1.0):
        for i, notes in enumerate(phrase):
            if i == len(phrase) - 1 and end:
                notes = end
            s.line(bar0 + i, inst, notes, vel, shift, legato=legato)

    def waltz(bar, sym, vel):
        s.add(bar * 3, "piano", bass(sym, 36), 1.0, min(1.0, vel * 1.4))
        for beat in (1, 2):
            for m in tones(sym, 55, 67)[:3]:
                s.add(bar * 3 + beat, "piano", m, 0.7, vel * 0.7)

    def harp_arp(bar, sym, vel, up=0):
        notes = tones(sym, 50 + up, 79 + up)[:6]
        for k, m in enumerate(notes):
            s.add(bar * 3 + k * 0.5, "harp", m, 0.5, vel)

    def gliss(bar, beat, vel):  # D harmonic minor run upwards over one beat
        scale = [m for m in range(62, 87) if m % 12 in (2, 4, 5, 7, 9, 10, 1)]
        for k, m in enumerate(scale):
            s.add(bar * 3 + beat + k / len(scale), "harp", m, 0.3, vel)

    # intro: harp alone over a soft cello pedal
    for i, sym in enumerate(intro):
        harp_arp(i, sym, 0.45)
        s.add(i * 3, "vc", bass(sym, 38), 3.0, 0.3)
    s.add(0, "glock", 86, 1, 0.4)
    gliss(3, 2, 0.35)
    # A1 (bars 4-11): piano tells the tune
    for i in range(4, 12):
        waltz(i, chords[i], 0.45)
        s.add(i * 3, "vc", bass(chords[i], 38), 3.0, 0.35)
    melody(4, mel_a, "piano", 0.8, 12)
    # A2 (12-19): violins take it, cello pizz on the downbeat, glock sparkles
    for i in range(12, 20):
        waltz(i, chords[i], 0.4)
        s.add(i * 3, "vc_pizz", bass(chords[i], 38), 1, 0.55)
        if i % 2:
            s.add(i * 3 + 2, "glock", tones(chords[i], 79, 91)[1], 1, 0.35)
    melody(12, mel_a, "vln", 0.45, 12, end=mel_a_end, legato=1.05)
    gliss(19, 2, 0.4)
    # B (20-27) and B2 (28-35): relative major, violins sing, then the flute doubles an octave up
    for i in range(20, 36):
        waltz(i, chords[i], 0.45)
        s.add(i * 3, "vc", bass(chords[i], 38), 3.0, 0.4)
        if i >= 28:
            harp_arp(i, chords[i], 0.35, 12)
    melody(20, mel_b, "vln", 0.48, legato=1.05)
    melody(28, mel_b, "vln", 0.52, legato=1.05)
    melody(28, mel_b, "flute", 0.4, 12, legato=1.05)
    gliss(35, 2, 0.45)
    # A3 (36-43): the tune in full: violins high, cellos an octave below
    for i in range(36, 44):
        waltz(i, chords[i], 0.5)
        harp_arp(i, chords[i], 0.3, 12)
    melody(36, mel_a, "vln", 0.55, 12, end=mel_a_end, legato=1.05)
    melody(36, mel_a, "vc", 0.45, -12, end=mel_a_end, legato=1.05)
    s.add(36 * 3, "cymbal", 0, 3, 0.15)
    # coda (44-47): fades back towards the intro
    for i in range(44, 48):
        waltz(i, chords[i], 0.3)
        s.add(i * 3, "vln", tones(chords[i], 69, 80)[0], 3.0, 0.3)
    gliss(47, 1, 0.3)
    return finish(s.render(I, rt60=1.9, wet=0.22), -22.0)


def battle_theme(I):
    """Pizzicato march, 4/4: sneaky pizz oom-pah and bassoon, then violins, then horns at the climax."""
    s = Score(120, 4, 32, seed=2)
    phrase = ["Dm", "Dm", "Gm", "A", "Gm", "Gm", "Bb", "A"]
    chords = ["Dm", "Dm", "Gm", "A"] + phrase * 3 + ["Dm", "Bb", "Gm", "A"]
    motif = [[(62, 1), (65, 1), (69, 1), (67, 1)], [(65, 1.5), (64, 0.5), (62, 2)],
             [(60, 1), (62, 1), (64, 1), (65, 1)], [(64, 2), (61, 1), (None, 1)]]
    answer = [[(67, 1), (70, 1), (74, 1), (72, 1)], [(70, 1.5), (69, 0.5), (67, 2)],
              [(65, 1), (67, 1), (69, 1), (70, 1)], [(69, 2), (73, 1), (None, 1)]]
    tune = motif + answer
    dyn = [0.5] * 4 + [0.55] * 8 + [0.65] * 8 + [0.8] * 8 + [0.5] * 4

    for i, sym in enumerate(chords):
        v = dyn[i]
        root = bass(sym, 38)
        fifth = root + 7 if root + 7 <= 50 else root - 5
        for beat, m in ((0, root), (1, fifth), (2, root), (3, fifth)):  # oom-pah
            s.add(i * 4 + beat, "vc_pizz", m, 1, v)
        up = tones(sym, 62, 74)
        for k, beat in enumerate((0.5, 1.5, 2.5, 3.5)):  # sneaky off-beats
            s.add(i * 4 + beat, "vln_pizz", up[k % 2 + 1], 0.5, v * 0.8)
        s.add(i * 4, "timp", bass(sym, 41), 1, v * 0.8)
        if 4 <= i < 28:  # light march snare
            for beat, sv in ((0, 0.6), (1.5, 0.3), (2, 0.4), (2.75, 0.25), (3, 0.5)):
                s.add(i * 4 + beat, "snare", 0, 0.5, v * sv)

    # A (4-11): bassoon carries the leitmotif, staccato, low and a bit comic
    for k, notes in enumerate(tune):
        s.line(4 + k, "bassoon", notes, 0.7, -12, legato=0.6)
    # B (12-19): violins spiccato an octave up, horn stabs on the downbeats, piano bass in octaves
    for k, notes in enumerate(tune):
        s.line(12 + k, "vln_spic", notes, 0.75, 12, legato=0.6)
        s.line(12 + k, "bassoon", notes, 0.5, -12, legato=0.6)
    for i in range(12, 20):
        for m in tones(chords[i], 55, 64)[:2]:
            s.add(i * 4, "horn_stac", m, 0.5, 0.6)
        for beat in (0, 1, 2, 3):
            s.add(i * 4 + beat, "piano", bass(chords[i], 26), 0.4, 0.5)
            s.add(i * 4 + beat, "piano", bass(chords[i], 38), 0.4, 0.5)
    # C (20-27): climax: horns sing the leitmotif, violins drive in eighths, timpani on 1 and 3
    s.add(20 * 4, "cymbal", 0, 4, 0.6)
    for k, notes in enumerate(tune):
        s.line(20 + k, "horn", notes, 0.8, 0, legato=0.95)
        s.line(20 + k, "vc_spic", notes, 0.6, -12, legato=0.6)
    for i in range(20, 28):
        tt = tones(chords[i], 69, 81)
        for e in range(8):
            s.add(i * 4 + e * 0.5, "vln_spic", tt[(0, 1, 2, 1)[e % 4]], 0.4, 0.55 if e % 2 else 0.7)
        s.add(i * 4 + 2, "timp", bass(chords[i], 41), 1, 0.7)
    # D (28-31): breakdown: pizz and a creeping chromatic bassoon line back to the start
    s.line(28, "bassoon", [(62, 1), (61, 1), (60, 1), (59, 1)], 0.55, -12, legato=0.6)
    s.line(29, "bassoon", [(58, 1), (57, 1), (58, 1), (57, 1)], 0.55, -12, legato=0.6)
    s.line(30, "bassoon", [(55, 1), (57, 1), (58, 1), (60, 1)], 0.55, -12, legato=0.6)
    s.line(31, "bassoon", [(61, 2), (None, 2)], 0.6, -12, legato=0.6)
    for k in range(8):
        s.add(31 * 4 + 2 + k * 0.25, "snare", 0, 0.25, 0.15 + k * 0.04)
    return finish(s.render(I, rt60=1.3, wet=0.18), -21.0)


def town_theme(I):
    """Warm town song in F major with a D-minor shadow: piano arpeggios, singing violins, horn answers."""
    s = Score(96, 4, 32, seed=3)
    intro = ["F", "Bb", "Dm", "C"]
    a = ["F", "Dm", "C7", "F", "F", "Bb", "C", "F"]
    b = ["Dm", "Bb", "Gm", "A", "Dm", "Bb", ("Gm", "C"), "F"]
    tag = ["Bb", "C", "Dm", "C7"]
    chords = intro + a + b + a + tag
    mel_a = [[(65, 1), (69, 1), (72, 1.5), (70, 0.5)], [(69, 2), (67, 1), (65, 1)],
             [(64, 1), (65, 1), (67, 1), (70, 1)], [(69, 4)],
             [(65, 1), (69, 1), (72, 1.5), (74, 0.5)], [(77, 2), (76, 1), (74, 1)],
             [(72, 1), (70, 1), (69, 1), (67, 1)], [(65, 4)]]
    mel_b = [[(69, 2), (74, 2)], [(72, 1.5), (70, 0.5), (69, 2)], [(70, 1), (69, 1), (67, 1), (65, 1)],
             [(64, 2), (61, 2)], [(62, 1), (65, 1), (69, 1), (74, 1)], [(72, 2), (70, 2)],
             [(70, 1), (69, 1), (67, 1), (64, 1)], [(65, 4)]]

    def arp(bar, sym, vel, beat=0.0, beats=4):
        root, q = parse(sym)
        third = 3 if q in ("m", "dim") else 4
        r = bass(sym, 41)
        shape = [0, 7, 12, 12 + third, 19, 12 + third, 12, 7]
        for e in range(int(beats * 2)):
            s.add(bar * 4 + beat + e * 0.5, "piano", r + shape[e % 8], 0.9, vel * (1.0 if e % 4 == 0 else 0.8))

    for i, sym in enumerate(chords):
        parts = sym if isinstance(sym, tuple) else (sym,)
        span = 4 / len(parts)
        for k, p in enumerate(parts):
            arp(i, p, 0.5, k * span, span)
            s.add(i * 4 + k * span, "vc", bass(p, 36), span, 0.4 if i < 4 else 0.55)
    for i, sym in enumerate(intro):
        s.add(i * 4, "harp", bass(sym, 53), 2, 0.4)
    # A (4-11) violins sing the leitmotif in major
    for k, notes in enumerate(mel_a):
        s.line(4 + k, "vln", notes, 0.45, legato=1.05)
    s.line(11, "horn", [(None, 1), (60, 1), (65, 1), (69, 1)], 0.45)  # horn answer in the held note
    # B (12-19) minor shadow: the original minor motif returns in bar 16
    for k, notes in enumerate(mel_b):
        s.line(12 + k, "vln", notes, 0.48, legato=1.05)
    s.line(15, "horn", [(None, 2), (57, 1), (61, 1)], 0.45)
    s.line(19, "horn", [(None, 1), (60, 1), (65, 1), (67, 1)], 0.5)
    s.add(16 * 4, "timp", bass("Dm", 41), 1, 0.4)
    # A' (20-27) fuller: flute doubles an octave up, harp plucks the beats
    for k, notes in enumerate(mel_a):
        s.line(20 + k, "vln", notes, 0.52, legato=1.05)
        s.line(20 + k, "flute", notes, 0.38, 12, legato=1.05)
    for i in range(20, 28):
        sym = chords[i]
        for beat in range(4):
            s.add(i * 4 + beat, "harp", tones(sym, 65, 84)[beat % 3], 1, 0.35)
    s.add(20 * 4, "timp", bass("F", 41), 1, 0.45)
    s.add(20 * 4, "cymbal", 0, 4, 0.12)
    # tag (28-31): long violin chords, horn quotes the motif head, leads back to F
    for i in range(28, 32):
        for m in tones(chords[i], 64, 76)[:2]:
            s.add(i * 4, "vln", m, 4, 0.35)
    s.line(29, "horn", [(65, 1), (69, 1), (72, 2)], 0.4, -12)
    return finish(s.render(I, rt60=1.7, wet=0.22), -21.4)


# =============================================================== main

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    base = sys.argv[1]
    only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else None  # e.g. "menu,town"
    insts = {name: Instrument(name, base) for name in INSTRUMENTS}
    for name, fn in (("menu_theme", menu_theme), ("town_theme", town_theme), ("battle_theme", battle_theme)):
        if only and name.split("_")[0] not in only:
            continue
        for inst in insts.values():
            inst.rr = 0
        s = fn(insts)
        print(ga.check(name, s, loop=True), f"rms {20 * np.log10(np.sqrt(np.mean(s ** 2))):.1f} dB")
        ga.write(os.path.join(MUSIC_DIR, name + ".wav"), s)


if __name__ == "__main__":
    main()
