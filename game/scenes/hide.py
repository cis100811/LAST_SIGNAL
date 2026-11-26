"""Hiding inside a locker: slatted first-person view, heartbeat, hold your breath."""
from __future__ import annotations

import math
import random

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

W, H = config.SCREEN_W, config.SCREEN_H


class HideScene(Scene):
    blocks_update = False      # the world (and the monster) keeps running behind us
    transparent = True
    mouse_click_ok = True

    def __init__(self, app, world, ev):
        super().__init__(app)
        self.world = world
        self.t = 0
        self.breath = 100.0
        self.holding = False
        self.peek = None
        self.pass_cd = 0
        self.gasp = 0
        self.was_listening = False
        self.left_msg = 0
        world.player.holding_breath = False
        # v3.4: the first time in a locker, say how breathing works (seen on the slats, not in a toast behind them)
        self.tip = 0
        if not world.state.sw("tip_breath"):
            world.state.set_sw("tip_breath")
            self.tip = 420

    def update(self):
        self.t += 1
        inp = self.inp
        w = self.world
        if w.monsters.catching:
            self.finish()
            return
        self.holding = inp.pressed("dash") and not self.gasp
        if self.holding:
            # v3.4: 0.5 -> 0.3, and only while it is close (or at the door): players hold it the moment they get in
            # and keep holding; with nothing near, that used to empty the lungs before it ever came to listen
            near = w.monsters.listening_at_player() > 0 or any(
                e.monster and e.page and not e.erased and abs(e.x - w.player.x) + abs(e.y - w.player.y) <= 5
                for e in w.events)
            self.breath = max(0.0, self.breath - (0.3 if near else 0.04))
            if self.breath <= 0:
                # lungs give out: a loud gasp, and a few seconds you cannot hold it again
                audio.se("gasp", 1.0)
                self.gasp = 50
                self.holding = False
        else:
            self.breath = min(100.0, self.breath + 0.5)
        if self.gasp:
            self.gasp -= 1
        if self.tip:
            self.tip -= 1
        w.player.holding_breath = self.holding
        k = w.monsters.listening_at_player()
        if k > 0 and not self.was_listening:
            audio.se("heartbeat", 1.0)
        if self.was_listening and k <= 0 and not w.monsters.catching:
            self.left_msg = 200          # it gave up on this door: say so, or you never dare to come out
        self.was_listening = k > 0
        if self.left_msg:
            self.left_msg -= 1
        # v3.3: breathing only matters while it stands at this door listening (monsters.search_lockers)
        if self.t > 20 and (inp.triggered("ok") or inp.triggered("cancel")):
            inp.consume()
            self.finish()

    # ---- view: a wide locker door with thin, slightly see-through slats ----
    _overlay = None
    _edge = None
    PAD = 6                      # extra rows above/below so the breathing sway never shows an edge

    @classmethod
    def _build_overlay(cls):
        pad = cls.PAD
        ov = pygame.Surface((W, H + pad * 2), pygame.SRCALPHA)
        # soft vignette: dark at the door frame, clear in the middle (built small, smooth-scaled up)
        sw_, sh_ = 160, 90
        vig = pygame.Surface((sw_, sh_), pygame.SRCALPHA)
        for y in range(sh_):
            for x in range(sw_):
                dx = (x - sw_ / 2) / (sw_ / 2 * 0.95)
                dy = (y - sh_ / 2) / (sh_ / 2 * 0.9)
                d = math.sqrt(dx * dx + dy * dy)
                a = 0 if d < 0.6 else min(230, int((d - 0.6) / 0.5 * 230))
                vig.set_at((x, y), (3, 3, 5, a))
        ov.blit(pygame.transform.smoothscale(vig, (W, H + pad * 2)), (0, 0))
        # slats: 7px of dark metal (shapes still faintly visible behind), 13px open gaps
        slat, gap = 7, 13
        band = pygame.Surface((W, slat), pygame.SRCALPHA)
        band.fill((10, 11, 13, 185))
        pygame.draw.line(band, (70, 74, 80, 200), (0, 0), (W, 0))
        pygame.draw.line(band, (0, 0, 0, 220), (0, slat - 1), (W, slat - 1))
        for y in range(0, H + pad * 2, slat + gap):
            ov.blit(band, (0, y))
        pygame.draw.rect(ov, (6, 6, 8, 255), (0, 0, W, H + pad * 2), 8)
        cls._overlay = ov
        edge = pygame.Surface((W // 3, H), pygame.SRCALPHA)
        for x in range(0, W // 3, 4):
            pygame.draw.rect(edge, (130, 0, 0, int(255 * (1 - x / (W / 3)) ** 1.5)), (x, 0, 4, H))
        cls._edge = edge
        return ov

    def _door_figure(self, w, lk):
        """Right outside the slats: a body blocking the light, and where the head should be, live static."""
        fig = pygame.Surface((W, H), pygame.SRCALPHA)
        fig.fill((0, 0, 0, int(70 + 60 * lk)))
        cx = W // 2 + int(math.sin(self.t / 23) * 6)
        body = [(cx - 120, H), (cx - 92, 150), (cx - 70, 118), (cx + 70, 116), (cx + 94, 152), (cx + 124, H)]
        pygame.draw.polygon(fig, (2, 2, 4, 245), body)
        pygame.draw.rect(fig, (2, 2, 4, 245), (cx - 9, 70, 18, 52))                       # the long bare neck
        pygame.draw.line(fig, (60, 64, 72, 160), (cx - 70, 118), (cx + 70, 116), 2)      # rim light on the shoulders
        # static head: fine snow inside an ellipse, red-shifted, pulsing as it listens
        tex = pygame.transform.smoothscale(random.choice(w._static_tex(64, 72)), (132, 146)).convert_alpha()
        mask = pygame.Surface((132, 146), pygame.SRCALPHA)
        pygame.draw.ellipse(mask, (255, 255, 255, 255), (0, 0, 132, 146))
        tex.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        k = 0.75 + 0.25 * math.sin(self.t / 4)
        tex.fill((int(255 * k), int(120 * k), int(110 * k), 255), special_flags=pygame.BLEND_RGBA_MULT)
        fig.blit(tex, (cx - 66 + random.randint(-2, 2), -8 + random.randint(-1, 1)))
        return fig

    def draw(self, surf):
        # world (and the monster) is drawn underneath; we look at it through the slats
        w = self.world
        mon_near, mon_dx = 99, 0
        for ev in w.events:
            if ev.monster and ev.page:
                d = math.hypot(ev.x - w.player.x, ev.y - w.player.y)
                if d < mon_near:
                    mon_near, mon_dx = d, ev.x - w.player.x
        ov = self._overlay or self._build_overlay()
        sway = 0 if self.holding else math.sin(self.t / 38) * 2.0    # breathing moves the head a little
        # v3: it passes right in front of the door - its head of static fills the gaps between the slats
        if mon_near <= 2.3 and not w.monsters.listening_at_player():
            near_ev = min((e for e in w.events if e.monster and e.page),
                          key=lambda e: math.hypot(e.x - w.player.x, e.y - w.player.y))
            if not near_ev.monster.get("blind"):
                k = max(0.0, 1 - mon_near / 2.3)
                tex = pygame.transform.scale(random.choice(w._static_tex(40, 48)), (260, 312))
                v = int(40 + 150 * k)
                chasing = w.monsters._m(near_ev).get("chasing")
                tex.fill((v, int(v * (0.45 if chasing else 1)), int(v * (0.45 if chasing else 1.05))),
                         special_flags=pygame.BLEND_RGB_MULT)
                cx = W // 2 + int(max(-1.5, min(1.5, near_ev.real_x / 32 - w.player.x)) * 150)
                surf.blit(tex, (cx - 130 + random.randint(-3, 3), -30 + int(sway)), special_flags=pygame.BLEND_RGB_ADD)
                if self.pass_cd <= 0:
                    self.pass_cd = 240
                    audio.se("static_breath", 0.8, max(-1, min(1, near_ev.x - w.player.x)))
                    w.screen.shake(2, 20)
        if self.pass_cd > 0:
            self.pass_cd -= 1
        surf.blit(ov, (0, int(-self.PAD + sway)))
        # danger: a red pulse from the side the monster is on
        if mon_near < 5:
            a = int(110 * (1 - mon_near / 5) * (0.6 + 0.4 * math.sin(self.t / 5)))
            edge = self._edge.copy()
            edge.set_alpha(a)
            if mon_dx <= 0:
                surf.blit(edge, (0, 0))
            if mon_dx >= 0:
                surf.blit(pygame.transform.flip(edge, True, False), (W - W // 3, 0))
        # breath meter + hints on the dark bottom frame
        k = self.breath / 100
        bw = 140
        y0 = H - 26
        pygame.draw.rect(surf, (0, 0, 0), (W // 2 - bw // 2 - 1, y0 - 1, bw + 2, 6))
        pygame.draw.rect(surf, (30, 30, 34), (W // 2 - bw // 2, y0, bw, 4))
        col = (120, 180, 200) if self.holding else ((200, 90, 70) if k < 0.3 else (170, 170, 160))
        pygame.draw.rect(surf, col, (W // 2 - bw // 2, y0, int(bw * k), 4))
        msg = "숨을 참는 중…" if self.holding else ("숨이 차다…" if self.gasp else "Shift: 숨 참기    확인: 나가기")
        t = assets.text(msg, "small", ui.DIM)
        surf.blit(t, ((W - t.get_width()) // 2, y0 + 7))
        # v3.3: it is standing right at this door, listening
        lk = w.monsters.listening_at_player()
        if self.tip and lk <= 0:
            for i, line in enumerate(("그것이 문 앞에 와서 귀를 대면 — Shift를 누르고 버틴다",
                                      "그것이 가까울수록 숨이 빨리 준다 · 다 듣고 나면 떠난다")):
                t3 = assets.text(line, "small", (220, 210, 190), shadow=(0, 0, 0))
                surf.blit(t3, ((W - t3.get_width()) // 2, 26 + i * 16))
        if self.left_msg and lk <= 0:
            t4 = assets.text("…발소리가 멀어진다. 이제 숨 쉬어도 된다.", "body", (200, 210, 190), shadow=(0, 0, 0))
            t4.set_alpha(min(255, self.left_msg * 4))
            surf.blit(t4, ((W - t4.get_width()) // 2, 30))
        if lk > 0:
            # its static fills the slats; a shadow blocks the light; a red warning that does not need reading twice
            surf.blit(self._door_figure(w, lk), (0, int(sway * 0.5)))
            surf.blit(ov, (0, int(-self.PAD + sway)))
            blink = (self.t // 10) % 2 == 0
            line = "그것이 문 앞에 있다" if self.holding else "그것이 문 앞에 있다 — 숨을 참아 (Shift)"
            col = (230, 70, 60) if (blink or self.holding) else (150, 40, 36)
            t2 = assets.text(line, "body", col, shadow=(0, 0, 0))
            surf.blit(t2, ((W - t2.get_width()) // 2 + random.randint(-1, 1), 30))
            pygame.draw.rect(surf, (120, 20, 16), (W // 2 - 60, 50, int(120 * (1 - lk)), 2))
