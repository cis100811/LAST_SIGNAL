"""Loudness-normalise BGM/BGS so drones sit under voices and effects (RMS targets, peak-safe)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import soundfile as sf

from import_legacy import write_ogg

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "assets" / "audio"
TARGET = {"bgm": -23.0, "bgs": -29.0}
SPECIAL = {"bgm/chase": -19.0, "bgm/tension": -21.0, "bgs/tone_power": -26.0, "bgs/tone_drain": -25.0}


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


def main():
    for group, tgt in TARGET.items():
        for f in sorted((A / group).glob("*.ogg")):
            key = f"{group}/{f.stem}"
            target = SPECIAL.get(key, tgt)
            d, sr = sf.read(str(f), always_2d=True)
            cur = rms_db(d.mean(1))
            gain = 10 ** ((target - cur) / 20)
            peak = np.abs(d).max() * gain
            if peak > 0.89:                       # keep 1 dB headroom
                gain *= 0.89 / peak
            if abs(20 * np.log10(gain)) < 0.5:
                continue
            write_ogg(f, (d * gain).astype(np.float32), sr)
            print(f"{key:24s} {cur:6.1f} -> {rms_db((d * gain).mean(1)):6.1f} dB")


if __name__ == "__main__":
    main()
