"""Grid-moving characters (player, NPCs, monsters, objects) with RPG-Maker style move routes."""
from __future__ import annotations

import random

import pygame

from . import assets, audio, config
from .config import DIRS, DIR_ROW, DOWN, LEFT, RIGHT, UP, REVERSE, TILE as T

_sheet_cache: dict[str, list[list[pygame.Surface]]] = {}


def load_sheet(name: str) -> list[list[pygame.Surface]]:
    """Return frames[row][col] for a 3x4 character sheet."""
    frames = _sheet_cache.get(name)
    if frames is None:
        img = assets.image("chars/" + name)
        fw, fh = img.get_width() // 3, img.get_height() // 4
        frames = [[img.subsurface((c * fw, r * fh, fw, fh)) for c in range(3)] for r in range(4)]
        _sheet_cache[name] = frames
    return frames


def clear_cache():
    _sheet_cache.clear()


class Character:
    def __init__(self, x=0, y=0, sheet: str | None = None, direction=DOWN):
        self.x, self.y = x, y
        self.real_x, self.real_y = float(x * T), float(y * T)
        self.direction = direction
        self.sheet = sheet
        self.image: pygame.Surface | None = None   # static image (props / doors) instead of sheet
        self.pattern = 1
        self.anim_count = 0.0
        self.speed = config.WALK_SPEED
        self.walk_anime = True
        self.step_anime = False
        self.direction_fix = False
        self.through = False
        self.priority = "same"         # below | same | above
        self.opacity = 255
        self.visible = True
        self.world = None
        self.route: list | None = None
        self.route_index = 0
        self.route_repeat = False
        self.route_skip = True
        self.route_wait = 0
        self.stop_count = 0
        self.bob = 0.0
        self.offset_y = 0
        self.offset_x = 0
        self.tint: tuple | None = None
        self.shake = 0
        self.footstep: str | None = None
        self.step_parity = 0
        self.jitter = 0.0              # horror twitch for monsters

    # ------------------------------------------------------------------
    @property
    def moving(self) -> bool:
        return self.real_x != self.x * T or self.real_y != self.y * T

    def moveto(self, x, y):
        self.x, self.y = x, y
        self.real_x, self.real_y = float(x * T), float(y * T)

    def front(self, d=None):
        dx, dy = DIRS[d or self.direction]
        return self.x + dx, self.y + dy

    def can_pass(self, x, y, d) -> bool:
        dx, dy = DIRS[d]
        nx, ny = x + dx, y + dy
        if self.world is None:
            return True
        if not self.world.map.inside(nx, ny):
            return False
        if self.through:
            return True
        if not self.world.map.passable(nx, ny):
            return False
        return not self.world.char_blocking(nx, ny, self)

    def set_direction(self, d):
        if not self.direction_fix and d:
            self.direction = d

    def move(self, d, turn=True) -> bool:
        if turn:
            self.set_direction(d)
        if self.can_pass(self.x, self.y, d):
            dx, dy = DIRS[d]
            self.x += dx
            self.y += dy
            self.on_step()
            return True
        self.on_bump(d)
        return False

    def on_step(self):
        self.step_parity ^= 1
        if self.footstep and self.world is not None:
            vol, pan = self.world.sound_falloff(self)
            if vol > 0.03:
                audio.se(f"{self.footstep}{self.step_parity + 1}", vol, pan)

    def on_bump(self, d):
        pass

    def turn_toward(self, cx, cy):
        dx, dy = cx - self.x, cy - self.y
        if abs(dx) > abs(dy):
            self.set_direction(RIGHT if dx > 0 else LEFT)
        elif dy != 0:
            self.set_direction(DOWN if dy > 0 else UP)

    def dir_toward(self, cx, cy):
        dx, dy = cx - self.x, cy - self.y
        if abs(dx) > abs(dy):
            return RIGHT if dx > 0 else LEFT
        return DOWN if dy > 0 else UP

    def move_toward(self, cx, cy) -> bool:
        dx, dy = cx - self.x, cy - self.y
        horiz = RIGHT if dx > 0 else LEFT
        vert = DOWN if dy > 0 else UP
        order = [horiz, vert] if abs(dx) > abs(dy) else [vert, horiz]
        if dx == 0:
            order = [vert]
        if dy == 0:
            order = [horiz]
        for d in order:
            if self.move(d):
                return True
        if order:
            self.set_direction(order[0])
        return False

    def move_away(self, cx, cy) -> bool:
        d = REVERSE[self.dir_toward(cx, cy)]
        return self.move(d)

    # ------------------------------------------------------------------
    def set_route(self, route: list, repeat=False, skip=True):
        self.route = list(route)
        self.route_index = 0
        self.route_repeat = repeat
        self.route_skip = skip
        self.route_wait = 0

    @property
    def route_running(self) -> bool:
        return self.route is not None

    def _route_step(self):
        if self.route is None or self.moving or self.route_wait > 0:
            if self.route_wait > 0:
                self.route_wait -= 1
            return
        while self.route is not None:
            if self.route_index >= len(self.route):
                if self.route_repeat and self.route:
                    self.route_index = 0
                else:
                    self.route = None
                return
            cmd = self.route[self.route_index]
            name, _, arg = str(cmd).partition(":")
            done = self._route_command(name, arg)
            if done is None:       # blocked & not skipping -> retry next frame
                return
            self.route_index += 1
            if name in ("up", "down", "left", "right", "fwd", "back", "toward", "away", "random", "wait"):
                return

    def _route_command(self, name, arg):
        dmap = {"up": UP, "down": DOWN, "left": LEFT, "right": RIGHT}
        if name in dmap:
            ok = self.move(dmap[name])
            return True if ok or self.route_skip else None
        if name == "fwd":
            ok = self.move(self.direction)
            return True if ok or self.route_skip else None
        if name == "back":
            ok = self.move(REVERSE[self.direction], turn=False)
            return True if ok or self.route_skip else None
        if name.startswith("turn_"):
            self.set_direction(dmap.get(name[5:], self.direction))
        elif name == "face_player" and self.world:
            p = self.world.player
            self.turn_toward(p.x, p.y)
        elif name == "toward" and self.world:
            p = self.world.player
            self.move_toward(p.x, p.y)
        elif name == "away" and self.world:
            p = self.world.player
            self.move_away(p.x, p.y)
        elif name == "random":
            self.move(random.choice((UP, DOWN, LEFT, RIGHT)))
        elif name == "wait":
            self.route_wait = int(arg or 30)
        elif name == "speed":
            self.speed = float(arg)
        elif name == "through":
            self.through = arg != "off"
        elif name == "se" and getattr(self, "world", None) is not None:
            vol, pan = self.world.sound_falloff(self)
            if vol > 0.03:
                audio.se(arg, vol, pan)
        elif name == "hide":
            self.visible = False
        elif name == "show":
            self.visible = True
        elif name == "opacity":
            self.opacity = int(arg)
        elif name == "se":
            vol, pan = self.world.sound_falloff(self) if self.world else (1, 0)
            audio.se(arg, max(0.2, vol), pan)
        elif name == "dirfix":
            self.direction_fix = arg != "off"
        elif name == "anim":
            self.walk_anime = arg != "off"
        elif name == "step":
            self.step_anime = arg != "off"
        elif name == "pattern":
            self.pattern = int(arg)
        elif name == "jump":
            self.bob = float(arg or 8)
        elif name == "warp":
            wx, _, wy = arg.partition(",")
            self.moveto(int(wx), int(wy))
        return True

    # ------------------------------------------------------------------
    def update(self):
        self._route_step()
        tx, ty = self.x * T, self.y * T
        if self.moving:
            sp = self.speed
            if self.real_x < tx:
                self.real_x = min(tx, self.real_x + sp)
            elif self.real_x > tx:
                self.real_x = max(tx, self.real_x - sp)
            if self.real_y < ty:
                self.real_y = min(ty, self.real_y + sp)
            elif self.real_y > ty:
                self.real_y = max(ty, self.real_y - sp)
            self.stop_count = 0
        else:
            self.stop_count += 1
        self._animate()
        if self.bob > 0:
            self.bob = max(0.0, self.bob - 1.2)
        if self.shake > 0:
            self.shake -= 1

    def _animate(self):
        if self.moving and self.walk_anime and not self.step_anime:
            # one stride per tile, in step with the footstep sound: lead foot out for most of the tile,
            # feet passing (stand frame) as the tile is reached; the lead foot alternates every tile
            rem = abs(self.x * T - self.real_x) + abs(self.y * T - self.real_y)
            prog = 1.0 - min(1.0, rem / T)
            self.pattern = (0 if self.step_parity else 2) if prog < 0.78 else 1
            self.anim_count = 0.0
            return
        if self.moving and self.walk_anime or self.step_anime:
            self.anim_count += self.speed / 2.0 if self.moving else 1.0
            if self.anim_count >= 9:
                self.anim_count = 0
                self.pattern = (self.pattern + 1) % 4
        elif self.walk_anime and not self.step_anime:
            if self.stop_count > 2:
                self.pattern = 1

    def frame(self) -> pygame.Surface | None:
        if self.image is not None:
            return self.image
        if not self.sheet:
            return None
        frames = load_sheet(self.sheet)
        col = (0, 1, 2, 1)[self.pattern % 4]
        return frames[DIR_ROW[self.direction]][col]

    def screen_pos(self, cam_x, cam_y, img: pygame.Surface):
        w, h = img.get_size()
        sx = self.real_x - cam_x + (T - w) / 2 + self.offset_x
        sy = self.real_y - cam_y + T - h - self.offset_y - self.bob
        if self.shake:
            sx += random.randint(-2, 2)
        if self.jitter and random.random() < self.jitter:
            sx += random.choice((-1, 1))
        return int(sx), int(sy)

    @property
    def sort_y(self):
        base = self.real_y + T
        if self.priority == "below":
            return base - 1000
        if self.priority == "above":
            return base + 10000
        return base

    def draw(self, surf: pygame.Surface, cam_x, cam_y):
        if not self.visible or self.opacity <= 0:
            return
        img = self.frame()
        if img is None:
            return
        if self.opacity < 255 or self.tint:
            img = img.copy()
            if self.tint:
                img.fill(self.tint, special_flags=pygame.BLEND_RGBA_MULT)
            if self.opacity < 255:
                img.set_alpha(self.opacity)
        surf.blit(img, self.screen_pos(cam_x, cam_y, img))
