"""Cached loading of images, fonts and sounds."""
from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path

import pygame

from . import config

log = logging.getLogger(__name__)

_images: dict[str, pygame.Surface] = {}
_fonts: dict[tuple, pygame.font.Font] = {}


def image(name: str) -> pygame.Surface:
    """Load assets/gfx/<name>.png (alpha). Missing files give a magenta placeholder."""
    surf = _images.get(name)
    if surf is None:
        path = config.ASSETS / "gfx" / f"{name}.png"
        try:
            surf = pygame.image.load(str(path))
            if pygame.display.get_surface() is not None:
                surf = surf.convert_alpha()
        except (FileNotFoundError, pygame.error):
            log.warning("missing image %s", path)
            surf = pygame.Surface((32, 32), pygame.SRCALPHA)
            surf.fill((255, 0, 255, 160))
        _images[name] = surf
    return surf


def has_image(name: str) -> bool:
    return name in _images or (config.ASSETS / "gfx" / f"{name}.png").exists()


FONT_FILES = {
    "body": "Galmuri11.ttf",
    "bold": "Galmuri11-Bold.ttf",
    "small": "Galmuri9.ttf",
    "large": "Galmuri14.ttf",
}
# Native pixel sizes for crisp rendering
FONT_SIZES = {"body": 12, "bold": 12, "small": 10, "large": 15}


def font(kind: str = "body", size: int | None = None) -> pygame.font.Font:
    size = size or FONT_SIZES.get(kind, 12)
    key = (kind, size)
    f = _fonts.get(key)
    if f is None:
        f = pygame.font.Font(str(config.ASSETS / "fonts" / FONT_FILES[kind]), size)
        _fonts[key] = f
    return f


def text(s: str, kind: str = "body", color=(230, 230, 230), size: int | None = None,
         shadow: tuple | None = (0, 0, 0)) -> pygame.Surface:
    """Render pixel text (no antialias) with an optional 1px drop shadow."""
    f = font(kind, size)
    fg = f.render(s, False, color)
    if not shadow:
        return fg
    out = pygame.Surface((fg.get_width() + 1, fg.get_height() + 1), pygame.SRCALPHA)
    sh = f.render(s, False, shadow)
    out.blit(sh, (1, 1))
    out.blit(fg, (0, 0))
    return out


@lru_cache(maxsize=None)
def load_json(rel: str):
    path = config.DATA / rel
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def clear():
    _images.clear()
    load_json.cache_clear()
