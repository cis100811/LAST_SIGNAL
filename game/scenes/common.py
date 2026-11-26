"""Shared widgets for menu-like scenes."""
from __future__ import annotations

import pygame

from engine import assets, audio, config, settings, ui

W, H = config.SCREEN_W, config.SCREEN_H


class ListMenu:
    def __init__(self, items: list, x, y, w, row_h=18, visible_rows=None, enabled=None):
        self.items = items
        self.index = 0
        self.x, self.y, self.w = x, y, w
        self.row_h = row_h
        self.rows = visible_rows or len(items)
        self.top = 0
        self.enabled = enabled or (lambda i: True)
        self.t = 0

    def update(self, inp) -> str | None:
        self.t += 1
        n = len(self.items)
        if not n:
            if inp.triggered("cancel"):
                inp.consume()
                return "cancel"
            return None
        # mouse: hover selects, click confirms, wheel scrolls
        hit = self.row_at(inp.mouse)
        if hit is not None and (inp.mouse_moved or inp.click) and hit != self.index:
            self.index = hit
            audio.se("cursor", 0.3)
        if inp.wheel and n > self.rows:
            self.top = max(0, min(n - self.rows, self.top - inp.wheel))
            self.index = max(self.top, min(self.top + self.rows - 1, self.index))
        if hit is not None and inp.take_click():
            if self.enabled(self.index):
                audio.se("confirm", 0.6)
                return "ok"
            audio.se("error", 0.5)
            return None
        if inp.repeat("down"):
            self.index = (self.index + 1) % n
            audio.se("cursor", 0.45)
        elif inp.repeat("up"):
            self.index = (self.index - 1) % n
            audio.se("cursor", 0.45)
        elif inp.triggered("ok"):
            inp.consume()
            if self.enabled(self.index):
                audio.se("confirm", 0.6)
                return "ok"
            audio.se("error", 0.5)
        elif inp.triggered("cancel"):
            inp.consume()
            audio.se("cancel", 0.6)
            return "cancel"
        if self.index < self.top:
            self.top = self.index
        if self.index >= self.top + self.rows:
            self.top = self.index - self.rows + 1
        return None

    def row_at(self, pos):
        mx, my = pos
        if not (self.x <= mx < self.x + self.w) or my < self.y:
            return None
        i = self.top + (my - self.y) // self.row_h
        if i < self.top + self.rows and 0 <= i < len(self.items):
            return i
        return None

    def draw(self, surf, label=lambda it: str(it), active=True):
        for i in range(self.top, min(len(self.items), self.top + self.rows)):
            ry = self.y + (i - self.top) * self.row_h
            sel = i == self.index
            if sel and active:
                ui.cursor_rect(surf, pygame.Rect(self.x, ry, self.w, self.row_h - 1), self.t)
            col = ui.INK if self.enabled(i) else ui.DIM
            if not active and not sel:
                col = ui.DIM
            surf.blit(assets.text(label(self.items[i]), "body", col), (self.x + 8, ry + 3))
        if self.top > 0:
            pygame.draw.polygon(surf, ui.DIM, [(self.x + self.w - 10, self.y - 2), (self.x + self.w - 6, self.y - 6), (self.x + self.w - 2, self.y - 2)])
        if self.top + self.rows < len(self.items):
            yb = self.y + self.rows * self.row_h + 1
            pygame.draw.polygon(surf, ui.DIM, [(self.x + self.w - 10, yb), (self.x + self.w - 6, yb + 4), (self.x + self.w - 2, yb)])


def dim_background(surf, alpha=150):
    ov = pygame.Surface((W, H), pygame.SRCALPHA)
    ov.fill((0, 0, 0, alpha))
    surf.blit(ov, (0, 0))


def header(surf, text, x=16, y=12):
    surf.blit(assets.text(text, "large", ui.INK), (x, y))
    pygame.draw.line(surf, (150, 52, 48), (x, y + 20), (x + 120, y + 20))
    pygame.draw.line(surf, (60, 60, 66), (x + 120, y + 20), (W - 16, y + 20))


