"""UI primitives: window skin, rich text, message window, choices, toasts, balloons."""
from __future__ import annotations

import re

import pygame

from . import assets, audio, config, settings

W, H = config.SCREEN_W, config.SCREEN_H

# palette
INK = (226, 222, 214)
DIM = (140, 136, 132)
RED = (214, 72, 64)
AMBER = (232, 184, 92)
CYAN = (120, 196, 204)
GREEN = (136, 196, 128)
TAG_COLORS = {"r": RED, "y": AMBER, "c": CYAN, "g": DIM, "w": INK, "e": GREEN}

_win_cache: dict[tuple, pygame.Surface] = {}


def window(w: int, h: int, style: str = "normal", alpha: int = 225) -> pygame.Surface:
    key = (w, h, style, alpha)
    s = _win_cache.get(key)
    if s is not None:
        return s
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    if style == "paper":
        base, edge, hi = (214, 204, 182), (120, 104, 84), (236, 228, 210)
        s.fill((*base, 255))
        for y in range(0, h, 3):
            pygame.draw.line(s, (204, 194, 172, 255), (0, y), (w, y))
        pygame.draw.rect(s, edge, s.get_rect(), 1)
        pygame.draw.line(s, hi, (1, 1), (w - 2, 1))
    else:
        top, bot = (16, 18, 24), (6, 7, 10)
        for y in range(h):
            k = y / max(1, h - 1)
            col = tuple(int(a + (b - a) * k) for a, b in zip(top, bot))
            pygame.draw.line(s, (*col, alpha), (0, y), (w, y))
        # scanlines
        for y in range(0, h, 2):
            pygame.draw.line(s, (0, 0, 0, 40), (0, y), (w, y))
        border = {"normal": (92, 96, 104), "future": (58, 150, 138)}.get(style, (150, 52, 48))
        pygame.draw.rect(s, (*border, 255), s.get_rect(), 1)
        pygame.draw.rect(s, (0, 0, 0, 255), s.get_rect().inflate(-2, -2), 1)
        pygame.draw.line(s, (54, 58, 66, 255), (2, 2), (w - 3, 2))
        # corner ticks
        c = {"normal": (180, 176, 168, 255), "future": (120, 228, 206, 255)}.get(style, (214, 72, 64, 255))
        for (x, y, dx, dy) in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
            pygame.draw.line(s, c, (x, y), (x + 5 * dx, y))
            pygame.draw.line(s, c, (x, y), (x, y + 5 * dy))
    _win_cache[key] = s
    return s


