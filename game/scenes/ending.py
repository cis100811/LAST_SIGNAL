"""Ending sequence.

intro (scene fades up under letterbox) -> pages (typewritten narration over a slowly panning, layered dawn
illustration, weather particles, per-page sound/light beats) -> card (glitched title, the final line, a record of
this run) -> credits (over the darkened scene) -> sting (a short post-credits beat that differs by ending and by
whether I kept to the recording or broke away from it) -> title.
"""
from __future__ import annotations

import math
import random

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

W, H = config.SCREEN_W, config.SCREEN_H
PAN = 120                      # layer images are 760 wide: 120px of travel

# per-ending staging: parallax layers, weather, beats on given pages (index into pages)
STAGE = {
    "escape": {"layers": [("sky", 0.30), ("far", 0.50), ("mid", 0.80), ("near", 1.0)], "weather": "dust",
               "birds": True, "beats": {2: "radio"}},
    "shutdown": {"layers": [("sky", 0.30), ("far", 0.50), ("mid", 0.80), ("near", 1.0)], "weather": "ash",
                 "birds": False, "beats": {1: "fade_glow"}},
    "witness": {"layers": [("sky", 0.30), ("far", 0.50), ("mid", 0.80), ("near", 1.0)], "weather": "motes",
                "birds": True, "ghost": True, "beats": {0: "radio", 1: "static"}},
}

STING = {
    ("escape", False): [("radio", "무전기", "«통제실, 들립니까?»"),
                        ("text", "", "…나는 아직 아무 말도 하지 않았다."),
                        ("count", "", "다음 신호까지  {n}")],
    ("escape", True): [("text", "나", "«…들려?»"),
                       ("count", "", "+{u}초"),
                       ("radio", "무전기", "«…들려?»"),
                       ("text", "", "이번에는, 무전기가 나를 따라왔다.")],
    ("shutdown", False): [("type", "", "수신 대기 중…"), ("type", "", "신호 없음."), ("text", "", "")],
    ("shutdown", True): [("type", "", "수신 대기 중…"), ("type", "", "신호 없음."),
                         ("type", "", "마지막 입력 — 정비 07 (직접 입력)")],
    ("witness", False): [("type", "", "조사 기록 #0216 · 녹음 재생"),
                         ("type", "", "02:16:19  «통제실, 들립니까?»"),
                         ("type", "", "02:16:19 – 02:16:30  (무음 11초)"),
                         ("type", "", "08:41:07  «…들려요. 이제 들려요.»")],
    ("witness", True): [("type", "", "조사 기록 #0216 · 녹음 재생"),
                        ("type", "", "02:16:19  «통제실, 들립니까?»"),
                        ("type", "", "02:16:19 – 02:16:30  (무음 11초)"),
                        ("type", "", "08:41:07  «제 말이 먼저예요. 이번에는.»")],
}


def _fmt_time(sec):
    sec = int(sec)
    return f"{sec // 3600:d}:{sec // 60 % 60:02d}:{sec % 60:02d}"


