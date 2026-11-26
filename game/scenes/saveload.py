"""Save / load slots with thumbnails."""
from __future__ import annotations

import time

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene
from engine.state import SAVE_SLOTS, read_save, slot_path, write_save

from .common import ListMenu, dim_background, fmt_time, header

W, H = config.SCREEN_W, config.SCREEN_H


class SaveLoadScene(Scene):
    transparent = True

    def __init__(self, app, mode: str, world=None):
        super().__init__(app)
        self.mode = mode
        self.world = world
        slots = list(range(SAVE_SLOTS))
        self.infos = {s: read_save(s) for s in slots}
        self.thumbs = {}
        for s in slots:
            p = slot_path(s).with_suffix(".png")
            if p.exists():
                try:
                    self.thumbs[s] = pygame.image.load(str(p)).convert()
                except pygame.error:
                    pass

        def enabled(i):
            if mode == "save":
                return i != 0
            return self.infos.get(i) is not None
        self.menu = ListMenu(slots, 20, 46, 600, 50, 6, enabled)
        if mode == "save":
            self.menu.index = 1
        else:
            latest = max((s for s in slots if self.infos[s]), key=lambda s: self.infos[s][0].get("time", 0), default=0)
            self.menu.index = latest
        self.confirm = None
        self.flash = 0

    def update(self):
        if self.flash:
            self.flash -= 1
            if self.flash == 0:
                self.finish(True)
            return
        r = self.menu.update(self.inp)
        if r == "cancel":
            self.finish(False)
        elif r == "ok":
            s = self.menu.items[self.menu.index]
            if self.mode == "save":
                w = self.world
                write_save(s, w.state, w.save_meta(), w.thumbnail_png())
                self.infos[s] = read_save(s)
                p = slot_path(s).with_suffix(".png")
                if p.exists():
                    self.thumbs[s] = pygame.image.load(str(p)).convert()
                audio.se("save")
                self.flash = 40
            else:
                info = self.infos.get(s)
                if info:
                    from .title import start_game
                    audio.se("confirm")
                    start_game(self.app, info[1])

    def draw(self, surf):
        dim_background(surf, 235)
        header(surf, "기록 저장" if self.mode == "save" else "기록 불러오기")
        m = self.menu
        for i in range(m.top, min(len(m.items), m.top + m.rows)):
            s = m.items[i]
            y = m.y + (i - m.top) * m.row_h
            surf.blit(ui.window(600, 46, alpha=210), (20, y))
            if i == m.index:
                ui.cursor_rect(surf, pygame.Rect(22, y + 2, 596, 42), m.t)
            th = self.thumbs.get(s)
            if th:
                surf.blit(pygame.transform.scale(th, (72, 40)), (26, y + 3))
            else:
                pygame.draw.rect(surf, (20, 20, 24), (26, y + 3, 72, 40))
            label = "자동 저장" if s == 0 else f"기록 {s:02d}"
            info = self.infos.get(s)
            surf.blit(assets.text(label, "bold", ui.AMBER if s else ui.CYAN), (108, y + 6))
            if info:
                meta = info[0]
                surf.blit(assets.text(meta.get("chapter", ""), "body", ui.INK), (190, y + 6))
                surf.blit(assets.text(meta.get("map", ""), "small", ui.DIM), (190, y + 24))
                when = time.strftime("%m/%d %H:%M", time.localtime(meta.get("time", 0)))
                pt = fmt_time(meta.get("playtime", 0))
                t = assets.text(f"{pt}   {when}", "small", ui.DIM)
                surf.blit(t, (608 - t.get_width(), y + 26))
            else:
                surf.blit(assets.text("— 비어 있음 —", "body", ui.DIM), (190, y + 14))
        if self.flash:
            t = assets.text("기록했다.", "bold", ui.INK)
            surf.blit(t, ((W - t.get_width()) // 2, H - 26))
