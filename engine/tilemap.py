"""Tile map: terrain auto-rendering (RPG-Maker style 3/4 walls), decor objects, passability."""
from __future__ import annotations

import random

import pygame

from . import assets, config

T = config.TILE
FACE_H = 2  # wall faces are two tiles tall


class Terrain:
    def __init__(self, key: str, spec: dict):
        self.key = key
        self.kind = spec.get("kind", "floor")
        self.img = spec.get("img")
        self.variants = spec.get("variants", 1)
        self.face = spec.get("face")
        self.top = tuple(spec.get("top", (18, 17, 22)))
        self.rim = tuple(spec.get("rim", (70, 68, 78)))
        self.passable = spec.get("passable", self.kind == "floor")
        self.weights = spec.get("weights")


class MapObject:
    """Static decor sprite occupying a footprint of tiles."""

    def __init__(self, d: dict, props: dict):
        self.spr = d["spr"]
        spec = props.get(self.spr, {})
        self.x, self.y = d["x"], d["y"]
        fw, fh = d.get("foot", spec.get("foot", [1, 1]))
        self.foot = (fw, fh)
        self.solid = d.get("solid", spec.get("solid", True))
        self.layer = d.get("layer", spec.get("layer", "ysort"))   # below | ysort | above
        self.dx, self.dy = d.get("dx", 0), d.get("dy", 0)
        self.flip = d.get("flip", False)
        self.image = assets.image("props/" + self.spr)
        if self.flip:
            self.image = pygame.transform.flip(self.image, True, False)
        # bottom of footprint in pixels (for y-sorting)
        self.base_y = (self.y + fh) * T + self.dy
        self.cells = [(self.x + i, self.y + j) for i in range(fw) for j in range(fh)]

    def draw_pos(self):
        w, h = self.image.get_size()
        fw, fh = self.foot
        px = self.x * T + (fw * T - w) // 2 + self.dx
        py = (self.y + fh) * T - h + self.dy
        return px, py


