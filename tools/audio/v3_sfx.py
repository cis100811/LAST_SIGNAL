"""v3.0 sound effects (synthesised, no assets):
  signal_lock   : the static man's signature - a tuning sweep that locks onto you (spotted)
  static_breath : low static that rises and falls like breathing (idle, near)
  far_steps     : heavy dragging steps somewhere in the walls (scare director)
  door_slam     : a distant door slammed shut
  vent_crawl    : something crawling through a duct overhead
  radio_whisper : a whisper of my own call sign through the static
  tune_in       : a radio dial sweeping in (memory echo start)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from synth import SR, bp, env, exp_env, hp, lp, noise, norm, reverb, save, t_axis  # noqa: E402


def signal_lock():
    dur = 1.6
    t = t_axis(dur)
    n = len(t)
    f = 300 + 2600 * (t / dur) ** 1.6
    f[t > 0.9] = 2900 + 40 * np.sin(t[t > 0.9] * 90)
    ph = 2 * np.pi * np.cumsum(f) / SR
    squeal = np.sin(ph) * 0.35 + np.sign(np.sin(ph * 0.5)) * 0.08
    st = bp(noise(n), 600, 6000) * (0.9 - 0.6 * t / dur)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * (8 + 30 * t / dur) * t)
    x = (squeal * am + st * 0.7) * env(n, 0.01, 0.2, 0.7, 0.35, dur - 0.6)
    thump = np.sin(2 * np.pi * 48 * t) * exp_env(n, 0.25) * (t > 0.88)
    x = x + thump * 0.9
    return reverb(x, 1.4, 0.3)


def static_breath():
    dur = 4.0
    t = t_axis(dur)
    n = len(t)
    breath = np.clip(np.sin(2 * np.pi * t / 2.0 - 1.2), 0, 1) ** 1.5
    x = bp(noise(n), 200, 3500) * (0.2 + 0.8 * breath)
    x += lp(noise(n), 300) * breath * 0.8
    return reverb(x * env(n, 0.2, 0.1, 1.0, 0.4, dur - 0.7), 1.6, 0.25)


def far_steps():
    dur = 3.4
    t = t_axis(dur)
    n = len(t)
    x = np.zeros(n)
    for k, st in enumerate((0.1, 0.9, 1.65, 2.5)):
        i = int(st * SR)
        m = min(n - i, int(0.5 * SR))
        tt = np.arange(m) / SR
        hit = (np.sin(2 * np.pi * 60 * tt) * np.exp(-tt / 0.09) + lp(noise(m), 900) * np.exp(-tt / 0.05) * 0.7)
        drag = bp(noise(m), 300, 1800) * np.exp(-((tt - 0.25) / 0.12) ** 2) * 0.25
        x[i:i + m] += (hit + drag) * (0.7 + 0.1 * k)
    return reverb(lp(x, 1400), 2.4, 0.5)


def door_slam():
    dur = 2.6
    t = t_axis(dur)
    n = len(t)
    x = np.sin(2 * np.pi * 52 * t) * exp_env(n, 0.18) + lp(noise(n), 1500) * exp_env(n, 0.06)
    x += bp(noise(n), 1500, 4000) * exp_env(n, 0.02) * 0.4
    x[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    return reverb(x, 2.8, 0.55)


def vent_crawl():
    dur = 3.0
    t = t_axis(dur)
    n = len(t)
    rng = np.random.default_rng(3)
    x = np.zeros(n)
    tt0 = 0.05
    while tt0 < dur - 0.2:
        i = int(tt0 * SR)
        m = int(0.12 * SR)
        tt = np.arange(m) / SR
        x[i:i + m] += bp(noise(m), 1200, 5000) * np.exp(-tt / 0.03) * rng.uniform(0.3, 0.8)
        x[i:i + m] += np.sin(2 * np.pi * rng.uniform(180, 260) * tt) * np.exp(-tt / 0.05) * 0.4
        tt0 += rng.uniform(0.09, 0.3)
    x = bp(x, 150, 4000) * env(n, 0.3, 0.1, 1.0, 0.8, dur - 1.2)
    return reverb(x, 1.2, 0.35)


def radio_whisper():
    dur = 2.4
    t = t_axis(dur)
    n = len(t)
    # formant-ish whisper: band-passed noise gated like syllables "공-칠"
    gate = np.exp(-((t - 0.7) / 0.13) ** 2) + np.exp(-((t - 1.15) / 0.15) ** 2)
    w = (bp(noise(n), 700, 1100) + bp(noise(n), 1800, 2600) * 0.7) * gate
    st = bp(noise(n), 300, 5000) * 0.25 * env(n, 0.05, 0.1, 1.0, 0.4, dur - 0.5)
    return reverb(w * 1.4 + st, 1.8, 0.4)


def tune_in():
    dur = 2.2
    t = t_axis(dur)
    n = len(t)
    f = 900 + 1500 * np.sin(t * 2.6) ** 2
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * 0.2 * (1 - t / dur) + bp(noise(n), 400, 5000) * (1 - t / dur) * 0.8
    x += np.sin(2 * np.pi * 220 * t) * np.clip((t - 1.2) / 0.6, 0, 1) * 0.3 * np.sin(np.pi * t / dur)
    return reverb(x * env(n, 0.05, 0.1, 1.0, 0.4, dur - 0.5), 2.0, 0.35)


def main():
    save("se", "signal_lock", norm(signal_lock(), 0.95), stereo_width=0.2)
    save("se", "static_breath", norm(static_breath(), 0.7), stereo_width=0.3)
    save("se", "far_steps", norm(far_steps(), 0.8), stereo_width=0.4)
    save("se", "door_slam", norm(door_slam(), 0.9), stereo_width=0.3)
    save("se", "vent_crawl", norm(vent_crawl(), 0.8), stereo_width=0.5)
    save("se", "radio_whisper", norm(radio_whisper(), 0.8), stereo_width=0.2)
    save("se", "tune_in", norm(tune_in(), 0.8), stereo_width=0.2)
    print("v3 sfx ok")


if __name__ == "__main__":
    main()
