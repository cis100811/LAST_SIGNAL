"""v2.4 audio: echo trap, the blind 'echoes' of B-2, water, sluice pumps, drain BGM/BGS.

  step_water1/2 : shallow splash footsteps
  trap_set      : clack of the clamp + rising capacitor whine
  trap_zap      : discharge — crack, arc buzz, falling whine
  trap_lure     : the trap plays 07's own recorded call, small speaker, short
  echo_click    : the echoes' throat clicks (they listen with them)
  echo_shriek   : alerted echo — breath pulled into a radio squeal
  pump_roar     : sluice pumps spinning up, 11 s, then winding down
  gate_open     : heavy flood gate grinding open
  bgm drain     : low submerged drone with slow water drips
  bgs tone_drain: running water, distant pipe groans
"""
from __future__ import annotations

import numpy as np
import soundfile as sf
from scipy import signal

from synth import (DST, SR, bp, drone_track, exp_env, hp, lp, noise, reverb, save, t_axis)

rng = np.random.default_rng(24)


def splash(seed, dur=0.32):
    r = np.random.default_rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = bp(noise(n), 500, 5200) * exp_env(n, 0.06)
    # bubbly droplets
    for _ in range(9):
        s = int(r.uniform(0.02, 0.22) * SR)
        f = r.uniform(700, 2400)
        m = int(0.05 * SR)
        k = np.arange(m) / SR
        drop = np.sin(2 * np.pi * (f + 6000 * k) * k) * np.exp(-k / 0.012) * r.uniform(0.15, 0.35)
        x[s:s + m] += drop[: max(0, min(m, n - s))]
    x += lp(noise(n), 300) * exp_env(n, 0.05) * 0.6
    return reverb(x * (t < dur), 0.6, 0.18, 3500)


def trap_set():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    clack = hp(noise(int(0.05 * SR)), 1500) * exp_env(int(0.05 * SR), 0.01)
    x = np.zeros(n)
    x[:len(clack)] += clack
    x[int(0.07 * SR):int(0.07 * SR) + len(clack)] += clack * 0.6
    whine = np.sin(2 * np.pi * (900 + 2600 * t ** 1.5) * t) * np.clip((t - 0.1) * 3, 0, 1) * np.exp(-np.clip(t - 0.6, 0, 9) / 0.08)
    x += whine * 0.18
    save("se", "trap_set", reverb(x, 0.8, 0.2), 0.7)


def trap_zap():
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    crack = hp(noise(n), 2000) * exp_env(n, 0.02) * 1.4
    buzz = signal.square(2 * np.pi * 120 * t) * 0.35 + signal.sawtooth(2 * np.pi * 241 * t) * 0.2
    buzz *= (0.5 + 0.5 * (rng.random(n) > 0.4)) * np.exp(-t / 0.5)
    buzz = bp(buzz + hp(noise(n), 3000) * 0.4 * np.exp(-t / 0.4), 90, 6000)
    fall = np.sin(2 * np.pi * (3200 - 2900 * np.clip(t / 1.2, 0, 1)) * t) * np.exp(-t / 0.6) * 0.15
    x = crack + buzz + fall
    # 0.72 peak: the harsh square buzz overshoots in the OGG encoder (clipped at 0.9)
    save("se", "trap_zap", reverb(np.tanh(x * 1.5), 1.4, 0.3), 0.72, 0.3)


def load_voice(name):
    x, sr = sf.read(DST / "voice" / f"{name}.ogg", dtype="float32")
    if x.ndim > 1:
        x = x.mean(axis=1)
    if sr != SR:
        x = signal.resample(x, int(len(x) * SR / sr))
    return x.astype(float)


def trap_lure():
    x = load_voice("p_hear")[: int(1.6 * SR)]
    x = bp(x, 450, 3200, 3)
    x = np.tanh(x * 4 / (np.max(np.abs(x)) + 1e-9))
    x = np.round(x * 16) / 16
    n = len(x)
    x += hp(noise(n), 2500) * 0.05
    sq = np.zeros(int(0.12 * SR))
    sq += np.sin(2 * np.pi * 1900 * np.arange(len(sq)) / SR) * exp_env(len(sq), 0.03) * 0.3
    save("se", "trap_lure", reverb(np.concatenate([sq, x, sq * 0.7]), 1.6, 0.35, 2600), 0.7)


def echo_click():
    for i in range(2):
        r = np.random.default_rng(40 + i)
        n = int(0.9 * SR)
        x = np.zeros(n)
        pos = 0.0
        for k in range(r.integers(4, 8)):
            s = int(pos * SR)
            m = int(0.018 * SR)
            c = bp(noise(m), 900, 4200) * exp_env(m, 0.004) * r.uniform(0.6, 1.0)
            x[s:s + m] += c
            pos += r.uniform(0.045, 0.11)
        t = np.arange(n) / SR
        x += lp(noise(n), 400) * np.exp(-t / 0.3) * 0.15
        save("se", f"echo_click{i}", reverb(x, 1.2, 0.3, 3000), 0.75, 0.25)


