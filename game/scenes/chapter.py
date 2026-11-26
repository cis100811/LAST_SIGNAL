"""Full-screen chapter title card."""
from __future__ import annotations

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

W, H = config.SCREEN_W, config.SCREEN_H


class ChapterCard(Scene):
    mouse_click_ok = True
    def __init__(self, app, args):
        super().__init__(app)
        self.num = args.get("num", "")
        self.title = args.get("title", "")
        self.sub = args.get("sub", "")
        self.recap = args.get("recap") or []          # v3: "지금까지 알게 된 것" - the story so far in 2-3 lines
        self.life = 260 + 110 * len(self.recap)
        self.t = 0
        audio.se("stinger", 0.6)

    def update(self):
        self.t += 1
        if self.t > self.life or (self.t > 60 and self.inp.triggered("ok")):
            self.inp.consume()
            self.finish()

    def draw(self, surf):
        surf.fill((2, 2, 3))
        k = min(1.0, self.t / 50, max(0.0, (self.life - self.t) / 40))
        n = assets.text(self.num, "small", (150, 52, 48))
        t = assets.text(self.title, "large", ui.INK)
        s = assets.text(self.sub, "body", ui.DIM)
        for img, y in ((n, H // 2 - 36), (t, H // 2 - 18), (s, H // 2 + 14)):
            img.set_alpha(int(255 * k))
            surf.blit(img, ((W - img.get_width()) // 2, y))
        lw = int(100 * k)
        pygame.draw.line(surf, (150, 52, 48), (W // 2 - lw, H // 2 + 6), (W // 2 + lw, H // 2 + 6))
        if self.recap:
            y = H // 2 + 50
            head = assets.text("지금까지 알게 된 것", "small", (58, 150, 138))
            ka = min(1.0, max(0.0, (self.t - 70) / 40)) * k
            head.set_alpha(int(255 * ka))
            surf.blit(head, ((W - head.get_width()) // 2, y))
            for i, line in enumerate(self.recap):
                kk = min(1.0, max(0.0, (self.t - 100 - i * 45) / 40)) * k
                img = assets.text("· " + line, "small", (176, 174, 168))
                img.set_alpha(int(255 * kk))
                surf.blit(img, ((W - img.get_width()) // 2, y + 18 + i * 16))
