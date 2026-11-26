"""Picture layer (RPG-Maker 'Show Picture'): full-screen images, CGs, jump scares."""
from __future__ import annotations

import pygame

from engine import assets, config

W, H = config.SCREEN_W, config.SCREEN_H


class Pictures:
    def __init__(self):
        self.pics: dict[str, dict] = {}

    def clear(self):
        self.pics.clear()

    def show(self, pid, img, x=0, y=0, opacity=255, fade=0, center=False):
        surf = assets.image(img) if img else None
        if surf is not None and center:
            x = (W - surf.get_width()) // 2
            y = (H - surf.get_height()) // 2
        self.pics[pid] = {"img": surf, "x": x, "y": y, "op": 0 if fade else opacity, "target": opacity,
                          "step": (opacity / fade) if fade else 0, "hide": False}

    def hide(self, pid, fade=0):
        p = self.pics.get(pid)
        if not p:
            return
        if not fade:
            self.pics.pop(pid, None)
        else:
            p["hide"] = True
            p["step"] = p["op"] / fade

    def update(self):
        for pid in list(self.pics):
            p = self.pics[pid]
            if p["hide"]:
                p["op"] -= p["step"]
                if p["op"] <= 0:
                    self.pics.pop(pid)
            elif p["op"] < p["target"]:
                p["op"] = min(p["target"], p["op"] + p["step"])

    def draw_world(self, surf, cx, cy):
        pass

    def draw_screen(self, surf):
        for p in self.pics.values():
            img = p["img"]
            if img is None:
                continue
            if p["op"] < 255:
                img = img.copy()
                img.set_alpha(int(max(0, p["op"])))
            surf.blit(img, (p["x"], p["y"]))
