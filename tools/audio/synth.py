"""Procedural SFX and BGM synthesis (numpy/scipy) -> OGG."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from scipy import signal

from import_legacy import write_ogg

SR = 44100
ROOT = Path(__file__).resolve().parents[2]
DST = ROOT / "assets" / "audio"
rng = np.random.default_rng(7)


def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def env(n, a=0.005, d=0.1, s=0.0, r=0.1, sustain_len=0.0):
    a_n, d_n, s_n, r_n = int(a * SR), int(d * SR), int(sustain_len * SR), int(r * SR)
    e = np.concatenate([np.linspace(0, 1, max(1, a_n)), np.linspace(1, s, max(1, d_n)),
                        np.full(s_n, s), np.linspace(s, 0, max(1, r_n))])
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def exp_env(n, tau):
    return np.exp(-np.arange(n) / SR / tau)


def lp(x, cutoff, order=2):
    b, a = signal.butter(order, min(0.99, cutoff / (SR / 2)), "low")
    return signal.lfilter(b, a, x)


def hp(x, cutoff, order=2):
    b, a = signal.butter(order, min(0.99, cutoff / (SR / 2)), "high")
    return signal.lfilter(b, a, x)


def bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(0.99, hi / (SR / 2))], "band")
    return signal.lfilter(b, a, x)


def noise(n):
    return rng.standard_normal(n)


def reverb(x, seconds=2.2, mix=0.35, damp=3000, pre=0.02):
    n = int(seconds * SR)
    ir = noise(n) * np.exp(-np.arange(n) / SR / (seconds / 6.5))
    ir = lp(ir, damp)
    ir[: int(pre * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    wet = signal.fftconvolve(x, ir)[: len(x) + n]
    dry = np.pad(x, (0, n))[: len(wet)]
    return dry * (1 - mix) + wet * mix * 0.6


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1
    return x / m * peak


def save(group, name, x, peak=0.85, stereo_width=0.0):
    x = norm(x, peak)
    if stereo_width:
        d = int(0.011 * SR)
        r = np.pad(x, (d, 0))[: len(x)]
        st = np.stack([x, x * (1 - stereo_width) + r * stereo_width], axis=1)
    else:
        st = np.stack([x, x], axis=1)
    p = DST / group / f"{name}.ogg"
    p.parent.mkdir(parents=True, exist_ok=True)
    write_ogg(p, st.astype(np.float32), SR)


def tone(freq, dur, kind="sine", phase=0.0):
    t = t_axis(dur)
    if kind == "sine":
        return np.sin(2 * np.pi * freq * t + phase)
    if kind == "tri":
        return signal.sawtooth(2 * np.pi * freq * t + phase, 0.5)
    if kind == "saw":
        return signal.sawtooth(2 * np.pi * freq * t + phase)
    if kind == "square":
        return signal.square(2 * np.pi * freq * t + phase)


def error_buzz():
    """Two falling device blips. Shaped (not a flat square wave) so it sits at effect level, under the voices."""
    parts = []
    for f, d in ((392, 0.12), (262, 0.25)):
        n = int(d * SR)
        x = tone(f, d, "tri") * 0.7 + tone(f, d, "square") * 0.3
        parts.append(x * np.minimum(1, np.arange(n) / (0.004 * SR)) * exp_env(n, d * 0.45))
    return lp(np.concatenate(parts), 2200)


def piano(freq, dur, vel=1.0):
    t = t_axis(dur)
    x = np.zeros_like(t)
    for k, amp in enumerate((1.0, 0.45, 0.25, 0.12, 0.08, 0.05), start=1):
        inh = 1 + 0.0004 * k * k
        x += amp * np.sin(2 * np.pi * freq * k * inh * t) * np.exp(-t * (1.2 + k * 0.9))
    hammer = lp(noise(len(t)), 3000) * np.exp(-t * 60) * 0.08
    return (x + hammer) * vel * env(len(t), 0.002, 0.05, 1.0, 0.05, dur)


def midi(n):
    return 440 * 2 ** ((n - 69) / 12)


# ----------------------------------------------------------------------
# SFX
# ----------------------------------------------------------------------
def sfx():
    # UI
    x = tone(1320, 0.03, "square") * env(int(0.03 * SR), 0.001, 0.02, 0, 0.005)
    save("se", "blip", lp(x, 4000), 0.35)
    x = tone(880, 0.05, "tri") * exp_env(int(0.05 * SR), 0.015)
    save("se", "cursor", x, 0.5)
    x = np.concatenate([tone(660, 0.05, "tri") * exp_env(int(0.05 * SR), 0.03), tone(990, 0.12, "tri") * exp_env(int(0.12 * SR), 0.05)])
    save("se", "confirm", reverb(x, 0.6, 0.2), 0.55)
    x = np.concatenate([tone(520, 0.05, "tri") * exp_env(int(0.05 * SR), 0.03), tone(350, 0.1, "tri") * exp_env(int(0.1 * SR), 0.04)])
    save("se", "cancel", x, 0.5)
    n = int(0.25 * SR)
    x = lp(noise(n), 1800) * env(n, 0.01, 0.2, 0, 0.04) * 0.6 + tone(220, 0.25) * exp_env(n, 0.08) * 0.3
    save("se", "menu_open", reverb(x, 0.8, 0.25), 0.5)
    # flashlight click
    n = int(0.06 * SR)
    x = hp(noise(n), 2000) * exp_env(n, 0.004) + tone(3200, 0.06) * exp_env(n, 0.006) * 0.5
    save("se", "flashlight", x, 0.6)
    save("se", "switch", np.concatenate([x, np.zeros(int(0.04 * SR)), x * 0.7]), 0.6)
    # monster breath: filtered noise swells with a growl
    d = 2.2
    n = int(d * SR)
    t = t_axis(d)
    swell = np.sin(np.pi * t / d) ** 1.5
    br = bp(noise(n), 300, 1400) * swell
    growl = (tone(52, d, "saw") + 0.5 * tone(55.5, d, "saw")) * swell * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t))
    x = br * 0.7 + lp(growl, 400) * 0.6
    save("se", "monster_breath", reverb(x, 1.8, 0.4, 1500), 0.8)
    # radio-click chitter (the receiver's call)
    d = 1.6
    n = int(d * SR)
    x = np.zeros(n)
    for i in range(40):
        p = int(rng.uniform(0, d - 0.05) * SR)
        m = int(0.01 * SR)
        x[p:p + m] += hp(noise(m), 1500) * rng.uniform(0.3, 1)
    x += bp(noise(n), 900, 2600) * 0.15 * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * t_axis(d)))
    save("se", "chitter", reverb(x, 1.2, 0.35), 0.7)
    # jump scare: noise burst + detuned screech + sub hit
    d = 1.8
    n = int(d * SR)
    t = t_axis(d)
    scr = sum(tone(f, d, "saw") for f in (620, 655, 1240, 1302)) * np.exp(-t * 1.6)
    scr = bp(scr, 400, 5000)
    burst = noise(n) * np.exp(-t * 3.0)
    sub = np.sin(2 * np.pi * (60 * np.exp(-t * 2)) * t) * np.exp(-t * 2.5)
    x = scr * 0.6 + burst * 0.5 + sub * 1.2
    save("se", "jumpscare", reverb(x, 1.6, 0.3), 0.95)
    # stinger: low boom + reversed cymbal
    d = 2.5
    n = int(d * SR)
    t = t_axis(d)
    rev = (hp(noise(n), 3000) * np.linspace(0, 1, n) ** 3)
    boom = np.sin(2 * np.pi * 45 * t) * np.exp(-(t - 1.5).clip(0) * 2.5) * (t > 1.5)
    x = rev * 0.5 + boom * 1.2
    save("se", "stinger", reverb(x, 2.5, 0.35), 0.9)
    # knock (three bangs on a door)
    d = 1.6
    x = np.zeros(int(d * SR))
    for i, p in enumerate((0.0, 0.35, 0.62)):
        m = int(0.25 * SR)
        k = lp(noise(m), 600) * exp_env(m, 0.03) + np.sin(2 * np.pi * 90 * t_axis(0.25)) * exp_env(m, 0.05)
        s = int(p * SR)
        x[s:s + m] += k * (1 - i * 0.1)
    save("se", "knock", reverb(x, 1.2, 0.3), 0.85)
    # whisper (filtered noise syllables)
    d = 2.4
    n = int(d * SR)
    t = t_axis(d)
    syll = (np.sin(2 * np.pi * 2.7 * t) * 0.5 + 0.5) ** 3 * np.sin(np.pi * t / d)
    x = bp(noise(n), 1800, 6000) * syll
    save("se", "whisper", reverb(x, 2.0, 0.5), 0.5, 0.4)
    # puzzle tones
    for i, f in enumerate((523, 587, 659, 698, 784, 880, 988, 1046, 1175, 1318)):
        d = 0.18
        x = tone(f, d, "sine") * exp_env(int(d * SR), 0.06) + tone(f * 2, d) * exp_env(int(d * SR), 0.03) * 0.2
        save("se", f"key{i}", x, 0.45)
    save("se", "error", error_buzz(), 0.3)
    # elevator ding
    x = piano(midi(76), 1.2) + piano(midi(72), 1.2) * 0.6
    save("se", "ding", reverb(x, 1.5, 0.3), 0.5)
    # save point chime
    x = np.concatenate([piano(midi(n), 0.25, 0.8) for n in (69, 72, 76)] + [piano(midi(81), 1.4, 0.8)])
    save("se", "save", reverb(x, 2.0, 0.35), 0.55)
    # tape rewind / signal reverse (story cue)
    d = 1.4
    t = t_axis(d)
    f = 200 + 1800 * (t / d) ** 2
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5 + bp(noise(len(t)), 500, 4000) * 0.3
    save("se", "rewind", x * np.sin(np.pi * t / d), 0.6)


# ----------------------------------------------------------------------
# BGM
# ----------------------------------------------------------------------
def drone_track(name, root, dur=96.0, color=1200, pulse=None, bells=None, seed=1, extra=None):
    r = np.random.default_rng(seed)
    t = t_axis(dur)
    n = len(t)
    x = np.zeros(n)
    # slow evolving pad (detuned saws through moving low-pass)
    for k, mult in enumerate((1, 1.5, 2, 3)):
        f = root * mult
        for det in (-0.12, 0.0, 0.11):
            x += signal.sawtooth(2 * np.pi * (f + det) * t + r.uniform(0, 6)) * (0.35 / (k + 1))
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * t / (dur / 3))
    # block-wise moving filter
    out = np.zeros(n)
    blk = SR // 4
    zi = None
    for i in range(0, n, blk):
        cut = 220 + color * lfo[i]
        b, a = signal.butter(2, cut / (SR / 2), "low")
        if zi is None:
            zi = signal.lfilter_zi(b, a) * 0
        seg, zi = signal.lfilter(b, a, x[i:i + blk], zi=zi)
        out[i:i + blk] = seg
    x = out
    # sub
    x += np.sin(2 * np.pi * root / 2 * t) * 0.35
    # air / hiss
    x += bp(noise(n), 2000, 7000) * 0.015
    if pulse:
        period = pulse
        for p in np.arange(0, dur, period):
            m = int(0.5 * SR)
            s = int(p * SR)
            hit = np.sin(2 * np.pi * root * t_axis(0.5)) * exp_env(m, 0.12) * 0.5
            x[s:s + m] += hit[: max(0, min(m, n - s))]
    if bells:
        for p in np.arange(4, dur - 4, bells):
            note = r.choice([0, 3, 5, 7, 10, 12, 15]) + 12 * 3
            f = root * 2 ** (note / 12) / 2
            m = int(4 * SR)
            s = int((p + r.uniform(-1, 1)) * SR)
            b = piano(f, 4.0, 0.25)
            x[s:s + m] += b[: max(0, min(m, n - s))]
    if extra:
        x += extra(t, r)
    # seamless loop: crossfade tail into head
    xf = int(3 * SR)
    x = reverb(x, 3.5, 0.4, 2200)[: n + xf]
    head = x[:xf] * np.linspace(0, 1, xf) + x[n:n + xf] * np.linspace(1, 0, xf)
    x = np.concatenate([head, x[xf:n]])
    save("bgm", name, x, 0.7, 0.35)


def story_piano(name, notes, bpm=56, dur=None, root_pad=110):
    beat = 60 / bpm
    total = dur or len(notes) * beat + 4
    n = int(total * SR)
    x = np.zeros(n)
    for i, chord in enumerate(notes):
        s = int(i * beat * SR)
        for j, m in enumerate(chord if isinstance(chord, (list, tuple)) else [chord]):
            if m is None:
                continue
            p = piano(midi(m), beat * 3, 0.5 if j else 0.7)
            off = s + int(j * 0.015 * SR)
            x[off:off + len(p)] += p[: max(0, n - off)]
    t = t_axis(total)
    pad = lp(sum(signal.sawtooth(2 * np.pi * (root_pad + d) * t) for d in (-0.2, 0.15)), 400) * 0.08
    x += pad * np.sin(np.pi * t / total) ** 0.5
    x = reverb(x, 3.0, 0.45)[:n]
    save("bgm", name, x, 0.65, 0.3)


def bgm():
    drone_track("facility", 55.0, 110, color=700, bells=13, seed=1)
    drone_track("power", 49.0, 100, color=900, pulse=2.4, seed=2,
                extra=lambda t, r: lp(np.sign(np.sin(2 * np.pi * 50 * t)) * 0.04, 300))
    drone_track("research", 61.7, 110, color=1400, bells=7, seed=3,
                extra=lambda t, r: np.sin(2 * np.pi * 1760 * t) * 0.01 * (np.sin(2 * np.pi * 0.21 * t) > 0.97))
    drone_track("medical", 58.3, 100, color=600, bells=11, seed=4)
    drone_track("basement", 41.2, 110, color=500, pulse=3.7, seed=5,
                extra=lambda t, r: lp(noise(len(t)), 120) * 0.25)
    drone_track("core", 46.2, 90, color=1800, pulse=1.2, seed=6,
                extra=lambda t, r: np.sin(2 * np.pi * 92.4 * t) * np.sin(2 * np.pi * 0.11 * t) * 0.2)
    # safe room: warm, gentle
    story_piano("safe", [[57, 64, 69], 72, 71, 69, [53, 60, 65], 72, 69, 67, [55, 62, 67], 71, 69, 67,
                         [52, 59, 64], 67, 64, 62, [57, 64, 69], 72, 74, 76, [53, 60, 65], 74, 72, 69,
                         [50, 57, 62], 69, 65, 64, [52, 59, 64], None, None, None], bpm=64, root_pad=110)
    # memory / story cue: melancholic
    story_piano("memory", [[45, 52, 60], 64, 67, 64, [41, 48, 57], 60, 64, 60, [43, 50, 59], 62, 67, 62,
                           [40, 47, 55], 59, 64, 59, [45, 52, 60], 64, 69, 71, [41, 48, 57], 72, 71, 69,
                           [43, 50, 59], 67, 65, 64, [40, 47, 56], None, None, None], bpm=54, root_pad=55)


def main():
    sfx()
    bgm()
    print("synth ok")


if __name__ == "__main__":
    main()
