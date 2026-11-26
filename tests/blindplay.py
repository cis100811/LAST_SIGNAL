"""Real-input playtest bot.

Unlike tests/playthrough.py (which teleports and disables getting caught), this bot plays like a person:
it only presses keys (arrows, Shift, Z), walks every tile at real speed, opens doors on its way, and the
monsters are fully live and can kill it. On a game over it picks «마지막 지점부터 다시» and carries on.

Chase policy (what a first-time player does with the on-screen hints): run for the exit with Shift; if the
thing is ahead / too close, duck into the nearest locker it cannot reach first, hold breath when it is near,
and come out once it has gone.

usage: python tests/blindplay.py [escape|shutdown|witness] [--seed N] [--policy smart|run|hide] [--chase-only]
"""
from __future__ import annotations

import argparse
import heapq
import math
import os
import random
import sys
import tempfile
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["LAST_SIGNAL_USER_DIR"] = tempfile.mkdtemp(prefix="ls_blind_")

from engine.app import App, Scene  # noqa: E402
from engine.config import DOWN, LEFT, RIGHT, UP  # noqa: E402
import game.scenes.puzzles as puzzles  # noqa: E402


class AutoPuzzle(Scene):
    transparent = True

    def update(self):
        self.finish(1)


puzzles.make_puzzle = lambda app, world, kind, args: AutoPuzzle(app)

# what the notify line tells the player to do when a scripted chase starts
HINT_ROUTES = {"power": [(31, 25), (20, 28), (5, 27)]}

DIRS = {UP: (0, -1), DOWN: (0, 1), LEFT: (-1, 0), RIGHT: (1, 0)}
KEY = {UP: "up", DOWN: "down", LEFT: "left", RIGHT: "right"}


class Stuck(Exception):
    pass