def cursor_rect(surf, rect: pygame.Rect, t: int):
    a = 70 + int(40 * abs(((t // 2) % 40) - 20) / 20)
    ov = pygame.Surface(rect.size, pygame.SRCALPHA)
    ov.fill((200, 196, 186, a // 3))
    pygame.draw.rect(ov, (220, 216, 206, a + 60), ov.get_rect(), 1)
    surf.blit(ov, rect.topleft)


# ----------------------------------------------------------------------
# Rich text: tags <r>..</r>, pauses '|' (short) and '||' (long)
# ----------------------------------------------------------------------
TOKEN = re.compile(r"<(/?)([a-z])>")


def parse_rich(text: str):
    """Return list of (char, color, pause_frames)."""
    out = []
    color_stack = [INK]
    i = 0
    while i < len(text):
        m = TOKEN.match(text, i)
        if m:
            if m.group(1):
                if len(color_stack) > 1:
                    color_stack.pop()
            else:
                color_stack.append(TAG_COLORS.get(m.group(2), INK))
            i = m.end()
            continue
        ch = text[i]
        if ch == "|":
            if out:
                c, col, p = out[-1]
                out[-1] = (c, col, p + 18)
            i += 1
            continue
        out.append((ch, color_stack[-1], 0))
        i += 1
    return out


def wrap_rich(chars, max_w, fnt) -> list[list]:
    """Word-aware wrapping for Korean/English rich chars."""
    lines, line, width = [], [], 0
    last_space = -1
    for item in chars:
        ch = item[0]
        if ch == "\n":
            lines.append(line)
            line, width, last_space = [], 0, -1
            continue
        cw = fnt.size(ch)[0]
        if width + cw > max_w and line:
            if last_space > 0 and ch != " ":
                rest = line[last_space + 1:]
                lines.append(line[:last_space])
                line = rest
                width = sum(fnt.size(c[0])[0] for c in line)
            else:
                lines.append(line)
                line, width = [], 0
            last_space = -1
            if ch == " ":
                continue
        if ch == " ":
            last_space = len(line)
        line.append(item)
        width += cw
    if line:
        lines.append(line)
    return lines


def render_lines(lines, fnt, visible: int, line_h: int, shadow=True) -> pygame.Surface:
    w = max([sum(fnt.size(c[0])[0] for c in ln) for ln in lines] + [1])
    surf = pygame.Surface((w + 2, max(1, len(lines)) * line_h + 2), pygame.SRCALPHA)
    n = 0
    for li, ln in enumerate(lines):
        x = 0
        for ch, col, _ in ln:
            if n >= visible:
                return surf
            if ch != " ":
                if shadow:
                    surf.blit(fnt.render(ch, False, (0, 0, 0)), (x + 1, li * line_h + 1))
                surf.blit(fnt.render(ch, False, col), (x, li * line_h))
            x += fnt.size(ch)[0]
            n += 1
    return surf


def wrap_plain(text: str, max_w: int, kind="body") -> list[str]:
    fnt = assets.font(kind)
    out = []
    for ln in wrap_rich(parse_rich(text), max_w, fnt):
        out.append("".join(c[0] for c in ln))
    return out


# ----------------------------------------------------------------------
# Message window
# ----------------------------------------------------------------------
class MessageWindow:
    BOX_H = 92
    LINE_H = 17
    MAX_LINES = 4

    def __init__(self, inp):
        self.inp = inp
        self.active = False
        self.speaker = ""
        self.face = None
        self.pages: list = []
        self.lines = []
        self.visible = 0
        self.total = 0
        self.t = 0
        self.position = "bottom"
        self.open_k = 0.0
        self.waiting = False
        self.kind = ""
        self.choices: list | None = None
        self.choice_index = 0
        self.prompt_lines = None
        self.log: list[tuple[str, str]] = []
        self.auto_close = True
        self.style = "normal"

    # generator used by the interpreter --------------------------------------
    def show(self, c: dict, ctx):
        self.speaker = c.get("who", "")
        self.kind = c.get("kind", "")
        self.face = c.get("face")
        self.position = c.get("pos", "bottom")
        self.style = c.get("style", "normal")
        text = c["text"]
        self.log.append((self.speaker, re.sub(r"<[^>]+>|\|", "", text)))
        if len(self.log) > 200:
            self.log = self.log[-200:]
        if c.get("voice"):
            audio.voice(c["voice"])
        self.active = True
        fnt = assets.font("body")
        text_w = self._text_width()
        lines = wrap_rich(parse_rich(text), text_w, fnt)
        pages = [lines[i:i + self.MAX_LINES] for i in range(0, len(lines), self.MAX_LINES)] or [[]]
        while self.open_k < 1:
            self.open_k = min(1.0, self.open_k + 0.25)
            yield
        for page in pages:
            self.lines = page
            self.total = sum(len(l) for l in page)
            self.visible = 0
            self.waiting = False
            speed = {0: 0.5, 1: 1.0, 2: 1.6, 3: 3.0, 4: 99}[settings.get("text_speed")]
            acc = 0.0
            pause = 0
            flat = [ch for ln in page for ch in ln]
            while self.visible < self.total:
                self.t += 1
                if self.inp.triggered("ok") or self.inp.pressed("skip") or self.inp.take_click():
                    self.visible = self.total
                    self.inp.consume()
                    break
                if pause > 0:
                    pause -= 1
                    yield
                    continue
                acc += speed
                while acc >= 1 and self.visible < self.total:
                    acc -= 1
                    ch, _, p = flat[self.visible]
                    self.visible += 1
                    if ch not in " \n" and self.visible % 2 == 0 and speed < 50:
                        audio.se("blip", 0.25)
                    if ch in ".?!…,":
                        pause = 6 if ch == "," else 10
                    if p:
                        pause = p
                        break
                yield
            self.waiting = True
            while True:
                self.t += 1
                yield
                if self.inp.triggered("ok") or self.inp.take_click() or (self.inp.pressed("skip") and self.t % 3 == 0):
                    self.inp.consume()
                    audio.se("cursor", 0.4)
                    break
            self.waiting = False
        if c.get("close", True) and not c.get("keep"):
            yield from self.close()

    def close(self):
        while self.open_k > 0:
            self.open_k = max(0.0, self.open_k - 0.34)
            yield
        self.active = False
        self.lines = []

    def choose(self, options: list[str], cancel: int, ctx, prompt: str | None = None):
        self.choices = options
        self.choice_index = 0
        self.active = True
        if prompt:
            self.prompt_lines = wrap_rich(parse_rich(prompt), self._text_width(), assets.font("body"))
            self.speaker, self.face, self.kind, self.position, self.style = "", None, "", "bottom", "normal"
            while self.open_k < 1:
                self.open_k = min(1.0, self.open_k + 0.25)
                yield
        while True:
            self.t += 1
            yield
            hit = self.choice_at(self.inp.mouse)
            if hit is not None and self.inp.mouse_moved and hit != self.choice_index:
                self.choice_index = hit
                audio.se("cursor", 0.3)
            if hit is not None and self.inp.take_click():
                self.choice_index = hit
                audio.se("confirm", 0.7)
                break
            if self.inp.repeat("down"):
                self.choice_index = (self.choice_index + 1) % len(options)
                audio.se("cursor", 0.5)
            elif self.inp.repeat("up"):
                self.choice_index = (self.choice_index - 1) % len(options)
                audio.se("cursor", 0.5)
            elif self.inp.triggered("ok"):
                self.inp.consume()
                audio.se("confirm", 0.7)
                break
            elif self.inp.triggered("cancel") and cancel >= 0:
                self.inp.consume()
                audio.se("cancel", 0.7)
                self.choice_index = cancel
                break
        idx = self.choice_index
        self.choices = None
        had_prompt = self.prompt_lines is not None
        self.prompt_lines = None
        if not self.lines:
            if had_prompt:
                yield from self.close()
            self.active = False
        return idx

    def choice_at(self, pos):
        r = getattr(self, "_choice_rect", None)
        if not r or not self.choices:
            return None
        x, y, cw, fh = r
        mx, my = pos
        if x <= mx < x + cw and y + 7 <= my < y + 7 + fh * len(self.choices):
            return (my - y - 7) // fh
        return None

    def _text_width(self):
        return W - 32 - (84 if self.face else 0) - 8

    # drawing ------------------------------------------------------------
    def box_rect(self):
        bw = W - 24
        y = H - self.BOX_H - 10 if self.position == "bottom" else 10 if self.position == "top" else (H - self.BOX_H) // 2
        return pygame.Rect(12, y, bw, self.BOX_H)

    def draw(self, surf: pygame.Surface):
        if not self.active:
            return
        r = self.box_rect()
        if self.lines or self.choices is None or self.prompt_lines:
            k = self.open_k
            if k > 0 and (self.lines or self.prompt_lines):
                hh = max(4, int(r.h * k))
                box = window(r.w, r.h, self.style if self.style in ("danger", "future") else "normal")
                if hh < r.h:
                    box = pygame.transform.scale(box, (r.w, hh))
                surf.blit(box, (r.x, r.centery - hh // 2))
                if k >= 1:
                    self._draw_contents(surf, r)
        if self.choices:
            self._draw_choices(surf, r)

    def _draw_contents(self, surf, r):
        tx = r.x + 14
        if self.face:
            img = assets.image("faces/" + self.face)
            fr = pygame.Rect(r.x + 8, r.y + 8, 76, 76)
            pygame.draw.rect(surf, (0, 0, 0), fr.inflate(2, 2))
            surf.blit(img, fr.topleft, pygame.Rect(0, 0, 76, 76))
            pygame.draw.rect(surf, (80, 84, 92), fr.inflate(2, 2), 1)
            tx = fr.right + 12
        lines = self.lines or self.prompt_lines or []
        fnt = assets.font("body")
        body = render_lines(lines, fnt, self.visible if self.lines else 10 ** 6, self.LINE_H)
        ty = r.y + 12
        if self.speaker:
            name = assets.text(self.speaker, "bold", AMBER if self.kind != "방송" else CYAN)
            plate = window(name.get_width() + 16, 18, "normal", 245)
            surf.blit(plate, (tx - 8, r.y - 9))
            surf.blit(name, (tx, r.y - 7))
            ty = r.y + 14
        surf.blit(body, (tx, ty))
        if self.waiting:
            bob = (self.t // 8) % 2
            pts = [(r.right - 18, r.bottom - 12 + bob), (r.right - 10, r.bottom - 12 + bob), (r.right - 14, r.bottom - 7 + bob)]
            pygame.draw.polygon(surf, INK, pts)

    def _draw_choices(self, surf, r):
        fnt_h = 18
        cw = max(assets.font("body").size(o)[0] for o in self.choices) + 40
        ch = len(self.choices) * fnt_h + 14
        x = r.right - cw
        y = r.y - ch - 6 if (self.lines or self.prompt_lines) else (H - ch) // 2
        surf.blit(window(cw, ch), (x, y))
        self._choice_rect = (x, y, cw, fnt_h)
        for i, opt in enumerate(self.choices):
            ry = y + 7 + i * fnt_h
            if i == self.choice_index:
                cursor_rect(surf, pygame.Rect(x + 5, ry, cw - 10, fnt_h - 1), self.t)
            surf.blit(assets.text(opt, "body", INK if i == self.choice_index else DIM), (x + 20, ry + 2))


# ----------------------------------------------------------------------
class Toasts:
    def __init__(self):
        self.items: list[list] = []   # [text, icon, frames]

    def push(self, text, icon=None):
        # long hints stay up long enough to read
        self.items.append([text, icon, min(420, 180 + 4 * max(0, len(text) - 16))])
        if len(self.items) > 4:
            self.items.pop(0)

    def update(self):
        for it in self.items:
            it[2] -= 1
        self.items = [it for it in self.items if it[2] > 0]

    MAX_TEXT_W = 420   # long hints wrap instead of running off the left edge
    LINE_H = 15

    def draw(self, surf, top=34):
        """top: first row's y — the world passes the bottom of the lead-signal panel so the two never overlap."""
        y = top
        for text, icon, f in self.items:
            has_icon = bool(icon and assets.has_image("icons/" + icon))
            pad = 30 if has_icon else 16
            imgs = [assets.text(ln, "body", INK) for ln in (wrap_plain(text, self.MAX_TEXT_W, "body") or [text])]
            w = max(im.get_width() for im in imgs) + pad
            h = 22 + self.LINE_H * (len(imgs) - 1)
            life = min(420, 180 + 4 * max(0, len(text) - 16))
            a = min(1.0, f / 20, (life - f) / 10 + 0.01)
            x = int(W - w - 10 + (1 - min(1, (life - f) / 10)) * 40)
            box = window(w, h).copy()
            box.set_alpha(int(255 * max(0, min(1, a))))
            surf.blit(box, (x, y))
            tx = x + 8
            if has_icon:
                surf.blit(assets.image("icons/" + icon), (x + 5, y + 3))
                tx = x + 25
            for i, im in enumerate(imgs):
                surf.blit(im, (tx, y + 5 + i * self.LINE_H))
            y += h + 4


class Balloons:
    KINDS = {"!": 0, "?": 1, "...": 2, "heart": 3, "anger": 4, "sweat": 5, "silence": 6, "music": 7}

    def __init__(self):
        self.items = []   # [char, kind, frame]

    def add(self, char, kind):
        self.items.append([char, self.KINDS.get(kind, 0), 0])

    def update(self):
        for it in self.items:
            it[2] += 1
        self.items = [it for it in self.items if it[2] < 56]

    def draw(self, surf, cam_x, cam_y):
        sheet = assets.image("ui/balloons")
        for char, row, f in self.items:
            col = min(7, f // 4) if f < 32 else 4 + (f // 6) % 4
            if f >= 48:
                col = 7
            img = sheet.subsurface((col * 24, row * 24, 24, 24))
            fr = char.frame()
            h = fr.get_height() if fr else 48
            x = int(char.real_x - cam_x + 4)
            y = int(char.real_y - cam_y + config.TILE - h - 22)
            surf.blit(img, (x, y))
