"""User settings persisted to settings.json."""
from __future__ import annotations

import json

from . import audio, config

DEFAULTS = {
    "master": 0.9, "bgm": 0.7, "bgs": 0.7, "se": 0.85, "voice": 1.0,
    "fullscreen": False, "scale": 2, "text_speed": 2, "screen_shake": True,
    "always_dash": False, "film_grain": True, "brightness": 0,
}

current: dict = dict(DEFAULTS)


def path():
    return config.user_dir() / "settings.json"


def load():
    current.clear()
    current.update(DEFAULTS)
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
        for k, v in data.items():
            if k in DEFAULTS and type(v) is type(DEFAULTS[k]):
                current[k] = v
            elif k in DEFAULTS and isinstance(DEFAULTS[k], float) and isinstance(v, int):
                current[k] = float(v)
    except (OSError, ValueError):
        pass
    apply_audio()


def save():
    try:
        path().write_text(json.dumps(current, indent=1), encoding="utf-8")
    except OSError:
        pass


def apply_audio():
    for k in ("master", "bgm", "bgs", "se", "voice"):
        audio.VOLUME[k] = float(current[k])
    audio.apply_volumes()


def get(k, default=None):
    return current.get(k, DEFAULTS.get(k, default))