class Bot:
    def __init__(self, policy="smart", verbose=True):
        self.app = App(headless=True)
        from game.scenes.title import new_state, start_game
        start_game(self.app, new_state())
        self.policy = policy
        self.verbose = verbose
        self.choice_pick = 0
        self.deaths = []
        self.failed_doors: set = set()
        self.hide_since = 0
        self.calm = 0
        self.frames = 0
        self.mode = "walk"
        self.notes = []
        self.ring = []
        self.wait_n = 0
        self.human = True

    # ------------------------------------------------------------------ plumbing
    @property
    def world(self):
        from game.world import World
        for s in self.app.scenes:
            if isinstance(s, World):
                return s
        return None

    def press(self, *acts):
        for a in acts:
            self.app.input.inject(a)

    def tick(self):
        """One frame. Handles every non-world screen like a player would (reads, then presses Z)."""
        w = self.world
        top = self.app.top
        name = type(top).__name__
        f = self.app.frame
        if w is not None and f % 6 == 0 and name != "GameOverScene":
            ms = [(m.id, m.x, m.y, int(bool(w.monsters._m(m).get("chasing"))), int(m.id in w.monsters.forced))
                  for m in self.monsters()]
            self.ring.append(f"f{f} {w.map.id} P({w.player.x},{w.player.y}) st={w.player.stamina:.0f} "
                             f"hid={int(w.player.hidden)} seen={int(w.monsters.hide_seen)} {self.mode} {ms}")
            del self.ring[:-int(os.environ.get("BP_RING", "60"))]
        if name == "GameOverScene":
            if top.t == 1 and os.environ.get("BP_TRACE"):
                print(chr(10).join("      " + r for r in self.ring[-int(os.environ.get("BP_RING", "45")):]))
            if top.t == 1:
                self.waypoints = None
                self.locker_target = None
                self.deaths.append((w.map.id, w.player.x, w.player.y, top.reason, self.mode))
                if self.verbose:
                    print(f"    ✗ 사망 #{len(self.deaths)} [{w.map.id} {w.player.x},{w.player.y}] {top.reason} ({self.mode})")
            if top.t > 92 and f % 6 == 0:
                top.menu.index = 0
                self.press("ok")
        elif name in ("ChapterCard", "ControlsScene") and f % 5 == 0:
            self.press("ok")
        elif name in ("DocumentScene", "SaveLoadScene", "MenuScene", "LogScene") and f % 5 == 0:
            self.press("cancel")
        elif name == "HideScene":
            self.hide_logic(top)
        elif w is not None and f % 4 == 0:
            msg = w.message
            if msg.choices is not None:
                msg.choice_index = self.choice_pick
                self.press("ok")
            elif msg.active and msg.lines:
                self.press("ok")
        self.app.input.update()
        self.app.step()
        self.app.frame += 1
        self.frames += 1

    def free(self):
        w = self.world
        return (w is not None and self.app.top is w and not w.busy() and not w.message.active
                and w.screen.fade < 0.5 and not w.player.hidden)

    def settle(self, limit=4000):
        n = 0
        while not self.free():
            self.tick()
            n += 1
            if n > limit:
                raise Stuck(f"화면이 넘어가지 않음 (top={type(self.app.top).__name__})")
        for _ in range(3):
            self.tick()

    # ------------------------------------------------------------------ perception (what is on screen)
    def monsters(self):
        w = self.world
        out = []
        for ev in w.events:
            if ev.monster is not None and ev.page is not None and not ev.erased and ev.visible:
                out.append(ev)
        return out

    def chasing(self):
        w = self.world
        return [ev for ev in self.monsters() if w.monsters._m(ev).get("chasing")]

    def blockers(self, allow_doors=True):
        w = self.world
        cells = {}
        for e in w.events:
            if e.blocks():
                img = (e.page or {}).get("img", "") or ""
                cells[(e.x, e.y)] = "door" if (allow_doors and "door_" in img and e.trigger == "action"
                                               and (w.map.id, e.id) not in self.failed_doors) else "solid"
        for m in self.monsters():
            cells[(m.x, m.y)] = "mon"
        return cells

    def path(self, start, goals, avoid_mon=0):
        """BFS on tiles; closed doors are walkable (we open them). Returns list of cells (excluding start)."""
        w = self.world
        m = w.map
        blk = self.blockers()
        mons = [(e.x, e.y) for e in self.monsters()]
        goals = set(goals)
        prev = {start: None}
        q = deque([start])
        found = None
        while q:
            c = q.popleft()
            if c in goals:
                found = c
                break
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if n in prev or not m.passable(*n):
                    continue
                b = blk.get(n)
                if b in ("solid", "mon") and n not in goals:
                    continue
                if b == "door" and n not in goals:
                    # a door cell is only useful as a pass-through
                    pass
                if avoid_mon and any(abs(n[0] - a) + abs(n[1] - b2) <= avoid_mon for a, b2 in mons) and n not in goals:
                    continue
                prev[n] = c
                q.append(n)
        if found is None:
            return None
        out = []
        c = found
        while c != start:
            out.append(c)
            c = prev[c]
        return list(reversed(out))

    def mon_dist(self, mons):
        """Tiles each cell is from the nearest chasing monster (BFS through floor, doors count as open)."""
        w = self.world
        m = w.map
        dist = {}
        q = deque()
        for e in mons:
            dist[(e.x, e.y)] = 0
            q.append((e.x, e.y))
        while q:
            c = q.popleft()
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if n in dist or not m.passable(*n):
                    continue
                dist[n] = dist[c] + 1
                q.append(n)
        return dist

    def path_safe(self, start, goals, mons, margin=3):
        """Shortest path on which we pass every tile clearly before the thing could get there."""
        w = self.world
        m = w.map
        md = self.mon_dist(mons)
        blk = self.blockers()
        goals = set(goals)
        prev = {start: None}
        depth = {start: 0}
        q = deque([start])
        found = None
        while q:
            c = q.popleft()
            if c in goals:
                found = c
                break
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if n in prev or not m.passable(*n):
                    continue
                b = blk.get(n)
                if b in ("solid", "mon") and n not in goals:
                    continue
                k = depth[c] + 1
                if n in md and k * 8 + margin * 8 > md[n] * 9.6:
                    continue
                prev[n] = c
                depth[n] = k
                q.append(n)
        if found is None:
            return None
        out = []
        c = found
        while c != start:
            out.append(c)
            c = prev[c]
        return list(reversed(out))

    # ------------------------------------------------------------------ actions
    def step_toward(self, nxt, dash=False):
        w = self.world
        p = w.player
        d = next(k for k, (dx, dy) in DIRS.items() if (p.x + dx, p.y + dy) == nxt)
        blk = self.blockers()
        if blk.get(nxt) == "door":
            if p.direction != d:
                self.press(KEY[d])
                self.tick()
                return
            self.press("ok")
            self.tick()
            self.settle()
            ev = next((e for e in w.events if (e.x, e.y) == nxt and e.blocks()), None)
            if ev is not None and self.world.map is w.map:
                self.failed_doors.add((w.map.id, ev.id))
            return
        self.press(KEY[d])
        if dash:
            self.press("dash")
        self.tick()

    def walk_to(self, goals, label="", budget=30000):
        goals = set(goals)
        start_map = self.world.map.id
        d0 = len(self.deaths)
        n = 0
        while True:
            w = self.world
            if w.map.id != start_map or len(self.deaths) > d0:
                return False
            if self.free() and (w.player.x, w.player.y) in goals and not w.player.moving:
                return True
            n += 1
            if n > budget:
                if os.environ.get("BP_TRACE"):
                    print(chr(10).join("      " + r for r in self.ring))
                raise Stuck(f"{label}: {budget}프레임 동안 도착 못 함 (위치 {w.player.x},{w.player.y})")
            if not self.free():
                self.tick()
                continue
            if w.player.moving:
                # keep holding the current direction for smooth walking
                self.tick()
                continue
            if self.human and random.random() < 0.02:
                # people hesitate, look around, read the screen
                for _ in range(random.randint(3, 25)):
                    self.tick()
                continue
            if not self.chasing():
                self.waypoints = None
                self.locker_target = None
            if w.map.id == "drain" and self.policy != "naive" and (not self.chasing() or w.noise_mask > 0):
                if self.sneak_step(goals):
                    continue
            fs = w.foresight
            if (self.policy != "naive" and fs and not fs.get("done") and "사물함" in fs.get("text", "")
                    and self.hide_now()):
                continue          # the radio (11 s ahead) says where to be: be there
            if self.chasing() and self.policy != "naive":
                if self.evade(goals):
                    continue
            pth = self.path((w.player.x, w.player.y), goals)
            if pth is not None and self.monsters() and self.policy != "naive" and self.wait_n < 1200:
                # a careful player watches a patrol: don't walk toward it while it looks this way
                risky = False
                for m in self.monsters():
                    if m.monster.get("dormant") and not w.monsters._m(m).get("chasing"):
                        continue          # the sleepers in the echo corridor do not look
                    fx, fy = DIRS.get(m.direction, (0, 0))
                    for c in pth[:6]:
                        dx, dy = c[0] - m.x, c[1] - m.y
                        dd = abs(dx) + abs(dy)
                        if dd <= 2 or (dd <= 8 and dx * fx + dy * fy >= 0):
                            risky = True
                if risky:
                    self.wait_n += 1
                    self.mode = "waiting"
                    # duck into a locker close by and watch it pass
                    me = (w.player.x, w.player.y)
                    for lk in self.lockers():
                        spots = [c for c, _ in self.adjacent_spot(lk)[1:] if w.map.passable(*c)]
                        if me in spots:
                            d = next(dd for c, dd in self.adjacent_spot(lk) if c == me)
                            if w.player.direction != d:
                                self.press(KEY[d])
                                self.tick()
                            self.press("ok")
                            self.tick()
                            break
                        lp = self.path(me, spots)
                        if lp is not None and len(lp) <= 4:
                            self.step_toward(lp[0])
                            break
                    else:
                        self.tick()
                    continue
            self.wait_n = 0
            if pth is None:
                # maybe a monster stands in the way: wait a moment
                self.tick()
                if n % 600 == 0 and self.verbose:
                    print(f"    … 길이 없음 {label} ({w.player.x},{w.player.y})")
                continue
            self.mode = "flee" if self.chasing() else "walk"
            self.step_toward(pth[0], dash=bool(self.chasing()))

    # ------------------------------------------------------------------ B-2: blind things hunt by sound
    def echoes(self):
        w = self.world
        return [m for m in self.monsters() if (m.monster or {}).get("blind") and w.monsters._m(m).get("stun", 0) <= 0
                and w.monsters._m(m).get("cool", 0) <= 30
                and not w.monsters._m(m).get("chasing")]

    def path_quiet(self, start, goals, echoes):
        """Cheapest path: wading costs more (it splashes), cells near a resting echo cost a lot."""
        w = self.world
        m = w.map
        blk = self.blockers()
        goals = set(goals)
        dist = {start: 0}
        prev = {start: None}
        q = [(0, start)]
        found = None
        while q:
            dcur, c = heapq.heappop(q)
            if c in goals:
                found = c
                break
            if dcur > dist.get(c, 1e9):
                continue
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if not m.passable(*n):
                    continue
                b = blk.get(n)
                if b in ("solid", "mon") and n not in goals:
                    continue
                t = m.terr(*n)
                cost = 1 + (2 if t is not None and t.key == "f_water" else 0)
                for e in echoes:
                    dd = math.hypot(e.x - n[0], e.y - n[1])
                    if dd < 4.2:
                        cost += (4.2 - dd) * 6
                nd = dcur + cost
                if nd < dist.get(n, 1e9):
                    dist[n] = nd
                    prev[n] = c
                    heapq.heappush(q, (nd, n))
        if found is None:
            return None
        out = []
        c = found
        while c != start:
            out.append(c)
            c = prev[c]
        return list(reversed(out))

    def sneak_step(self, goals):
        """Walk (never run) unless the pumps cover the noise; freeze while an echo is within earshot."""
        w = self.world
        p = w.player
        me = (p.x, p.y)
        mask = w.noise_mask > 0
        echoes = self.echoes()
        pth = self.path_quiet(me, goals, [] if mask else echoes)
        if pth is None:
            # no way round its ears: a person waits a while, then picks a moment and goes (still walking, still freezing)
            self.qfail = getattr(self, "qfail", 0) + 1
            if self.qfail < 300:
                self.tick()
                return True
            pth = self.path_quiet(me, goals, [])
            if pth is None:
                self.tick()
                return True
        else:
            self.qfail = 0
        c = pth[0]
        if not mask and self.wait_n < 1500:
            t = w.map.terr(*c)
            nz = 3.6 if (t is not None and t.key == "f_water") else 2.2
            for e in echoes:
                hear = (e.monster or {}).get("hear", 1.0)
                if math.hypot(e.x - c[0], e.y - c[1]) <= nz * hear + 0.3 or abs(e.x - c[0]) + abs(e.y - c[1]) <= 1:
                    self.wait_n += 1
                    self.mode = "freeze"
                    self.tick()
                    return True
        self.wait_n = 0
        self.mode = "sneak" if not mask else "masked-run"
        self.step_toward(c, dash=mask)
        return True

    def wait_until(self, fn, limit=2400):
        for _ in range(limit):
            if fn():
                return True
            self.tick()
        return False

    def lure_west(self):
        """Trap in the culvert by the west valve room door, back off, wait for the guard to step on it."""
        w = self.world
        d0 = len(self.deaths)
        if not w.state.has("trap"):
            return self.interact("valve_w")
        if not self.walk_to([(11, 16)], label="trap spot") or len(self.deaths) > d0:
            return False
        self.press("trap")
        self.tick()
        self.settle()
        if not self.walk_to([(3, 13)], label="wait spot"):
            return False
        guard = w.event_by_id("echo_west")
        self.mode = "wait-lure"
        self.wait_until(lambda: guard is None or w.monsters._m(guard).get("stun", 0) > 0 or len(self.deaths) > d0, 1800)
        return self.interact("valve_w")

    def lure_east(self):
        """Bang the culvert pipe, slip away, let the flooded room's echo walk out, then go in along the far edge."""
        w = self.world
        d0 = len(self.deaths)
        if not self.interact("pipe_c", 0):
            return False
        if len(self.deaths) > d0:
            return False
        if not self.walk_to([(24, 13)], label="pipe retreat"):
            return False
        ee = w.event_by_id("echo_east")
        self.mode = "wait-lure"
        self.wait_until(lambda: ee is None or ee.y <= 16 or len(self.deaths) > d0, 1500)
        return self.interact("valve_e")

    def adjacent_spot(self, ev):
        w = self.world
        cells = []
        if ev.priority != "same":
            cells.append(((ev.x, ev.y), w.player.direction))
        for d, (dx, dy) in ((UP, (0, 1)), (DOWN, (0, -1)), (LEFT, (1, 0)), (RIGHT, (-1, 0))):
            cells.append(((ev.x + dx, ev.y + dy), d))
        return cells

    def interact(self, ev_id, choice=0, settle=True):
        w = self.world
        ev = w.event_by_id(ev_id)
        if ev is None or ev.page is None:
            raise Stuck(f"[{w.map.id}] {ev_id} 없음/비활성")
        spots = self.adjacent_spot(ev)
        cells = [c for c, _ in spots if w.map.passable(*c)]
        if not self.walk_to(cells, label=ev_id):
            return False
        w = self.world
        ev = w.event_by_id(ev_id)
        here = (w.player.x, w.player.y)
        d = next(dd for c, dd in self.adjacent_spot(ev) if c == here)
        if here != (ev.x, ev.y) and w.player.direction != d:
            self.press(KEY[d])
            self.tick()
            self.tick()
        self.choice_pick = choice
        self.press("ok")
        self.tick()
        if settle:
            self.settle()
        return True

    def touch(self, ev_id):
        w = self.world
        ev = w.event_by_id(ev_id)
        self.walk_to([(ev.x, ev.y)], label=ev_id)
        self.settle()

    # ------------------------------------------------------------------ chase behaviour
    def lockers(self):
        w = self.world
        return [e for e in w.events if e.page is not None and "locker" in ((e.page or {}).get("img") or "")
                and e.trigger == "action"]

    def evade(self, goals):
        """Return True if we took an action this frame."""
        w = self.world
        p = w.player
        me = (p.x, p.y)
        mons = self.chasing()
        mdist = min(abs(m.x - p.x) + abs(m.y - p.y) for m in mons)
        # follow the on-screen hint (e.g. «남쪽 배전반 쪽으로») when there is one
        wp = getattr(self, "waypoints", None)
        if wp is None:
            wp = self.waypoints = list(HINT_ROUTES.get(w.map.id, []))
        while wp and abs(wp[0][0] - p.x) + abs(wp[0][1] - p.y) <= 1:
            wp.pop(0)
        target = {wp[0]} if wp else goals
        scripted = any(m.id in w.monsters.forced or (m.monster or {}).get("despawn") for m in mons)
        scripted = scripted or w.state.sw("final_run")      # the on-screen order: run for the emergency exit
        if not scripted:
            # a patrol spotted us: the job is to get away from it (hide or outrun), not to reach the objective
            exits = self.exit_events()
            target = set()
            for e in exits:
                target |= {c for c, _ in self.adjacent_spot(e) if w.map.passable(*c)}
        pth = self.path_safe(me, target, mons, margin=2) if not scripted else self.path(me, target, avoid_mon=1)
        pth = pth or None
        danger = pth is None or mdist <= 1
        if pth:
            for c in pth[:3]:
                if any(abs(m.x - c[0]) + abs(m.y - c[1]) <= 1 for m in mons):
                    danger = True
        if self.policy == "hide":
            danger = True
        lt = getattr(self, "locker_target", None)
        if lt is not None and (lt.page is None or lt not in w.events):
            lt = self.locker_target = None
        if self.policy == "run" or (not danger and lt is None):
            if pth is None:
                return False
            self.mode = "flee"
            self.step_toward(pth[0], dash=True)
            return True
        # pick (and stick with) a locker we reach before it does; with it right behind us, just run
        cands = [lt] if lt is not None else self.lockers()
        if mdist <= 2:
            cands = []
            self.locker_target = lt = None
        best = None
        for lk in cands:
            spots = [c for c, _ in self.adjacent_spot(lk)[1:] if w.map.passable(*c)]
            mp = self.path(me, spots, avoid_mon=1)
            if mp is None:
                continue
            their = min(abs(m.x - lk.x) + abs(m.y - lk.y) for m in mons)
            ok = len(mp) * 8 < their * 9.6 - 16 or len(mp) == 0
            if lt is not None:
                ok = their > 2 or len(mp) == 0
            if ok and (best is None or len(mp) < len(best[1])):
                best = (lk, mp)
        if best is None and lt is not None:
            self.locker_target = None
            return self.evade(goals) if self.policy != "hide" else False
        if best is not None:
            lk, mp = best
            self.locker_target = lk
            self.mode = "to-locker"
            if not mp:
                d = next(dd for c, dd in self.adjacent_spot(lk) if c == me)
                if p.direction != d:
                    self.press(KEY[d])
                    self.tick()
                self.press("ok")
                self.tick()
                self.locker_target = None
                return True
            self.step_toward(mp[0], dash=True)
            return True
        if pth is not None and mdist > 1:
            self.mode = "flee"
            self.step_toward(pth[0], dash=True)
            return True
        # nothing safe: run away from it into open space (a person keeps distance and waits for it to give up)
        md = self.mon_dist(mons)
        best_c, best_v, prev = None, -1e9, {me: None}
        q = deque([(me, 0)])
        blk = self.blockers()
        while q:
            c, k = q.popleft()
            if k > 0:
                v = md.get(c, 99) - 0.9 * k
                if v > best_v and md.get(c, 99) * 9.6 > k * 8 + 8:
                    best_c, best_v = c, v
            if k >= 14:
                continue
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if n in prev or not w.map.passable(*n) or blk.get(n) in ("solid", "mon"):
                    continue
                if n in md and md[n] * 9.6 <= (k + 1) * 8 + 4:
                    continue
                prev[n] = c
                q.append((n, k + 1))
        if best_c is not None:
            c = best_c
            while prev[c] != me:
                c = prev[c]
            self.mode = "run-away"
            self.step_toward(c, dash=True)
            return True
        self.mode = "backing"
        best_c, best_s = None, -1
        blk = self.blockers()
        for d, (dx, dy) in DIRS.items():
            c = (p.x + dx, p.y + dy)
            if not w.map.passable(*c) or blk.get(c) in ("solid", "mon", "door"):
                continue
            s = min(abs(m.x - c[0]) + abs(m.y - c[1]) for m in mons)
            if s > best_s:
                best_c, best_s = c, s
        if best_c is not None:
            self.step_toward(best_c, dash=True)
            return True
        return False

    def exit_events(self):
        w = self.world
        return [e for e in w.events if e.id.startswith("door_central") or e.id in ("elevator", "stairs")]

    def hide_now(self):
        """Walk to the nearest locker and get in."""
        w = self.world
        me = (w.player.x, w.player.y)
        best = None
        for lk in self.lockers():
            for c, d in self.adjacent_spot(lk):
                if not w.map.passable(*c) and c != me:
                    continue
                if c == me:
                    best = (0, lk, [], d)
                    break
                pth = self.path(me, {c})
                if pth is not None and (best is None or len(pth) < best[0]):
                    best = (len(pth), lk, pth, d)
            if best and best[0] == 0:
                break
        if best is None:
            return False
        _, lk, pth, d = best
        self.mode = "hide-ahead"
        if not pth:
            if w.player.direction != d:
                self.press(KEY[d])
                self.tick()
            self.press("ok")
            self.tick()
            return True
        self.step_toward(pth[0], dash=False)
        return True

    def hide_logic(self, scene):
        w = self.world
        p = w.player
        mons = self.monsters()
        near = min([abs(m.x - p.x) + abs(m.y - p.y) for m in mons] or [99])
        self.mode = "hidden"
        # what the on-screen cue says: hold your breath while it stands at this door (and only then - air runs out)
        if w.monsters.listening_at_player() > 0 or (near <= 1 and scene.breath > 40):
            self.press("dash")
        ch = [m for m in mons if w.monsters._m(m).get("chasing")]
        # peek through the slats: come out once it is far away, or has its back to us
        away = True
        for m in mons:
            fx, fy = DIRS.get(m.direction, (0, 0))
            dd = abs(m.x - p.x) + abs(m.y - p.y)
            if dd <= 10 and not (dd >= 4 and (p.x - m.x) * fx + (p.y - m.y) * fy < 0):
                away = False
        if not ch and away:
            self.calm += 1
        else:
            self.calm = 0
        fs = w.foresight
        if fs and not fs.get("done") and "사물함" in fs.get("text", ""):
            self.calm = 0          # the warned moment has not come yet: stay in
        if any(m.id in w.monsters.forced for m in mons):
            self.calm = min(self.calm, 0)
        if self.calm > 20 and scene.t > 60 and self.app.frame % 4 == 0:
            self.calm = 0
            self.press("ok")


