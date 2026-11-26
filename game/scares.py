"""Scare director (v3.0): the facility is never quite quiet.

While the player is exploring (no chase, no cutscene, no monster close by) it schedules small unscripted events
every 35-80 seconds, never the same twice in a row:
  sound     - dragging steps in the walls, a door slammed far away, something crawling in a duct (panned)
  whisper   - with the radio: a whisper of the call sign through the static
  flicker   - the lights stutter and die for a moment, then come back
  glimpse   - far down a dark stretch a head of static glimmers... and is gone when the light comes back
Quiet maps (opening, epilogue) and the first minutes of a new area are left alone.
"""
from __future__ import annotations

import math
import random

import pygame

from engine import audio
from engine.config import TILE as T

QUIET_MAPS = {"control", "surface"}


class ScareDirector:
    def __init__(self, world):
        self.world = world
        self.cd = 1500
        self.last = None
        self.glimpse = None        # dict(x, y, t, life)
        self.flick = 0
        self._amb = None
        self.count = 0

    def on_map(self):
        self.cd = max(self.cd, 1200)          # give a new area a moment of its own
        self.glimpse = None
        self._restore()

    def _restore(self):
        if self.flick and self._amb is not None:
            self.world.lighting.set_ambient(self._amb, 10)
        self.flick = 0
        self._amb = None

    def _allowed(self):
        w = self.world
        if w.map is None or w.map.id in QUIET_MAPS or not w.state.sw("intro_done"):
            return False
        if w.busy() or w.message.active or w.player.hidden or w.monsters.any_chasing or w.foresight:
            return False
        if w.letterbox_target > 0 or w.screen.fade > 0.01 or w.app.top is not w:
            return False
        for ev in w.events:
            if ev.monster is not None and ev.page is not None and ev.visible and not ev.erased:
                if math.hypot(ev.x - w.player.x, ev.y - w.player.y) < 10:
                    return False
        return True

    def update(self):
        w = self.world
        if self.flick:
            self.flick -= 1
            if self.flick in (40, 26, 8):
                w.lighting.set_ambient((8, 8, 10), 0)
            elif self.flick in (34, 18):
                w.lighting.set_ambient(self._amb, 0)
            if self.flick == 0:
                self._restore()
        if self.glimpse:
            g = self.glimpse
            g["t"] += 1
            if g["t"] >= g["life"]:
                self.glimpse = None
        if self.cd > 0:
            self.cd -= 1
            return
        if not self._allowed():
            self.cd = 120
            return
        kinds = ["sound", "sound", "flicker", "glimpse"]
        if w.state.has("radio"):
            kinds.append("whisper")
        kinds = [k for k in kinds if k != self.last] or kinds
        kind = random.choice(kinds)
        if kind == "glimpse" and not self._place_glimpse():
            kind = "sound"
        self.last = kind
        self.count += 1
        self.cd = random.randint(35 * 60, 80 * 60)
        pan = random.uniform(-0.9, 0.9)
        if kind == "sound":
            name = random.choice(("far_steps", "door_slam", "vent_crawl"))
            audio.se(name, random.uniform(0.45, 0.75), pan)
            if name == "door_slam":
                w.screen.shake(2, 10)
        elif kind == "whisper":
            audio.se("radio_whisper", 0.6, pan * 0.3)
            w.screen.glitch(8, 0.35)
        elif kind == "flicker":
            self._amb = w.lighting.ambient
            self.flick = 48
            audio.se("flicker", 0.8)
        elif kind == "glimpse":
            audio.se("static_breath", 0.35, max(-1, min(1, (self.glimpse["x"] - w.player.x) / 8)))

    def _place_glimpse(self):
        """Pick a passable tile 6-10 tiles away, on screen, in the direction the player is NOT facing hard."""
        w = self.world
        p = w.player
        cands = []
        for _ in range(60):
            dx, dy = random.randint(-10, 10), random.randint(-6, 6)
            d = math.hypot(dx, dy)
            if not 6 <= d <= 10:
                continue
            x, y = p.x + dx, p.y + dy
            if not w.map.passable(x, y) or not w.map.passable(x, y - 1):
                continue
            sx = x * T - w.cam_x
            sy = y * T - w.cam_y
            if not (20 < sx < 620 and 60 < sy < 340):
                continue
            cands.append((x, y))
        if not cands:
            return False
        x, y = random.choice(cands)
        self.glimpse = {"x": x, "y": y, "t": 0, "life": random.randint(26, 40)}
        return True

    def draw(self, scene, cx, cy):
        """Drawn after lighting: only the static head shows, glimmering in the dark."""
        g = self.glimpse
        if not g:
            return
        w = self.world
        k = math.sin(math.pi * g["t"] / g["life"])
        if random.random() < 0.1:
            return
        bx = g["x"] * T + T // 2 - cx
        by = g["y"] * T + T - cy
        tex = random.choice(w._static_tex(24, 28)).copy()
        v = int(170 * k + 30)
        tex.fill((v, v, min(255, v + 10), 255), special_flags=pygame.BLEND_RGBA_MULT)
        mask = pygame.Surface((24, 28), pygame.SRCALPHA)
        pygame.draw.ellipse(mask, (255, 255, 255, 255), (1, 1, 22, 26))
        tex.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        scene.blit(tex, (bx - 12 + random.randint(-1, 1), by - 104), special_flags=pygame.BLEND_RGB_ADD)
        # the faintest suggestion of a long neck and shoulders under it
        sil = pygame.Surface((24, 80))            # additive: black adds nothing, so only the faint shape shows
        pygame.draw.line(sil, (int(26 * k), int(28 * k), int(32 * k)), (12, 0), (12, 26), 3)
        pygame.draw.polygon(sil, (int(12 * k), int(13 * k), int(16 * k)), [(2, 30), (22, 30), (18, 78), (6, 78)])
        scene.blit(sil, (bx - 12, by - 80), special_flags=pygame.BLEND_RGB_ADD)
