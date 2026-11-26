"""The map scene: player control, events, camera, lighting, HUD, transfers and system hooks."""
from __future__ import annotations

import copy
import io
import logging
import math
import random

import pygame

from engine import assets, audio, config, settings, ui
from engine.app import Scene
from engine.character import Character, load_sheet
from engine.config import DIRS, DIR_ROW, DOWN, LEFT, RIGHT, UP, TILE as T
from engine.events import GameEvent, Interpreter, eval_cond
from engine.lighting import Lighting
from engine.screen import Screen
from engine.state import GameState, write_save
from engine.tilemap import TileMap

from .monsters import MonsterDirector
from .scares import ScareDirector
from .pictures import Pictures
from .traps import Traps
from .grades import grade_for

log = logging.getLogger(__name__)
W, H = config.SCREEN_W, config.SCREEN_H


class Player(Character):
    def __init__(self, world):
        super().__init__(0, 0, "hero")
        self.world = world
        self.footstep = "step"
        self.hidden = False
        self.stamina = 100.0
        self.exhausted = False

    TURN_FRAMES = 4   # a short tap only turns in place; holding walks

    def update_input(self, inp, can_move: bool):
        if not can_move or self.moving:
            return False
        d = inp.dir4()
        if not d:
            return False
        if d != self.direction and self.stop_count > 1:
            names = {2: "down", 4: "left", 6: "right", 8: "up"}
            if inp.held.get(names[d], 0) < self.TURN_FRAMES:
                self.set_direction(d)
                return False
        dash = inp.pressed("dash") != bool(settings.get("always_dash"))
        if dash and not self.exhausted:
            self.speed = config.DASH_SPEED
        else:
            self.speed = config.WALK_SPEED
        if self.move(d):
            if self.speed > config.WALK_SPEED:
                self.stamina = max(0.0, self.stamina - 3.0)
                if self.stamina <= 0:
                    self.exhausted = True
            return True
        return False

    def update(self):
        super().update()
        if self.speed <= config.WALK_SPEED or not self.moving:
            self.stamina = min(100.0, self.stamina + (0.5 if not self.moving else 0.3))
            if self.exhausted and self.stamina > 30:
                self.exhausted = False

    STEP_BY_FLOOR = {"f_lab": "step_tile", "f_lab_dark": "step_tile", "f_med": "step_tile", "f_checker": "step_tile",
                     "f_grate": "step_metal", "f_metal": "step_metal", "f_core": "step_metal",
                     "f_carpet": "step_soft", "f_carpet_red": "step_soft", "f_wood": "step_soft",
                     "f_water": "step_water"}

    def noise(self) -> float:
        """How far (tiles) the last step carried: blind things hunt by this."""
        if not self.moving:
            return 0.0
        t = self.world.map.terr(self.x, self.y)
        wet = t is not None and t.key == "f_water"
        if self.speed > config.WALK_SPEED:
            return 7.5 if wet else 6.5
        return 3.6 if wet else 2.2

    def on_step(self):
        t = self.world.map.terr(self.x, self.y)
        self.footstep = self.STEP_BY_FLOOR.get(t.key if t else "", "step")
        super().on_step()
        self.world.on_player_step()