# ---------------------------------------------------------------------- story script
# (kind, map, id, done-condition, choice).  The bot only knows what the objective list / hints say.
def steps(ending):
    S = []
    a = S.append
    a(("i", "central", "flashlight", {"item": "flashlight"}))
    a(("i", "central", "radio", {"item": "radio"}))
    a(("i", "central", "memo", None))
    a(("i", "central", "exit", {"sw": "c1_radio_call"}))
    a(("i", "central", "sec_key", {"item": "security_key"}))
    a(("i", "central", "cctv_console", None))
    a(("i", "central", "sec_shift", None))
    a(("t", "central", "first_sight_8_17", {"sw": "rcv_intro_gone"}))
    a(("i", "central", "calendar", None))
    a(("i", "central", "safe", {"item": "battery"}))
    a(("i", "central", "fuse", {"item": "fuse"}))
    a(("i", "central", "fuel", {"obj": "c2_supplies"}))
    a(("i", "central", "panel_storage", None))
    a(("i", "central", "maint_door", {"obj": "c2_enter"}))
    a(("i", "power", "bleed", {"sw": "bled"}))
    a(("i", "power", "loads", {"sw": "loads_ok"}))
    a(("i", "power", "generator", {"sw": "power_on"}))
    a(("i", "power", "door_central", {"sw": "chase_power_done"}))
    a(("i", "central", "door_res", {"sw": "research_entered"}))
    a(("i", "research", "obs_bc", {"obj": "c3_broadcast"}))
    a(("t", "research", "ghost_scene_6_20", None))
    a(("i", "research", "lab_warning", None))
    a(("i", "research", "receiver_term", {"sw": "c3_verified"}))
    if ending == "shutdown":
        a(("i", "research", "door_arch", {"sw": "arch_alarm"}, 0))
    else:
        a(("i", "research", "isolate", {"sw": "research_isolated"}, 0))
    a(("i", "research", "archive_unit", {"obj": "c3_drive"}))
    a(("i", "research", "door_central", {"map": "central", "item": "medical_card"}))
    a(("i", "central", "door_med", {"sw": "medical_entered"}))
    a(("i", "medical", "staff_relay", {"obj": "c4_memo"}))
    if ending == "witness":
        a(("i", "medical", "patient_zero", {"doc": "patient_zero"}))
    a(("i", "medical", "body", {"obj": "c4_record"}, 0))
    a(("i", "medical", "coil", {"item": "relay_coil"}))
    a(("i", "medical", "door_central", {"map": "central", "item": "relay_coil"}))
    a(("i", "central", "door_ctrl", {"sw": "ctrl_entered"}))
    a(("t", "ctrl", "ctl_echo_trig_15_10", {"sw": "ctrl_echo_seen"}))
    a(("i", "ctrl", "comms_rules", None))
    a(("i", "ctrl", "comms_console", {"sw": "ctrl_report"}))
    a(("i", "ctrl", "stairs", {"map": "central", "sw": "ctrl_done"}))
    a(("i", "central", "lift_panel", {"sw": "lift_online"}))
    a(("i", "central", "elevator", {"sw": "drain_entered"}, 0))
    a(("i", "drain", "land_trap", {"self": "land_trap"}))
    a(("i", "drain", "echo_record", {"doc": "echo_record"}))
    a(("x", "drain", "lure_west", {"obj": "d_valve_w"}))
    a(("x", "drain", "lure_east", {"obj": "d_valve_e"}))
    a(("i", "drain", "lever_bank", {"sw": "pumps_on"}))
    a(("t", "drain", "stairs_43_5", {"sw": "basement_entered"}))
    a(("i", "basement", "valve_order", None))
    a(("i", "basement", "coolant", {"sw": "coolant_ok"}))
    a(("i", "basement", "door_cont", None))
    a(("i", "basement", "core_shutdown", {"doc": "core_shutdown"}))
    a(("i", "basement", "last_rec", {"sw": "heard_last"}))
    a(("i", "basement", "core_key", {"item": "core_key"}))
    if ending != "shutdown":
        a(("i", "basement", "hollow", {"sw": "dev_hollow"} if ending == "witness" else {"sw": "answered_echo"},
           1 if ending == "witness" else 0))
    a(("i", "basement", "door_core", {"sw": "core_open"}))
    a(("x", "hall", "cross_hall", {"obj": "h_cross"}))
    a(("i", "hall", "core_gate", {"map": "final"}))
    a(("t", "final", "watcher_scene_7_11", None))
    a(("i", "final", "console", None, {"escape": 0, "shutdown": 1, "witness": 2}[ending]))
    return S