class EndingScene(Scene):
    mouse_click_ok = True

    def __init__(self, app, world, eid):
        super().__init__(app)
        self.world = world
        self.eid = eid
        self.data = dict(assets.load_json("db/endings.json")[eid])
        st = world.state if world is not None else None
        # did I keep to the recording, or did I break away from it? (선행 신호를 벗어난 횟수)
        self.dev = int(st.var("dev")) if st is not None else 0
        self.deviated = self.dev >= 2 and "deviated" in self.data
        if self.deviated:
            self.data.update(self.data["deviated"])
        self.pages = self.data["pages"]
        self.stage = STAGE.get(eid, STAGE["escape"])
        self.layers = []
        for name, k in self.stage["layers"]:
            key = f"pictures/end_{eid}_{name}"
            if assets.has_image(key):
                self.layers.append((assets.image(key), k))
        self.glow = assets.image(f"pictures/end_{eid}_glow") if assets.has_image(f"pictures/end_{eid}_glow") else None
        self.ghost = (assets.image(f"pictures/end_{eid}_ghost")
                      if self.stage.get("ghost") and assets.has_image(f"pictures/end_{eid}_ghost") else None)
        # the record of this run
        docs_total = len(assets.load_json("db/documents.json"))
        from .title import endings_seen, mark_ending
        mark_ending(eid)
        self.record = [
            ("플레이 시간", _fmt_time(st.playtime) if st else "-"),
            ("사망", f"{st.deaths}회" if st else "-"),
            ("작동한 덫", f"{int(st.var('traps_hit'))}회" if st else "-"),
            ("기록 이탈", f"{min(self.dev, 3)} / 3"),
            ("수집한 기록", f"{len(st.documents) if st else 0} / {docs_total}"),
            ("발견한 결말", f"{len(endings_seen())} / 3"),
        ]
        self.credits = assets.load_json("db/credits.json")
        self.sting = STING.get((eid, self.deviated), [])
        self.page = 0
        self.t = 0
        self.gt = 0
        self.typed = 0.0
        self.phase = "intro"
        self.scroll = 0.0
        self.sting_i = 0
        self.flash = 0
        self.glitch = 0
        self.glow_k = 1.0
        self.parts = []
        self.birds = []
        audio.bgm(self.data.get("bgm"), 2500)
        audio.bgs(self.data.get("bgs"), 2500, 0.8)
        audio.loop("heartbeat", None)
        audio.loop("radio_near", None)

    # ------------------------------------------------------------------
    def _beat(self, page):
        b = self.stage.get("beats", {}).get(page)
        if b == "radio":
            audio.se("static", 0.5)
            audio.se("foresee", 0.5)
            self.glitch = 16
        elif b == "static":
            audio.se("static_heavy", 0.4)
            self.glitch = 10
        elif b == "fade_glow":
            audio.se("beep", 0.4)

    def _cur_text(self):
        if self.phase == "pages":
            return self.pages[self.page]
        return ""

    def update(self):
        self.t += 1
        self.gt += 1
        if self.flash:
            self.flash -= 1
        if self.glitch:
            self.glitch -= 1
        self._update_particles()
        inp = self.inp
        if self.phase == "intro":
            if self.t > 150 or (self.t > 30 and inp.triggered("ok")):
                inp.consume()
                self.phase, self.t, self.typed = "pages", 0, 0
                self._beat(0)
        elif self.phase == "pages":
            full = len(self._cur_text())
            self.typed = min(full, self.typed + (0.55 if self.t > 20 else 0))
            if inp.triggered("ok") and self.t > 12:
                inp.consume()
                if self.typed < full:
                    self.typed = full
                else:
                    self.page += 1
                    self.t, self.typed = 0, 0
                    if self.page >= len(self.pages):
                        self.phase = "card"
                        self.flash = 24
                        self.glitch = 30
                        audio.se("ending_hit", 0.9)
                    else:
                        self._beat(self.page)
        elif self.phase == "card":
            if (self.t > 200 and inp.triggered("ok")) or self.t > 900:
                inp.consume()
                self.phase, self.t = "credits", 0
        elif self.phase == "credits":
            speed = 1.8 if inp.pressed("ok") else 0.42
            self.scroll += speed
            if self.scroll > len(self.credits) * 22 + H + 40 or inp.triggered("cancel"):
                inp.consume()
                self.phase, self.t, self.sting_i = "sting", 0, 0
                audio.bgm(None, 2500)
                audio.bgs(None, 2500)
        elif self.phase == "sting":
            if self.sting_i < len(self.sting):
                kind = self.sting[self.sting_i][0]
                dur = {"radio": 200, "count": 150, "type": 120, "text": 170}[kind]
                if self.t == 40:
                    if kind == "radio":
                        audio.se("static_heavy", 0.6)
                        audio.voice("p_hear" if self.eid != "escape" or not self.deviated else None)
                        self.glitch = 18
                    elif kind == "type":
                        audio.se("beep", 0.3)
                if self.t > dur or (self.t > 50 and inp.triggered("ok")):
                    inp.consume()
                    self.sting_i += 1
                    self.t = 0
            elif self.t > 160 or inp.triggered("ok"):
                self.phase, self.t = "out", 0
        elif self.phase == "out":
            if self.t > 90:
                from .title import TitleScene
                self.app.replace(TitleScene(self.app))

    def _update_particles(self):
        w = self.stage.get("weather")
        if w and len(self.parts) < 70 and random.random() < 0.6:
            if w == "ash":
                self.parts.append([random.uniform(-20, W), -4, random.uniform(0.1, 0.5), random.uniform(0.35, 0.9),
                                   random.choice((1, 1, 2)), random.randint(150, 210)])
            else:
                self.parts.append([random.uniform(0, W), random.uniform(60, H), random.uniform(-0.15, 0.15),
                                   random.uniform(-0.2, -0.05), 1, random.randint(90, 200)])
        for p in self.parts:
            p[0] += p[2] + (math.sin((self.gt + p[5]) / 40) * 0.15 if w != "ash" else 0)
            p[1] += p[3]
        self.parts = [p for p in self.parts if -30 < p[1] < H + 10 and -30 < p[0] < W + 30]
        if self.stage.get("birds") and self.phase in ("intro", "pages") and random.random() < 0.004 and len(self.birds) < 4:
            y = random.uniform(40, 120)
            for i in range(random.randint(2, 5)):
                self.birds.append([-10 - i * 14 - random.uniform(0, 8), y + random.uniform(-8, 8), random.uniform(0.6, 0.9)])
        for b in self.birds:
            b[0] += b[2]
        self.birds = [b for b in self.birds if b[0] < W + 20]

    # ------------------------------------------------------------------
    def draw(self, surf):
        surf.fill((3, 3, 4))
        dim = {"intro": 1.0, "pages": 1.0, "card": 0.45, "credits": 0.32, "sting": 0.0, "out": 0.0}[self.phase]
        if self.phase == "intro":
            dim = min(1.0, self.t / 120)
        if dim > 0:
            self._draw_scene(surf, dim)
        if self.phase in ("intro", "pages"):
            self._draw_letterbox(surf)
        if self.phase == "pages":
            self._draw_page(surf)
        elif self.phase == "card":
            self._draw_card(surf)
        elif self.phase == "credits":
            self._draw_credits(surf)
        elif self.phase == "sting":
            self._draw_sting(surf)
        if self.glitch:
            self._apply_glitch(surf)
        surf.blit(assets.image("ui/vignette"), (0, 0))
        if self.flash:
            ov = pygame.Surface((W, H))
            ov.fill((255, 255, 255))
            ov.set_alpha(int(180 * self.flash / 24))
            surf.blit(ov, (0, 0))
        if self.phase == "out":
            ov = pygame.Surface((W, H))
            ov.set_alpha(int(255 * min(1, self.t / 80)))
            surf.blit(ov, (0, 0))

    def _pan(self):
        k = min(1.0, self.gt / (60 * 75))
        return 0.5 - 0.5 * math.cos(k * math.pi)

    def _draw_scene(self, surf, dim):
        p = self._pan()
        zoom_y = int(6 * (1 - p))
        scene = pygame.Surface((W, H))
        for img, k in self.layers:
            scene.blit(img, (-int(PAN * k * p), -zoom_y * k))
            if k == 0.5:
                for b in self.birds:                       # birds fly between the far ridge and the lot
                    flap = 1 if (self.gt // 8 + int(b[0])) % 2 else -1
                    x, y = int(b[0]), int(b[1])
                    pygame.draw.line(scene, (20, 18, 24), (x - 3, y + flap), (x, y))
                    pygame.draw.line(scene, (20, 18, 24), (x, y), (x + 3, y + flap))
        if self.ghost is not None:
            # where I stood a moment ago: fades over the narration
            prog = (self.page + (self.t / 300 if self.phase == "pages" else 0)) / max(1, len(self.pages))
            if self.phase == "intro":
                prog = 0
            a = max(0, 1 - prog * 1.1) if self.phase in ("intro", "pages") else 0
            if a > 0.02:
                g = self.ghost.copy()
                g.set_alpha(int(255 * a * (0.75 + 0.25 * math.sin(self.gt / 5))))
                jit = random.randint(-2, 2) if random.random() < 0.2 else 0
                scene.blit(g, (-int(PAN * p) + jit, -zoom_y))
        if self.glow is not None:
            k = self._glow_level()
            if k > 0.02:
                g = self.glow.copy()
                g.fill((int(255 * k),) * 3, special_flags=pygame.BLEND_RGB_MULT)
                scene.blit(g, (-int(PAN * p), -zoom_y), special_flags=pygame.BLEND_RGB_ADD)
        for x, y, _, _, s, a in self.parts:
            col = (220, 220, 224) if self.stage.get("weather") == "ash" else (255, 230, 190)
            pa = pygame.Surface((s, s))
            pa.fill(col)
            pa.set_alpha(a if self.stage.get("weather") == "ash" else a // 2)
            scene.blit(pa, (int(x), int(y)))
        if dim < 1:
            scene.fill((int(255 * dim),) * 3, special_flags=pygame.BLEND_RGB_MULT)
        surf.blit(scene, (0, 0))

    def _glow_level(self):
        if self.eid == "escape":
            # the radio on my hip blinks on the recording's 11-second beat - unless I broke away from it
            if self.deviated:
                return 0.55
            ph = (self.gt % 660) / 660
            return 0.45 + (0.55 if ph < 0.04 else 0)
        if self.eid == "witness":
            return 0.6 + 0.4 * (1 if (self.gt // 14) % 2 else 0)
        return 0.0

    def _draw_letterbox(self, surf):
        h = int(20 * min(1.0, self.gt / 60))
        pygame.draw.rect(surf, (0, 0, 0), (0, 0, W, h))
        pygame.draw.rect(surf, (0, 0, 0), (0, H - h, W, h))

    def _draw_page(self, surf):
        # a soft dark band behind the narration
        # narration sits in the sky, above the scene, so the subject below stays visible
        grad = pygame.Surface((W, 110), pygame.SRCALPHA)
        for y in range(110):
            pygame.draw.line(grad, (0, 0, 0, int(190 * (1 - y / 110) ** 1.3)), (0, y), (W, y))
        surf.blit(grad, (0, 0))
        text = self._cur_text()
        shown = text[: int(self.typed)]
        lines = []
        for para in shown.split(chr(10)):
            lines += ui.wrap_plain(para, 460) if para else [""]
        y = 42
        for i, ln in enumerate(lines):
            t = assets.text(ln, "body", ui.INK)
            sh = assets.text(ln, "body", (0, 0, 0))
            surf.blit(sh, ((W - t.get_width()) // 2 + 1, y + i * 18 + 1))
            surf.blit(t, ((W - t.get_width()) // 2, y + i * 18))
        # page dots + prompt
        n = len(self.pages)
        for i in range(n):
            col = ui.INK if i == self.page else (70, 70, 76)
            pygame.draw.rect(surf, col, (W // 2 - n * 6 + i * 12, H - 18, 6, 2))
        if self.typed >= len(text) and (self.gt // 20) % 2:
            pts = [(W - 26, H - 20), (W - 18, H - 20), (W - 22, H - 15)]
            pygame.draw.polygon(surf, ui.DIM, pts)

    def _draw_card(self, surf):
        t = self.t
        lab = assets.text(self.data["label"], "small", (190, 70, 60))
        k = min(1.0, t / 40)
        lab.set_alpha(int(255 * k))
        surf.blit(lab, ((W - lab.get_width()) // 2, 70))
        title = self.data["title"]
        ttl = assets.text(title, "large", ui.INK, size=28)
        tx, ty = (W - ttl.get_width()) // 2, 88
        if t < 40:
            # glitch-in: RGB split and slices settling
            for col, off in (((255, 40, 40), 6 - t // 7), ((60, 220, 255), -(6 - t // 7))):
                c = ttl.copy()
                c.fill((*col, 255), special_flags=pygame.BLEND_RGBA_MULT)
                c.set_alpha(140)
                surf.blit(c, (tx + off + random.randint(-2, 2), ty))
            if random.random() < 0.6:
                surf.blit(ttl, (tx + random.randint(-5, 5), ty), pygame.Rect(0, 0, ttl.get_width(), ttl.get_height() // 2))
        else:
            surf.blit(ttl, (tx, ty))
        lw = int(150 * min(1, max(0, (t - 30) / 40)))
        pygame.draw.line(surf, (150, 52, 48), (W // 2 - lw, 132), (W // 2 + lw, 132))
        fin = assets.text(self.data["final"], "body", (210, 208, 200))
        fin.set_alpha(int(255 * min(1, max(0, (t - 60) / 50))))
        surf.blit(fin, ((W - fin.get_width()) // 2, 142))
        cons = assets.text(self.data["consequence"], "small", (140, 140, 146))
        cons.set_alpha(int(255 * min(1, max(0, (t - 90) / 50))))
        surf.blit(cons, ((W - cons.get_width()) // 2, 162))
        # record of this run
        if t > 120:
            box = ui.window(260, 22 + len(self.record) * 15, "future" if self.deviated else "normal", alpha=190).copy()
            ka = min(1, (t - 120) / 40)
            box.set_alpha(int(255 * ka))
            bx, by = (W - 260) // 2, 190
            surf.blit(box, (bx, by))
            hd = assets.text("이번 기록", "small", ui.AMBER)
            hd.set_alpha(int(255 * ka))
            surf.blit(hd, (bx + 10, by + 5))
            for i, (k_, v) in enumerate(self.record):
                if t < 140 + i * 14:
                    continue
                a = assets.text(k_, "small", ui.DIM)
                b = assets.text(v, "small", ui.INK)
                surf.blit(a, (bx + 14, by + 20 + i * 15))
                surf.blit(b, (bx + 246 - b.get_width(), by + 20 + i * 15))
            if t > 140 + len(self.record) * 14 + 20:
                stamp = "기록 이탈 — 신호보다 먼저" if self.deviated else "기록대로 — 11초 늦게"
                col = (120, 228, 206) if self.deviated else (210, 90, 70)
                s = assets.text(stamp, "bold", col)
                sk = min(1.0, (t - (160 + len(self.record) * 14)) / 12)
                sc = pygame.transform.rotozoom(s, -4, 1.6 - 0.6 * sk)
                sc.set_alpha(int(255 * sk))
                surf.blit(sc, (bx + 260 - sc.get_width() + 20, by + 22 + len(self.record) * 15 - 4))
        if t > 200 and (self.gt // 24) % 2:
            p = assets.text("Z · 계속", "small", (110, 110, 116))
            surf.blit(p, (W - p.get_width() - 12, H - 18))

    def _draw_credits(self, surf):
        y0 = H - self.scroll
        for i, (kind, text) in enumerate(self.credits):
            y = y0 + i * 22
            if -20 < y < H:
                col = ui.AMBER if kind == "h" else ui.INK if kind == "n" else ui.DIM
                t = assets.text(text, "bold" if kind == "h" else "body", col)
                edge = min(1, y / 60, (H - y) / 60)
                t.set_alpha(int(255 * max(0, edge)))
                surf.blit(t, ((W - t.get_width()) // 2, int(y)))

    def _draw_sting(self, surf):
        y = H // 2 - len(self.sting) * 12
        for i in range(min(self.sting_i + 1, len(self.sting))):
            kind, who, text = self.sting[i]
            if not text:
                continue
            cur = i == self.sting_i
            t = self.t if cur else 999
            if kind == "type":
                shown = text[: max(0, (t - 10) // 2)]
                s = assets.text(shown + ("_" if cur and (self.gt // 15) % 2 else ""), "body", (150, 230, 200))
                surf.blit(s, (W // 2 - 150, y + i * 24))
                continue
            a = min(1.0, max(0, (t - 10) / 40))
            if kind == "count":
                col = (120, 228, 206)
                tt = min(t, 140)
                s = assets.text(text.replace("{n}", str(max(0, 11 - tt // 12))).replace("{u}", str(min(11, tt // 12))),
                                "small", col)
            elif kind == "radio":
                col = (120, 228, 206)
                s = assets.text(f"{who}  {text}", "body", col)
                if cur and random.random() < 0.2:
                    a *= 0.5
            else:
                col = ui.INK if who else ui.DIM
                s = assets.text(f"{who}  {text}" if who else text, "body", col)
            s.set_alpha(int(255 * a))
            surf.blit(s, ((W - s.get_width()) // 2, y + i * 24))

    def _apply_glitch(self, surf):
        copy = surf.copy()
        for _ in range(4):
            y = random.randrange(0, H)
            h = random.randint(2, 12)
            surf.blit(copy, (random.randint(-14, 14), y), pygame.Rect(0, y, W, h))
        red = copy.copy()
        red.fill((255, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
        red.set_alpha(70)
        surf.blit(red, (3, 0))
