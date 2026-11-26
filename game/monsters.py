"""Monster AI: patrol, sight, A* chase, losing the player when hidden, catching."""
from __future__ import annotations

import heapq
import math
import random

from engine import audio, config
from engine.config import DOWN, LEFT, RIGHT, UP

DIRV = {UP: (0, -1), DOWN: (0, 1), LEFT: (-1, 0), RIGHT: (1, 0)}


def line_of_sight(m, x0, y0, x1, y1) -> bool:
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
    err = dx - dy
    x, y = x0, y0
    while (x, y) != (x1, y1):
        if (x, y) != (x0, y0) and not m.passable(x, y):
            return False
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy
    return True


def astar(world, start, goal, mover, limit=900):
    m = world.map
    if start == goal:
        return []
    openq = [(0, 0, start)]
    came = {start: None}
    g = {start: 0}
    n = 0
    while openq:
        _, _, cur = heapq.heappop(openq)
        if cur == goal:
            break
        n += 1
        if n > limit:
            break
        for d, (dx, dy) in DIRV.items():
            nx, ny = cur[0] + dx, cur[1] + dy
            nxt = (nx, ny)
            if nxt != goal:
                if not m.passable(nx, ny):
                    continue
                if world.char_blocking(nx, ny, mover):
                    continue
            ng = g[cur] + 1
            if ng < g.get(nxt, 1e9):
                g[nxt] = ng
                came[nxt] = (cur, d)
                h = abs(goal[0] - nx) + abs(goal[1] - ny)
                # tie-break toward the straight line so it closes the larger gap first (no zig-zag)
                e = (goal[0] - nx) ** 2 + (goal[1] - ny) ** 2
                heapq.heappush(openq, (ng + h, e, nxt))
    if goal not in came:
        # best effort: closest explored node
        best = min(came, key=lambda p: abs(goal[0] - p[0]) + abs(goal[1] - p[1]))
        goal = best
        if goal == start:
            return []
    path = []
    cur = goal
    while came[cur] is not None:
        prev, d = came[cur]
        path.append(d)
        cur = prev
    return list(reversed(path))


