"""Game over screen with retry from last checkpoint."""
from __future__ import annotations

import random

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

from .common import ListMenu

W, H = config.SCREEN_W, config.SCREEN_H


class GameOverScene(Scene):
    def __init__(self, app, world, reason):
        super().__init__(app)
        self.world = world
        self.reason = reason
        self.t = 0
        self.menu = ListMenu([("retry", "마지막 지점부터 다시"), ("load", "기록 불러오기"), ("title", "타이틀로")],
                             (W - 200) // 2, 230, 200, 20)
        audio.se("static_heavy", 0.6)

    def update(self):
        self.t += 1
        if self.t < 90:
            return
        r = self.menu.update(self.inp)
        if r == "ok":
            key = self.menu.items[self.menu.index][0]
            if key == "retry":
                self.finish("retry")
                self.world.restore_checkpoint()
            elif key == "load":
                from .saveload import SaveLoadScene
                self.app.push(SaveLoadScene(self.app, "load"))
            else:
                from .title import TitleScene
                self.app.replace(TitleScene(self.app))

    def draw(self, surf):
        surf.fill((6, 2, 3))
        rng = random.Random(self.t // 2)
        for _ in range(500):
            v = rng.randrange(20, 70)
            surf.set_at((rng.randrange(W), rng.randrange(H)), (v, v // 4, v // 4))
        for y in range(0, H, 2):
            pygame.draw.line(surf, (0, 0, 0), (0, y), (W, y))
        k = min(1.0, self.t / 60)
        title = assets.text("신호가 끊겼다", "large", (200, 40, 34), shadow=(30, 0, 0))
        jitter = rng.randint(-2, 2) if self.t < 50 or rng.random() < 0.05 else 0
        title.set_alpha(int(255 * k))
        surf.blit(title, ((W - title.get_width()) // 2 + jitter, 140))
        if self.reason:
            r = assets.text(self.reason, "body", ui.DIM)
            r.set_alpha(int(255 * k))
            surf.blit(r, ((W - r.get_width()) // 2, 172))
        if self.t >= 90:
            self.menu.draw(surf, lambda it: it[1])
