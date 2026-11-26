"""Full-screen post effects: shake, flash, tint, fade, glitch, film grain and vignette."""
from __future__ import annotations

import random

import pygame

from . import assets, config, settings

W, H = config.SCREEN_W, config.SCREEN_H


def _lerp(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


class Screen:
    def __init__(self):
        self.shake_power = 0
        self.shake_frames = 0
        self.flash_color = (255, 255, 255)
        self.flash_frames = 0
        self.flash_total = 1
        self.tint = (0, 0, 0, 0)
        self.tint_from = (0, 0, 0, 0)
        self.tint_target = (0, 0, 0, 0)
        self.tint_frames = 0
        self.tint_total = 1
        self.fade = 0.0          # 0 = visible, 1 = fully faded
        self.fade_color = (0, 0, 0)
        self.glitch_frames = 0
        self.glitch_power = 1.0
        self.grain_frames = []
        self.grain_i = 0
        self._vignette = None
        self.hurt = 0
        self.pulse = 0.0         # red heartbeat pulse during chases

    # --- triggers -----------------------------------------------------
    def shake(self, power, frames):
        if settings.get("screen_shake"):
            self.shake_power, self.shake_frames = power, frames

    def flash(self, color, frames):
        self.flash_color, self.flash_frames, self.flash_total = color, frames, max(1, frames)

    def tint_to(self, color, frames):
        if len(color) == 3:
            color = (*color, 255)
        self.tint_from = self.tint
        self.tint_target = color
        self.tint_frames = frames
        self.tint_total = max(1, frames)
        if frames <= 0:
            self.tint = color

    def fade_out(self, frames, color=(0, 0, 0)):
        self.fade_color = color
        frames = max(1, int(frames))
        start = self.fade
        for i in range(frames):
            self.fade = start + (1 - start) * (i + 1) / frames
            yield
        self.fade = 1.0

    def fade_in(self, frames):
        frames = max(1, int(frames))
        start = self.fade
        for i in range(frames):
            self.fade = start * (1 - (i + 1) / frames)
            yield
        self.fade = 0.0

    def glitch(self, frames, power=1.0):
        self.glitch_frames, self.glitch_power = frames, power

    # --- per frame -----------------------------------------------------
    def update(self):
        if self.shake_frames > 0:
            self.shake_frames -= 1
        if self.flash_frames > 0:
            self.flash_frames -= 1
        if self.tint_frames > 0:
            self.tint_frames -= 1
            t = 1 - self.tint_frames / self.tint_total
            self.tint = _lerp(self.tint_from, self.tint_target, t)
        if self.glitch_frames > 0:
            self.glitch_frames -= 1
        if self.hurt > 0:
            self.hurt -= 1

    def offset(self):
        if self.shake_frames > 0 and self.shake_power:
            p = self.shake_power
            return random.randint(-p, p), random.randint(-p // 2, p // 2)
        return 0, 0

    def vignette(self):
        if self._vignette is None:
            self._vignette = assets.image("ui/vignette")
        return self._vignette

    def _grain(self):
        if not self.grain_frames:
            for _ in range(4):
                g = assets.image(f"ui/grain{_}") if assets.has_image(f"ui/grain{_}") else None
                if g:
                    self.grain_frames.append(g)
        if not self.grain_frames:
            return None
        self.grain_i = (self.grain_i + 1) % (len(self.grain_frames) * 3)
        return self.grain_frames[self.grain_i // 3]

    def apply(self, surf: pygame.Surface, vignette=True, grain=True):
        if self.tint[3] > 0:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill(self.tint)
            surf.blit(ov, (0, 0))
        if self.pulse > 0:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((120, 0, 0, int(60 * self.pulse)))
            surf.blit(ov, (0, 0))
        if vignette:
            surf.blit(self.vignette(), (0, 0))
        if self.hurt > 0:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((180, 0, 0, int(110 * self.hurt / 20)))
            surf.blit(ov, (0, 0))
        if self.glitch_frames > 0:
            self._apply_glitch(surf)
        if grain and settings.get("film_grain"):
            g = self._grain()
            if g:
                surf.blit(g, (0, 0))
        if self.flash_frames > 0:
            a = int(255 * self.flash_frames / self.flash_total)
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((*self.flash_color, a))
            surf.blit(ov, (0, 0))
        b = settings.get("brightness")
        if b:
            ov = pygame.Surface((W, H))
            v = min(255, abs(b) * 12)
            ov.fill((v, v, v))
            surf.blit(ov, (0, 0), special_flags=pygame.BLEND_RGB_ADD if b > 0 else pygame.BLEND_RGB_SUB)
        if self.fade > 0:
            ov = pygame.Surface((W, H))
            ov.fill(self.fade_color)
            ov.set_alpha(int(255 * self.fade))
            surf.blit(ov, (0, 0))

    def _apply_glitch(self, surf):
        p = self.glitch_power
        copy = surf.copy()
        for _ in range(int(6 * p)):
            y = random.randrange(0, H)
            h = random.randint(2, 18)
            dx = random.randint(-int(24 * p), int(24 * p))
            surf.blit(copy, (dx, y), pygame.Rect(0, y, W, h))
        # chromatic split
        if random.random() < 0.6:
            red = copy.copy()
            red.fill((255, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
            red.set_alpha(90)
            surf.blit(red, (random.randint(2, 5), 0))