def fmt_time(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


SETTING_ROWS = [
    ("master", "전체 음량", "vol"),
    ("bgm", "배경음악", "vol"),
    ("bgs", "환경음", "vol"),
    ("se", "효과음", "vol"),
    ("voice", "음성", "vol"),
    ("text_speed", "글자 속도", ("매우 느림", "느림", "보통", "빠름", "즉시")),
    ("always_dash", "항상 달리기", "bool"),
    ("screen_shake", "화면 흔들림", "bool"),
    ("film_grain", "필름 노이즈", "bool"),
    ("brightness", "밝기 보정", "bright"),
    ("fullscreen", "전체 화면 (F4)", "bool"),
    ("scale", "창 크기", "scale"),
]


class SettingsPanel:
    """Embeddable settings editor."""

    def __init__(self, app, x, y, w):
        self.app = app
        self.menu = ListMenu(SETTING_ROWS + [("_back", "돌아가기", None)], x, y, w, 19)

    def value_text(self, key, kind):
        v = settings.get(key)
        if kind == "vol":
            return "■" * int(round(v * 10)) + "□" * (10 - int(round(v * 10)))
        if kind == "bool":
            return "켜기" if v else "끄기"
        if kind == "bright":
            return f"{v:+d}"
        if kind == "scale":
            return f"×{v}"
        if isinstance(kind, tuple):
            return kind[v]
        return ""

    BAR_W = 110

    def _value_rect(self, i):
        m = self.menu
        ry = m.y + (i - m.top) * m.row_h
        return pygame.Rect(m.x + m.w - self.BAR_W - 26, ry, self.BAR_W + 24, m.row_h)

    def _mouse(self, inp):
        """Click/drag on a value: volume bars set directly, other rows step with arrows."""
        m = self.menu
        mx, my = inp.mouse
        for i in range(m.top, min(len(m.items), m.top + m.rows)):
            key, _, kind = m.items[i]
            if key == "_back":
                continue
            r = self._value_rect(i)
            if not r.collidepoint(mx, my):
                continue
            if kind == "vol" and (inp.click or (inp.mouse_held and m.index == i)):
                inp.mouse_used = True
                m.index = i
                v = round(max(0.0, min(1.0, (mx - (r.x + 12)) / self.BAR_W)) * 20) / 20
                if v != settings.get(key):
                    settings.current[key] = v
                    settings.apply_audio()
                    if inp.click:
                        audio.se("cursor", 0.5)
                return "set"
            if inp.click:
                inp.mouse_used = True
                m.index = i
                if kind == "bool":
                    return "right"
                return "left" if mx < r.centerx else "right"
        return None

    def update(self, inp):
        mres = self._mouse(inp)
        r = self.menu.update(inp)
        key, _, kind = self.menu.items[self.menu.index]
        if r == "cancel" or (r == "ok" and key == "_back"):
            settings.save()
            return "back"
        delta = 0
        if mres == "left":
            delta = -1
        elif mres == "right":
            delta = 1
        elif inp.repeat("right"):
            delta = 1
        elif inp.repeat("left"):
            delta = -1
        elif r == "ok" and kind == "bool":
            delta = 1
        if delta and key != "_back":
            v = settings.get(key)
            if kind == "vol":
                v = round(max(0.0, min(1.0, v + delta * 0.1)), 2)
            elif kind == "bool":
                v = not v
            elif kind == "bright":
                v = max(-4, min(4, v + delta))
            elif kind == "scale":
                v = max(1, min(4, v + delta))
            elif isinstance(kind, tuple):
                v = max(0, min(len(kind) - 1, v + delta))
            settings.current[key] = v
            settings.apply_audio()
            audio.se("cursor", 0.5)
            if key in ("fullscreen", "scale"):
                self.app.apply_display()
        return None

    def draw(self, surf):
        m = self.menu

        def label(row):
            return row[1]
        m.draw(surf, label)
        for i in range(m.top, min(len(m.items), m.top + m.rows)):
            key, _, kind = m.items[i]
            if key == "_back":
                continue
            r = self._value_rect(i)
            col = ui.AMBER if i == m.index else ui.DIM
            if kind == "vol":
                v = settings.get(key)
                bx, by = r.x + 12, r.y + 7
                pygame.draw.rect(surf, (24, 24, 28), (bx, by, self.BAR_W, 5))
                pygame.draw.rect(surf, col, (bx, by, int(self.BAR_W * v), 5))
                pygame.draw.rect(surf, (80, 80, 86), (bx - 1, by - 1, self.BAR_W + 2, 7), 1)
                kx = bx + int(self.BAR_W * v)
                pygame.draw.rect(surf, (220, 216, 206), (kx - 2, by - 3, 5, 11))
                pct = assets.text(f"{int(round(v * 100))}", "small", col)
                surf.blit(pct, (r.x - pct.get_width() - 4, r.y + 4))
            else:
                txt = assets.text(self.value_text(key, kind), "body", col)
                surf.blit(txt, (r.centerx - txt.get_width() // 2, r.y + 3))
                surf.blit(assets.text("◀", "small", col), (r.x + 2, r.y + 4))
                surf.blit(assets.text("▶", "small", col), (r.right - 10, r.y + 4))
