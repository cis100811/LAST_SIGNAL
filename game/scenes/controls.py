"""Controls guide overlay (shown at game start, H/F1 anytime, title menu)."""
from __future__ import annotations

import pygame

from engine import assets, audio, config, ui
from engine.app import Scene

from .common import dim_background

W, H = config.SCREEN_W, config.SCREEN_H

ROWS = [
    (["↑", "↓", "←", "→"], "이동  (WASD도 가능 · 짧게 누르면 제자리에서 방향만 바꿈)"),
    (["Shift"], "달리기 — 오래 달리면 숨이 찬다 / 숨어 있을 때: 숨 참기"),
    (["Z", "Enter"], "조사 · 문 열기 · 대화 넘기기 · 결정"),
    (["X", "Esc"], "취소 · 메뉴 열기"),
    (["Tab"], "메뉴 — 소지품 · 기록 · 목표 · 설정"),
    (["F"], "손전등 켜기/끄기 — 빛은 그것의 눈에도 띈다"),
    (["G"], "잔향 덫 설치 — 소리로 끌어들이고, 밟으면 11초간 멈춘다"),
    (["Q"], "지나간 대사 다시 보기"),
    (["Ctrl"], "대사 빨리 넘기기"),
    (["H"], "이 조작법 다시 보기"),
    (["F4"], "전체 화면"),
]


def keycap(surf, x, y, label):
    img = assets.text(label, "bold", (30, 30, 34), shadow=None)
    w = max(18, img.get_width() + 10)
    r = pygame.Rect(x, y, w, 18)
    pygame.draw.rect(surf, (20, 20, 24), r.move(0, 2))
    pygame.draw.rect(surf, (206, 202, 192), r)
    pygame.draw.line(surf, (236, 232, 222), r.topleft, (r.right - 1, r.top))
    pygame.draw.rect(surf, (120, 116, 108), r, 1)
    surf.blit(img, (r.centerx - img.get_width() // 2, r.y + 3))
    return w


class ControlsScene(Scene):
    transparent = True

    def __init__(self, app, first_time=False):
        super().__init__(app)
        self.first = first_time
        self.t = 0
        self.k = 0.0

    def update(self):
        self.t += 1
        self.k = min(1.0, self.k + 0.12)
        inp = self.inp
        if self.t > 20 and (inp.triggered("ok") or inp.triggered("cancel") or inp.triggered("help") or self.app.mouse_clicked):
            inp.consume()
            audio.se("confirm", 0.5)
            self.finish()

    def draw(self, surf):
        dim_background(surf, int(200 * self.k))
        pw, ph = 500, 334
        x0, y0 = (W - pw) // 2, (H - ph) // 2 + int((1 - self.k) * 16)
        surf.blit(ui.window(pw, ph), (x0, y0))
        title = "조작 방법" if not self.first else "조작 방법 — 시작하기 전에"
        surf.blit(assets.text(title, "large", ui.INK), (x0 + 18, y0 + 12))
        pygame.draw.line(surf, (150, 52, 48), (x0 + 18, y0 + 34), (x0 + 140, y0 + 34))
        y = y0 + 46
        for keys, desc in ROWS:
            x = x0 + 22
            for k in keys:
                x += keycap(surf, x, y, k) + 4
            surf.blit(assets.text(desc, "body", ui.INK), (x0 + 150, y + 3))
            y += 22
        hint = "마우스로도 메뉴와 설정을 조작할 수 있다.   확인 / 클릭: 닫기"
        t = assets.text(hint, "small", ui.DIM)
        surf.blit(t, (x0 + (pw - t.get_width()) // 2, y0 + ph - 18))