def echo_shriek():
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    inh = bp(noise(n), 900, 5000) * np.clip(t / 0.35, 0, 1) * (t < 0.4)
    f = 700 + 1900 * np.clip((t - 0.35) / 0.25, 0, 1) - 600 * np.clip((t - 0.7) / 0.8, 0, 1)
    ph = np.cumsum(2 * np.pi * f / SR)
    sq = (np.sin(ph) + 0.6 * np.sin(2.01 * ph) + 0.3 * signal.sawtooth(3.0 * ph)) * (t > 0.35)
    sq *= np.exp(-np.clip(t - 0.6, 0, 9) / 0.4) * (1 + 0.5 * np.sin(2 * np.pi * 37 * t))
    x = inh * 0.5 + bp(sq, 300, 6000) * 0.5 + hp(noise(n), 3000) * 0.08 * (t > 0.35) * np.exp(-t / 0.8)
    save("se", "echo_shriek", reverb(np.tanh(x * 2), 2.0, 0.4, 2800), 0.9, 0.4)


def pump_roar():
    dur = 12.5
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.clip(t / 1.2, 0, 1) * np.clip((dur - t) / 1.5, 0, 1)
    rpm = 18 + 22 * np.clip(t / 1.5, 0, 1) - 14 * np.clip((t - 11) / 1.5, 0, 1)
    ph = np.cumsum(2 * np.pi * rpm / SR)
    x = (signal.sawtooth(ph) * 0.5 + signal.sawtooth(2 * ph) * 0.3 + np.sin(ph * 0.5) * 0.4)
    x = lp(x, 500) + bp(noise(n), 200, 1600) * (0.4 + 0.2 * np.sin(ph * 4))
    x += lp(noise(n), 160) * 0.9          # water rushing
    save("se", "pump_roar", reverb(x * env, 2.5, 0.3, 1500), 0.85, 0.3)


def gate_open():
    n = int(3.2 * SR)
    t = np.arange(n) / SR
    grind = bp(noise(n), 120, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t)) * np.clip(t / 0.3, 0, 1) * np.clip((3.0 - t) / 0.4, 0, 1)
    clunk = np.zeros(n)
    m = int(0.4 * SR)
    hit = lp(noise(m), 200) * exp_env(m, 0.08) * 2
    clunk[int(2.9 * SR):int(2.9 * SR) + m] += hit[: n - int(2.9 * SR)]
    squeal = np.sin(2 * np.pi * (420 + 60 * np.sin(2 * np.pi * 0.7 * t)) * t) * 0.06 * (t < 2.9)
    save("se", "gate_open", reverb(grind + clunk + squeal, 2.4, 0.4, 1800), 0.85)


def bgs_drain():
    dur = 40.0
    n = int(dur * SR)
    t = np.arange(n) / SR
    water = lp(noise(n), 700) * 0.5 + bp(noise(n), 1500, 4000) * 0.06 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t))
    for p in np.arange(1.5, dur - 2, 3.7):
        m = int(2.5 * SR)
        s = int((p + rng.uniform(-1, 1)) * SR)
        k = np.arange(m) / SR
        groan = np.sin(2 * np.pi * (60 + 25 * np.sin(2 * np.pi * 0.4 * k)) * k) * np.sin(np.pi * k / 2.5) * 0.12
        water[s:s + m] += groan[: max(0, min(m, n - s))]
    xf = int(2 * SR)
    head = water[:xf] * np.linspace(0, 1, xf) + water[n - xf:] * np.linspace(1, 0, xf)
    x = np.concatenate([head, water[xf:n - xf]])
    # 0.38 peak ≈ -25 dB RMS: water stays audible but no longer 8 dB over the other room tones
    save("bgs", "tone_drain", reverb(x, 2.0, 0.3, 2000), 0.38, 0.5)


def main():
    save("se", "step_water1", splash(1), 0.55)
    save("se", "step_water2", splash(2), 0.55)
    trap_set()
    trap_zap()
    trap_lure()
    echo_click()
    echo_shriek()
    pump_roar()
    gate_open()
    bgs_drain()
    drone_track("drain", 36.7, 100, color=420, pulse=5.3, seed=9,
                extra=lambda t, r: lp(noise(len(t)), 90) * 0.3 + np.sin(2 * np.pi * 73.4 * t) * 0.05 * (np.sin(2 * np.pi * 0.05 * t) > 0.6))
    print("drain audio ok")


if __name__ == "__main__":
    main()