def cond_ok(w, cond):
    if not cond:
        return False
    st = w.state
    for k, v in cond.items():
        if k == "sw" and not st.sw(v):
            return False
        if k == "item" and not st.has(v):
            return False
        if k == "obj" and v not in st.objectives_done:
            return False
        if k == "doc" and v not in st.documents:
            return False
        if k == "map" and w.map.id != v:
            return False
        if k == "self" and not st.self_sw("drain", v, "A"):
            return False
    return True


def play(ending, policy="smart", seed=0, verbose=True, start=None, snap_dir=None):
    random.seed(seed)
    B = Bot(policy, verbose)
    B.settle(20000)
    if start:
        # resume from a snapshot taken when an earlier run entered that map
        import json
        from engine.state import GameState
        d = json.load(open(start, encoding="utf-8"))
        w = B.world
        w.state = GameState.from_dict(d)
        w.load_map(w.state.map_id, w.state.x, w.state.y, w.state.direction)
        w.checkpoint_save()
        B.settle()
    seen_maps = set()
    S = steps(ending)
    i = 0
    tries = {}
    while i < len(S):
        st = S[i]
        kind, mp, eid, cond = st[:4]
        choice = st[4] if len(st) > 4 else 0
        w = B.world
        if snap_dir and w.map.id not in seen_maps:
            import json
            seen_maps.add(w.map.id)
            json.dump(w.state.to_dict(), open(os.path.join(snap_dir, f"snap_{ending}_{w.map.id}.json"), "w",
                                              encoding="utf-8"))
        # after a death the checkpoint may be earlier: resume after the last step that is still done
        last_done = max([j for j, s in enumerate(S) if cond_ok(w, s[3])] or [-1])
        if last_done >= i:
            i = last_done + 1
            continue
        if w.map.id != mp:
            # a retry put us back on an earlier map: back up to the first step of this map
            back = [j for j, s in enumerate(S[:i]) if s[1] == w.map.id]
            if back and not cond_ok(w, S[back[-1]][3]):
                i = back[0] if back else i
                while i < len(S) and cond_ok(w, S[i][3]):
                    i += 1
                continue
            raise Stuck(f"단계 {eid}: 맵 {mp} 예상, 현재 {w.map.id} sw={sorted(k for k, v in w.state.switches.items() if v)[-30:]}")
        key = (i, len(B.deaths))
        tries[i] = tries.get(i, 0) + 1
        if tries[i] > 12:
            raise Stuck(f"단계 {eid} 12번 시도해도 진행 안 됨 (사망 {len(B.deaths)})")
        try:
            obj = w.current_objective()[1]["text"]
        except Exception:
            obj = "-"
        if verbose:
            print(f"  [{mp}] {eid:22s} (시도 {tries[i]}) 화면 목표: {obj}")
        d0 = len(B.deaths)
        if kind == "x":
            getattr(B, eid)()
        elif kind == "i":
            B.interact(eid, choice, settle=(eid != "console"))
        else:
            B.touch(eid)
        if eid == "console":
            exit_cells = [(x, y) for x in range(20, 25) for y in (15, 16)]
            for _ in range(60000):
                ww = B.world
                if (ending == "escape" and ww.map.id == "final" and ww.state.sw("final_run") and B.free()
                        and (ww.player.x, ww.player.y) not in exit_cells):
                    try:
                        B.walk_to(exit_cells, label="exit_run", budget=20000)
                    except Stuck:
                        pass
                B.tick()
                if type(B.app.top).__name__ == "EndingScene":
                    break
            else:
                raise Stuck("엔딩 화면에 도달 못 함")
            assert B.app.top.eid == ending, B.app.top.eid
            break
        # monsters may still be after us after an interaction: get to a calm state
        calm_n = 0
        while B.chasing() and calm_n < 3000 and B.world.map.id == mp and len(B.deaths) == d0:
            calm_n += 1
            B.walk_to_safety()
        if len(B.deaths) > d0:
            # the retry restored an earlier state: continue after the last step that is still done
            B.settle(6000)
            w = B.world
            i = max([j for j, s in enumerate(S) if cond_ok(w, s[3])] or [-1]) + 1
            if verbose:
                print(f"    ↺ 재시도 지점: {w.map.id} ({w.player.x},{w.player.y}) → 단계 {S[i][2]}  완료목표={w.state.objectives_done[-3:]}")
            continue
        if cond and not cond_ok(B.world, cond):
            continue      # retry the same step
        i += 1
    return B


