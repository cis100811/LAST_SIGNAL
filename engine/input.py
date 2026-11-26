"""Keyboard / gamepad abstraction with RPG-Maker style trigger/repeat semantics."""
from __future__ import annotations

import pygame

KEYMAP = {
    "up": (pygame.K_UP, pygame.K_w),
    "down": (pygame.K_DOWN, pygame.K_s),
    "left": (pygame.K_LEFT, pygame.K_a),
    "right": (pygame.K_RIGHT, pygame.K_d),
    "ok": (pygame.K_z, pygame.K_SPACE, pygame.K_RETURN, pygame.K_e, pygame.K_KP_ENTER),
    "cancel": (pygame.K_x, pygame.K_ESCAPE, pygame.K_BACKSPACE),
    "menu": (pygame.K_TAB, pygame.K_c, pygame.K_i),
    "dash": (pygame.K_LSHIFT, pygame.K_RSHIFT),
    "light": (pygame.K_f,),
    "skip": (pygame.K_LCTRL, pygame.K_RCTRL),
    "log": (pygame.K_q,),
    "help": (pygame.K_h, pygame.K_F1),
    "trap": (pygame.K_g,),
}

# Gamepad (SDL standard controller layout)
PADMAP = {"ok": (0,), "cancel": (1,), "menu": (3,), "light": (2,), "dash": (5, 10), "log": (4, 9), "trap": (6,)}


class Input:
    REPEAT_DELAY = 22
    REPEAT_RATE = 6

    def __init__(self):
        self.held: dict[str, int] = {k: 0 for k in KEYMAP}
        self._pressed_now: set[str] = set()
        self._injected: set[str] = set()
        self._pad_held: set[str] = set()
        self._pad_axis: set[str] = set()
        self.joysticks = []
        self.text_events: list = []
        self.last_dir_order: list[str] = []
        # mouse (canvas coordinates)
        self.mouse = (-1, -1)
        self.mouse_moved = False
        self.click = False          # left button pressed this frame
        self.rclick = False
        self.mouse_held = False
        self.wheel = 0
        self.mouse_used = False     # a widget consumed this frame's click

    def init_pads(self):
        try:
            pygame.joystick.init()
            self.joysticks = [pygame.joystick.Joystick(i) for i in range(pygame.joystick.get_count())]
        except pygame.error:
            self.joysticks = []

    def process_event(self, ev):
        if ev.type == pygame.JOYBUTTONDOWN:
            for act, btns in PADMAP.items():
                if ev.button in btns:
                    self._pad_held.add(act)
        elif ev.type == pygame.JOYBUTTONUP:
            for act, btns in PADMAP.items():
                if ev.button in btns:
                    self._pad_held.discard(act)
        elif ev.type == pygame.JOYHATMOTION:
            x, y = ev.value
            self._pad_axis = set()
            if x < 0: self._pad_axis.add("left")
            if x > 0: self._pad_axis.add("right")
            if y > 0: self._pad_axis.add("up")
            if y < 0: self._pad_axis.add("down")
        elif ev.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self.init_pads()

    def end_frame(self):
        self.click = self.rclick = False
        self.mouse_moved = False
        self.wheel = 0
        self.mouse_used = False

    def take_click(self) -> bool:
        if self.click and not self.mouse_used:
            self.mouse_used = True
            return True
        return False

    def inject(self, action: str):
        """Simulate a single press (used by automated tests/demo)."""
        self._injected.add(action)

    def update(self):
        keys = pygame.key.get_pressed()
        axis = set(self._pad_axis)
        for js in self.joysticks:
            try:
                ax, ay = js.get_axis(0), js.get_axis(1)
            except pygame.error:
                continue
            if ax < -0.5: axis.add("left")
            if ax > 0.5: axis.add("right")
            if ay < -0.5: axis.add("up")
            if ay > 0.5: axis.add("down")
        for act, codes in KEYMAP.items():
            down = any(keys[c] for c in codes) or act in self._pad_held or act in axis or act in self._injected
            if down:
                self.held[act] += 1
                if self.held[act] == 1 and act in ("up", "down", "left", "right"):
                    if act in self.last_dir_order:
                        self.last_dir_order.remove(act)
                    self.last_dir_order.append(act)
            else:
                self.held[act] = 0
                if act in self.last_dir_order:
                    self.last_dir_order.remove(act)
        self._injected.clear()

    def pressed(self, act: str) -> bool:
        return self.held.get(act, 0) > 0

    def triggered(self, act: str) -> bool:
        return self.held.get(act, 0) == 1

    def repeat(self, act: str) -> bool:
        h = self.held.get(act, 0)
        return h == 1 or (h >= self.REPEAT_DELAY and (h - self.REPEAT_DELAY) % self.REPEAT_RATE == 0)

    def dir4(self) -> int:
        """Most recently pressed held direction as numpad dir (2/4/6/8) or 0."""
        from .config import DOWN, LEFT, RIGHT, UP
        m = {"down": DOWN, "left": LEFT, "right": RIGHT, "up": UP}
        for act in reversed(self.last_dir_order):
            if self.held.get(act):
                return m[act]
        return 0

    def consume(self):
        """Clear triggers so the same press is not handled twice."""
        for k, v in self.held.items():
            if v == 1:
                self.held[k] = 2
