"""Application shell: window, integer scaling, scene stack and main loop."""
from __future__ import annotations

import logging
import os

import pygame

from . import audio, config, settings
from .input import Input

log = logging.getLogger(__name__)


class Scene:
    transparent = False      # draw scenes below this one too
    blocks_update = True     # scenes below don't update

    def __init__(self, app: "App"):
        self.app = app
        self.done = False
        self.result = None

    @property
    def inp(self) -> Input:
        return self.app.input

    def update(self):
        pass

    def draw(self, surf: pygame.Surface):
        pass

    def on_enter(self):
        pass

    def finish(self, result=None):
        self.result = result
        self.done = True


class App:
    def __init__(self, headless=False):
        self.headless = headless
        pygame.init()
        pygame.display.set_caption(config.TITLE)
        settings.load()
        audio.init()
        settings.apply_audio()
        self.input = Input()
        self.input.init_pads()
        self.canvas = pygame.Surface((config.SCREEN_W, config.SCREEN_H))
        self.window = None
        self._setup_window()
        self.clock = pygame.time.Clock()
        self.scenes: list[Scene] = []
        self.running = True
        self.frame = 0
        self.fps = 0.0
        self.script = None          # optional automated input script (tests)
        self.view = (0, 0, 1.0, 1.0)  # window->canvas transform (ox, oy, sx, sy)

    @property
    def mouse_clicked(self):
        return self.input.click

    def to_canvas(self, pos):
        ox, oy, sx, sy = self.view
        return int((pos[0] - ox) / sx), int((pos[1] - oy) / sy)

    def _setup_window(self):
        if self.headless:
            self.window = pygame.display.set_mode((config.SCREEN_W, config.SCREEN_H))
            return
        try:
            icon = pygame.image.load(str(config.ASSETS / "gfx" / "ui" / "icon.png"))
            pygame.display.set_icon(icon)
        except (FileNotFoundError, pygame.error):
            pass
        if settings.get("fullscreen"):
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            info = pygame.display.Info()
            max_scale = max(1, min((info.current_w - 40) // config.SCREEN_W, (info.current_h - 80) // config.SCREEN_H))
            scale = max(1, min(int(settings.get("scale")), max_scale))
            self.window = pygame.display.set_mode((config.SCREEN_W * scale, config.SCREEN_H * scale))

    def apply_display(self):
        self._setup_window()

    # scenes -------------------------------------------------------------
    @property
    def top(self) -> Scene | None:
        return self.scenes[-1] if self.scenes else None

    def push(self, scene: Scene):
        self.scenes.append(scene)
        scene.on_enter()
        return scene

    def pop(self):
        if self.scenes:
            self.scenes.pop()

    def replace(self, scene: Scene):
        self.scenes = [scene]
        scene.on_enter()

    def run_scene(self, scene: Scene):
        """Generator helper for interpreters: push scene and wait until it finishes."""
        self.push(scene)
        while not scene.done:
            yield
        if scene in self.scenes:
            self.scenes.remove(scene)
        return scene.result

    # main loop ----------------------------------------------------------
    def run(self, max_frames=0, screenshot=None):
        while self.running:
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.running = False
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F4 and not (ev.mod & pygame.KMOD_ALT):
                    settings.current["fullscreen"] = not settings.get("fullscreen")
                    settings.save()
                    self.apply_display()
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F12:
                    self.save_screenshot()
                elif ev.type == pygame.MOUSEMOTION:
                    self.input.mouse = self.to_canvas(ev.pos)
                    self.input.mouse_moved = True
                elif ev.type == pygame.MOUSEBUTTONDOWN:
                    self.input.mouse = self.to_canvas(ev.pos)
                    if ev.button == 1:
                        self.input.click = True
                        self.input.mouse_held = True
                    elif ev.button == 3:
                        self.input.rclick = True
                elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                    self.input.mouse_held = False
                elif ev.type == pygame.MOUSEWHEEL:
                    self.input.wheel += ev.y
                self.input.process_event(ev)
            if self.script:
                self.script(self)
            top = self.top
            if top is not None:
                # simple scenes: left click acts as OK, right click as cancel
                if self.input.rclick:
                    self.input.inject("cancel")
                if self.input.click and getattr(top, "mouse_click_ok", False):
                    self.input.inject("ok")
                    self.input.mouse_used = True
            self.input.update()
            self.step()
            self.present()
            self.input.end_frame()
            self.frame += 1
            self.clock.tick(0 if self.headless else config.FPS)
            self.fps = self.clock.get_fps()
            if max_frames and self.frame >= max_frames:
                break
        if screenshot:
            pygame.image.save(self.canvas, str(screenshot))
        pygame.quit()

    def step(self):
        # update top scene (and lower ones if allowed)
        for s in reversed(list(self.scenes)):
            s.update()
            if s.blocks_update:
                break
        # remove finished scenes that aren't awaited by generators
        self.scenes = [s for s in self.scenes if not (s.done and getattr(s, "auto_pop", True))]
        self.canvas.fill((0, 0, 0))
        start = 0
        for i in range(len(self.scenes) - 1, -1, -1):
            start = i
            if not self.scenes[i].transparent:
                break
        for s in self.scenes[start:]:
            s.draw(self.canvas)

    def present(self):
        ww, wh = self.window.get_size()
        if (ww, wh) == (config.SCREEN_W, config.SCREEN_H):
            self.view = (0, 0, 1.0, 1.0)
            self.window.blit(self.canvas, (0, 0))
        else:
            scale = min(ww / config.SCREEN_W, wh / config.SCREEN_H)
            iscale = int(scale) if scale >= 1 else scale
            if iscale >= 1 and abs(scale - iscale) < 0.01 or not settings.get("fullscreen"):
                iscale = max(1, int(scale))
            tw, th = int(config.SCREEN_W * iscale), int(config.SCREEN_H * iscale)
            if settings.get("fullscreen") and scale - int(scale) > 0.01:
                # fill the screen: nearest scale to integer, then smooth to the remainder
                tw, th = int(config.SCREEN_W * scale), int(config.SCREEN_H * scale)
                big = pygame.transform.scale_by(self.canvas, max(1, int(scale)))
                img = pygame.transform.smoothscale(big, (tw, th))
            else:
                img = pygame.transform.scale(self.canvas, (tw, th))
            self.window.fill((0, 0, 0))
            self.window.blit(img, ((ww - tw) // 2, (wh - th) // 2))
            self.view = ((ww - tw) // 2, (wh - th) // 2, tw / config.SCREEN_W, th / config.SCREEN_H)
        pygame.display.flip()

    def save_screenshot(self):
        d = config.user_dir() / "screenshots"
        d.mkdir(exist_ok=True)
        n = len(list(d.glob("*.png")))
        pygame.image.save(self.canvas, str(d / f"shot_{n:04d}.png"))