class MonsterDirector:
    def __init__(self, world):
        self.world = world
        self.mem: dict[str, dict] = {}
        self.any_chasing = False
        self.hide_seen = False
        self.forced: set[str] = set()
        self.catching = False
        self.warn_cd = 600
        self.warn_hist: list[float] = []

    def reset(self):
        self.mem.clear()
        self.forced.clear()
        self.any_chasing = False
        self.hide_seen = False
        self.catching = False
        self.warn_cd = 600
        self.warn_hist = []
        audio.loop("heartbeat", None)
        audio.loop("radio_near", None)
        self.world.screen.pulse = 0
        self.world.signal_level = 0.0

    def _m(self, ev):
        mm = self.mem.get(ev.id)
        if mm is None:
            mm = {"chasing": False, "last": None, "search": 0, "lost": 0, "path": [], "repath": 0, "growl": random.randint(60, 200),
                  "mimic": random.randint(420, 900),
                  "home": (ev.x, ev.y)}
            self.mem[ev.id] = mm
        return mm

    def set_chase(self, on, ev_id=None):
        w = self.world
        for ev in w.events:
            if ev.monster is None or (ev_id and ev.id != ev_id):
                continue
            mm = self._m(ev)
            mm["chasing"] = bool(on)
            if on:
                mm["last"] = (w.player.x, w.player.y)
                mm["lost"] = 0
                # a scripted chase knows where the player is only for a short while, then it must see them
                mm["track"] = ev.monster.get("track", 150)
                mm["delay"] = ev.monster.get("delay", 0)
                self.forced.add(ev.id)
            else:
                self.forced.discard(ev.id)

    def on_player_hide(self, locker_ev):
        w = self.world
        self.hide_seen = False
        for ev in w.events:
            if ev.monster is None or ev.page is None:
                continue
            mm = self._m(ev)
            dist = abs(ev.x - w.player.x) + abs(ev.y - w.player.y)
            if mm["chasing"] and dist <= 3 and line_of_sight(w.map, ev.x, ev.y, w.player.x, w.player.y):
                self.hide_seen = True
                mm["target_locker"] = (locker_ev.x, locker_ev.y) if locker_ev else (w.player.x, w.player.y)

    def wake_nearest(self, radius=12):
        """반향 회랑: you stepped where the future you did not - the nearest sleeping one lifts its head."""
        w = self.world
        p = w.player
        best = None
        for ev in w.events:
            mon = ev.monster
            if mon is None or ev.page is None or ev.erased or not mon.get("dormant"):
                continue
            d = abs(ev.x - p.x) + abs(ev.y - p.y)
            if d <= radius and (best is None or d < best[0]):
                best = (d, ev)
        if not best:
            return None
        ev = best[1]
        mm = self._m(ev)
        if mm["chasing"]:
            return ev
        self.set_chase(True, ev.id)
        mm["chase_t"] = 0
        mm["delay"] = ev.monster.get("react", 40)
        ev.turn_toward(p.x, p.y)
        w.balloon(ev, "!")
        vol, pan = w.sound_falloff(ev)
        audio.se("signal_lock", max(0.8, vol), pan)
        w.screen.glitch(20, 0.9)
        return ev

    def on_player_unhide(self):
        self.hide_seen = False
        for mm in self.mem.values():
            mm.pop("lockers", None)
            mm["listen"] = 0

    # v3.3 -------------------------------------------------------------
    LISTEN = 150          # frames it stands at a locker door listening (v3.4: 170 -> 150)
    LISTEN_GRACE = 40     # reaction time before your breathing gives you away (v3.4: 28 -> 40, first-timers)

    def lockers_near(self, spot, radius=6):
        """Lockers it would think of checking: the ones closest to where it lost you come first."""
        w = self.world
        out = []
        for e in w.events:
            if e.page is None or e.erased:
                continue
            if any(isinstance(c, dict) and c.get("op") == "hide" for c in (e.page.get("cmds") or [])):
                d = abs(e.x - spot[0]) + abs(e.y - spot[1])
                if d <= radius:
                    out.append((d, (e.x, e.y)))
        out.sort()
        return [xy for _, xy in out]

    def _front(self, ev, xy):
        """The free tile in front of a locker that is nearest to the monster."""
        m = self.world.map
        best = None
        for dx, dy in DIRV.values():
            t = (xy[0] + dx, xy[1] + dy)
            if not m.passable(*t):
                continue
            d = abs(t[0] - ev.x) + abs(t[1] - ev.y)
            if best is None or d < best[0]:
                best = (d, t)
        return best[1] if best else None

    def listening_at_player(self):
        """0..1: how far into listening at *your* locker door it is (0 = not there)."""
        w = self.world
        hl = getattr(w, "hide_locker", None)
        if not w.player.hidden or hl is None:
            return 0.0
        for mm in self.mem.values():
            if mm.get("lockers") and mm["lockers"][0] == hl and mm.get("listen", 0) > 0:
                return min(1.0, mm["listen"] / self.LISTEN)
        return 0.0

    def give_up(self, ev, mm, prowl=True):
        mm["chasing"] = False
        mm["search"] = 0
        mm["cool"] = 240
        mm.pop("lockers", None)
        mm["listen"] = 0
        mm.pop("inv", None)
        if prowl and not (ev.monster or {}).get("despawn"):
            mm["prowl"] = (ev.monster or {}).get("prowl", 600)
        self.world.balloon(ev, "?")

    def command(self, ev, c):
        mm = self._m(ev)
        if c.get("stop"):
            mm["chasing"] = False
            ev.route = None

    # ------------------------------------------------------------------
    def update(self):
        w = self.world
        p = w.player
        chasing_any = False
        nearest = 99.0
        nearest_idle = 99.0
        for ev in w.events:
            mon = ev.monster
            if mon is None or ev.page is None or ev.erased:
                continue
            mm = self._m(ev)
            if not ev.visible and not mm["chasing"]:
                if ev.route is None:
                    ev.visible, ev.through = True, False
                else:
                    continue        # away in the ducts: neither sees nor is seen
            dist = math.hypot(ev.x - p.x, ev.y - p.y)
            nearest = min(nearest, dist)
            base_sheet = ev.page.get("sheet")
            # stunned by an echo trap: frozen and harmless, then it has lost you
            if mm.get("stun", 0) > 0:
                mm["stun"] -= 1
                ev.route = None
                still = mon.get("stun_sheet") or ("receiver_still" if base_sheet and base_sheet.startswith("receiver") else base_sheet)
                if still and ev.sheet != still:
                    ev.sheet = still
                if mm["stun"] == 0:
                    mm["chasing"] = False
                    mm["was_chasing"] = bool(mon.get("despawn"))   # a stunned hunter slinks off afterwards
                    mm["cool"] = 330            # dazed: it does not take up a chase again for a while
                    mm["linger"] = 330          # ...and stays where it was hit (stun + daze = 11 s)
                    mm["lost"] = 0
                    mm["path"] = []
                    if base_sheet:
                        ev.sheet = base_sheet
                    w.balloon(ev, "?")
                continue
            if not mm["chasing"] and ev.visible:
                nearest_idle = min(nearest_idle, dist)
            blind = bool(mon.get("blind"))
            # perception
            if mm.get("cool", 0) > 0:
                mm["cool"] -= 1
            if blind:
                self.hear(ev, mon, mm, dist)
            elif not p.hidden and not w.busy() and not (mon.get("dormant") and not mm["chasing"]):
                sight = mon.get("sight", 6) + (2 if w.state.flashlight and w.state.has_flashlight else 0)
                if p.speed > config.WALK_SPEED and p.moving:
                    sight += 2
                if not mm["chasing"]:
                    # it looks where it faces; behind its back it only notices you up close (or running)
                    fx, fy = DIRV.get(ev.direction, (0, 0))
                    if (p.x - ev.x) * fx + (p.y - ev.y) * fy < 0:
                        sight = 4 if (p.speed > config.WALK_SPEED and p.moving) else 2
                if mm.get("cool", 0) > 0 and not mm["chasing"]:
                    sight = 2          # it just gave up on you: only notices you right in front of it
                if dist <= sight and line_of_sight(w.map, ev.x, ev.y, p.x, p.y):
                    if not mm["chasing"]:
                        mm["chasing"] = True
                        mm["chase_t"] = 0
                        mm.pop("inv", None)
                        mm["prowl"] = 0
                        mm.pop("lockers", None)
                        mm["listen"] = 0
                        # the "!" beat: it stops, turns, screams - the player gets a moment to react
                        mm["delay"] = mon.get("react", 28)
                        ev.turn_toward(p.x, p.y)
                        w.balloon(ev, "!")
                        # its signature: a radio dial sweeping in and locking onto you
                        vol, pan = w.sound_falloff(ev)
                        audio.se("signal_lock", max(0.75, vol), pan)
                        w.screen.glitch(14, 0.7)
                    mm["last"] = (p.x, p.y)
                    mm["lost"] = 0
                elif mm["chasing"] and ev.id not in self.forced:
                    mm["lost"] += 1
                    if mm["lost"] > mon.get("lose_time", 420):
                        mm["chasing"] = False
                        if not mon.get("despawn"):
                            mm["prowl"] = mon.get("prowl", 600)
                # v3.3: it hears you. Running carries; through a wall it carries less. It comes to look.
                if (not mm["chasing"] and mm.get("cool", 0) <= 0 and not mon.get("deaf")
                        and not (mon.get("dormant") and not mm["chasing"])):
                    nz = p.noise() if w.noise_mask <= 0 else 0.0
                    if nz > 0:
                        r = nz * mon.get("hear", 1.0) * 0.85
                        if not line_of_sight(w.map, ev.x, ev.y, p.x, p.y):
                            r *= 0.45
                        if dist <= r and mm.get("inv") != (p.x, p.y):
                            if not mm.get("inv"):
                                w.balloon(ev, "?")
                                vol, pan = w.sound_falloff(ev)
                                if vol > 0.05:
                                    audio.se("monster_search", max(0.3, vol), pan)
                            mm["inv"] = (p.x, p.y)
                            mm["inv_look"] = 0
                            mm["linger"] = 0
                # nothing runs forever: outlast it (keep your distance) and it gives up
                if mm["chasing"] and ev.id not in self.forced:
                    mm["chase_t"] = mm.get("chase_t", 0) + 1
                    if mm["chase_t"] > mon.get("max_chase", 480) and dist >= 4:
                        self.give_up(ev, mm)
                        self.mimic(ev, 1.2)
                if ev.id in self.forced and mm["chasing"]:
                    mm["last"] = (p.x, p.y)
                    mm["track"] = mm.get("track", 150) - 1
                    if mm["track"] <= 0:
                        self.forced.discard(ev.id)
            # v3.4: a forced hunt also runs out while you hide (it only counted down while it could see you, so a
            # hunter called by a wrong answer circled your locker forever)
            if p.hidden and not blind and ev.id in self.forced and mm["chasing"]:
                mm["track"] = mm.get("track", 150) - 1
                if mm["track"] <= 0:
                    self.forced.discard(ev.id)
            if mm.get("was_chasing") and not mm["chasing"] and mon.get("despawn"):
                # a hunter that lost its prey withdraws into the dark
                mm["was_chasing"] = False
                self.forced.discard(ev.id)
                vol, pan = w.sound_falloff(ev)
                audio.se("monster_search", max(0.2, vol), pan)
                if mon.get("recall"):
                    # a summoned hunter (wrong answers on a device): it goes back where it came from and can be
                    # called again - switch its page off and forget this hunt
                    w.state.set_sw(mon["recall"], False)
                    if mon.get("on_gone"):
                        w.state.set_sw(mon["on_gone"], True)
                    home = mm.get("home") or (ev.x, ev.y)
                    self.mem.pop(ev.id, None)
                    ev.moveto(*home)
                    w.refresh_needed = True
                    continue
                ev.erase()
                if mon.get("on_gone"):
                    w.state.set_sw(mon["on_gone"], True)
                # gone for good on this visit (a retry from a later checkpoint must not bring it back)
                key = f"{w.map.id}:{ev.id}"
                if key not in w.state.erased:
                    w.state.erased.append(key)
                continue
            mm["was_chasing"] = mm["chasing"]
            chase_sheet = mon.get("chase_sheet") or ("receiver_chase" if base_sheet and base_sheet.startswith("receiver") else None)
            if chase_sheet:
                want = chase_sheet if mm["chasing"] else base_sheet
                if ev.sheet != want:
                    ev.sheet = want
            if mm["chasing"]:
                chasing_any = True
            # growls
            mm["growl"] -= 1
            if mm["growl"] <= 0:
                mm["growl"] = random.randint(150, 420)
                vol, pan = w.sound_falloff(ev)
                if vol > 0.05:
                    audio.se(mon.get("sound", "monster_breath"), vol, pan)
            # it calls out in your voice, the way it heard it: "통제실, 들립니까?"
            mm["mimic"] -= 1
            if mm["mimic"] <= 0:
                mm["mimic"] = random.randint(700, 1400)
                if not mm["chasing"] and not w.busy() and not mon.get("no_mimic"):
                    self.mimic(ev, 1.0 if not p.hidden else 1.4)
            if mm.get("prowl", 0) > 0 and not mm["chasing"]:
                mm["prowl"] -= 1
            if w.busy() and not p.hidden and not mon.get("move_during_events"):
                continue
            if not mm["chasing"] and ev.route is not None and not w.busy() and                     w.traps.lure_for(ev, mon.get("hear", 1.0) * (1.35 if blind else 1.0)) is not None:
                ev.route = None          # a sound pulls it off its beat
            if ev.moving or ev.route_running and not mm["chasing"]:
                continue
            if mm.get("delay", 0) > 0:
                # rising / turning toward the player before the first step
                mm["delay"] -= 1
                ev.turn_toward(p.x, p.y)
                continue
            # map values were tuned for the old 2.0px walk; scale with the player's speed
            k = config.WALK_SPEED / 2.0
            speed_walk = mon.get("speed", 1.6) * k
            # chase speed sits between the player's walk (2.67) and dash (4.0): running away works while stamina lasts
            # v3: a touch faster than before (x0.93 -> x0.98): walking away no longer works, running does while it lasts
            speed_chase = mon.get("chase_speed", 2.4) * k * 0.98
            # caught?
            on_top = math.hypot(ev.real_x - p.real_x, ev.real_y - p.real_y) < config.TILE * 0.6
            if (not p.hidden and mm["chasing"] and mon.get("kill", True)
                    and (abs(ev.x - p.x) + abs(ev.y - p.y) <= 1 and not p.moving or on_top)):
                self.catch(ev)
                return
            # v3.4 safety net: whatever else goes wrong, a hunt for someone hidden does not last forever
            if p.hidden and mm["chasing"] and not self.hide_seen and ev.id not in self.forced and not blind:
                mm["hid_t"] = mm.get("hid_t", 0) + 1
                if mm["hid_t"] > 1500 and self.listening_at_player() <= 0:
                    mm["hid_t"] = 0
                    self.give_up(ev, mm, prowl=False)
                    mm["cool"] = 600
                    continue
            else:
                mm["hid_t"] = 0
            if p.hidden and self.hide_seen and mm["chasing"]:
                tx, ty = mm.get("target_locker", (p.x, p.y))
                if abs(ev.x - tx) + abs(ev.y - ty) <= 1:
                    self.catch(ev, found=True)
                    return
                ev.speed = speed_chase
                self._step_toward(ev, mm, (tx, ty))
                continue
            if mm["chasing"]:
                ev.route = None
                if not ev.visible:
                    # it was halfway into the duct when it noticed you: it drops back out
                    ev.visible = True
                    ev.through = False
                ev.speed = speed_chase
                goal = (p.x, p.y) if not (p.hidden or blind) else mm["last"]
                if goal is None:
                    continue
                # v3.4: once it has started on the lockers it keeps at it - it used to drop the search as soon as the
                # locker took it 2 tiles from the last-seen spot, walk back, start again: back and forth for minutes
                if p.hidden and not blind and ("lockers" in mm or abs(ev.x - goal[0]) + abs(ev.y - goal[1]) <= 1):
                    if self.search_lockers(ev, mm, speed_walk):
                        return
                    continue
                if (p.hidden or blind) and abs(ev.x - goal[0]) + abs(ev.y - goal[1]) <= (0 if blind else 1):
                    # reached the last seen / heard spot: search around then give up
                    mm["search"] += 1
                    if blind:
                        ev.speed = speed_walk
                        if mm["search"] % 2:
                            self.click(ev)
                    if mm["search"] > (5 if blind else 3):
                        mm["chasing"] = False
                        mm["search"] = 0
                        mm["cool"] = 90
                        w.balloon(ev, "?")
                    else:
                        ev.move(random.choice((UP, DOWN, LEFT, RIGHT)))
                    continue
                self._step_toward(ev, mm, goal)
            else:
                ev.speed = speed_walk
                mode = mon.get("idle", "wander")
                if mm.get("inv") and mm.get("linger", 0) <= 0:
                    g = mm["inv"]
                    ev.route = None
                    ev.speed = speed_walk * 1.35
                    if abs(ev.x - g[0]) + abs(ev.y - g[1]) <= 1 or mm.get("inv_look", 0) > 0:
                        # there: stand and look around, then go back
                        mm["inv_look"] = mm.get("inv_look", 0) + 1
                        if random.random() < 0.03:
                            ev.set_direction(random.choice((UP, DOWN, LEFT, RIGHT)))
                        if mm["inv_look"] > 120:
                            mm.pop("inv", None)
                            mm["inv_look"] = 0
                            mm["home_tries"] = 0
                    else:
                        before = (ev.x, ev.y)
                        self._step_toward(ev, mm, g)
                        if (ev.x, ev.y) == before and not ev.moving and not mm["path"]:
                            mm["inv_look"] = 1          # cannot get there: look from here
                    continue
                if mm.get("prowl", 0) > 0 and mode in ("route", "wander") and mm.get("linger", 0) <= 0:
                    # it lost you, it did not forget you: it searches around where it last saw you
                    ev.route = None
                    ev.speed = speed_walk
                    pg = mm.get("pgoal")
                    if pg is None or abs(ev.x - pg[0]) + abs(ev.y - pg[1]) <= 1 or mm.get("pg_t", 0) > 300:
                        mm["pgoal"] = self._near_tile(*(mm.get("last") or mm["home"]), 5) or mm["home"]
                        mm["pg_t"] = 0
                    mm["pg_t"] = mm.get("pg_t", 0) + 1
                    self._step_toward(ev, mm, mm["pgoal"])
                    continue
                mm.pop("pgoal", None)
                if mm.get("linger", 0) > 0:
                    mm["linger"] -= 1
                    ev.route = None
                    if random.random() < 0.012:
                        ev.set_direction(random.choice((UP, DOWN, LEFT, RIGHT)))
                        if blind:
                            self.click(ev)
                    continue
                L = w.traps.lure_for(ev, mon.get("hear", 1.0) * (1.35 if blind else 1.0)) if not w.busy() else None
                if L is not None:
                    if mm.get("lure_goal") != (L["x"], L["y"]):
                        mm["lure_goal"] = (L["x"], L["y"])
                        w.balloon(ev, "...")
                        if blind:
                            self.click(ev)
                    ev.route = None
                if mm.get("lure_goal"):
                    g = mm["lure_goal"]
                    ev.route = None
                    ev.speed = speed_walk * 1.3
                    if (ev.x, ev.y) == g or (L is None and abs(ev.x - g[0]) + abs(ev.y - g[1]) <= 1):
                        if L is None:
                            mm.pop("lure_goal", None)
                            mm["home_tries"] = 0
                        elif random.random() < 0.05:
                            ev.turn_toward(g[0], g[1])
                    else:
                        self._step_toward(ev, mm, g)
                    continue
                if blind and random.random() < 0.004:
                    self.click(ev)
                if mode == "wander":
                    if random.random() < 0.02:
                        ev.move(random.choice((UP, DOWN, LEFT, RIGHT)))
                elif mode == "route" and not ev.route_running:
                    # after a chase it walks back to where its beat starts, so it never drifts into rooms
                    home = mm["home"]
                    if (ev.x, ev.y) != home and mm.get("home_tries", 0) < 400:
                        mm["home_tries"] = mm.get("home_tries", 0) + 1
                        self._step_toward(ev, mm, home)
                    else:
                        mm["home_tries"] = 0
                        ev.set_route(mon.get("route", []), repeat=True)
                elif mode == "stalk" and random.random() < 0.06 and dist > 3:
                    self._step_toward(ev, mm, (p.x, p.y))
        # global chase atmosphere
        if chasing_any != self.any_chasing:
            self.any_chasing = chasing_any
            if chasing_any:
                w.state.set_sw("chasing", True)
                self._pre_bgm = audio.current_bgm()
                audio.bgm("chase", 200)
            else:
                w.state.set_sw("chasing", False)
                audio.bgm((w.region or {}).get("bgm") or w.map.bgm, 1500)
                w.notify("기척이 멀어졌다")
        self.lead_warning(nearest_idle, chasing_any)
        # signal interference: the radio (and the picture) pick it up before you see it
        k_sig = max(0.0, 1 - nearest / 11) if nearest < 11 else 0.0
        w.signal_level = k_sig
        if w.state.has("radio") and k_sig > 0 and not w.busy():
            audio.loop("radio_near", "static", 0.08 + 0.42 * k_sig * k_sig)
        else:
            audio.loop("radio_near", None)
        if nearest < 4.5 and not w.busy() and random.random() < 0.012 * (4.5 - nearest):
            w.screen.glitch(random.randint(2, 5), 0.18 + 0.08 * (4.5 - nearest))
        if nearest < 9:
            k = max(0.0, 1 - nearest / 9)
            audio.loop("heartbeat", "heartbeat", 0.25 + 0.75 * k)
            w.screen.pulse = k * (0.5 + 0.5 * math.sin(w.t / (6 - 3 * k)))
        else:
            audio.loop("heartbeat", None)
            w.screen.pulse = 0

    WARN = ["…그게 이쪽으로 와. 등을 돌렸을 때 지나갔어야 했어.",
            "…발소리가 가까워져. 숨을 곳을 미리 봐 뒀어야 했어.",
            "…붉은 빛이 이쪽을 향했어. 시야 밖으로 비켰어야 했어."]

    WARN_ECHO = ["…물소리를 듣고 그게 돌아섰어. 마른 데로 올라갔어야 했어.",
                 "…딸깍거리는 소리가 가까워졌어. 그 자리에 멈춰 섰어야 했어.",
                 "…그게 바로 옆을 지나갔어. 숨도 쉬지 말았어야 했어."]

    def lead_warning(self, nearest_idle, chasing_any):
        """11 seconds ahead, I already know it found me: the radio says so in my voice."""
        w = self.world
        self.warn_cd = max(0, self.warn_cd - 1)
        if w.t % 30:
            return
        self.warn_hist = (self.warn_hist + [nearest_idle])[-3:]
        if (self.warn_cd or chasing_any or not w.state.has("radio") or w.busy() or w.player.hidden
                or w.foresight or len(self.warn_hist) < 3):
            return
        h = self.warn_hist
        if h[-1] < 9 and h[0] - h[-1] >= 1.5:
            st = w.state
            if w.map.id == "drain":
                text = random.choice(self.WARN_ECHO) if w.player.speed <= config.WALK_SPEED else "…뛰는 소리를 듣고 왔어. 멈춰 섰어야 했어."
            elif st.has_flashlight and st.flashlight:
                text = "…손전등 빛을 보고 왔어. 불을 껐어야 했어."
            elif w.player.speed > config.WALK_SPEED:
                text = "…뛰는 소리를 듣고 왔어. 걸었어야 했어."
            else:
                text = random.choice(self.WARN)
            self.warn_cd = 2400
            audio.se("foresee", 0.7)
            w.screen.glitch(6, 0.3)
            w.start_foresight(text)
            st.set_var("lead_warnings", st.var("lead_warnings") + 1)

    def hear(self, ev, mon, mm, dist):
        """Blind echoes: no sight at all. They hear steps (running carries far, water splashes) and bumping into you."""
        w = self.world
        p = w.player
        heard = None
        if not p.hidden and not w.busy():
            md = abs(ev.x - p.x) + abs(ev.y - p.y)
            nz = p.noise() if w.noise_mask <= 0 else 0.0
            if md <= 1 or (nz > 0 and dist <= nz * mon.get("hear", 1.0)):
                heard = (p.x, p.y)
        if heard:
            if not mm["chasing"] and mm.get("cool", 0) <= 0:
                mm["chasing"] = True
                mm["chase_t"] = 0
                mm["delay"] = mon.get("react", 42)
                mm.pop("lure_goal", None)
                ev.turn_toward(p.x, p.y)
                w.balloon(ev, "!")
                vol, pan = w.sound_falloff(ev)
                audio.se("echo_shriek", max(0.4, vol), pan)
            if mm["chasing"]:
                mm["last"] = heard
                mm["lost"] = 0
                mm["search"] = 0
        elif mm["chasing"] and ev.id not in self.forced:
            mm["lost"] += 1
            if mm["lost"] > mon.get("lose_time", 420):
                mm["chasing"] = False
        if ev.id in self.forced and mm["chasing"]:
            mm["last"] = (p.x, p.y)
            mm["track"] = mm.get("track", 150) - 1
            if mm["track"] <= 0:
                self.forced.discard(ev.id)

    def click(self, ev):
        vol, pan = self.world.sound_falloff(ev)
        if vol > 0.05:
            audio.se(f"echo_click{random.randrange(2)}", min(1.0, vol * 1.2), pan)

    def mimic(self, ev, gain=1.0):
        vol, pan = self.world.sound_falloff(ev)
        if vol > 0.08:
            audio.se(f"mimic_{random.randrange(6)}", min(1.0, vol * gain), pan)

    def _near_tile(self, x, y, r):
        m = self.world.map
        for _ in range(20):
            tx, ty = x + random.randint(-r, r), y + random.randint(-r, r)
            if m.passable(tx, ty):
                return (tx, ty)
        return None

    def search_lockers(self, ev, mm, speed_walk) -> bool:
        """It lost you right here. It goes to the lockers around, one by one, and listens. True if it found you."""
        w = self.world
        if "lockers" not in mm:
            mm["lockers"] = self.lockers_near(mm["last"] or (ev.x, ev.y), 6)[:2]
            mm["listen"] = 0
            mm["l_tries"] = 0
        if not mm["lockers"]:
            self.give_up(ev, mm)
            return False
        lxy = mm["lockers"][0]
        front = self._front(ev, lxy)
        ev.speed = speed_walk * 1.2
        if front is None or mm["l_tries"] > 240:
            mm["lockers"].pop(0)
            mm["l_tries"] = 0
            return False
        if (ev.x, ev.y) != front:
            mm["l_tries"] += 1
            self._step_toward(ev, mm, front)
            return False
        ev.turn_toward(*lxy)
        mm["listen"] = mm.get("listen", 0) + 1
        mine = lxy == getattr(w, "hide_locker", None)
        if mm["listen"] == 1:
            vol, pan = w.sound_falloff(ev)
            audio.se("locker_rattle", max(0.5, vol), pan)
            w.balloon(ev, "...")
            if mine:
                w.screen.shake(3, 16)
        if mine and mm["listen"] > self.LISTEN_GRACE and not getattr(w.player, "holding_breath", False):
            self.catch(ev, found=True)
            return True
        if mm["listen"] >= self.LISTEN:
            if mine:
                # v3.4: you outlasted it at your own door - it is done here. It leaves (no second locker, no
                # prowling back and forth in front of your slats).
                self.give_up(ev, mm, prowl=False)
                mm["cool"] = 600
                ev.route = None
                return False
            mm["lockers"].pop(0)
            mm["listen"] = 0
            mm["l_tries"] = 0
            if not mine:
                vol, pan = w.sound_falloff(ev)
                audio.se("locker_open", max(0.4, vol), pan)       # it tears an empty one open
        return False

    def _step_toward(self, ev, mm, goal):
        mm["repath"] -= 1
        if not mm["path"] or mm["repath"] <= 0 or mm.get("goal") != goal:
            mm["path"] = astar(self.world, (ev.x, ev.y), goal, ev)
            mm["goal"] = goal
            mm["repath"] = 6
        if mm["path"]:
            d = mm["path"].pop(0)
            if not ev.move(d):
                mm["path"] = []

    def catch(self, ev, found=False):
        if self.catching:
            return
        self.catching = True
        w = self.world
        ev.turn_toward(w.player.x, w.player.y)
        w.player.turn_toward(ev.x, ev.y)
        from engine.events import Interpreter
        reason = "숨은 곳을 들켰다." if found else "그것에게 붙잡혔다."
        blind = bool(ev.monster and ev.monster.get("blind"))
        cmds = self.catch_cmds(blind) + [{"op": "game_over", "reason": reason}]
        if w.interpreter and w.interpreter.event:
            w.interpreter.event.locked = False
        w.message.active = False
        w.interpreter = Interpreter(w, None, cmds)

    @staticmethod
    def catch_cmds(blind=False):
        cmds = [
            {"op": "se", "name": "jumpscare"},
            {"op": "flash", "color": [180, 0, 0], "frames": 30},
            {"op": "shake", "power": 8, "frames": 40},
            {"op": "glitch", "frames": 40, "power": 1.6},
        ]
        if blind:
            cmds += [{"op": "pic", "id": "scare", "img": "pictures/jumpscare", "center": True, "opacity": 255},
                     {"op": "wait", "frames": 40}]
        else:
            # 잡음 인간: the static head rushes the camera, 07's face surfaces inside the snow for a moment
            cmds += [{"op": "se", "name": "static_heavy", "vol": 1.0}]
            for i, fr in enumerate((5, 5, 6, 18, 6, 12)):
                cmds += [{"op": "pic", "id": "scare", "img": f"pictures/jumpscare_{i}", "center": True, "opacity": 255},
                         {"op": "wait", "frames": fr}]
                if i == 3:
                    cmds.append({"op": "shake", "power": 10, "frames": 20})
        cmds += [{"op": "pic_hide", "id": "scare"}]
        return cmds
