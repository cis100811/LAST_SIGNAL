"""Device puzzles. Each scene finishes with 1 (solved), 0 (failed) or -1 (cancelled)."""
from __future__ import annotations

import math
import random

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

from .common import dim_background

W, H = config.SCREEN_W, config.SCREEN_H
PANEL = pygame.Rect(70, 34, 500, 292)
GREEN = (110, 220, 150)


class Puzzle(Scene):
    transparent = True
    mouse_click_ok = True
    title = ""

    def __init__(self, app, world, args):
        super().__init__(app)
        self.world = world
        self.args = args
        self.t = 0
        self.msg = args.get("hint", "")
        self.msg_col = ui.DIM
        self.solved_t = 0
        self.k = 0.0
        self.loud_t = 0

    def say(self, text, col=None):
        self.msg = text
        self.msg_col = col or ui.INK

    # v3.4 strikes: a wrong answer on a deduction device is loud. Every third one brings it here.
    STRIKES = 3

    @property
    def strike_var(self):
        # "strike_if": the rule only starts once the player has met it (no monster before the first encounter)
        need = self.args.get("strike_if")
        if need and not self.world.state.sw(need):
            return None
        return self.args.get("strike_var")

    @property
    def strikes(self):
        return int(self.world.state.var(self.strike_var)) if self.strike_var else 0

    def strike(self, text):
        """Wrong answer. Returns True when this one was the third: the scene closes with 0 (the fail branch
        brings the monster)."""
        if not self.strike_var:
            self.say(text, ui.RED)
            return False
        n = self.strikes + 1
        if n >= self.STRIKES:
            self.world.state.set_var(self.strike_var, 0)
            audio.se("alarm", 0.7)
            self.world.screen.glitch(20, 0.9)
            self.say(f"{text}  — 세 번째 오답. 경보음이 울린다.", ui.RED)
            self.loud_t = 1
            return True
        self.world.state.set_var(self.strike_var, n)
        left = self.STRIKES - n
        self.say(f"{text}  (오답 {n}/{self.STRIKES} · {left}번 더 틀리면 그것이 온다)", ui.RED)
        return False

    def solve(self):
        self.solved_t = 1
        audio.se("device_ok")

    def update(self):
        self.t += 1
        self.k = min(1.0, self.k + 0.15)
        if self.solved_t:
            self.solved_t += 1
            if self.solved_t > 70:
                self.finish(1)
            return
        if self.loud_t:
            self.loud_t += 1
            if self.loud_t > 75:
                self.finish(0)
            return
        if self.inp.triggered("cancel"):
            self.inp.consume()
            audio.se("cancel", 0.6)
            self.finish(-1)
            return
        self.step()

    def step(self):
        pass

    def draw(self, surf):
        dim_background(surf, int(180 * self.k))
        surf.blit(ui.window(PANEL.w, PANEL.h), PANEL.topleft)
        surf.blit(assets.text(self.args.get("title", self.title), "bold", ui.AMBER), (PANEL.x + 14, PANEL.y + 10))
        pygame.draw.line(surf, (70, 70, 76), (PANEL.x + 12, PANEL.y + 28), (PANEL.right - 12, PANEL.y + 28))
        self.draw_body(surf)
        lines = ui.wrap_plain(self.msg, PANEL.w - 28)
        for i, ln in enumerate(lines[-2:]):
            surf.blit(assets.text(ln, "small", self.msg_col), (PANEL.x + 14, PANEL.bottom - 34 + i * 13))
        surf.blit(assets.text("취소: 나가기", "small", (90, 90, 96)), (PANEL.right - 70, PANEL.y + 12))
        if self.strike_var:
            n = self.strikes if not self.loud_t else self.STRIKES
            warn = "경고: 3번 틀리면 그것이 온다  " + "●" * n + "○" * (self.STRIKES - n)
            col = ui.RED if n else (200, 150, 90)
            if self.loud_t and (self.loud_t // 6) % 2:
                col = (255, 90, 70)
            t = assets.text(warn, "small", col)
            surf.blit(t, (PANEL.right - 86 - t.get_width(), PANEL.y + 12))
        if self.solved_t:
            a = min(255, self.solved_t * 8)
            t = assets.text(self.args.get("ok_text", "정상 동작 확인"), "large", GREEN)
            t.set_alpha(a)
            surf.blit(t, ((W - t.get_width()) // 2, PANEL.centery - 10))

    def draw_body(self, surf):
        pass


def knob_row(surf, x, y, label, value, vmin, vmax, active, t, fmt="{}"):
    col = ui.INK if active else ui.DIM
    surf.blit(assets.text(label, "body", col), (x, y))
    bx = x + 110
    pygame.draw.rect(surf, (24, 24, 28), (bx, y + 5, 160, 6))
    k = (value - vmin) / max(1, vmax - vmin)
    pygame.draw.rect(surf, (150, 146, 136) if active else (90, 90, 96), (bx, y + 5, int(160 * k), 6))
    pygame.draw.rect(surf, (80, 80, 86), (bx - 1, y + 4, 162, 8), 1)
    surf.blit(assets.text(fmt.format(value), "body", ui.AMBER if active else ui.DIM), (bx + 170, y))
    if active and (t // 15) % 2:
        surf.blit(assets.text("◀ ▶", "small", ui.DIM), (bx + 220, y + 2))


# ----------------------------------------------------------------------
class Keypad(Puzzle):
    title = "번호 잠금"
    KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "C", "0", "OK"]

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.code = str(args["code"])
        self.entry = ""
        self.sel = 0
        self.err = 0

    def step(self):
        inp = self.inp
        if self.err:
            self.err -= 1
        mx, my = inp.mouse
        x0, y0 = PANEL.centerx - 70, PANEL.y + 44
        for i in range(12):
            rr, cc = divmod(i, 3)
            if pygame.Rect(x0 + cc * 48, y0 + 36 + rr * 36, 42, 30).collidepoint(mx, my) and (inp.mouse_moved or inp.click):
                self.sel = i
        r, c = divmod(self.sel, 3)
        if inp.repeat("left"):
            c = (c - 1) % 3
        elif inp.repeat("right"):
            c = (c + 1) % 3
        elif inp.repeat("up"):
            r = (r - 1) % 4
        elif inp.repeat("down"):
            r = (r + 1) % 4
        nsel = r * 3 + c
        if nsel != self.sel:
            self.sel = nsel
            audio.se("cursor", 0.4)
        if inp.triggered("ok"):
            inp.consume()
            k = self.KEYS[self.sel]
            if k == "C":
                self.entry = ""
                audio.se("beep", 0.5)
            elif k == "OK":
                if self.entry == self.code:
                    self.solve()
                else:
                    audio.se("error")
                    self.err = 30
                    self.strike(self.args.get("fail_text", self.args.get("fail", "번호가 맞지 않는다.")))
                    self.entry = ""
            elif len(self.entry) < len(self.code):
                self.entry += k
                audio.se(f"key{int(k)}", 0.6)

    def draw_body(self, surf):
        x0, y0 = PANEL.centerx - 70, PANEL.y + 44
        disp = pygame.Rect(x0, y0, 140, 26)
        pygame.draw.rect(surf, (10, 20, 16), disp)
        pygame.draw.rect(surf, (60, 70, 66), disp, 1)
        shown = self.entry.ljust(len(self.code), "_")
        col = ui.RED if self.err else GREEN
        t = assets.text(" ".join(shown), "large", col)
        surf.blit(t, (disp.centerx - t.get_width() // 2, disp.y + 5))
        for i, k in enumerate(self.KEYS):
            r, c = divmod(i, 3)
            rect = pygame.Rect(x0 + c * 48, y0 + 36 + r * 36, 42, 30)
            pygame.draw.rect(surf, (52, 54, 58), rect)
            pygame.draw.rect(surf, (90, 92, 96), rect, 1)
            pygame.draw.line(surf, (110, 112, 116), rect.topleft, (rect.right - 1, rect.top))
            if i == self.sel:
                ui.cursor_rect(surf, rect.inflate(2, 2), self.t)
            t = assets.text(k, "bold", ui.INK)
            surf.blit(t, (rect.centerx - t.get_width() // 2, rect.centery - 7))


# ----------------------------------------------------------------------
class Breakers(Puzzle):
    title = "비상 회선 부하 배전반"

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.lines = args.get("lines", [
            {"id": "cool", "name": "냉각 보호", "amps": 2, "need": True},
            {"id": "research", "name": "연구 회선", "amps": 3, "need": True},
            {"id": "lift", "name": "정비 승강 부하", "amps": 4, "need": False},
            {"id": "light", "name": "중앙 조명", "amps": 2, "need": False},
        ])
        self.limit = args.get("limit", 6)
        self.on = {l["id"]: False for l in self.lines}
        self.on["lift"] = True
        self.on["light"] = True
        self.sel = 0

    @property
    def total(self):
        return sum(l["amps"] for l in self.lines if self.on[l["id"]])

    def step(self):
        inp = self.inp
        n = len(self.lines) + 1
        mx, my = inp.mouse
        x0, y0 = PANEL.x + 24, PANEL.y + 44
        for i in range(n):
            y = y0 + i * 34 + (8 if i == len(self.lines) else 0)
            if pygame.Rect(x0, y, 260, 28).collidepoint(mx, my) and (inp.mouse_moved or inp.click):
                self.sel = i
        if inp.repeat("down"):
            self.sel = (self.sel + 1) % n
            audio.se("cursor", 0.4)
        elif inp.repeat("up"):
            self.sel = (self.sel - 1) % n
            audio.se("cursor", 0.4)
        elif inp.triggered("ok"):
            inp.consume()
            if self.sel < len(self.lines):
                lid = self.lines[self.sel]["id"]
                self.on[lid] = not self.on[lid]
                audio.se("switch", 0.8)
            else:
                self.check()

    def check(self):
        if self.total > self.limit:
            audio.se("spark")
            self.world.screen.shake(3, 12)
            self.say(f"과부하. 합계 {self.total}A가 출력 제한 {self.limit}A를 넘는다.", ui.RED)
            return
        missing = [l["name"] for l in self.lines if l["need"] and not self.on[l["id"]]]
        if missing:
            audio.se("device_ng")
            self.say(f"{', '.join(missing)} 회선이 꺼져 있다. 시동 조건을 만족하지 못한다.", ui.RED)
            return
        self.solve()

    def draw_body(self, surf):
        x0, y0 = PANEL.x + 24, PANEL.y + 44
        for i, l in enumerate(self.lines):
            y = y0 + i * 34
            rect = pygame.Rect(x0, y, 260, 28)
            if i == self.sel:
                ui.cursor_rect(surf, rect, self.t)
            on = self.on[l["id"]]
            # switch body
            sw = pygame.Rect(x0 + 6, y + 4, 14, 20)
            pygame.draw.rect(surf, (30, 30, 34), sw)
            lever = pygame.Rect(sw.x + 2, sw.y + (2 if on else 10), 10, 8)
            pygame.draw.rect(surf, (200, 196, 186) if on else (110, 108, 104), lever)
            surf.blit(assets.text(l["name"], "body", ui.INK), (x0 + 30, y + 7))
            surf.blit(assets.text(f"{l['amps']}A", "body", ui.AMBER if on else ui.DIM), (x0 + 200, y + 7))
            led = (90, 230, 120) if on else (60, 30, 28)
            pygame.draw.circle(surf, led, (x0 + 240, y + 14), 3)
        y = y0 + len(self.lines) * 34 + 8
        rect = pygame.Rect(x0, y, 260, 26)
        if self.sel == len(self.lines):
            ui.cursor_rect(surf, rect, self.t)
        surf.blit(assets.text("▶ 시동 검증", "bold", ui.INK), (x0 + 10, y + 6))
        # ammeter
        cx, cy, r = PANEL.right - 110, PANEL.y + 120, 62
        pygame.draw.circle(surf, (210, 206, 194), (cx, cy), r)
        pygame.draw.circle(surf, (40, 40, 44), (cx, cy), r, 3)
        for a in range(0, 11):
            ang = math.radians(210 - a * 24)
            col = (180, 40, 30) if a > self.limit else (40, 40, 44)
            p1 = (cx + math.cos(ang) * (r - 6), cy - math.sin(ang) * (r - 6))
            p2 = (cx + math.cos(ang) * (r - 14), cy - math.sin(ang) * (r - 14))
            pygame.draw.line(surf, col, p1, p2, 2)
            tt = assets.text(str(a), "small", col, shadow=None)
            surf.blit(tt, (cx + math.cos(ang) * (r - 24) - 3, cy - math.sin(ang) * (r - 24) - 6))
        val = min(10.5, self.total + math.sin(self.t / 6) * 0.08)
        ang = math.radians(210 - val * 24)
        pygame.draw.line(surf, (190, 30, 24), (cx, cy), (cx + math.cos(ang) * (r - 10), cy - math.sin(ang) * (r - 10)), 2)
        pygame.draw.circle(surf, (30, 30, 34), (cx, cy), 5)
        t = assets.text(f"합계 {self.total}A / 제한 {self.limit}A", "body", ui.RED if self.total > self.limit else ui.INK)
        surf.blit(t, (cx - t.get_width() // 2, cy + r + 10))


# ----------------------------------------------------------------------
class Bleed(Puzzle):
    """Hold OK to bleed air from the fuel line; release in the green band."""
    title = "연료 라인 압력 배출기"

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.p = 92.0
        self.vent = False
        self.lo, self.hi = 38, 50
        self.tries = 0
        self.say("확인 키를 누르고 있으면 밸브가 열린다. 압력이 초록 구간에 들어오면 놓는다.")

    def step(self):
        inp = self.inp
        held = inp.pressed("ok") or inp.mouse_held
        if held and not self.vent:
            audio.se("valve", 0.7)
            audio.loop("bleed", "static", 0.4)
        if not held and self.vent:
            audio.loop("bleed", None)
            if self.lo <= self.p <= self.hi:
                self.solve()
            elif self.p < self.lo:
                audio.se("device_ng")
                self.say("너무 많이 뺐다. 라인에 공기가 다시 찬다…", ui.RED)
                self.p = 92.0
            else:
                self.say("아직 압력이 높다. 조금 더.", ui.AMBER)
        self.vent = held
        if held:
            self.p -= 0.55 + 0.25 * math.sin(self.t / 7)
            self.p = max(0, self.p)
        else:
            if self.p < 92 and not self.solved_t:
                self.p += 0.03

    def draw_body(self, surf):
        x, y, h = PANEL.centerx - 20, PANEL.y + 48, 200
        pygame.draw.rect(surf, (24, 24, 28), (x, y, 40, h))
        ly = y + h - int(h * self.lo / 100)
        hy = y + h - int(h * self.hi / 100)
        pygame.draw.rect(surf, (40, 90, 60), (x, hy, 40, ly - hy))
        fill = int(h * self.p / 100)
        pygame.draw.rect(surf, (190, 120, 60), (x + 8, y + h - fill, 24, fill))
        pygame.draw.rect(surf, (90, 90, 96), (x, y, 40, h), 1)
        for v in range(0, 101, 10):
            yy = y + h - int(h * v / 100)
            pygame.draw.line(surf, (90, 90, 96), (x + 40, yy), (x + 46, yy))
            surf.blit(assets.text(str(v), "small", ui.DIM), (x + 50, yy - 6))
        surf.blit(assets.text(f"{self.p:5.1f} kPa", "large", ui.INK), (x - 120, y + 80))
        if self.vent:
            for _ in range(6):
                pygame.draw.circle(surf, (200, 200, 200), (x + 20 + random.randint(-14, 14), y - random.randint(0, 20)), 1)


# ----------------------------------------------------------------------
class Signal(Puzzle):
    """Align the incoming waveform with the sealed reference by tuning frequency and delay."""
    title = "독립 수신기 / 현장 검증 단말"

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.freq = 3
        self.delay = 0
        self.target_f = 7
        self.target_d = -11
        self.sel = 0
        self.say("봉인된 기준 파형(녹색)에 수신 파형(호박색)을 맞춘다. 주파수와 지연을 조절한다.")
        self.aligned_t = 0

    def step(self):
        inp = self.inp
        if inp.repeat("down") or inp.repeat("up"):
            self.sel = 1 - self.sel
            audio.se("cursor", 0.4)
        d = 1 if inp.repeat("right") else -1 if inp.repeat("left") else 0
        if d:
            if self.sel == 0:
                self.freq = max(1, min(12, self.freq + d))
            else:
                self.delay = max(-20, min(20, self.delay + d))
            audio.se("beep", 0.25)
        ok = self.freq == self.target_f and self.delay == self.target_d
        if ok:
            self.aligned_t += 1
            if self.aligned_t == 1:
                audio.se("glitch", 0.7)
                self.say("일치한다. 그런데 지연 값이 음수다 — 수신이 발신보다 11초 먼저 기록됐다.", ui.AMBER)
            if inp.triggered("ok"):
                inp.consume()
                self.solve()
        else:
            self.aligned_t = 0

    def draw_body(self, surf):
        scope = pygame.Rect(PANEL.x + 20, PANEL.y + 40, PANEL.w - 40, 140)
        pygame.draw.rect(surf, (6, 14, 12), scope)
        for gx in range(scope.x, scope.right, 24):
            pygame.draw.line(surf, (16, 34, 30), (gx, scope.y), (gx, scope.bottom))
        for gy in range(scope.y, scope.bottom, 20):
            pygame.draw.line(surf, (16, 34, 30), (scope.x, gy), (scope.right, gy))
        cy = scope.centery
        prev_r = prev_s = None
        for i in range(scope.w):
            x = scope.x + i
            ph = i / scope.w * math.tau
            ref = math.sin(ph * self.target_f + self.target_d * 0.3) * 40 + math.sin(ph * 3 * self.target_f) * 8
            sig = math.sin(ph * self.freq + self.delay * 0.3) * 40 + math.sin(ph * 3 * self.freq) * 8
            sig += random.uniform(-2, 2)
            pr = (x, cy - ref)
            ps = (x, cy - sig)
            if prev_r:
                pygame.draw.line(surf, (60, 180, 110), prev_r, pr)
                pygame.draw.line(surf, (230, 170, 70), prev_s, ps)
            prev_r, prev_s = pr, ps
        pygame.draw.rect(surf, (60, 70, 66), scope, 1)
        if self.aligned_t:
            surf.blit(assets.text("일치 — 확인 키로 기록", "bold", GREEN), (scope.x + 8, scope.y + 6))
        y = scope.bottom + 14
        knob_row(surf, PANEL.x + 24, y, "주파수", self.freq, 1, 12, self.sel == 0, self.t, "{} Hz")
        knob_row(surf, PANEL.x + 24, y + 26, "지연", self.delay, -20, 20, self.sel == 1, self.t, "{:+d} s")


# ----------------------------------------------------------------------
class Wiring(Puzzle):
    title = "지하 승강기 회로 패널"

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.wires = [(w[0], tuple(w[1])) for w in args.get("wires", [("R", (200, 60, 50)), ("L", (220, 200, 80)),
                                                                     ("C", (80, 150, 220))])]
        self.terms = [tuple(t) for t in args.get("terms", [("coil", "릴레이 코일 구동"), ("motor", "승강 모터"),
                                                          ("guard", "냉각 보호 감지")])]
        self.answer = dict(args.get("answer", {"R": "coil", "L": "motor", "C": "guard"}))
        self.n = len(self.wires)
        self.fails = 0
        self.links: dict[str, str] = {}
        self.side = 0     # 0 wires, 1 terminals, 2 test button
        self.wi = 0
        self.ti = 0
        self.holding = None
        self.say(args.get("hint", "왼쪽 출력선을 고른 뒤 오른쪽 단자에 연결한다. 직원실 메모의 표식을 떠올린다."))

    def step(self):
        inp = self.inp
        if self.side == 0:
            if inp.repeat("down"):
                self.wi = (self.wi + 1) % (self.n + 1)
                audio.se("cursor", 0.4)
            elif inp.repeat("up"):
                self.wi = (self.wi - 1) % (self.n + 1)
                audio.se("cursor", 0.4)
            elif inp.triggered("ok"):
                inp.consume()
                if self.wi == self.n:
                    self.test()
                else:
                    self.holding = self.wires[self.wi][0]
                    self.side = 1
                    audio.se("metal", 0.5)
        elif self.side == 1:
            if inp.repeat("down"):
                self.ti = (self.ti + 1) % self.n
                audio.se("cursor", 0.4)
            elif inp.repeat("up"):
                self.ti = (self.ti - 1) % self.n
                audio.se("cursor", 0.4)
            elif inp.triggered("ok"):
                inp.consume()
                term = self.terms[self.ti][0]
                for w, t in list(self.links.items()):
                    if t == term:
                        del self.links[w]
                self.links[self.holding] = term
                self.holding = None
                self.side = 0
                audio.se("switch", 0.7)
            elif inp.triggered("menu"):
                self.side = 0

    def test(self):
        if len(self.links) < self.n:
            audio.se("device_ng")
            self.say("연결되지 않은 단자가 있다.", ui.RED)
            return
        wrong = [w for w, t in self.links.items() if self.answer[w] != t]
        if wrong:
            audio.se("spark")
            self.world.screen.shake(3, 10)
            self.fails += 1
            # it does not tell you which one: only how many, the way a continuity tester would
            msg = self.args.get("fail_text") or self.args.get("fail", "검전 실패. 단락 흔적이 남았다. 선의 용도를 다시 대조한다.")
            self.strike(f"{msg} (불일치 {len(wrong)}회선)")
            return
        self.solve()

    def draw_body(self, surf):
        lx, rx = PANEL.x + 60, PANEL.right - 200
        gap = 50 if self.n <= 3 else 38
        ys = [PANEL.y + 56 + i * gap for i in range(self.n)]
        for i, (w, col) in enumerate(self.wires):
            rect = pygame.Rect(lx - 20, ys[i] - 12, 70, 24)
            if self.side == 0 and self.wi == i:
                ui.cursor_rect(surf, rect, self.t)
            pygame.draw.circle(surf, col, (lx + 30, ys[i]), 7)
            pygame.draw.circle(surf, (150, 150, 156), (lx + 30, ys[i]), 7, 1)
            lab_col = col if sum(col) > 260 else (150, 150, 156)
            if len(w) == 1:
                surf.blit(assets.text(w, "large", lab_col), (lx - 10, ys[i] - 9))
            else:
                t = assets.text(w, "bold", lab_col)
                surf.blit(t, (lx + 18 - t.get_width(), ys[i] - 7))
        for i, (tid, name) in enumerate(self.terms):
            rect = pygame.Rect(rx - 14, ys[i] - 12, 190, 24)
            if self.side == 1 and self.ti == i:
                ui.cursor_rect(surf, rect, self.t)
            pygame.draw.rect(surf, (150, 146, 136), (rx - 8, ys[i] - 5, 10, 10))
            surf.blit(assets.text(name, "body", ui.INK), (rx + 10, ys[i] - 7))
        for w, t in self.links.items():
            wi = [x[0] for x in self.wires].index(w)
            ti = [x[0] for x in self.terms].index(t)
            col = self.wires[wi][1]
            p0, p1 = (lx + 30, ys[wi]), (rx - 3, ys[ti])
            mid = ((p0[0] + p1[0]) // 2, (p0[1] + p1[1]) // 2 + 14)
            pts = [p0, mid, p1]
            pygame.draw.lines(surf, col, False, pts, 3)
        if self.holding:
            wi = [x[0] for x in self.wires].index(self.holding)
            p0 = (lx + 30, ys[wi])
            p1 = (rx - 3, ys[self.ti])
            pygame.draw.line(surf, self.wires[wi][1], p0, p1, 1)
        rect = pygame.Rect(lx - 20, ys[-1] + 30, 120, 24)
        if self.side == 0 and self.wi == self.n:
            ui.cursor_rect(surf, rect, self.t)
        surf.blit(assets.text("▶ 검전", "bold", ui.INK), (lx - 10, ys[-1] + 35))


# ----------------------------------------------------------------------
class Coolant(Puzzle):
    title = "냉각소 펌프와 차압 계기"

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.a = False
        self.b = False
        self.pump = 2
        self.trim = 1
        self.sel = 0
        self.disp_s = self.disp_r = 0.0
        self.say("공급(A)과 복귀(B) 분기를 열고, 펌프와 복귀 조절로 두 압력을 40–60kPa, 차이 8kPa 이하로 맞춘다.")

    def pressures(self):
        if not self.a:
            s = 34 + self.pump * 14
            r = 6 if self.b else 0
        elif not self.b:
            s = 30 + self.pump * 12
            r = 0
        else:
            s = 18 + self.pump * 9
            r = s - (22 - self.trim * 4)
        return max(0, s), max(0, r)

    def ok(self):
        s, r = self.pressures()
        return 40 <= s <= 60 and 40 <= r <= 60 and abs(s - r) <= 8

    def step(self):
        inp = self.inp
        n = 5
        mx, my = inp.mouse
        for i in range(n):
            if pygame.Rect(PANEL.x + 20, PANEL.y + 44 + i * 30, 240, 26).collidepoint(mx, my) and (inp.mouse_moved or inp.click):
                self.sel = i
        if inp.repeat("down"):
            self.sel = (self.sel + 1) % n
            audio.se("cursor", 0.4)
        elif inp.repeat("up"):
            self.sel = (self.sel - 1) % n
            audio.se("cursor", 0.4)
        d = 1 if inp.repeat("right") else -1 if inp.repeat("left") else 0
        if inp.triggered("ok"):
            inp.consume()
            if self.sel == 4:
                if self.ok():
                    self.solve()
                else:
                    audio.se("device_ng")
                    self.say("순환 검증 실패. 계기가 정상 범위를 벗어났다.", ui.RED)
                return
            d = 1
        if d:
            if self.sel == 0:
                self.a = not self.a
                audio.se("valve", 0.6)
            elif self.sel == 1:
                self.b = not self.b
                audio.se("valve", 0.6)
            elif self.sel == 2:
                self.pump = max(1, min(5, self.pump + d))
                audio.se("switch", 0.5)
            elif self.sel == 3:
                self.trim = max(1, min(5, self.trim + d))
                audio.se("switch", 0.5)
        s, r = self.pressures()
        self.disp_s += (s - self.disp_s) * 0.06
        self.disp_r += (r - self.disp_r) * 0.06

    def gauge(self, surf, cx, cy, val, label):
        r = 48
        pygame.draw.circle(surf, (210, 206, 194), (cx, cy), r)
        pygame.draw.circle(surf, (40, 40, 44), (cx, cy), r, 3)
        a0, a1 = math.radians(40 * 2.4 + 30), math.radians(60 * 2.4 + 30)
        for v in range(40, 61):
            ang = math.radians(210 - v * 2.4)
            pygame.draw.line(surf, (60, 150, 80), (cx + math.cos(ang) * (r - 4), cy - math.sin(ang) * (r - 4)),
                             (cx + math.cos(ang) * (r - 10), cy - math.sin(ang) * (r - 10)), 2)
        for v in range(0, 101, 20):
            ang = math.radians(210 - v * 2.4)
            pygame.draw.line(surf, (40, 40, 44), (cx + math.cos(ang) * (r - 4), cy - math.sin(ang) * (r - 4)),
                             (cx + math.cos(ang) * (r - 12), cy - math.sin(ang) * (r - 12)), 2)
        v = val + math.sin(self.t / 5 + cx) * 0.6
        ang = math.radians(210 - v * 2.4)
        pygame.draw.line(surf, (190, 30, 24), (cx, cy), (cx + math.cos(ang) * (r - 8), cy - math.sin(ang) * (r - 8)), 2)
        pygame.draw.circle(surf, (30, 30, 34), (cx, cy), 4)
        t = assets.text(f"{label} {val:4.0f}", "small", ui.INK)
        surf.blit(t, (cx - t.get_width() // 2, cy + r + 4))

    def draw_body(self, surf):
        x0, y0 = PANEL.x + 20, PANEL.y + 44
        rows = [("A 공급 분기", "열림" if self.a else "닫힘"), ("B 복귀 분기", "열림" if self.b else "닫힘"),
                ("펌프 단계", "■" * self.pump + "□" * (5 - self.pump)), ("복귀 미세조절", "■" * self.trim + "□" * (5 - self.trim)),
                ("▶ 순환 검증", "")]
        for i, (name, val) in enumerate(rows):
            rect = pygame.Rect(x0, y0 + i * 30, 240, 26)
            if i == self.sel:
                ui.cursor_rect(surf, rect, self.t)
            surf.blit(assets.text(name, "bold" if i == 4 else "body", ui.INK), (x0 + 8, y0 + i * 30 + 6))
            surf.blit(assets.text(val, "body", ui.AMBER), (x0 + 140, y0 + i * 30 + 6))
        self.gauge(surf, PANEL.right - 170, PANEL.y + 110, self.disp_s, "공급")
        self.gauge(surf, PANEL.right - 60, PANEL.y + 110, self.disp_r, "복귀")
        diff = abs(self.disp_s - self.disp_r)
        t = assets.text(f"차압 {diff:4.1f} kPa", "body", GREEN if diff <= 8 and self.disp_r > 1 else ui.RED)
        surf.blit(t, (PANEL.right - 115 - t.get_width() // 2, PANEL.y + 190))


# ----------------------------------------------------------------------
class Sluice(Puzzle):
    """Drain all five channels. Each lever flips several sluice gates at once (lights-out)."""
    title = "수문 제어반"
    LEVERS = [("A", (0, 1)), ("B", (1, 2)), ("C", (2, 3, 4)), ("D", (0, 4))]

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.water = [1, 1, 1, 1, 1]
        self.level = [1.0] * 5
        self.pulled = [False] * 4
        self.sel = 0
        self.say("레버를 당기면 표시된 수로들의 수문이 함께 뒤집힌다. 다섯 수로를 모두 비운다.")

    def lever_rect(self, i):
        return pygame.Rect(PANEL.x + 40 + i * 112, PANEL.y + 176, 84, 70)

    def step(self):
        inp = self.inp
        for k in range(5):
            goal = 1.0 if self.water[k] else 0.0
            self.level[k] += (goal - self.level[k]) * 0.12
        mx, my = inp.mouse
        for i in range(4):
            if self.lever_rect(i).collidepoint(mx, my) and (inp.mouse_moved or inp.click):
                self.sel = i
        if inp.repeat("right"):
            self.sel = (self.sel + 1) % 4
            audio.se("cursor", 0.4)
        elif inp.repeat("left"):
            self.sel = (self.sel - 1) % 4
            audio.se("cursor", 0.4)
        elif inp.triggered("ok"):
            inp.consume()
            self.pull(self.sel)

    def pull(self, i):
        self.pulled[i] = not self.pulled[i]
        for k in self.LEVERS[i][1]:
            self.water[k] ^= 1
        audio.se("switch", 0.8)
        audio.se("valve", 0.5)
        if not any(self.water):
            self.say("다섯 수로 모두 배수 확인. 펌프가 돈다.", GREEN)
            self.solve()
        else:
            left = sum(self.water)
            self.say(f"아직 물이 찬 수로 {left}개.", ui.INK)

    def draw_body(self, surf):
        # five channels as tanks
        x0, y0 = PANEL.x + 30, PANEL.y + 44
        for k in range(5):
            r = pygame.Rect(x0 + k * 90, y0, 70, 104)
            pygame.draw.rect(surf, (12, 16, 18), r)
            lv = self.level[k]
            h = int((r.h - 6) * (0.08 + 0.92 * lv))
            wr = pygame.Rect(r.x + 3, r.bottom - 3 - h, r.w - 6, h)
            pygame.draw.rect(surf, (26, 70, 84), wr)
            for i in range(0, wr.w, 6):          # surface ripples
                yy = wr.y + int(1.5 * math.sin((self.t + i * 3) / 9 + k))
                pygame.draw.line(surf, (90, 160, 170), (wr.x + i, yy), (wr.x + i + 3, yy))
            pygame.draw.rect(surf, (80, 86, 90), r, 1)
            lab = assets.text(f"{k + 1}번 수로", "small", ui.INK if self.water[k] else GREEN)
            surf.blit(lab, (r.centerx - lab.get_width() // 2, r.bottom + 4))
            st = assets.text("침수" if self.water[k] else "배수", "small", (200, 120, 90) if self.water[k] else GREEN)
            surf.blit(st, (r.centerx - st.get_width() // 2, r.y + 4))
        # levers
        for i, (name, chans) in enumerate(self.LEVERS):
            r = self.lever_rect(i)
            active = i == self.sel
            pygame.draw.rect(surf, (40, 44, 48) if active else (26, 28, 32), r)
            pygame.draw.rect(surf, ui.AMBER if active else (70, 74, 78), r, 1)
            slot = pygame.Rect(r.x + 10, r.y + 10, 8, 46)
            pygame.draw.rect(surf, (10, 10, 12), slot)
            ky = slot.y + (36 if self.pulled[i] else 2)
            pygame.draw.rect(surf, (200, 60, 46), (slot.x - 4, ky, 16, 8))
            surf.blit(assets.text(f"레버 {name}", "bold", ui.INK), (r.x + 26, r.y + 10))
            surf.blit(assets.text("·".join(str(c + 1) for c in chans), "small", ui.DIM), (r.x + 26, r.y + 30))
            surf.blit(assets.text("당김" if self.pulled[i] else "", "small", ui.AMBER), (r.x + 26, r.y + 46))


# ----------------------------------------------------------------------
class Comms(Puzzle):
    """송수신 대조기: mark every received call as 07 himself or 'signal' (an 11-second-early copy / a call made
    after he died). Feedback is only the number of mismatches - the rules are on the comms room wall."""
    title = "송수신 대조기"
    STATES = (None, "src", "sig")

    def __init__(self, app, world, args):
        super().__init__(app, world, args)
        self.rows = [dict(r) for r in args["rows"]]
        for r in self.rows:
            r["mark"] = None
        self.sel = 0
        self.fails = 0
        self.say(args.get("hint", "기록마다 07 본인인지 신호인지 표시하고 대조를 실행한다. 대조 원칙은 통신실 벽 안내문에 있다."))

    def step(self):
        inp = self.inp
        n = len(self.rows) + 1
        mx, my = inp.mouse
        for i in range(n):
            if self.row_rect(i).collidepoint(mx, my) and (inp.mouse_moved or inp.click):
                self.sel = i
        if inp.repeat("down"):
            self.sel = (self.sel + 1) % n
            audio.se("cursor", 0.4)
        elif inp.repeat("up"):
            self.sel = (self.sel - 1) % n
            audio.se("cursor", 0.4)
        d = 1 if inp.repeat("right") else -1 if inp.repeat("left") else 0
        if inp.triggered("ok"):
            inp.consume()
            if self.sel == len(self.rows):
                self.check()
                return
            d = 1
        if d and self.sel < len(self.rows):
            r = self.rows[self.sel]
            i = self.STATES.index(r["mark"])
            r["mark"] = self.STATES[(i + d) % 3]
            audio.se("switch", 0.5)
            if r["mark"]:
                audio.se("radio", 0.25)

    def check(self):
        if any(r["mark"] is None for r in self.rows):
            audio.se("device_ng")
            self.say("판정하지 않은 기록이 있다.", ui.RED)
            return
        wrong = sum(1 for r in self.rows if r["mark"] != r["ans"])
        if wrong:
            self.fails += 1
            audio.se("error")
            self.world.screen.glitch(8, 0.4)
            extra = ""
            if self.fails >= 3:
                extra = " 같은 문장이 두 번 들어온 곳을 본다. 그리고 07이 죽은 시각."
            self.strike(f"대조 불일치 {wrong}건.{extra}")
            return
        self.solve()

    def row_rect(self, i):
        return pygame.Rect(PANEL.x + 14, PANEL.y + 36 + i * 27, 300, 24)

    @staticmethod
    def secs(ts):
        h, mi, se_ = (int(x) for x in ts.split(":"))
        return h * 3600 + mi * 60 + se_

    def draw_body(self, surf):
        for i, r in enumerate(self.rows):
            rect = self.row_rect(i)
            if i == self.sel:
                ui.cursor_rect(surf, rect, self.t)
            surf.blit(assets.text(r["t"], "small", ui.AMBER), (rect.x + 6, rect.y + 6))
            txt = r["text"] if len(r["text"]) <= 15 else r["text"][:14] + "…"
            surf.blit(assets.text(f"«{txt}»", "small", ui.INK), (rect.x + 66, rect.y + 6))
            m = r["mark"]
            lab, col = {None: ("미판정", (90, 90, 96)), "src": ("07 본인", GREEN), "sig": ("신호", ui.RED)}[m]
            tag = pygame.Rect(rect.right - 58, rect.y + 4, 54, 16)
            pygame.draw.rect(surf, (18, 18, 22), tag)
            pygame.draw.rect(surf, col, tag, 1)
            t = assets.text(lab, "small", col)
            surf.blit(t, (tag.centerx - t.get_width() // 2, tag.y + 2))
        rect = self.row_rect(len(self.rows))
        if self.sel == len(self.rows):
            ui.cursor_rect(surf, rect, self.t)
        surf.blit(assets.text("▶ 대조 실행", "bold", ui.INK), (rect.x + 8, rect.y + 5))
        # timeline: where each call falls (the 02:16 minute magnified)
        tl = pygame.Rect(PANEL.right - 168, PANEL.y + 40, 150, 200)
        pygame.draw.rect(surf, (8, 12, 14), tl)
        pygame.draw.rect(surf, (60, 70, 66), tl, 1)
        surf.blit(assets.text("02:16 구간", "small", ui.DIM), (tl.x + 6, tl.y + 4))
        lo, hi = self.secs("02:16:00"), self.secs("02:16:50")
        top, bot = tl.y + 42, tl.bottom - 30
        for k in range(0, 51, 10):
            yy = top + (bot - top) * k / 50
            pygame.draw.line(surf, (24, 40, 36), (tl.x + 4, yy), (tl.right - 4, yy))
            surf.blit(assets.text(f":{k:02d}", "small", (70, 90, 84)), (tl.x + 6, yy - 6))
        before = after = 0
        for i, r in enumerate(self.rows):
            sv = self.secs(r["t"])
            col = {None: (150, 150, 140), "src": GREEN, "sig": ui.RED}[r["mark"]]
            rad = 5 if i == self.sel else 3
            if lo <= sv <= hi:
                yy = top + (bot - top) * (sv - lo) / (hi - lo)
                x = tl.x + 64 + (i % 2) * 40
                pygame.draw.line(surf, col, (tl.x + 36, yy), (x, yy))
                pygame.draw.circle(surf, col, (x, int(yy)), rad)
            elif sv < lo:
                pygame.draw.circle(surf, col, (tl.x + 70 + before * 14, tl.y + 28), rad)
                before += 1
            else:
                pygame.draw.circle(surf, col, (tl.x + 70 + after * 14, tl.bottom - 14), rad)
                after += 1
        surf.blit(assets.text("이전", "small", (70, 90, 84)), (tl.x + 36, tl.y + 22))
        surf.blit(assets.text("이후", "small", (70, 90, 84)), (tl.x + 36, tl.bottom - 20))
        if self.sel < len(self.rows):
            full = self.rows[self.sel]["text"]
            surf.blit(assets.text(full, "small", ui.DIM), (PANEL.x + 14, PANEL.bottom - 50))


PUZZLES = {"keypad": Keypad, "breakers": Breakers, "bleed": Bleed, "signal": Signal, "wiring": Wiring, "coolant": Coolant, "sluice": Sluice,
           "comms": Comms}


def make_puzzle(app, world, kind, args):
    return PUZZLES[kind](app, world, args)
