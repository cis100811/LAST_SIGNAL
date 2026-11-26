"""Title screen, new game / continue, opening prologue."""
from __future__ import annotations

import json
import math
import random

import pygame

from engine import assets, audio, config, settings, ui
from engine.app import Scene
from engine.state import GameState, latest_slot, read_save

from .common import ListMenu, SettingsPanel

W, H = config.SCREEN_W, config.SCREEN_H


def endings_seen() -> list:
    p = config.user_dir() / "endings.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def mark_ending(eid):
    seen = endings_seen()
    if eid not in seen:
        seen.append(eid)
        (config.user_dir() / "endings.json").write_text(json.dumps(seen), encoding="utf-8")


def new_state() -> GameState:
    start = assets.load_json("db/system.json")["start"]
    st = GameState(map_id=start["map"], x=start["x"], y=start["y"], direction=start.get("dir", 2))
    return st


def start_game(app, state: GameState | None = None, skip_opening=False):
    from ..world import World
    audio.bgm(None, 400)
    if state is None:
        state = new_state()
    world = World(app, state)
    world.load_map(state.map_id, state.x, state.y, state.direction)
    if state.playtime == 0:
        world.checkpoint_save()
    else:
        import copy
        world.checkpoint = copy.deepcopy(state.to_dict())
    world.screen.fade = 1.0
    world.run_common([{"op": "fade_in", "frames": 50}])
    app.replace(world)


class TitleScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.t = 0
        has_save = latest_slot() is not None
        self.items = [("new", "처음부터"), ("continue", "이어하기"), ("load", "불러오기"), ("controls", "조작법"),
                      ("settings", "설정"), ("quit", "종료")]
        self.menu = ListMenu(self.items, W // 2 - 60, 232, 120, 19,
                             enabled=lambda i: has_save or self.items[i][0] not in ("continue", "load"))
        if has_save:
            self.menu.index = 1
        self.settings = None
        self.fade = 1.0
        self.leaving = None
        self.seen = endings_seen()
        audio.bgm("title", 1500)
        audio.bgs("hum", 1500, 0.5)
        self.glitch = 0

    def update(self):
        self.t += 1
        if self.leaving:
            self.fade = min(1.0, self.fade + 0.04)
            if self.fade >= 1:
                k = self.leaving
                self.leaving = None
                if k == "new":
                    audio.bgs(None, 300)
                    start_game(self.app)
                elif k == "continue":
                    s = latest_slot()
                    info = read_save(s) if s is not None else None
                    if info:
                        audio.bgs(None, 300)
                        start_game(self.app, info[1])
            return
        self.fade = max(0.0, self.fade - 0.02)
        if random.random() < 0.006:
            self.glitch = random.randint(4, 14)
        if self.glitch:
            self.glitch -= 1
        if self.settings:
            if self.settings.update(self.inp) == "back":
                self.settings = None
            return
        if self.t < 40:
            return
        r = self.menu.update(self.inp)
        if r == "ok":
            k = self.items[self.menu.index][0]
            if k in ("new", "continue"):
                self.leaving = k
                audio.se("title_reveal", 0.8)
                audio.bgm(None, 1200)
            elif k == "load":
                from .saveload import SaveLoadScene
                self.app.push(SaveLoadScene(self.app, "load"))
            elif k == "settings":
                self.settings = SettingsPanel(self.app, W // 2 - 190, 70, 380)
            elif k == "controls":
                from .controls import ControlsScene
                self.app.push(ControlsScene(self.app))
            elif k == "quit":
                self.app.running = False

    def draw(self, surf):
        bg = assets.image("pictures/title_bg")
        surf.blit(bg, (0, 0))
        # breathing light at the corridor end
        k = 0.5 + 0.5 * math.sin(self.t / 50)
        if random.random() < 0.03:
            k *= 0.2
        glow = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.ellipse(glow, (255, 230, 190, int(26 * k)), (W // 2 - 80, H // 2 - 12, 160, 40))
        surf.blit(glow, (0, 0))
        # the static man at the end of the corridor: where its head should be, live snow boils
        hx, hy = W // 2 + 1, H // 2 - 10 + 18 - 58
        snow = pygame.Surface((14, 16))
        for yy in range(16):
            for xx in range(14):
                dx, dy = (xx - 6.5) / 6.5, (yy - 7.5) / 7.5
                if dx * dx + dy * dy <= 1 + random.uniform(-0.15, 0.1):
                    v = random.randint(30, 200) * (0.55 if yy % 2 else 1)
                    snow.set_at((xx, yy), (int(v), int(v), int(v + 10)))
        snow.set_colorkey((0, 0, 0))
        if random.random() < 0.015:
            hx += random.choice((-2, 2))
        surf.blit(snow, (hx - 7, hy - 8), special_flags=pygame.BLEND_RGB_ADD)
        if (self.t // 40) % 9 == 0 and random.random() < 0.5:
            pygame.draw.circle(surf, (255, 50, 30), (hx, hy), 1)
        if self.settings:
            ov = pygame.Surface((W, H), pygame.SRCALPHA)
            ov.fill((0, 0, 0, 200))
            surf.blit(ov, (0, 0))
            surf.blit(ui.window(400, 260), (W // 2 - 200, 60))
            self.settings.draw(surf)
        else:
            self._logo(surf)
            box = ui.window(150, 122, alpha=180)
            surf.blit(box, (W // 2 - 75, 226))
            self.menu.draw(surf, lambda it: it[1])
            if self.seen:
                names = {"escape": "잔향", "shutdown": "침묵", "witness": "마지막 증언"}
                txt = "본 결말: " + " · ".join(names.get(e, e) for e in self.seen)
                t = assets.text(txt, "small", ui.DIM)
                surf.blit(t, (W - t.get_width() - 10, H - 18))
            v = assets.text(f"v{config.VERSION}", "small", (80, 80, 86))
            surf.blit(v, (10, H - 18))
        surf.blit(assets.image("ui/vignette"), (0, 0))
        if self.fade > 0:
            ov = pygame.Surface((W, H))
            ov.fill((0, 0, 0))
            ov.set_alpha(int(255 * self.fade))
            surf.blit(ov, (0, 0))

    def _logo(self, surf):
        f = assets.font("large", 30)
        txt = "LAST SIGNAL"
        base = f.render(txt, False, (226, 222, 214))
        x = (W - base.get_width()) // 2
        y = 70
        if self.glitch:
            red = f.render(txt, False, (200, 40, 30))
            cyan = f.render(txt, False, (60, 200, 210))
            surf.blit(red, (x - 3, y))
            surf.blit(cyan, (x + 3, y + 1))
            for _ in range(3):
                yy = random.randint(0, base.get_height() - 4)
                surf.blit(base, (x + random.randint(-12, 12), y + yy), pygame.Rect(0, yy, base.get_width(), 4))
        else:
            sh = f.render(txt, False, (0, 0, 0))
            surf.blit(sh, (x + 2, y + 2))
            surf.blit(base, (x, y))
        sub = assets.text("마 지 막   신 호", "body", (150, 52, 48))
        surf.blit(sub, ((W - sub.get_width()) // 2, y + 40))


# ----------------------------------------------------------------------
# Opening prologue: radio chatter in the control room, alarm, blackout, waking up.
# ----------------------------------------------------------------------
class OpeningScene(Scene):
    def __init__(self, app, state):
        super().__init__(app)
        self.state = state
        self.script = assets.load_json("db/opening.json")
        self.i = 0
        self.wait = 0
        self.t = 0
        self.sub = None          # (speaker, text, kind)
        self.sub_t = 0
        self.stamp = "B-3 원격 감시  02:15:41"
        self.alarm = False
        self.glitch = 0
        self.wave = [0.0] * 64
        self.black = False
        self.skip_hold = 0
        self.fade = 1.0
        self.done_flag = False

    def update(self):
        self.t += 1
        self.fade = max(0.0, self.fade - 0.03) if not self.done_flag else min(1.0, self.fade + 0.03)
        if self.inp.pressed("cancel") or self.inp.pressed("skip"):
            self.skip_hold += 1
            if self.skip_hold > 60:
                self._end()
        else:
            self.skip_hold = 0
        if self.done_flag:
            if self.fade >= 1:
                audio.bgs(None, 200)
                audio.voice(None)
                start_game(self.app, self.state)
            return
        if self.glitch:
            self.glitch -= 1
        speaking = audio.voice_busy()
        for k in range(len(self.wave)):
            target = random.uniform(0.2, 1.0) if speaking else random.uniform(0, 0.08)
            self.wave[k] += (target - self.wave[k]) * 0.35
        if self.wait > 0:
            self.wait -= 1
            return
        if self.sub and speaking:
            return
        while self.i < len(self.script):
            step = self.script[self.i]
            self.i += 1
            op = step["op"]
            if op == "bgs":
                audio.bgs(step.get("name"), step.get("fade", 1000), step.get("vol", 1.0))
            elif op == "se":
                audio.se(step["name"], step.get("vol", 1.0))
            elif op == "line":
                audio.voice(step.get("voice"))
                self.sub = (step["who"], step["text"], step.get("kind", ""))
                self.sub_t = 0
                self.wait = step.get("wait", 20)
                return
            elif op == "clear":
                self.sub = None
            elif op == "wait":
                self.wait = step["frames"]
                return
            elif op == "stamp":
                self.stamp = step["text"]
            elif op == "alarm":
                self.alarm = step.get("on", True)
            elif op == "glitch":
                self.glitch = step.get("frames", 20)
            elif op == "black":
                self.black = step.get("on", True)
        else:
            self._end()

    def _end(self):
        self.done_flag = True

    def draw(self, surf):
        surf.fill((2, 2, 3))
        if not self.black:
            # CCTV frame
            r = pygame.Rect(40, 30, W - 80, H - 110)
            pygame.draw.rect(surf, (10, 14, 14), r)
            for y in range(r.top, r.bottom, 2):
                pygame.draw.line(surf, (6, 9, 9), (r.left, y), (r.right, y))
            # waveform
            cx = r.centerx
            for k, v in enumerate(self.wave):
                x = r.left + 40 + k * ((r.w - 80) / len(self.wave))
                h = v * 50
                col = (90, 200, 170) if not self.alarm else (220, 70, 60)
                pygame.draw.line(surf, col, (x, r.centery - h), (x, r.centery + h), 2)
            pygame.draw.line(surf, (40, 70, 64), (r.left + 30, r.centery), (r.right - 30, r.centery))
            surf.blit(assets.text(self.stamp, "small", (150, 200, 180)), (r.left + 8, r.top + 6))
            rec = (self.t // 30) % 2
            if rec:
                pygame.draw.circle(surf, (200, 40, 30), (r.right - 40, r.top + 12), 3)
            surf.blit(assets.text("REC", "small", (200, 200, 190)), (r.right - 32, r.top + 6))
            pygame.draw.rect(surf, (50, 56, 58), r, 1)
            if self.alarm and (self.t // 20) % 2:
                ov = pygame.Surface((W, H), pygame.SRCALPHA)
                ov.fill((150, 0, 0, 40))
                surf.blit(ov, (0, 0))
        if self.sub:
            who, text, kind = self.sub
            col = ui.CYAN if kind == "방송" else ui.AMBER if kind == "주인공" else (200, 196, 186)
            n = assets.text(who, "small", col)
            tx = assets.text(text, "body", ui.INK)
            y = H - 62
            surf.blit(n, ((W - n.get_width()) // 2, y))
            surf.blit(tx, ((W - tx.get_width()) // 2, y + 16))
        if self.glitch:
            copy = surf.copy()
            for _ in range(8):
                y = random.randrange(H)
                h = random.randint(2, 12)
                surf.blit(copy, (random.randint(-20, 20), y), pygame.Rect(0, y, W, h))
        if self.skip_hold:
            t = assets.text("길게 눌러 건너뛰기", "small", ui.DIM)
            surf.blit(t, (W - t.get_width() - 10, H - 16))
            pygame.draw.rect(surf, ui.DIM, (W - t.get_width() - 10, H - 4, int(t.get_width() * min(1, self.skip_hold / 60)), 2))
        surf.blit(assets.image("ui/vignette"), (0, 0))
        if self.fade:
            ov = pygame.Surface((W, H))
            ov.set_alpha(int(255 * self.fade))
            surf.blit(ov, (0, 0))
