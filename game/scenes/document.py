"""Paper document reader."""
from __future__ import annotations

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

from .common import dim_background

W, H = config.SCREEN_W, config.SCREEN_H
INKP = (46, 40, 34)


class DocumentScene(Scene):
    transparent = True
    mouse_click_ok = True

    def __init__(self, app, doc_id):
        super().__init__(app)
        d = assets.load_json("db/documents.json").get(doc_id, {"title": doc_id, "body": ""})
        self.doc = d
        self.style = d.get("style", "paper")
        self.lines = []
        for para in d.get("body", "").split("\n"):
            self.lines += ui.wrap_plain(para, 360) if para else [""]
        self.page_lines = 15
        self.page = 0
        self.pages = max(1, (len(self.lines) + self.page_lines - 1) // self.page_lines)
        self.k = 0.0
        self.t = 0

    def update(self):
        self.t += 1
        self.k = min(1.0, self.k + 0.12)
        inp = self.inp
        if inp.triggered("ok") or inp.repeat("right") or inp.repeat("down"):
            inp.consume()
            if self.page < self.pages - 1:
                self.page += 1
                audio.se("paper", 0.6)
            elif inp.held.get("ok"):
                self.finish()
        elif inp.repeat("left") or inp.repeat("up"):
            if self.page > 0:
                self.page -= 1
                audio.se("paper", 0.6)
        elif inp.triggered("cancel"):
            inp.consume()
            self.finish()

    def draw(self, surf):
        dim_background(surf, int(190 * self.k))
        pw, ph = 400, 300
        x = (W - pw) // 2
        y = (H - ph) // 2 + int((1 - self.k) * 20)
        if self.style == "screen":
            surf.blit(ui.window(pw, ph), (x, y))
            title_col, body_col = ui.CYAN, (150, 220, 200)
        else:
            paper = ui.window(pw, ph, "paper").copy()
            # aged corners / stains
            pygame.draw.circle(paper, (196, 184, 160), (pw - 40, ph - 50), 18)
            pygame.draw.circle(paper, (205, 195, 172), (pw - 40, ph - 50), 14)
            surf.blit(paper, (x, y))
            title_col, body_col = (90, 30, 24), INKP
        f = assets.font("bold")
        surf.blit(f.render(self.doc.get("title", ""), False, title_col), (x + 20, y + 16))
        pygame.draw.line(surf, title_col, (x + 20, y + 34), (x + pw - 20, y + 34))
        if self.doc.get("where"):
            wf = assets.font("small")
            s = wf.render(self.doc["where"], False, body_col)
            surf.blit(s, (x + pw - 20 - s.get_width(), y + 20))
        bf = assets.font("body")
        lines = self.lines[self.page * self.page_lines:(self.page + 1) * self.page_lines]
        for i, ln in enumerate(lines):
            surf.blit(bf.render(ln, False, body_col), (x + 20, y + 44 + i * 16))
        foot = f"{self.page + 1} / {self.pages}" if self.pages > 1 else ""
        if foot:
            s = assets.font("small").render(foot, False, body_col)
            surf.blit(s, (x + pw - 20 - s.get_width(), y + ph - 18))
        hint = assets.text("확인: 다음 / 취소: 닫기", "small", ui.DIM)
        surf.blit(hint, ((W - hint.get_width()) // 2, y + ph + 6))