def _cross_hall(self):
    """반향 회랑 as a first-time player does it: wait at the entrance, then step only on the glowing footprints,
    always onto the next one in the order they appeared (they are on screen; the bot reads only what is drawn)."""
    w = self.world
    self.walk_to([(9, 8)], label="hall_entry")
    w = self.world
    n = 0
    while True:
        n += 1
        if n > 40000:
            raise Stuck("반향 회랑을 건너지 못함")
        w = self.world
        if w.map.id != "hall" or w.state.sw("hall_done"):
            return
        me = (w.player.x, w.player.y)
        if me[0] >= 37:
            self.walk_to([(40, 8)], label="hall_end")
            self.settle()
            return
        if not self.free() or w.player.moving:
            self.tick()
            continue
        if self.chasing():
            # we slipped: run for the far end
            if not self.evade({(40, 8)}):
                pth = self.path(me, {(40, 8)})
                if pth:
                    self.step_toward(pth[0], dash=True)
                else:
                    self.tick()
            continue
        trail = {}
        for x, y, t0, d in w.trails:
            if w.t - t0 < 620:
                trail[(x, y)] = max(trail.get((x, y), -1), t0)
        cur = trail.get(me)
        best = None
        for dx, dy in DIRS.values():
            nb = (me[0] + dx, me[1] + dy)
            if nb not in trail:
                continue
            t0 = trail[nb]
            if cur is None:
                if me[0] < 10 or me == (10, 8):
                    if nb == (10, 8) or (nb[0] >= 10 and w.t - t0 < 240):
                        best = nb if best is None or t0 < trail[best] else best
            elif t0 > cur and (best is None or t0 < trail[best]):
                best = nb
        if me == (9, 8) and best is None and (10, 8) in trail and w.t - trail[(10, 8)] < 200:
            best = (10, 8)
        if me == (9, 8) and best is None and any(w.t - t < 60 for (x, y), t in trail.items() if (x, y) == (11, 8)):
            best = (10, 8)
        if os.environ.get("BP_TRACE") and n % 500 == 0:
            print("   hall", me, "best", best, "trail", len(trail), "live", w.state.sw("hall_live"), "free", self.free(),
                  "fut", [(e.x, e.y, e.opacity) for e in w.events if e.id == "future_me"])
        if best is None:
            self.tick()
            continue
        self.mode = "footprints"
        self.step_toward(best)


