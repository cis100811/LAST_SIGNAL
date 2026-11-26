"""BGM / BGS / SE / voice playback with volume settings and fades."""
from __future__ import annotations

import logging
from pathlib import Path

import pygame

from . import config

log = logging.getLogger(__name__)

VOLUME = {"master": 0.9, "bgm": 0.7, "bgs": 0.7, "se": 0.85, "voice": 1.0}
_sounds: dict[str, pygame.mixer.Sound | None] = {}
_enabled = False
_bgm_name: str | None = None
_bgs_name: str | None = None
_bgs_channel: pygame.mixer.Channel | None = None
_voice_channel: pygame.mixer.Channel | None = None
_loop_channels: dict[str, pygame.mixer.Channel] = {}

AUDIO_DIR = config.ASSETS / "audio"


def init():
    global _enabled, _bgs_channel, _voice_channel
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.mixer.init()
        pygame.mixer.set_num_channels(24)
        pygame.mixer.set_reserved(3)
        _bgs_channel = pygame.mixer.Channel(0)
        _voice_channel = pygame.mixer.Channel(1)
        _enabled = True
    except pygame.error as exc:  # no audio device
        log.warning("audio disabled: %s", exc)
        _enabled = False


def _find(kind: str, name: str) -> Path | None:
    for ext in (".ogg", ".wav"):
        p = AUDIO_DIR / kind / f"{name}{ext}"
        if p.exists():
            return p
    return None


def sound(kind: str, name: str) -> pygame.mixer.Sound | None:
    key = f"{kind}/{name}"
    if key not in _sounds:
        p = _find(kind, name)
        snd = None
        if p and _enabled:
            try:
                snd = pygame.mixer.Sound(str(p))
            except pygame.error as exc:
                log.warning("bad sound %s: %s", p, exc)
        elif _enabled:
            log.warning("missing sound %s", key)
        _sounds[key] = snd
    return _sounds[key]


def _vol(kind: str) -> float:
    return VOLUME["master"] * VOLUME[kind]


def se(name: str, volume: float = 1.0, pan: float | None = None):
    snd = sound("se", name)
    if not snd:
        return None
    ch = snd.play()
    if ch:
        v = _vol("se") * volume
        if pan is None:
            ch.set_volume(v)
        else:
            pan = max(-1.0, min(1.0, pan))
            ch.set_volume(v * min(1, 1 - pan), v * min(1, 1 + pan))
    return ch


def bgm(name: str | None, fade_ms: int = 800, volume: float = 1.0):
    global _bgm_name
    if not _enabled or name == _bgm_name:
        return
    _bgm_name = name
    if not name:
        pygame.mixer.music.fadeout(fade_ms)
        return
    p = _find("bgm", name)
    if not p:
        log.warning("missing bgm %s", name)
        return
    try:
        pygame.mixer.music.load(str(p))
        pygame.mixer.music.set_volume(_vol("bgm") * volume)
        pygame.mixer.music.play(-1, fade_ms=fade_ms)
    except pygame.error as exc:
        log.warning("bgm error %s", exc)


def stop_bgm(fade_ms: int = 800):
    bgm(None, fade_ms)


def bgs(name: str | None, fade_ms: int = 800, volume: float = 1.0):
    global _bgs_name
    if not _enabled or _bgs_channel is None:
        return
    if name == _bgs_name:
        _bgs_channel.set_volume(_vol("bgs") * volume)
        return
    _bgs_name = name
    _bgs_channel.fadeout(fade_ms)
    if name:
        snd = sound("bgs", name)
        if snd:
            _bgs_channel.play(snd, loops=-1, fade_ms=fade_ms)
            _bgs_channel.set_volume(_vol("bgs") * volume)


def loop(key: str, name: str | None, volume: float = 1.0):
    """Keyed looping SE (e.g. heartbeat during chases). name=None stops it."""
    if not _enabled:
        return
    ch = _loop_channels.get(key)
    if name is None:
        if ch:
            ch.fadeout(400)
            _loop_channels.pop(key, None)
        return
    if ch is None or not ch.get_busy():
        snd = sound("se", name)
        if not snd:
            return
        ch = snd.play(loops=-1, fade_ms=300)
        if not ch:
            return
        _loop_channels[key] = ch
    ch.set_volume(_vol("se") * volume)


def voice(name: str | None):
    if not _enabled or _voice_channel is None:
        return
    _voice_channel.stop()
    if name:
        snd = sound("voice", name)
        if snd:
            _voice_channel.play(snd)
            _voice_channel.set_volume(_vol("voice"))


def voice_busy() -> bool:
    return bool(_enabled and _voice_channel and _voice_channel.get_busy())


def apply_volumes():
    if not _enabled:
        return
    pygame.mixer.music.set_volume(_vol("bgm"))
    if _bgs_channel:
        _bgs_channel.set_volume(_vol("bgs"))


def current_bgm():
    return _bgm_name


def current_bgs():
    return _bgs_name
