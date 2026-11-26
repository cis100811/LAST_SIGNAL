"""Light map: ambient darkness multiplied over the scene, additive point lights and a flashlight cone."""
from __future__ import annotations

import math
import random

import pygame

from . import config
from .config import DOWN, LEFT, RIGHT, UP

W, H = config.SCREEN_W, config.SCREEN_H
T = config.TILE

_glow_cache: dict[tuple, pygame.Surface] = {}
_cone_cache: dict[tuple, pygame.Surface] = {}


def radial(radius: int, color=(255, 255, 255), falloff=1.6) -> pygame.Surface:
    key = (radius, color, falloff)
    s = _glow_cache.get(key)
    if s is None:
        import numpy as np
        d = radius * 2
        yy, xx = np.mgrid[0:d, 0:d]
        dist = np.sqrt((xx - radius + 0.5) ** 2 + (yy - radius + 0.5) ** 2) / radius
        k = np.clip(1 - dist, 0, 1) ** falloff
        arr = np.zeros((d, d, 3), dtype=np.uint8)
        for i in range(3):
            arr[..., i] = (k * color[i]).astype(np.uint8)
        s = pygame.surfarray.make_surface(arr.transpose(1, 0, 2))
        _glow_cache[key] = s
    return s


def cone(length: int, spread_deg: float, direction: int) -> pygame.Surface:
    key = (length, spread_deg, direction)
    s = _cone_cache.get(key)
    if s is None:
        import numpy as np
        d = length * 2
        yy, xx = np.mgrid[0:d, 0:d]
        vx, vy = xx - length + 0.5, yy - length + 0.5
        dist = np.sqrt(vx ** 2 + vy ** 2)
        ang = {RIGHT: 0, DOWN: 90, LEFT: 180, UP: -90}[direction]
        a = np.degrees(np.arctan2(vy, vx)) - ang
        a = (a + 180) % 360 - 180
        half = spread_deg / 2
        edge = np.clip(1 - (np.abs(a) - half * 0.55) / (half * 0.45), 0, 1)
        radial_k = np.clip(1 - dist / length, 0, 1) ** 0.9
        k = edge * radial_k
        # bright hot spot
        k = np.clip(k * 1.25, 0, 1)
        near = np.clip(1 - dist / (T * 1.6), 0, 1) ** 1.5 * 0.85
        k = np.maximum(k, near)
        col = np.array([255, 244, 214])
        arr = (k[..., None] * col[None, None, :]).astype(np.uint8)
        s = pygame.surfarray.make_surface(arr.transpose(1, 0, 2))
        _cone_cache[key] = s
    return s


_FULLBRIGHT = bool(__import__('os').environ.get('LAST_SIGNAL_FULLBRIGHT'))   # debug/art review only


class Lighting:
    def __init__(self):
        self.ambient = (255, 255, 255)
        self._from = self.ambient
        self._to = self.ambient
        self._frames = 0
        self._total = 1
        self.map = pygame.Surface((W, H))
        self.t = 0
        self.flicker_state: dict[int, float] = {}

    def set_ambient(self, color, frames=0):
        self._from = self.ambient
        self._to = tuple(color)
        self._frames = frames
        self._total = max(1, frames)
        if frames <= 0:
            self.ambient = tuple(color)

    def update(self):
        self.t += 1
        if self._frames > 0:
            self._frames -= 1
            k = 1 - self._frames / self._total
            self.ambient = tuple(int(a + (b - a) * k) for a, b in zip(self._from, self._to))

    @property
    def active(self):
        return self.ambient != (255, 255, 255)

    def render(self, scene: pygame.Surface, cam_x, cam_y, lights: list, flashlight=None):
        """lights: list of dict(x,y in px world, r, color, flicker, id)."""
        if not self.active or _FULLBRIGHT:
            return
        lm = self.map
        lm.fill(self.ambient)
        for i, L in enumerate(lights):
            r = int(L["r"])
            fl = L.get("flicker", 0)
            mult = 1.0
            if fl:
                cur = self.flicker_state.get(i, 1.0)
                if random.random() < 0.08 * fl:
                    cur = random.uniform(1 - fl, 1.0)
                else:
                    cur += (1.0 - cur) * 0.15
                if random.random() < 0.01 * fl:
                    cur = 0.05
                self.flicker_state[i] = cur
                mult = cur
            color = tuple(int(c * mult) for c in L.get("color", (255, 220, 170)))
            g = radial(r, color, L.get("falloff", 1.6))
            sx, sy = L["x"] - cam_x - r, L["y"] - cam_y - r
            if sx > W or sy > H or sx + 2 * r < 0 or sy + 2 * r < 0:
                continue
            lm.blit(g, (sx, sy), special_flags=pygame.BLEND_RGB_ADD)
        if flashlight:
            fx, fy, d, power = flashlight
            length = int(T * 6.5)
            c = cone(length, 62, d)
            if power < 1:
                c = c.copy()
                c.fill((int(255 * power),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            lm.blit(c, (fx - cam_x - length, fy - cam_y - length), special_flags=pygame.BLEND_RGB_ADD)
        scene.blit(lm, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
