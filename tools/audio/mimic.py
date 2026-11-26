"""The receiver speaks with the player's voice: degrade the hero's own lines into 'mimic' SE.

Pitch dropped, ring-modulated by a radio carrier, stutter-repeated syllables, band-limited like a dish speaker,
long metallic reverb. Also renders 'foresee' — the clean-but-radio-filtered future-voice sting.
"""
from __future__ import annotations

import numpy as np
import soundfile as sf
from scipy import signal

from synth import DST, SR, bp, hp, lp, noise, reverb, save


def load(name):
    x, sr = sf.read(DST / "voice" / f"{name}.ogg", dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    if sr != SR:
        x = signal.resample(x, int(len(x) * SR / sr))
    return x.astype(float)


def pitch(x, k):
    """Naive resample pitch shift (also changes length — slower and lower, which is what we want)."""
    return signal.resample(x, int(len(x) / k))


def stutter(x, seed):
    rng = np.random.default_rng(seed)
    out = []
    i = 0
    n = len(x)
    while i < n:
        seg = int(rng.uniform(0.06, 0.16) * SR)
        chunk = x[i:i + seg]
        out.append(chunk)
        if rng.random() < 0.22:
            for _ in range(rng.integers(1, 3)):
                out.append(chunk * 0.8)
        if rng.random() < 0.08:
            out.append(np.zeros(int(0.05 * SR)))
        i += seg
    return np.concatenate(out)


def mimic(name, out, k=0.82, seed=1):
    x = load(name)
    x = pitch(x, k)
    x = stutter(x, seed)
    t = np.arange(len(x)) / SR
    ring = np.sin(2 * np.pi * 31 * t) * 0.55 + 0.45
    x = x * ring
    x = bp(x, 260, 2900, 3)
    x = np.tanh(x * 3.0 / (np.max(np.abs(x)) + 1e-9))
    x = np.round(x * 24) / 24                                          # crushed
    x = x + lp(noise(len(x)), 3000) * 0.04 * np.abs(np.sin(2 * np.pi * 0.7 * t))
    x = np.pad(x, (int(0.05 * SR), int(0.8 * SR)))
    save("se", out, reverb(x, 2.6, 0.45, 2400), 0.8, stereo_width=0.4)


def foresee():
    """Short sting under the future voice: a reversed static swell that 'arrives before' the line."""
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    s = hp(noise(n), 900) * (t / t[-1]) ** 3 * 0.6
    s += np.sin(2 * np.pi * (1800 - 900 * t) * t) * (t / t[-1]) ** 4 * 0.3
    s = s[::-1][::-1]
    tail = np.sin(2 * np.pi * 1320 * np.arange(int(0.18 * SR)) / SR) * np.exp(-np.arange(int(0.18 * SR)) / SR / 0.05)
    save("se", "foresee", reverb(np.concatenate([s, tail * 0.5]), 1.2, 0.3), 0.7)


def main():
    for i, v in enumerate(("p_hear", "p_control", "p_answer", "last_listen", "last_never", "p_what")):
        mimic(v, f"mimic_{i}", k=0.8 + 0.03 * (i % 3), seed=i + 3)
    foresee()
    print("mimic ok")


if __name__ == "__main__":
    main()