class World(Scene):
    def __init__(self, app, state: GameState):
        super().__init__(app)
        self.state = state
        self.screen = Screen()
        self.lighting = Lighting()
        self.message = ui.MessageWindow(app.input)
        self.toasts = ui.Toasts()
        self.balloons = ui.Balloons()
        self.pictures = Pictures()
        self.signal_level = 0.0
        self.foresight = None
        self.noise_mask = 0
        self.traps = Traps(self)
        self.monsters = MonsterDirector(self)
        self.scares = ScareDirector(self)
        self.trails: list = []
        self.player = Player(self)
        self.map: TileMap | None = None
        self.events: list[GameEvent] = []
        self.interpreter: Interpreter | None = None
        self.queue: list = []
        self.parallels: dict[str, Interpreter] = {}
        self.refresh_needed = True
        self.cam_x = self.cam_y = 0.0
        self.cam_lock = None
        self.region = None
        self.region_card = 0
        self.card = None
        self.card_t = 0
        self.t = 0
        self.checkpoint: dict | None = None
        self.hint_alpha = 0.0
        self.hud_alpha = 1.0
        self.interact_target = None
        self.chase_active = False
        self._ambient_target = None
        self._glow_objs = []
        self.letterbox = 0.0
        self.letterbox_target = 0.0
        self.skip_hold = 0
        self.objective_flash = 0
        self.items_db = assets.load_json("db/items.json")
        self.quests_db = assets.load_json("db/quests.json")

    # ------------------------------------------------------------------
    # map loading
    # ------------------------------------------------------------------
    def load_map(self, map_id: str, x: int, y: int, d: int | None = None):
        data = assets.load_json(f"maps/{map_id}.json")
        self.map = TileMap(data)
        self.map.prerender()
        self.state.map_id = map_id
        self.player.moveto(x, y)
        if d:
            self.player.direction = d
        self.player.visible = True
        self.player.through = False   # a hidden (cutscene) player is through=True; never carry that into a new map
        self.events = []
        erased = set(self.state.erased)
        for ed in data.get("events", []):
            if f"{map_id}:{ed['id']}" in erased:
                continue
            ev = GameEvent(ed, self)
            self.events.append(ev)
            # v3.4: a hunter summoned by wrong answers goes back when you leave (or retry): it never waits for you
            for pg in ed.get("pages", []):
                rc = (pg.get("monster") or {}).get("recall")
                if rc:
                    self.state.set_sw(rc, False)
        self.parallels = {}
        self.traps.reset()
        self.noise_mask = 0
        self.monsters.reset()
        self.scares.on_map()
        self.trails = []
        self.foresight = None
        self._ambient_target = None
        self.refresh()
        self.lighting.set_ambient(self.map_ambient(), 0)
        self._ambient_target = self.map_ambient()
        self._glow_objs = []
        for o in self.map.objects:
            gname = "props/" + o.spr + "_glow"
            if assets.has_image(gname):
                self._glow_objs.append((o, assets.image(gname)))
        audio.bgm(self.map.bgm)
        audio.bgs(self.map.bgs, volume=data.get("bgs_vol", 1.0))
        self.region = self.map.region_at(x, y)
        self._water = [(xx, yy) for yy in range(self.map.h) for xx in range(self.map.w)
                       if (self.map.terr(xx, yy) is not None and self.map.terr(xx, yy).key == "f_water")]
        self.snap_camera()
        first = map_id not in self.state.visited_maps
        if first:
            self.state.visited_maps.append(map_id)
        return first

    def refresh(self):
        for ev in self.events:
            ev.refresh()
        self.refresh_needed = False
        if self.map is not None:
            target = self.map_ambient()
            if target != self._ambient_target:
                self._ambient_target = target
                self.lighting.set_ambient(target, 90)

    def map_ambient(self):
        amb = tuple(self.map.ambient)
        for name, col in self.map.data.get("ambient_by_sw", []):
            if self.state.sw(name):
                amb = tuple(col)
        return amb

    def event_by_id(self, ev_id):
        for ev in self.events:
            if ev.id == ev_id:
                return ev
        return None

    def events_at(self, x, y):
        return [e for e in self.events if e.x == x and e.y == y and e.page is not None and not e.erased]

    def char_blocking(self, x, y, mover) -> bool:
        if mover is not self.player and self.player.x == x and self.player.y == y and not self.player.through:
            return True
        for e in self.events:
            if e is mover:
                continue
            if e.x == x and e.y == y and e.blocks():
                if mover is self.player and e.monster is not None:
                    mm = self.monsters.mem.get(e.id) or {}
                    if mm.get("stun", 0) > 0 or mm.get("linger", 0) > 0:
                        continue      # v3.4: a zapped one is frozen and harmless - you can squeeze past it
                return True
        return False

    def sound_falloff(self, ch):
        if ch is self.player:
            return 0.55, 0.0
        dx = ch.x - self.player.x
        dy = ch.y - self.player.y
        dist = math.hypot(dx, dy)
        vol = max(0.0, 1 - dist / 14)
        return vol ** 1.5, max(-1, min(1, dx / 8))

    # ------------------------------------------------------------------
    # event starting
    # ------------------------------------------------------------------
    def busy(self) -> bool:
        return self.interpreter is not None and not self.interpreter.done

    def start_event(self, ev: GameEvent, from_event_touch=False):
        if self.busy() or ev.page is None:
            return
        cmds = ev.page.get("cmds", [])
        if not cmds:
            return
        if not ev.direction_fix and ev.trigger in ("action", "touch") and ev.sheet and ev.monster is None:
            ev.turn_toward(self.player.x, self.player.y)
        self.interpreter = Interpreter(self, ev, cmds)
        ev.locked = True

    def run_common(self, cmds):
        if not self.busy():
            self.interpreter = Interpreter(self, None, cmds)

    def check_action(self):
        p = self.player
        for ev in self.events_at(p.x, p.y):
            if ev.trigger == "action" and ev.priority != "same":
                self.start_event(ev)
                return True
        fx, fy = p.front()
        for ev in self.events_at(fx, fy):
            if ev.trigger in ("action", "touch") and (ev.priority == "same" or ev.through or ev.trigger == "action"):
                self.start_event(ev)
                return True
        return False

    def check_echo_hall(self):
        """반향 회랑: only the tiles the future me walked are safe."""
        hall = self.map.data.get("echo_hall")
        if not hall or self.busy() or self.player.hidden:
            return
        p = self.player
        x0, y0, w, h = hall["rect"]
        if not (x0 <= p.x < x0 + w and y0 <= p.y < y0 + h):
            return
        if not self.state.sw(hall.get("sw", "hall_live")):
            return
        safe = self.__dict__.get("_hall_safe")
        if safe is None or self.__dict__.get("_hall_map") is not self.map:
            safe = {tuple(t) for t in hall["safe"]}
            self._hall_safe, self._hall_map = safe, self.map
        if (p.x, p.y) not in safe:
            if self.monsters.wake_nearest() is not None and not self.state.sw("hall_warned"):
                self.state.set_sw("hall_warned")
                self.notify("발자국을 벗어났다 — 잠든 것이 깨어났다")

    def on_player_step(self):
        p = self.player
        self.check_echo_hall()
        for ev in self.events_at(p.x, p.y):
            if ev.trigger == "touch" and ev.priority != "same":
                self.start_event(ev)
                break
        r = self.map.region_at(p.x, p.y)
        if r is not self.region:
            prev_bgm = (self.region or {}).get("bgm")
            self.region = r
            if r and r.get("name"):
                self.region_card = 150
            new_bgm = (r or {}).get("bgm")
            if new_bgm != prev_bgm and not self.monsters.any_chasing:
                audio.bgm(new_bgm or self.map.bgm, 1500)
            if r and r.get("on_enter"):
                key = f"region:{self.map.id}:{r['name']}"
                if not self.state.sw(key):
                    self.state.set_sw(key)
                    self.run_common(r["on_enter"])

    def check_bump(self):
        """Player walked into a same-priority touch event."""
        p = self.player
        fx, fy = p.front()
        for ev in self.events_at(fx, fy):
            if ev.trigger == "touch" and ev.priority == "same":
                self.start_event(ev)
                return

    def check_auto(self):
        if self.busy():
            return
        for ev in self.events:
            if ev.page is not None and ev.trigger == "auto":
                self.start_event(ev)
                return

    # ------------------------------------------------------------------
    # update
    # ------------------------------------------------------------------
    def update(self):
        self.t += 1
        st = self.state
        st.playtime += 1 / config.FPS
        if self.refresh_needed:
            self.refresh()
        self.screen.update()
        self.lighting.update()
        self.toasts.update()
        self.balloons.update()
        self.pictures.update()
        if self.card_t > 0:
            self.card_t -= 1
        if self.region_card > 0:
            self.region_card -= 1
        if self.objective_flash > 0:
            self.objective_flash -= 1
        self.letterbox += (self.letterbox_target - self.letterbox) * 0.12
        skip = self.map.data.get("skip") if self.map else None
        if skip and self.letterbox_target > 0 and self.busy():
            if self.inp.pressed("cancel") or self.inp.pressed("skip"):
                self.skip_hold += 1
                if self.skip_hold > 70:
                    self.skip_hold = 0
                    self.do_skip(skip)
                    return
            else:
                self.skip_hold = 0

        # interpreter
        if self.interpreter:
            self.interpreter.update()
            if self.interpreter and self.interpreter.done:
                if self.interpreter.event:
                    self.interpreter.event.locked = False
                self.interpreter = None
                if self.refresh_needed:
                    self.refresh()
        self.check_auto()
        if self.done:
            return

        # parallels
        for ev in self.events:
            if ev.page is not None and ev.trigger == "parallel":
                it = self.parallels.get(ev.id)
                if it is None or it.event is not ev or it.done:
                    if it is not None and it.done:
                        # restart loop next frame
                        self.parallels.pop(ev.id, None)
                        continue
                    self.parallels[ev.id] = Interpreter(self, ev, ev.page.get("cmds", []), parallel=True)
                self.parallels[ev.id].update()
            else:
                self.parallels.pop(ev.id, None)

        # player
        can_move = not self.busy() and not self.message.active and self.screen.fade < 1 and not self.player.hidden
        was_moving = self.player.moving
        if can_move and not self.player.moving:
            if self.inp.triggered("ok"):
                if self.check_action():
                    self.inp.consume()
            elif self.inp.triggered("menu"):
                self.inp.consume()
                self.open_menu()
            elif self.inp.triggered("cancel"):
                self.inp.consume()
                self.open_menu()
            elif self.inp.triggered("light") and st.has_flashlight:
                st.flashlight = not st.flashlight
                audio.se("flashlight", 0.7)
            elif self.inp.triggered("log"):
                self.inp.consume()
                self.open_log()
            elif self.inp.triggered("trap"):
                self.inp.consume()
                self.traps.place()
            elif self.inp.triggered("help"):
                self.inp.consume()
                self.open_controls()
        if not self.busy() and not self.player.moving:
            d = self.inp.dir4()
            moved = self.player.update_input(self.inp, can_move)
            if not moved and d and can_move:
                self.check_bump()
        self.player.update()
        # continuous walking: start the next step in the same frame the previous one ends
        if was_moving and not self.player.moving and can_move and not self.busy():
            self.player.update_input(self.inp, True)
        for ev in self.events:
            ev.update()
            if ev.page is not None and ev.page.get("trail") and ev.visible:
                last = ev.__dict__.get("_trail_last")
                if last != (ev.x, ev.y):
                    ev._trail_last = (ev.x, ev.y)
                    if ev.opacity > 0:
                        self.trails.append([ev.x, ev.y, self.t, ev.direction])
        if self.trails and self.t - self.trails[0][2] > 660:
            self.trails = [tr for tr in self.trails if self.t - tr[2] <= 660]
        self.traps.update()
        self.monsters.update()
        self.scares.update()
        if self.noise_mask > 0:
            self.noise_mask -= 1
        self.update_foresight()
        if getattr(self, "fs_interp", None) is not None:
            self.fs_interp.update()
            if self.fs_interp.done:
                self.fs_interp = None
        if (getattr(self, "pending_checkpoint", False) and not self.busy() and not self.monsters.any_chasing
                and not self.player.hidden and not self.player.moving and not self.message.active
                and self.app.top is self and self.screen.fade < 0.01 and not self.monster_close(6)):
            # v3.4: never a retry point with one of them within a few steps (even a stunned or resting one):
            # a checkpoint there is a death loop
            self.pending_checkpoint = False
            self.checkpoint_save()

        # flashlight battery
        if st.has_flashlight and st.flashlight:
            st.battery = max(0.0, st.battery - 0.0045)
            if st.battery <= 0:
                st.flashlight = False
                self.notify("손전등 배터리가 다 됐다", "battery")

        self.update_camera()
        self.update_hint()
        self.hud_alpha += ((0.0 if self.busy() and self.message.active else 1.0) - self.hud_alpha) * 0.15

    def update_hint(self):
        target = None
        if not self.busy() and not self.player.moving:
            fx, fy = self.player.front()
            for ev in self.events_at(fx, fy) + self.events_at(self.player.x, self.player.y):
                if ev.trigger == "action" and ev.page and ev.page.get("cmds"):
                    target = ev
                    break
        if target is not self.interact_target:
            self.interact_target = target
        goal = 1.0 if target else 0.0
        self.hint_alpha += (goal - self.hint_alpha) * 0.25

    # ------------------------------------------------------------------
    # camera
    # ------------------------------------------------------------------
    def _cam_goal(self):
        if self.cam_lock is not None:
            gx, gy = self.cam_lock
        else:
            gx = self.player.real_x + T / 2 - W / 2
            gy = self.player.real_y + T / 2 - H / 2 - 8
        mw, mh = self.map.w * T, self.map.h * T
        gx = (mw - W) / 2 if mw <= W else max(0, min(mw - W, gx))
        gy = (mh - H) / 2 if mh <= H else max(0, min(mh - H, gy))
        return gx, gy

    def snap_camera(self):
        self.cam_x, self.cam_y = self._cam_goal()

    def update_camera(self):
        gx, gy = self._cam_goal()
        k = 0.32 if self.cam_lock is None else 0.08
        self.cam_x += (gx - self.cam_x) * k
        self.cam_y += (gy - self.cam_y) * k
        if abs(gx - self.cam_x) < 0.3:
            self.cam_x = gx
        if abs(gy - self.cam_y) < 0.3:
            self.cam_y = gy

    def camera_to(self, x=None, y=None, target=None, frames=60):
        if target == "player" or (x is None and target is None):
            self.cam_lock = None
        else:
            if target:
                ev = self.event_by_id(target)
                x, y = (ev.x, ev.y) if ev else (self.player.x, self.player.y)
            self.cam_lock = (x * T + T / 2 - W / 2, y * T + T / 2 - H / 2)
        for _ in range(frames):
            yield

    # ------------------------------------------------------------------
    # drawing
    # ------------------------------------------------------------------
    def draw(self, surf):
        ox, oy = self.screen.offset()
        cx, cy = int(self.cam_x) - ox, int(self.cam_y) - oy
        scene = surf
        scene.fill((4, 4, 6))
        scene.blit(self.map.ground, (-cx, -cy))
        self.draw_water(scene, cx, cy)
        self.traps.draw(scene, cx, cy)
        # y-sorted sprites
        drawables = []
        for o in self.map.objects:
            if o.layer == "ysort":
                drawables.append((o.base_y, 0, o))
        for ev in self.events:
            if ev.page is not None and ev.visible:
                drawables.append((ev.sort_y, 1, ev))
        if self.player.visible:
            drawables.append((self.player.sort_y + 0.5, 2, self.player))
        drawables.sort(key=lambda d: (d[0], d[1]))
        for _, kind, obj in drawables:
            if kind == 0:
                px, py = obj.draw_pos()
                img = obj.image
                if px - cx > W or py - cy > H or px - cx + img.get_width() < 0 or py - cy + img.get_height() < 0:
                    continue
                scene.blit(img, (px - cx, py - cy))
            elif kind == 1 and obj.monster is not None:
                self.draw_monster(scene, obj, cx, cy)
            else:
                obj.draw(scene, cx, cy)
        for o in self.map.objects:
            if o.layer == "above":
                px, py = o.draw_pos()
                scene.blit(o.image, (px - cx, py - cy))
        self.pictures.draw_world(scene, cx, cy)
        # lighting
        self.lighting.render(scene, cx, cy, self.collect_lights(), self.flashlight_params())
        self.draw_glows(scene, cx, cy)
        self.traps.draw_glows(scene, cx, cy)
        self.scares.draw(scene, cx, cy)
        self.draw_trails(scene, cx, cy)
        g = grade_for(self.map.id, self.map.data, self.state) if self.lighting.active else None
        if g:
            scene.fill(g[0], special_flags=pygame.BLEND_RGB_MULT)
            if any(g[1]):
                scene.fill(g[1], special_flags=pygame.BLEND_RGB_ADD)
        self.balloons.draw(scene, cx, cy)
        self.draw_hint(scene, cx, cy)
        self.pictures.draw_screen(scene)
        self.screen.apply(scene)
        if self.letterbox < 0.5:
            self.draw_hud(scene)
        self.draw_foresight(scene)
        self.draw_letterbox(scene)
        self.message.draw(scene)
        self.toasts.draw(scene, max(34, self.foresight_bottom() + 4))
        self.draw_cards(scene)

    def draw_water(self, scene, cx, cy):
        if not getattr(self, "_water", None):
            return
        sheet = assets.image("terrain/water_shimmer")
        fr = (self.t // 12) % 4
        area = pygame.Rect(fr * T, 0, T, T)
        x0, y0 = cx // T - 1, cy // T - 1
        x1, y1 = x0 + W // T + 3, y0 + H // T + 3
        for (x, y) in self._water:
            if x0 <= x <= x1 and y0 <= y <= y1:
                scene.blit(sheet, (x * T - cx, y * T - cy), area, special_flags=pygame.BLEND_RGB_ADD)

    def collect_lights(self):
        lights = []
        for L in self.map.lights:
            if L.get("sw") and not self.state.sw(L["sw"]):
                continue
            if L.get("nsw") and self.state.sw(L["nsw"]):
                continue
            lights.append({**L, "x": L["x"] * T + T / 2 + L.get("dx", 0), "y": L["y"] * T + T / 2 + L.get("dy", 0)})
        for ev in self.events:
            if ev.light and ev.page is not None and ev.visible:
                L = ev.light
                lights.append({**L, "x": ev.real_x + T / 2 + L.get("dx", 0), "y": ev.real_y + T / 2 + L.get("dy", 0)})
        # the receiver's eye glows in the dark
        for ev in self.events:
            if ev.monster is not None and ev.page is not None and ev.visible and not ev.erased:
                chasing = self.monsters._m(ev).get("chasing")
                if ev.monster.get("blind"):
                    # the echoes: no eye, only a faint cold throat light and pale skin catching what light there is
                    lights.append({"x": ev.real_x + T / 2, "y": ev.real_y + T - 44, "r": 46 if chasing else 38,
                                   "color": (70, 120, 120) if chasing else (50, 80, 84), "flicker": 0.15})
                    continue
                # its static head throws a flickering TV-snow light around itself (red when it hunts)
                lights.append({"x": ev.real_x + T / 2, "y": ev.real_y + T - 84, "r": 62 if chasing else 48,
                               "color": (230, 60, 40) if chasing else (120, 130, 150), "flicker": 0.45})
                # the open chest throws a dim red light over its own body, so its shape reads in the dark
                lights.append({"x": ev.real_x + T / 2, "y": ev.real_y + T - 40, "r": 70 if chasing else 58,
                               "color": (120, 34, 26) if chasing else (92, 30, 24), "flicker": 0.2})
        # faint personal light so the player is never fully invisible
        p = self.player
        lights.append({"x": p.real_x + T / 2, "y": p.real_y + T / 2 - 8, "r": 70, "color": (78, 74, 72)})
        return lights

    def flashlight_params(self):
        st = self.state
        p = self.player
        if not (st.has_flashlight and st.flashlight) or not p.visible:
            return None
        power = 1.0 if st.battery > 20 else 0.35 + 0.65 * st.battery / 20
        if st.battery < 15 and random.random() < 0.04:
            power *= 0.3
        dx, dy = DIRS[p.direction]
        return (p.real_x + T / 2 + dx * 6, p.real_y + T / 2 - 6 + dy * 4, p.direction, power)

    def draw_monster(self, scene, ev, cx, cy):
        """The receiver: signal tearing through its sprite, a red afterimage while it hunts."""
        img = ev.frame()
        if img is None or not ev.visible or ev.opacity <= 0:
            return
        if ev.opacity < 255 or ev.tint:
            ev.draw(scene, cx, cy)
            return
        x, y = ev.screen_pos(cx, cy, img)
        chasing = self.monsters._m(ev).get("chasing")
        if chasing:
            ghost = img.copy()
            ghost.fill((255, 50, 40, 70), special_flags=pygame.BLEND_RGBA_MULT)
            dx, dy = DIRS[ev.direction]
            scene.blit(ghost, (x - dx * 5 + random.randint(-1, 1), y - dy * 5))
        w, h = img.get_size()
        if random.random() < (0.16 if chasing else 0.06):
            y0 = random.randrange(4, h - 10)
            hh = random.randint(2, 8)
            off = random.choice((-4, -3, -2, 2, 3, 4))
            scene.blit(img, (x, y), pygame.Rect(0, 0, w, y0))
            scene.blit(img, (x + off, y + y0), pygame.Rect(0, y0, w, hh))
            scene.blit(img, (x, y + y0 + hh), pygame.Rect(0, y0 + hh, w, h - y0 - hh))
        else:
            scene.blit(img, (x, y))

    def draw_glows(self, scene, cx, cy):
        """Emissive sprites (screens, indicator LEDs) drawn after lighting so they glow in the dark."""
        for ev in self.events:
            if ev.page is None or not ev.visible:
                continue
            if ev.sheet and ev.opacity > 0 and (ev.monster is not None or ev.sheet.startswith("receiver"))                     and assets.has_image("chars/" + ev.sheet + "_glow"):
                gf = load_sheet(ev.sheet + "_glow")[DIR_ROW[ev.direction]][(0, 1, 2, 1)[ev.pattern % 4]]
                fr = ev.frame()
                gx, gy = ev.screen_pos(cx, cy, fr)
                if ev.opacity >= 255 or (self.t // 2) % 2:
                    scene.blit(gf, (gx, gy), special_flags=pygame.BLEND_RGB_ADD)
                    self.draw_static_head(scene, ev, gx, gy)
                continue
            if ev.sheet and ev.sheet.startswith("ghost_") and ev.opacity > 0:
                # 신호 잔상: apparitions give off their own cold light, so they read in the dark
                fr = ev.frame()
                if fr is not None:
                    gx, gy = ev.screen_pos(cx, cy, fr)
                    k = ev.opacity / 255 * (0.55 + 0.12 * math.sin(self.t / 7 + ev.x))
                    if random.random() < 0.04:
                        k *= 0.3
                    lum = fr.copy()
                    lum.fill((int(150 * k), int(210 * k), int(235 * k)), special_flags=pygame.BLEND_RGB_MULT)
                    scene.blit(lum, (gx + random.choice((0, 0, 0, 1, -1)), gy), special_flags=pygame.BLEND_RGB_ADD)
            g = ev.page.get("glow")
            if g:
                img = assets.image(g)
                fr = ev.frame()
                ih = fr.get_height() if fr else T
                x = ev.real_x - cx + (T - img.get_width()) / 2
                y = ev.real_y - cy + T - ih - ev.offset_y
                if (self.t // 30) % 7 or not ev.page.get("glow_blink"):
                    scene.blit(img, (x, y), special_flags=pygame.BLEND_RGB_ADD)
        for o, gimg in self._glow_objs:
            px, py = o.draw_pos()
            if o.flip:
                gimg = pygame.transform.flip(gimg, True, False)
            scene.blit(gimg, (px - cx, py - cy), special_flags=pygame.BLEND_RGB_ADD)

    def draw_trails(self, scene, cx, cy):
        """Footprints of the me 11 seconds ahead: cold light that fades as the 11 seconds run out."""
        for x, y, t0, d in self.trails:
            age = self.t - t0
            k = max(0.0, 1 - age / 660)
            if k <= 0:
                continue
            v = int(150 * k ** 0.7)
            if age > 540 and (self.t // 4) % 2:
                v //= 2                                   # the last second: it flickers out
            col = (int(v * 0.45), v, int(v * 0.9))
            bx, by = x * T - cx, y * T - cy
            vertical = d in (UP, DOWN)
            for i, (ox, oy) in enumerate(((10, 8), (19, 20)) if vertical else ((8, 12), (20, 19))):
                r = pygame.Rect(bx + ox, by + oy, 4 if vertical else 6, 6 if vertical else 4)
                scene.fill(col, r, special_flags=pygame.BLEND_RGB_ADD)

    def _static_tex(self, w, h):
        """A few frames of TV snow (with scanlines) reused for every static head of that size."""
        key = (w, h)
        cache = self.__dict__.setdefault("_static_cache", {})
        if key not in cache:
            texs = []
            for _ in range(10):
                s = pygame.Surface((w, h), pygame.SRCALPHA)
                for yy in range(h):
                    dim = 0.55 if yy % 2 else 1.0
                    band = random.random() < 0.08
                    for xx in range(w):
                        v = random.randint(0, 230) * dim
                        if band:
                            v = min(255, v * 1.6 + 30)
                        s.set_at((xx, yy), (int(v), int(v), int(min(255, v + 10)), 255))
                texs.append(s)
            cache[key] = texs
        return cache[key]

    def draw_static_head(self, scene, ev, x, y):
        """잡음 인간: where its head should be, live static boils - and glows in the dark."""
        name = "chars/" + ev.sheet + "_head"
        if not assets.has_image(name):
            return
        mk = load_sheet(ev.sheet + "_head")[DIR_ROW[ev.direction]][(0, 1, 2, 1)[ev.pattern % 4]]
        w, h = mk.get_size()
        tex = random.choice(self._static_tex(w, h)).copy()
        chasing = ev.monster is not None and self.monsters._m(ev).get("chasing")
        if chasing:
            k = 210 + random.randint(-30, 40)
            tex.fill((min(255, k + 40), int(k * 0.55), int(k * 0.5), 255), special_flags=pygame.BLEND_RGBA_MULT)
        else:
            k = 120 + random.randint(-20, 30)
            if random.random() < 0.03:
                k = 230                               # a burst of signal
            tex.fill((k, k, min(255, k + 12), 255), special_flags=pygame.BLEND_RGBA_MULT)
        tex.blit(mk, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        jx = random.choice((0, 0, 0, -1, 1)) if not chasing else random.randint(-2, 2)
        scene.blit(tex, (x + jx, y), special_flags=pygame.BLEND_RGB_ADD)
        if chasing and random.random() < 0.5:
            # a single red point swimming in the snow: the only thing in there that looks back
            rows = [yy for yy in range(0, h, 3) if mk.get_at((w // 2, yy))[3]]
            if rows:
                ry = rows[len(rows) // 2] + random.randint(-2, 2)
                pygame.draw.circle(scene, (255, 60, 40), (x + w // 2 + random.randint(-3, 3), y + ry), 2)

    def draw_hint(self, scene, cx, cy):
        if self.hint_alpha < 0.05 or not self.interact_target:
            return
        ev = self.interact_target
        fr = ev.frame()
        h = fr.get_height() if fr else T
        x = int(ev.real_x - cx + T / 2)
        y = int(ev.real_y - cy + T - h - ev.offset_y - 10 - 2 * math.sin(self.t / 10))
        icon = assets.image("ui/interact")
        icon = icon.copy()
        icon.set_alpha(int(255 * self.hint_alpha))
        scene.blit(icon, (x - icon.get_width() // 2, y - icon.get_height()))
        if ev.hint:
            # v3.4: a document already read says so (people kept reopening the same notes)
            read = self.doc_read(ev)
            label = assets.text("[Z] " + ev.hint + (" · 읽음" if read else ""), "small", ui.DIM if read else ui.INK)
            box = ui.window(label.get_width() + 10, 16, alpha=200).copy()
            box.set_alpha(int(220 * self.hint_alpha))
            bx = max(2, min(W - box.get_width() - 2, x - box.get_width() // 2))
            by = y - icon.get_height() - 18
            scene.blit(box, (bx, by))
            label.set_alpha(int(255 * self.hint_alpha))
            scene.blit(label, (bx + 5, by + 2))

    def doc_read(self, ev) -> bool:
        """True if this event's page shows documents and every one of them is already read."""
        ids = []

        def walk(cmds):
            for c in cmds or ():
                if isinstance(c, dict):
                    if c.get("op") == "doc" and c.get("id"):
                        ids.append(c["id"])
                    for k in ("then", "else", "cmds", "branches"):
                        v = c.get(k)
                        if isinstance(v, list):
                            if v and isinstance(v[0], list):
                                for b in v:
                                    walk(b)
                            else:
                                walk(v)
        walk((ev.page or {}).get("cmds"))
        return bool(ids) and all(i in self.state.documents for i in ids)

    def current_objective(self):
        st = self.state
        for q in self.quests_db["quests"]:
            if q.get("optional"):
                continue
            if q["id"] in st.quests_done:
                continue
            if q.get("requires") and not all(r in st.quests_done for r in q["requires"]):
                continue
            for o in q["objectives"]:
                if o["id"] not in st.objectives_done:
                    return q, o
            return q, None
        return None, None

    def draw_hud(self, surf):
        a = self.hud_alpha
        if a < 0.05:
            return
        st = self.state
        # objective
        q, o = self.current_objective()
        if o and settings.get("show_objective", True):
            col = ui.AMBER if self.objective_flash and (self.objective_flash // 6) % 2 else ui.INK
            txt = assets.text("▸ " + o["text"], "small", col)
            box = ui.window(txt.get_width() + 14, 18, alpha=170).copy()
            box.set_alpha(int(255 * a))
            surf.blit(box, (8, 8))
            txt.set_alpha(int(255 * a))
            surf.blit(txt, (15, 11))
        # flashlight battery + stamina
        if st.has_flashlight:
            x0, y0 = 10, H - 22
            icon = assets.image("ui/hud_battery")
            surf.blit(icon, (x0, y0))
            cells = 5
            lvl = math.ceil(st.battery / 100 * cells)
            for i in range(cells):
                col = (210, 200, 160) if i < lvl else (40, 40, 44)
                if lvl <= 1 and i == 0 and (self.t // 15) % 2:
                    col = ui.RED
                pygame.draw.rect(surf, col, (x0 + 4 + i * 5, y0 + 4, 4, 8))
            if not st.flashlight:
                surf.blit(assets.text("OFF", "small", ui.DIM), (x0 + 34, y0 + 2))
        # radio interference: the radio hears it before you see it
        if st.has("radio"):
            x0, y0 = 66 if st.has_flashlight else 10, H - 22
            lvl = self.signal_level
            lab = assets.text("무전", "small", ui.RED if lvl > 0.55 and (self.t // 10) % 2 else ui.DIM)
            surf.blit(lab, (x0, y0 + 1))
            for i in range(5):
                on = lvl * 5 > i + (random.random() * 0.6 if lvl > 0 else 1)
                hgt = 3 + i * 2
                col = (ui.RED if lvl > 0.55 else (200, 170, 90)) if on else (40, 40, 44)
                pygame.draw.rect(surf, col, (x0 + 26 + i * 4, y0 + 12 - hgt, 3, hgt))
        p = self.player
        if p.stamina < 99:
            w = 40
            x0, y0 = W // 2 - w // 2, H - 10
            pygame.draw.rect(surf, (20, 20, 22), (x0 - 1, y0 - 1, w + 2, 4))
            col = ui.RED if p.exhausted else (170, 168, 160)
            pygame.draw.rect(surf, col, (x0, y0, int(w * p.stamina / 100), 2))
        # echo traps
        n = st.count("trap")
        if n or self.traps.traps:
            x0 = (66 if st.has_flashlight else 10) + (56 if st.has("radio") else 0)
            y0 = H - 22
            surf.blit(assets.image("icons/trap"), (x0, y0))
            surf.blit(assets.text(f"×{n}  [G]", "small", ui.INK if n else ui.DIM), (x0 + 18, y0 + 1))

    def do_skip(self, skip):
        from engine.events import Interpreter
        audio.voice(None)
        for s in skip.get("switches", []):
            self.state.set_sw(s)
        self.letterbox_target = 0.0
        self.message.active = False
        self.message.lines = []
        self.message.choices = None
        self.message.open_k = 0
        self.pictures.clear()
        self.screen.tint_to((0, 0, 0, 0), 0)
        self.cam_lock = None
        self.player.visible = True
        self.player.through = False   # skipped cutscenes never got to run their "show player" step
        if self.interpreter and self.interpreter.event:
            self.interpreter.event.locked = False
        self.interpreter = Interpreter(self, None, [
            {"op": "fade_out", "frames": 20},
            {"op": "transfer", "map": skip["map"], "x": skip["x"], "y": skip["y"], "dir": skip.get("dir", 2),
             "fade": "none", "se": None},
            {"op": "fade_in", "frames": 30}])

    def draw_letterbox(self, surf):
        if self.letterbox < 0.01:
            return
        h = int(38 * self.letterbox)
        pygame.draw.rect(surf, (0, 0, 0), (0, 0, W, h))
        pygame.draw.rect(surf, (0, 0, 0), (0, H - h, W, h))
        if self.skip_hold or (self.map.data.get("skip") and self.letterbox > 0.9 and self.busy()):
            t = assets.text("Esc 길게: 건너뛰기", "small", (90, 90, 96), shadow=None)
            surf.blit(t, (W - t.get_width() - 8, H - 15))
            if self.skip_hold:
                pygame.draw.rect(surf, (150, 52, 48), (W - t.get_width() - 8, H - 4, int(t.get_width() * self.skip_hold / 70), 2))

    def draw_cards(self, surf):
        if self.region_card > 0 and self.region and not self.card_t:
            k = min(1, self.region_card / 20, (150 - self.region_card) / 20)
            img = assets.text(self.region["name"], "bold", ui.INK)
            img.set_alpha(int(230 * k))
            x = W - img.get_width() - 14
            pygame.draw.line(surf, (120, 116, 110), (x - 6, 21), (W - 10, 21))
            surf.blit(img, (x, 7))
        if self.card_t > 0 and self.card:
            title, sub = self.card
            total = 240
            el = total - self.card_t
            k = min(1, el / 40, self.card_t / 40)
            band = pygame.Surface((W, 56), pygame.SRCALPHA)
            band.fill((0, 0, 0, int(160 * k)))
            surf.blit(band, (0, H // 2 - 40))
            t1 = assets.text(title, "large", ui.INK)
            t1.set_alpha(int(255 * k))
            surf.blit(t1, ((W - t1.get_width()) // 2, H // 2 - 34))
            if sub:
                t2 = assets.text(sub, "small", ui.DIM)
                t2.set_alpha(int(255 * k))
                surf.blit(t2, ((W - t2.get_width()) // 2, H // 2 - 10))
            lw = int(min(1, el / 50) * 160)
            pygame.draw.line(surf, (150, 52, 48), (W // 2 - lw, H // 2 - 15), (W // 2 + lw, H // 2 - 15))

    # ------------------------------------------------------------------
    # services used by the interpreter
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # lead signal (선행 신호): my own voice, 11 seconds ahead
    # ------------------------------------------------------------------
    def start_foresight(self, text, then=None, frames=660):
        self.foresight = {"text": text, "t": int(frames), "total": int(frames), "then": then, "done": 0}

    def update_foresight(self):
        f = self.foresight
        if not f:
            return
        if f["done"]:
            f["done"] -= 1
            if f["done"] <= 0:
                self.foresight = None
            return
        if f["t"] > 0:
            f["t"] -= 1
            if f["t"] in (180, 120, 60):
                audio.se("blip", 0.35)
            return
        if f["then"]:
            if self.player.moving:
                return
            if self.busy():
                if not self.player.hidden:
                    return
                # you are in a locker when the moment comes: it happens anyway, alongside you
                self.fs_interp = Interpreter(self, None, f["then"], parallel=True)
            else:
                self.interpreter = Interpreter(self, None, f["then"])
        f["done"] = 70
        audio.se("static", 0.4)

    def foresight_lines(self):
        return ui.wrap_plain(self.foresight["text"], 236, "small")[:2] if self.foresight else []

    def foresight_bottom(self):
        """y just under the lead-signal panel (0 when it is not shown)."""
        return 8 + 22 + 12 * len(self.foresight_lines()) if self.foresight else 0

    def draw_foresight(self, surf):
        f = self.foresight
        if not f:
            return
        a = 1.0 if not f["done"] else f["done"] / 70
        sec = max(0, math.ceil(f["t"] / 60))
        lines = self.foresight_lines()
        w = 252
        h = 22 + 12 * len(lines)
        x, y = W - w - 8, 8
        box = ui.window(w, h, "future", alpha=200).copy()
        box.set_alpha(int(255 * a))
        surf.blit(box, (x, y))
        jit = random.randint(-1, 1) if random.random() < 0.15 else 0
        head = "선행 신호 · 11초 뒤의 나" if not f["done"] else "선행 신호 · 지금"
        col = (120, 228, 206) if not f["done"] else ui.RED
        t1 = assets.text(head, "small", col)
        t1.set_alpha(int(255 * a))
        surf.blit(t1, (x + 7 + jit, y + 4))
        if not f["done"]:
            t2 = assets.text(f"{sec:02d}", "small", ui.RED if sec <= 3 and (self.t // 8) % 2 else (200, 240, 230))
            surf.blit(t2, (x + w - 20, y + 4))
            bw = int((w - 14) * f["t"] / max(1, f["total"]))
            pygame.draw.rect(surf, (58, 150, 138), (x + 7, y + 16, bw, 1))
        for i, ln in enumerate(lines):
            t3 = assets.text(ln, "small", ui.INK)
            t3.set_alpha(int(235 * a))
            surf.blit(t3, (x + 7, y + 19 + i * 12))

    def notify(self, text, icon=None):
        self.toasts.push(text, icon)

    def balloon(self, ch, kind):
        self.balloons.add(ch, kind)

    def title_card(self, title, sub=""):
        self.card = (title, sub)
        self.card_t = 240

    def hurt_flash(self):
        self.screen.hurt = 20
        self.screen.shake(4, 14)
        audio.se("hurt")

    def complete_objective(self, oid):
        st = self.state
        if oid in st.objectives_done:
            return
        # progress is a retry point too (taken once things are calm, see update)
        self.pending_checkpoint = True
        st.objectives_done.append(oid)
        quests = self.quests_db["quests"]
        for at, q in enumerate(quests):
            ids = [o["id"] for o in q["objectives"]]
            if oid in ids and all(i in st.objectives_done for i in ids) and q["id"] not in st.quests_done:
                st.quests_done.append(q["id"])
                if not q.get("optional"):
                    # v3.4: a whole later chapter is done - every earlier one is behind us, even if a step in it
                    # was gone around; the HUD must never keep pointing back at it
                    for q0 in quests[:at]:
                        if not q0.get("optional") and q0["id"] not in st.quests_done:
                            st.quests_done.append(q0["id"])
        self.objective_flash = 60
        audio.se("objective", 0.6)
        self.refresh_needed = True

    def transfer(self, map_id, x, y, d=None, fade="black", se=None):
        if se:
            audio.se(se)
        if fade != "none":
            col = (255, 255, 255) if fade == "white" else (0, 0, 0)
            yield from self.screen.fade_out(18, col)
        prev = self.state.map_id
        first = self.load_map(map_id, x, y, d)
        self.checkpoint_save()
        for _ in range(4):
            yield
        if fade != "none":
            yield from self.screen.fade_in(18)
        if first and self.map.data.get("card"):
            c = self.map.data["card"]
            self.title_card(c[0], c[1] if len(c) > 1 else "")

    def monster_close(self, r):
        p = self.player
        for ev in self.events:
            if ev.monster is not None and ev.page is not None and not ev.erased and ev.visible:
                if (ev.monster or {}).get("dormant"):
                    continue
                # where it is now, and where a retry would put it back
                hx, hy = ev.data.get("x", ev.x), ev.data.get("y", ev.y)
                if abs(ev.x - p.x) + abs(ev.y - p.y) <= r or abs(hx - p.x) + abs(hy - p.y) <= r:
                    return True
        return False

    def checkpoint_save(self):
        self.state.x, self.state.y = self.player.x, self.player.y
        self.state.direction = self.player.direction
        self.checkpoint = copy.deepcopy(self.state.to_dict())
        try:
            write_save(0, self.state, self.save_meta(), self.thumbnail_png())
        except OSError:
            log.exception("autosave failed")

    def save_meta(self):
        q, o = self.current_objective()
        return {"map": self.map.name if self.map else "", "chapter": q["title"] if q else "",
                "playtime": self.state.playtime}

    def thumbnail_png(self) -> bytes | None:
        try:
            surf = pygame.Surface((W, H))
            self.draw(surf)
            th = pygame.transform.smoothscale(surf, (160, 90))
            buf = io.BytesIO()
            pygame.image.save(th, buf, "png")
            return buf.getvalue()
        except Exception:
            return None

    def read_document(self, doc_id, new):
        from .scenes.document import DocumentScene
        if new:
            audio.se("paper")
            docs = assets.load_json("db/documents.json")
            self.notify(f"기록 획득: {docs.get(doc_id, {}).get('title', doc_id)}", "document")
        yield from self.app.run_scene(DocumentScene(self.app, doc_id))

    def open_menu(self):
        from .scenes.menu import MenuScene
        audio.se("menu_open", 0.7)
        self.app.push(MenuScene(self.app, self))

    def open_controls(self, first=False):
        from .scenes.controls import ControlsScene
        self.app.push(ControlsScene(self.app, first))

    def show_controls(self):
        from .scenes.controls import ControlsScene
        yield from self.app.run_scene(ControlsScene(self.app, True))

    def open_log(self):
        from .scenes.menu import LogScene
        self.app.push(LogScene(self.app, self.message.log))

    def open_save(self):
        from .scenes.saveload import SaveLoadScene
        self.state.x, self.state.y = self.player.x, self.player.y
        self.state.direction = self.player.direction
        yield from self.app.run_scene(SaveLoadScene(self.app, "save", self))

    def game_over(self, reason=""):
        from .scenes.gameover import GameOverScene
        audio.bgm(None, 200)
        audio.bgs(None, 200)
        audio.loop("heartbeat", None)
        self.state.deaths += 1
        yield from self.app.run_scene(GameOverScene(self.app, self, reason))

    def ending(self, ending_id):
        from .scenes.ending import EndingScene
        self.state.ending = ending_id
        yield from self.app.run_scene(EndingScene(self.app, self, ending_id))

    def puzzle(self, kind, args):
        from .scenes.puzzles import make_puzzle
        result = yield from self.app.run_scene(make_puzzle(self.app, self, kind, args))
        return result

    def call_scene(self, name, args):
        from .scenes import registry
        result = yield from self.app.run_scene(registry.make(name, self.app, self, args))
        return result

    def cutscene(self, cid):
        cmds = assets.load_json("db/cutscenes.json")[cid]
        it = Interpreter(self, None, cmds)
        while not it.done:
            it.update()
            yield

    def hide_in(self, ev, text=None):
        from .scenes.hide import HideScene
        p = self.player
        audio.se("locker_open")
        yield from self.screen.fade_out(10)
        p.visible = False
        p.hidden = True
        p.through = True
        self.hide_locker = (ev.x, ev.y) if ev else (p.x, p.y)
        self.monsters.on_player_hide(ev)
        yield from self.screen.fade_in(6)
        yield from self.app.run_scene(HideScene(self.app, self, ev))
        if self.done:
            return
        audio.se("locker_open")
        p.visible = True
        p.hidden = False
        p.through = False
        p.holding_breath = False
        self.hide_locker = None
        self.monsters.on_player_unhide()

    def set_chase(self, on, ev_id=None):
        self.monsters.set_chase(on, ev_id)

    def restore_checkpoint(self):
        if not self.checkpoint:
            return False
        st = GameState.from_dict(copy.deepcopy(self.checkpoint))
        st.deaths = self.state.deaths
        self.state = st
        self.player.hidden = False
        self.player.through = False
        self.player.stamina = 100
        self.interpreter = None
        self.message.active = False
        self.message.lines = []
        self.message.open_k = 0
        self.screen = Screen()
        self.pictures.clear()
        self.load_map(st.map_id, st.x, st.y, st.direction)
        self.screen.fade = 1.0
        self.run_common([{"op": "fade_in", "frames": 40}])
        return True
