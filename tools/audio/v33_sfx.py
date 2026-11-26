"""v3.3 sound effects (synthesised, no assets):
  locker_rattle : a hand on a locker door - the latch rattles, sheet metal flexes (it is checking)
  gasp          : lungs giving out after holding your breath too long
  rewind        : (kept) - see v3_sfx / legacy
  sluice_turn   : a heavy wheel valve grinding a quarter turn
  relay_click   : a relay pulling in, with a small arc
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from synth import SR, bp, env, exp_env, hp, lp, noise, norm, reverb, save, t_axis  # noqa: E402


def locker_rattle():
    dur = 1.5
    t = t_axis(dur)
    n = len(t)
    x = np.zeros(n)
    rng = np.random.default_rng(4)
    # latch rattles: short metallic clicks in two bursts
    for start in list(np.linspace(0.05, 0.45, 7)) + list(np.linspace(0.75, 1.05, 5)):
        i = int((start + rng.uniform(-0.02, 0.02)) * SR)
        m = int(0.05 * SR)
        k = np.arange(m) / SR
        f = rng.uniform(1800, 3200)
        click = (np.sin(2 * np.pi * f * k) + 0.6 * np.sin(2 * np.pi * f * 1.51 * k)) * np.exp(-k * 90)
        click += bp(noise(m), 2000, 7000) * np.exp(-k * 140) * 0.6
        x[i:i + m] += click[:max(0, min(m, n - i))] * rng.uniform(0.5, 1.0)
    # the sheet metal flexing: a low wobbling boom
    flex = np.sin(2 * np.pi * (70 + 12 * np.sin(2 * np.pi * 3 * t)) * t) * env(n, 0.05, 0.2, 0.5, 0.5, 0.6)
    x += flex * 0.5
    return reverb(x, 0.6, 0.18)


def gasp():
    dur = 1.1
    t = t_axis(dur)
    n = len(t)
    breath = bp(noise(n), 500, 4200) * env(n, 0.03, 0.15, 0.6, 0.6, 0.3)
    voice = np.sin(2 * np.pi * (180 - 40 * t) * t) * 0.15 * env(n, 0.02, 0.1, 0.4, 0.3, 0.2)
    return reverb(breath + voice, 0.4, 0.1)


def sluice_turn():
    dur = 1.6
    t = t_axis(dur)
    n = len(t)
    grind = bp(noise(n), 150, 1800) * (0.5 + 0.5 * np.sin(2 * np.pi * 11 * t) ** 2)
    squeal = np.sin(2 * np.pi * (600 + 120 * np.sin(2 * np.pi * 1.3 * t)) * t) * 0.18
    clunk = np.sin(2 * np.pi * 55 * t) * exp_env(n, 0.2) * (t > 1.3)
    x = (grind + squeal) * env(n, 0.1, 0.2, 0.8, 0.3, 1.0) + clunk
    return reverb(x, 1.0, 0.25)


def relay_click():
    dur = 0.5
    t = t_axis(dur)
    n = len(t)
    click = hp(noise(n), 2500) * exp_env(n, 0.012)
    arc = bp(noise(n), 3000, 9000) * exp_env(n, 0.08) * 0.4
    hum = np.sin(2 * np.pi * 120 * t) * exp_env(n, 0.3) * 0.3
    return reverb(click + arc + hum, 0.3, 0.1)


def main():
    save("se", "locker_rattle", norm(locker_rattle(), 0.9), stereo_width=0.2)
    save("se", "gasp", norm(gasp(), 0.85), stereo_width=0.1)
    save("se", "sluice_turn", norm(sluice_turn(), 0.85), stereo_width=0.3)
    save("se", "relay_click", norm(relay_click(), 0.8), stereo_width=0.1)
    print("v3.3 sfx ok")


if __name__ == "__main__":
    main()