Bot.cross_hall = _cross_hall


def _walk_to_safety(self):
    """While still chased after an interaction: keep evading toward a far-away cell (the map exit)."""
    w = self.world
    exits = self.exit_events()
    goals = []
    for e in exits:
        goals += [c for c, _ in self.adjacent_spot(e) if w.map.passable(*c)]
    if not goals:
        self.tick()
        return
    if w.player.moving:
        self.tick()
        return
    if self.free():
        me = (w.player.x, w.player.y)
        if me in goals and not w.player.moving:
            ex = next(e for e in exits if me in [c for c, _ in self.adjacent_spot(e)])
            d = next(dd for c, dd in self.adjacent_spot(ex) if c == me)
            if w.player.direction != d:
                self.press(KEY[d])
                self.tick()
            self.choice_pick = 0
            self.press("ok")
            self.tick()
            self.settle()
            return
        if self.evade(set(goals)):
            return
        pth = self.path((w.player.x, w.player.y), set(goals))
        if pth:
            self.step_toward(pth[0], dash=True)
            return
    self.tick()


Bot.walk_to_safety = _walk_to_safety


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("ending", nargs="?", default="escape")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--policy", default="smart")
    ap.add_argument("--start", default=None, help="state snapshot json to resume from")
    ap.add_argument("--snaps", default=None, help="directory to write per-map snapshots into")
    args = ap.parse_args()
    print(f"== 플레이: {args.ending} (policy={args.policy}, seed={args.seed})")
    try:
        B = play(args.ending, args.policy, args.seed, start=args.start, snap_dir=args.snaps)
        print(f"RESULT {args.ending} OK  사망 {len(B.deaths)}회  {B.frames / 60 / 60:.1f}분(게임 시간)")
        for d in B.deaths:
            print("   death:", d)
    except Stuck as e:
        print("RESULT STUCK:", e)
        sys.exit(2)