class TileMap:
    def __init__(self, data: dict):
        self.data = data
        self.id = data["id"]
        self.name = data.get("name", self.id)
        self.w, self.h = data["w"], data["h"]
        terr_db = assets.load_json("db/terrain.json")
        props_db = assets.load_json("db/props.json")
        legend = data["legend"]
        self.terrain: list[list[Terrain | None]] = []
        cache: dict[str, Terrain] = {}
        for row in data["terrain"]:
            line = []
            for ch in row.ljust(self.w)[: self.w]:
                key = legend.get(ch)
                if key is None:
                    line.append(None)
                else:
                    if key not in cache:
                        cache[key] = Terrain(key, terr_db[key])
                    line.append(cache[key])
            self.terrain.append(line)
        while len(self.terrain) < self.h:
            self.terrain.append([None] * self.w)
        self.objects = [MapObject(o, props_db) for o in data.get("objects", [])]
        self.decals = data.get("decals", [])
        self.regions = data.get("regions", [])
        self.lights = data.get("lights", [])
        self.ambient = tuple(data.get("ambient", (255, 255, 255)))
        self.bgm = data.get("bgm")
        self.bgs = data.get("bgs")
        self.block = [[not self._terrain_passable(x, y) for x in range(self.w)] for y in range(self.h)]
        for extra in data.get("block", []):
            x, y = extra
            if self.inside(x, y):
                self.block[y][x] = True
        for extra in data.get("open", []):
            x, y = extra
            if self.inside(x, y):
                self.block[y][x] = False
        for o in self.objects:
            if o.solid and o.layer != "below":
                for (cx, cy) in o.cells:
                    if self.inside(cx, cy):
                        self.block[cy][cx] = True
        self.ground: pygame.Surface | None = None
        self.overlay: pygame.Surface | None = None

    # ------------------------------------------------------------------
    def inside(self, x, y):
        return 0 <= x < self.w and 0 <= y < self.h

    def terr(self, x, y) -> Terrain | None:
        if not self.inside(x, y):
            return None
        return self.terrain[y][x]

    def is_wall(self, x, y) -> bool:
        t = self.terr(x, y)
        return t is None or t.kind == "wall"

    def _terrain_passable(self, x, y):
        t = self.terrain[y][x]
        return t is not None and t.passable

    def passable(self, x, y) -> bool:
        return self.inside(x, y) and not self.block[y][x]

    def face_part(self, x, y) -> int:
        """For a wall cell: 0 = ceiling top, 1 = lower face, 2 = upper face."""
        if not self.is_wall(x, y) or self.terr(x, y) is None:
            return 0
        for k in range(1, FACE_H + 1):
            below = self.terr(x, y + k)
            if below is not None and below.kind != "wall":
                # every cell between must be wall
                if all(self.is_wall(x, y + j) and self.terr(x, y + j) is not None for j in range(1, k)):
                    return k
                return 0
        return 0

    def region_at(self, x, y):
        for r in self.regions:
            rx, ry, rw, rh = r["rect"]
            if rx <= x < rx + rw and ry <= y < ry + rh:
                return r
        return None

    # ------------------------------------------------------------------
    def prerender(self):
        W, H = self.w * T, self.h * T
        ground = pygame.Surface((W, H)).convert()
        ground.fill((6, 6, 8))
        rng = random.Random(hash(self.id) & 0xFFFF)
        shadow_top = assets.image("terrain/shadow_top")
        shadow_left = assets.image("terrain/shadow_left")
        shadow_right = pygame.transform.flip(shadow_left, True, False)
        for y in range(self.h):
            for x in range(self.w):
                t = self.terrain[y][x]
                if t is None:
                    continue
                px, py = x * T, y * T
                if t.kind == "floor":
                    img = assets.image(t.img)
                    n = max(1, img.get_width() // T)
                    if t.weights:
                        v = rng.choices(range(n), weights=t.weights[:n])[0]
                    else:
                        v = rng.randrange(n)
                    ground.blit(img, (px, py), pygame.Rect(v * T, 0, T, T))
                else:
                    part = self.face_part(x, y)
                    if part and t.face:
                        face = assets.image(t.face)
                        n = max(1, face.get_width() // T)
                        v = (x * 7 + (y + part) * 3) % n if n > 1 else 0
                        src_y = (FACE_H - part) * T
                        ground.blit(face, (px, py), pygame.Rect(v * T, src_y, T, T))
                    else:
                        self._draw_ceiling(ground, x, y, t)
        # floor shadows (ambient occlusion along walls)
        for y in range(self.h):
            for x in range(self.w):
                t = self.terrain[y][x]
                if t is None or t.kind != "floor":
                    continue
                px, py = x * T, y * T
                if self.is_wall(x, y - 1):
                    ground.blit(shadow_top, (px, py))
                if self.is_wall(x - 1, y) and self.face_part(x - 1, y) == 0:
                    ground.blit(shadow_left, (px, py))
                if self.is_wall(x + 1, y) and self.face_part(x + 1, y) == 0:
                    ground.blit(shadow_right, (px, py))
        for d in self.decals:
            img = assets.image("decals/" + d["spr"])
            if d.get("flip"):
                img = pygame.transform.flip(img, True, False)
            if d.get("rot"):
                img = pygame.transform.rotate(img, d["rot"])
            ground.blit(img, (d["x"] * T + d.get("dx", 0), d["y"] * T + d.get("dy", 0)))
        for o in self.objects:
            if o.layer == "below":
                ground.blit(o.image, o.draw_pos())
        self.ground = ground

    def _draw_ceiling(self, surf, x, y, t: Terrain):
        px, py = x * T, y * T
        pygame.draw.rect(surf, t.top, (px, py, T, T))
        # subtle texture
        dark = tuple(max(0, c - 5) for c in t.top)
        for i in range(0, T, 8):
            pygame.draw.line(surf, dark, (px, py + i + (x % 2) * 4), (px + T - 1, py + i + (x % 2) * 4))
        rim = t.rim

        def open_(nx, ny):
            tt = self.terr(nx, ny)
            if tt is None:
                return False
            return tt.kind != "wall" or self.face_part(nx, ny) != 0

        if open_(x, y - 1):
            pygame.draw.line(surf, rim, (px, py), (px + T - 1, py), 2)
        if open_(x, y + 1):
            pygame.draw.line(surf, rim, (px, py + T - 2), (px + T - 1, py + T - 2), 2)
        if open_(x - 1, y):
            pygame.draw.line(surf, rim, (px, py), (px, py + T - 1), 2)
        if open_(x + 1, y):
            pygame.draw.line(surf, rim, (px + T - 2, py), (px + T - 2, py + T - 1), 2)
