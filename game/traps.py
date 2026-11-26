"""Echo traps and noise lures.

A trap is set at the player's feet (G / menu). After a short arming delay it plays 07's recorded call every few
seconds: a lure that pulls nearby monsters off their beat. When a monster steps on or next to it, the capacitors
discharge through it: it is stunned (frozen, harmless) for a few seconds and loses track of the player.

Lures are generic noise sources (traps, banged pipes, scripted sounds) that idle monsters walk toward.
"""
from __future__ import annotations

import math
import random

import pygame

from engine import assets, audio
from engine.config import TILE as T

ARM_FRAMES = 40
LURE_EVERY = 200
STUN_FRAMES = 330
MAX_TRAPS = 3


class Traps:
    def __init__(self, world):
        self.world = world
        self.traps: list[dict] = []
        self.lures: list[dict] = []
        self.sparks: list[list[float]] = []

    def reset(self):
        self.traps.clear()
        self.lures.clear()
        self.sparks.clear()

    # ------------------------------------------------------------------
    def can_place(self):
        w = self.world
        p = w.player
        if not w.state.has("trap"):
            return "덫이 없다."
        if w.busy() or p.hidden or p.moving or w.message.active:
            return "지금은 설치할 수 없다."
        if any(t["x"] == p.x and t["y"] == p.y for t in self.traps):
            return "여기에는 이미 덫이 있다."
        if len(self.traps) >= MAX_TRAPS:
            return f"덫은 한 구역에 {MAX_TRAPS}개까지만 둘 수 있다."
        return None

    def place(self):
        w = self.world
        why = self.can_place()
        if why:
            audio.se("error", 0.4)
            w.notify(why, "trap")
            return False
        p = w.player
        w.state.take("trap")
        self.traps.append({"x": p.x, "y": p.y, "arm": ARM_FRAMES, "lure": 30, "t": 0})
        audio.se("trap_set", 0.8)
        n = w.state.count("trap")
        w.notify(f"잔향 덫을 설치했다 · 남은 덫 {n}", "trap")
        st = w.state
        st.set_var("traps_set", st.var("traps_set") + 1)
        return True

    def lure(self, x, y, radius=8, frames=150, source="noise"):
        self.lures.append({"x": x, "y": y, "r": radius, "t": frames, "src": source})

    def lure_for(self, ev, hear=1.0):
        """Strongest (nearest) lure this monster can hear, or None."""
        best, bd = None, 1e9
        for L in self.lures:
            d = math.hypot(L["x"] - ev.x, L["y"] - ev.y)
            if d <= L["r"] * hear and d < bd:
                best, bd = L, d
        return best

    # ------------------------------------------------------------------
    def update(self):
        w = self.world
        for L in self.lures:
            L["t"] -= 1
        self.lures = [L for L in self.lures if L["t"] > 0]
        for s in self.sparks:
            s[0] += s[2]
            s[1] += s[3]
            s[3] += 0.25
            s[4] -= 1
        self.sparks = [s for s in self.sparks if s[4] > 0]
        if w.busy() and not w.monsters.any_chasing:
            return
        fired = []
        for tr in self.traps:
            tr["t"] += 1
            if tr["arm"] > 0:
                tr["arm"] -= 1
                continue
            tr["lure"] -= 1
            if tr["lure"] <= 0:
                tr["lure"] = LURE_EVERY
                self.lure(tr["x"], tr["y"], 9, LURE_EVERY, "trap")
                vol, pan = w.sound_falloff(_Pos(tr["x"], tr["y"]))
                if vol > 0.03:
                    audio.se("trap_lure", min(1.0, vol * 1.3), pan)
            for ev in w.events:
                if ev.monster is None or ev.page is None or ev.erased or not ev.visible:
                    continue
                mm = w.monsters._m(ev)
                if mm.get("stun", 0) > 0:
                    continue
                if abs(ev.x - tr["x"]) + abs(ev.y - tr["y"]) <= 1:
                    self.fire(tr, ev, mm)
                    fired.append(tr)
                    break
        if fired:
            self.traps = [t for t in self.traps if t not in fired]
            self.lures = [L for L in self.lures if not any(L["x"] == t["x"] and L["y"] == t["y"] for t in fired)]

    def fire(self, tr, ev, mm):
        w = self.world
        mm["stun"] = ev.monster.get("stun", STUN_FRAMES)
        mm["chasing"] = False
        mm["path"] = []
        mm.pop("lure_goal", None)
        w.monsters.forced.discard(ev.id)
        ev.route = None
        vol, pan = w.sound_falloff(ev)
        audio.se("trap_zap", max(0.35, vol), pan)
        w.screen.flash((150, 230, 255), 10)
        w.screen.shake(3, 16)
        w.screen.glitch(14, 0.6)
        w.balloon(ev, "!")
        cx, cy = tr["x"] * T + T / 2, tr["y"] * T + T / 2
        for _ in range(26):
            a = random.uniform(0, math.tau)
            sp = random.uniform(1.0, 3.6)
            self.sparks.append([cx, cy - 4, math.cos(a) * sp, math.sin(a) * sp - 2.2, random.randint(14, 30)])
        w.notify("덫 작동 — 11초간 쫓아오지 못한다", "trap")
        st = w.state
        st.set_var("traps_hit", st.var("traps_hit") + 1)

    # ------------------------------------------------------------------
    def draw(self, scene, cx, cy):
        img = assets.image("props/trap")
        for tr in self.traps:
            scene.blit(img, (tr["x"] * T - cx, tr["y"] * T - cy))

    def draw_glows(self, scene, cx, cy):
        w = self.world
        g = assets.image("props/trap_glow")
        for tr in self.traps:
            x, y = tr["x"] * T - cx, tr["y"] * T - cy
            blink = tr["arm"] > 0 and (tr["t"] // 4) % 2
            pulse = tr["arm"] <= 0 and tr["lure"] > LURE_EVERY - 40
            if blink or (tr["arm"] <= 0 and (w.t // 20) % 3) or pulse:
                scene.blit(g, (x, y), special_flags=pygame.BLEND_RGB_ADD)
            if pulse:
                k = 1 - (tr["lure"] - (LURE_EVERY - 40)) / 40
                r = int(6 + k * 40)
                ring = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
                pygame.draw.circle(ring, (70, 200, 190, int(120 * (1 - k))), (r + 1, r + 1), r, 1)
                scene.blit(ring, (x + T / 2 - r - 1, y + T / 2 - r - 6), special_flags=pygame.BLEND_RGB_ADD)
        for s in self.sparks:
            col = (200, 240, 255) if s[4] > 10 else (90, 160, 220)
            pygame.draw.rect(scene, col, (int(s[0] - cx), int(s[1] - cy), 2, 2))
        # stunned monsters crackle
        for ev in w.events:
            if ev.monster is None or ev.page is None or ev.erased or not ev.visible:
                continue
            if w.monsters._m(ev).get("stun", 0) > 0 and random.random() < 0.5:
                fr = ev.frame()
                if fr is None:
                    continue
                x, y = ev.screen_pos(cx, cy, fr)
                fw, fh = fr.get_size()
                px, py = x + random.randint(4, fw - 4), y + random.randint(fh // 4, fh - 6)
                for _ in range(3):
                    nx, ny = px + random.randint(-6, 6), py + random.randint(-6, 6)
                    pygame.draw.line(scene, (140, 220, 255), (px, py), (nx, ny))
                    px, py = nx, ny


class _Pos:
    def __init__(self, x, y):
        self.x, self.y = x, y
