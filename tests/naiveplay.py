"""First-time-player bot: knows the genre, not the game.

What it knows: RPG-Maker horror conventions - walk around, press Z on everything that looks like something,
open doors, run (Shift) when chased, get into a locker when something is coming, hold your breath when the
screen says so, take any door to somewhere new.

What it does NOT know: the maps (it only remembers tiles it has actually seen, line-of-sight inside the
screen and the light radius), the story script, the objective order, puzzle answers. It closes every
document the moment it opens (no reading), skips dialogue, and picks choices at random.

Puzzles are played on the real puzzle screens using only what that screen shows (gauges, waveforms,
"불일치 N" counts). Number locks get a handful of guesses per visit. If the bot makes no progress for
STALL_MIN game-minutes and a puzzle it has attempted is still unsolved, the answer is revealed and logged
as "막힘" - the place where a real player would have had to read something.

usage: python tests/naiveplay.py [--seed N] [--cap MIN]
"""
from __future__ import annotations

import argparse
import itertools
import json
import os
import random
import re
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blindplay as BP  # noqa: E402  (sets up the headless app environment)
from blindplay import DIRS, KEY, Stuck  # noqa: E402

import game.scenes.puzzles as puzzles  # noqa: E402

# play the real puzzle screens (blindplay replaces them with an auto-solver)
_REAL = puzzles.PUZZLES
puzzles.make_puzzle = lambda app, world, kind, args: _REAL[kind](app, world, args)

from engine.app import App  # noqa: E402

# fast-forward: nobody watches the bot, so only draw every DRAW_EVERY-th frame (drawing is ~80% of the cost;
# all game timers live in update(), so the game itself runs exactly the same)
DRAW_EVERY = int(os.environ.get("NAIVE_DRAW_EVERY", "20"))
_orig_step = App.step


def _fast_step(self):
    if self.frame % DRAW_EVERY == 0:
        return _orig_step(self)
    for s in reversed(list(self.scenes)):
        s.update()
        if s.blocks_update:
            break
    self.scenes = [s for s in self.scenes if not (s.done and getattr(s, "auto_pop", True))]


App.step = _fast_step

# what the notice line says (on screen) - the bot reads only these short notices, never documents
from engine import ui as _ui  # noqa: E402
NOTICES: list = []
_orig_push = _ui.Toasts.push


def _push(self, text, icon=None):
    NOTICES.append(text)
    return _orig_push(self, text, icon)


_ui.Toasts.push = _push
DIR_WORDS = {"동쪽": (1, 0), "서쪽": (-1, 0), "남쪽": (0, 1), "북쪽": (0, -1)}

FPS = 60
STALL_MIN = 20          # game minutes without progress before a puzzle answer is revealed
COMMON_CODES = ["0000", "1234", "1111", "4321", "1004", "0911", "1212", "9999", "2580", "0123", "1122", "7777"]


def gmin(frames):
    return frames / FPS / 60


class Rush(Exception):
    """A guard just got frozen: drop whatever we were walking to."""


class Naive(BP.Bot):
    def walk_to(self, goals, label="", budget=30000):
        try:
            return super().walk_to(goals, label, budget)
        except Rush:
            if self.luring:
                raise
            return False


    def __init__(self, seed=0):
        super().__init__(policy="smart", verbose=False)
        self.rng = random.Random(seed)
        random.seed(seed)
        self.known: dict[str, set] = {}       # map -> tiles seen
        self.stepped: dict[str, set] = {}
        self.view_key = None
        self.view: set = set()
        self.tried: dict = {}                 # (map, ev, page) -> times interacted
        self.bad_targets: dict = {}
        self.pz = None                        # (puzzle scene, generator, wait)
        self.pz_mem: dict = {}                # puzzle key -> memory (guesses + feedback)
        self.pz_unsolved: dict = {}           # puzzle key -> (map, ev id) last attempted, unsolved
        self.revealed: list = []
        self.cur_ev = None
        self.log: list = []
        self.last_sig = None
        self.last_progress = 0
        self.chapters: list = []
        self.docs_closed = 0
        self.wander_goal = None
        self.lured: dict = {}
        self.used_exits: set = set()
        self.rooms: dict = {}
        self.luring = False
        self.run_dir: dict = {}
        self.run_seen = -10 ** 9
        self.deaths_seen = 0
        self.run_room: dict = {}
        self.run_room_done: dict = {}
        self.run_exit: dict = {}
        self.rush_until = 0
        self.rush_center = self.rush_from = (0, 0)
        self.rush_map = None

    # ------------------------------------------------------------------ perception
    def update_view(self):
        w = self.world
        if w is None:
            return
        p = w.player
        r = 8 if (w.state.has_flashlight and w.state.flashlight) else 5
        key = (w.map.id, p.x, p.y, r)
        if key == self.view_key:
            return
        self.view_key = key
        m = w.map
        seen = set()
        for y in range(p.y - 6, p.y + 7):
            for x in range(p.x - 10, p.x + 11):
                if not m.inside(x, y) or (x - p.x) ** 2 + (y - p.y) ** 2 > r * r:
                    continue
                if self.los(m, p.x, p.y, x, y):
                    seen.add((x, y))
        self.view = seen
        self.known.setdefault(m.id, set()).update(seen)
        r = m.region_at(p.x, p.y)
        if r and r.get("name"):
            self.rooms.setdefault(m.id, {})[r["name"]] = r["rect"]      # the room-name card was on screen
        self.stepped.setdefault(m.id, set()).add((p.x, p.y))

    @staticmethod
    def los(m, x0, y0, x1, y1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
        err = dx - dy
        x, y = x0, y0
        while (x, y) != (x1, y1):
            if (x, y) != (x0, y0) and m.is_wall(x, y):
                return False
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy
        return True

    def monsters(self):
        w = self.world
        out = []
        for ev in super().monsters():
            # you see it if it is in view; you hear it (chase music) if it is hunting you
            if (ev.x, ev.y) in self.view or w.monsters._m(ev).get("chasing") or ev.id in w.monsters.forced:
                out.append(ev)
        return out

    def path(self, start, goals, avoid_mon=0):
        """Only through tiles we have seen."""
        w = self.world
        kn = self.known.get(w.map.id, set())
        m = w.map
        orig = m.passable

        def passable(x, y):
            return ((x, y) in kn or (x, y) in goals) and orig(x, y)
        goals = set(goals)
        m.passable = passable
        try:
            return super().path(start, goals, avoid_mon)
        finally:
            del m.passable

    def blockers(self, allow_doors=True):
        """A door that took us to another map is an exit, not a way through to the tiles behind it."""
        cells = super().blockers(allow_doors)
        w = self.world
        for e in super().monsters():
            mm = w.monsters._m(e)
            if (mm.get("stun", 0) > 0 or mm.get("linger", 0) > 0) and cells.get((e.x, e.y)) in ("mon", "solid"):
                del cells[(e.x, e.y)]       # frozen by a trap: you can squeeze past (it is on screen)
        for e in w.events:
            if (w.map.id, e.id) in self.used_exits and cells.get((e.x, e.y)) == "door":
                cells[(e.x, e.y)] = "solid"
        return cells

    def exit_events(self):
        """Doors we have seen that lead somewhere else (we watched ourselves come through them) - not the
        level designer's list."""
        w = self.world
        kn = self.known.get(w.map.id, set())
        out = []
        for e in w.events:
            if e.page is None or (e.x, e.y) not in kn or e.trigger != "action":
                continue
            if (w.map.id, e.id) in self.used_exits:
                out.append(e)
        return out

    def lockers(self):
        kn = self.known.get(self.world.map.id, set())
        return [e for e in super().lockers() if (e.x, e.y) in kn]

    # ------------------------------------------------------------------ the frame loop
    def tick(self):
        top = self.app.top
        w = self.world
        if w is not None and self.app.frame % 3 == 0:
            self.update_view()
            self.track_progress()
            self.read_notices()
        if isinstance(top, puzzles.Puzzle):
            self.drive_puzzle(top)
            self.app.input.update()
            self.app.step()
            self.app.frame += 1
            self.frames += 1
            return
        if self.pz is not None:
            self.puzzle_closed()
        name = type(top).__name__
        if name == "DocumentScene":
            # does not read: close it right away
            if self.app.frame % 3 == 0:
                if getattr(top, "_seen_by_bot", False) is False:
                    top._seen_by_bot = True
                    self.event(f"문서 열림(안 읽고 닫음): {top.doc.get('id') or top.doc.get('title', '?')}")
                self.docs_closed += 1
                self.press("cancel")
            self.app.input.update()
            self.app.step()
            self.app.frame += 1
            self.frames += 1
            return
        if name == "ChapterCard" and (not self.chapters or self.chapters[-1][1] is not top):
            self.chapters.append((self.frames, top))
            self.event(f"장 카드: {top.num} {top.title}")
        if w is not None and w.message.choices is not None and self.app.frame % 4 == 0:
            ch = list(w.message.choices)
            go = [i for i, c in enumerate(ch) if "그만" not in str(c)]
            # a curious first-timer mostly goes ahead; once in a while backs out anyway
            self.choice_pick = self.rng.choice(go) if go and self.rng.random() < 0.85 else self.rng.randrange(len(ch))
            if os.environ.get("NAIVE_FINAL_CHOICE") and w.map.id == "final":
                self.choice_pick = int(os.environ["NAIVE_FINAL_CHOICE"])     # test one ending on purpose
        super().tick()

    def step_toward(self, nxt, dash=False):
        w = self.world
        m0 = w.map.id
        door = next((e for e in w.events if (e.x, e.y) == nxt and e.blocks()), None)
        super().step_toward(nxt, dash)
        if door is not None and self.world.map.id != m0:
            self.used_exits.add((m0, door.id))

    def event(self, text):
        line = f"  {gmin(self.frames):6.1f}분  {text}"
        self.log.append(line)
        print(line, flush=True)

    def read_notices(self):
        w = self.world
        if len(self.deaths) != self.deaths_seen:
            self.deaths_seen = len(self.deaths)
            if w.map.id in self.run_dir and self.frames - self.run_seen < 6000:
                self.run_seen = self.frames          # retry: we remember what the notice said
                self.run_room_done[w.map.id] = False
        while NOTICES:
            t = NOTICES.pop(0)
            if "달려" in t or "달리기" in t:
                for word, v in DIR_WORDS.items():
                    if word in t:
                        if self.run_dir.get(w.map.id) != v:
                            self.event(f"안내 읽음: «{t}» → {word}으로 달린다")
                        self.run_dir[w.map.id] = v
                        self.run_seen = self.frames
                        # a room named in the notice that we have walked through (its name card was on screen)
                        self.run_room[w.map.id] = next((n for n in self.rooms.get(w.map.id, {}) if n in t), None)
                        self.run_exit[w.map.id] = "출구" in t

    def run_for_it(self):
        """A notice told us which way to run: when it is after us (or about to be), go that way, flat out."""
        w = self.world
        v = self.run_dir.get(w.map.id)
        if v is None:
            return False
        p = w.player
        # "run to the exit": follow it all the way; other notices: a head start before it is on us
        if self.frames - self.run_seen > (6000 if self.run_exit.get(w.map.id) else 900):
            return False
        if self.chasing() and not self.run_exit.get(w.map.id):
            return False
        dist = self.bfs_dist((p.x, p.y))
        if not dist:
            return False
        if self.run_exit.get(w.map.id):
            # a door labelled as the exit that we have seen: that is where the notice means
            kn = self.known.get(w.map.id, set())
            doors = [e for e in w.events if e.page is not None and (e.x, e.y) in kn
                     and "출구" in ((e.page or {}).get("hint") or "")]
            goals = set()
            for e in doors:
                goals |= {c for c, _ in self.adjacent_spot(e) if c in dist}
            pth = self.path((p.x, p.y), goals) if goals else None
            if pth:
                self.mode = "run-notice"
                self.step_toward(pth[0], dash=True)
                return True
        room = self.run_room.get(w.map.id)
        if room and not self.run_room_done.get(w.map.id):
            rx, ry, rw, rh = self.rooms[w.map.id][room]
            if rx <= p.x < rx + rw and ry <= p.y < ry + rh:
                self.run_room_done[w.map.id] = True
            else:
                goals = {c for c in dist if rx <= c[0] < rx + rw and ry <= c[1] < ry + rh}
                pth = self.path((p.x, p.y), goals) if goals else None
                if pth:
                    self.mode = "run-notice"
                    self.step_toward(pth[0], dash=True)
                    return True
        if room and self.run_room_done.get(w.map.id):
            rx, ry, rw, rh = self.rooms[w.map.id][room]
            dist = {c: d for c, d in dist.items() if c[0] * v[0] + c[1] * v[1] >= p.x * v[0] + p.y * v[1]}
            # "through the antechamber, then east": onward from that room, not back to where we fled from
            band = {c: d for c, d in dist.items()
                    if (v[0] and ry <= c[1] < ry + rh) or (v[1] and rx <= c[0] < rx + rw)}
            if band:
                dist = band
        score = {c: c[0] * v[0] + c[1] * v[1] for c in dist}
        top = max(score.values())
        mine = p.x * v[0] + p.y * v[1]
        # only tiles actually further that way: standing on one of the "far enough" tiles used to give an empty path,
        # which read as "nowhere to run" - and it stood in the corner of the antechamber until caught
        goals = {c for c, sc in score.items() if sc >= top - 1 and sc > mine}
        if top <= mine:
            # nothing seen further that way: the edge of what we have seen on that side (a dark doorway) is the way on
            fr = [c for c in self.frontier() if c in score and c != (p.x, p.y)]
            if not fr:
                return False      # let the usual chase logic do it
            best = max(score[c] for c in fr)
            goals = {c for c in fr if score[c] >= best - 1}
        pth = self.path((p.x, p.y), goals)
        if not pth:
            return False
        self.mode = "run-notice"
        self.step_toward(pth[0], dash=True)
        return True

    def track_progress(self):
        w = self.world
        st = w.state
        sig = (tuple(st.objectives_done), tuple(sorted(st.items)) if isinstance(st.items, dict) else len(st.items),
               w.map.id, len(st.documents))
        if self.last_sig is None:
            self.last_sig = sig
            self.last_progress = self.frames
            return
        if sig != self.last_sig:
            old = self.last_sig
            self.last_sig = sig
            new_obj = [o for o in sig[0] if o not in old[0]]
            if new_obj or sig[1] != old[1] or sig[3] != old[3]:     # a new document is new information too
                self.last_progress = self.frames
                self.failed_doors.clear()
                # got something new: what was locked before is worth another try
                self.tried = {k: min(v, 1) for k, v in self.tried.items()}
                self.bad_targets.clear()
            for o in new_obj:
                self.event(f"목표 달성: {o}")
            if sig[2] != old[2]:
                self.event(f"이동: {old[2]} → {sig[2]}")
                # the door we just came through: we know where it goes, it is not the next thing to try
                # (v3.4: also the lift / stairs back to where we were, even when we stepped out a few tiles away)
                p = w.player
                back = old[2]
                for e in w.events:
                    if e.page is not None and e.trigger == "action" and (
                            abs(e.x - p.x) + abs(e.y - p.y) <= 2 or back in self.leads_to(e.page.get("cmds"))):
                        k = (w.map.id, e.id, e.page_index)
                        self.tried[k] = max(self.tried.get(k, 0), 2)
                        if (e.page or {}).get("img"):
                            self.used_exits.add((w.map.id, e.id))     # and it is the way out if something comes

    # ------------------------------------------------------------------ puzzles (screen info only)
    def drive_puzzle(self, pz):
        if self.pz is None or self.pz[0] is not pz:
            kind = next(k for k, c in _REAL.items() if type(pz) is c)
            key = (self.world.map.id, kind, self.cur_ev)
            self.pz = [pz, self.solver(pz, kind, key), 20, key]
            self.event(f"퍼즐 시작: {kind} ({self.cur_ev})")
        if pz.solved_t:
            return
        self.pz[2] -= 1
        if self.pz[2] > 0:
            return
        try:
            self.pz[2] = next(self.pz[1])
        except StopIteration:
            self.pz[2] = 10 ** 9
            self.press("cancel")      # give up for now

    def puzzle_closed(self):
        pz, _, _, key = self.pz
        self.pz = None
        if pz.solved_t:
            self.event(f"퍼즐 해결: {key[1]}")
            self.pz_unsolved.pop(key, None)
        else:
            self.event(f"퍼즐 포기(나중에 다시): {key[1]}")
            self.pz_unsolved[key] = self.frames

    def reveal(self, key):
        return key in [r[0] for r in self.revealed]

    def solver(self, pz, kind, key):
        mem = self.pz_mem.setdefault(key, {"hist": [], "tried": set(), "visits": 0})
        mem["visits"] += 1
        yield 40          # look at it
        gen = getattr(self, "s_" + kind)
        yield from gen(pz, mem, self.reveal(key))

    def msg_count(self, pz, pat):
        m = re.search(pat, pz.msg or "")
        return int(m.group(1)) if m else None

    def s_keypad(self, pz, mem, reveal):
        n = len(pz.code)
        guesses = [c for c in COMMON_CODES if len(c) == n and c not in mem["tried"]]
        for _ in range(6):
            if reveal:
                g = pz.code
            elif guesses:
                g = guesses.pop(0)
            else:
                g = "".join(self.rng.choice("0123456789") for _ in range(n))
            mem["tried"].add(g)
            pz.entry = g
            yield 14 * n
            pz.sel = 11
            self.press("ok")
            yield 40
            if pz.solved_t:
                return

    def s_breakers(self, pz, mem, reveal):
        ids = [l["id"] for l in pz.lines]
        combos = list(itertools.product([False, True], repeat=len(ids)))
        self.rng.shuffle(combos)
        for c in combos:
            for i, v in zip(ids, c):
                pz.on[i] = v
            yield 30
            pz.sel = len(pz.lines)
            self.press("ok")
            yield 40
            if pz.solved_t:
                return

    def s_bleed(self, pz, mem, reveal):
        for _ in range(6):
            # hold the valve, let go when the needle looks like it is in the green band (with a human's aim)
            target = self.rng.uniform(pz.lo - 7, pz.hi + 5)
            pz.vent = True
            while pz.p > target:
                pz.p -= 0.55
                yield 1
            pz.vent = False
            if pz.lo <= pz.p <= pz.hi:
                pz.solve()
                return
            if pz.p < pz.lo:
                pz.say("너무 많이 뺐다. 라인에 공기가 다시 찬다…")
                pz.p = 92.0
            yield 30

    def s_signal(self, pz, mem, reveal):
        # the number of humps on the scope is plain to see: match the frequency, then sweep the delay
        while pz.freq != pz.target_f:
            pz.freq += 1 if pz.freq < pz.target_f else -1
            yield 12
        yield 40
        order = list(range(pz.delay, 21)) + list(range(pz.delay - 1, -21, -1))
        for d in order:
            pz.delay = d
            yield 10
            if pz.freq == pz.target_f and pz.delay == pz.target_d:
                yield 30
                self.press("ok")
                yield 20
                return

    def s_wiring(self, pz, mem, reveal):
        wires = [w[0] for w in pz.wires]
        terms = [t[0] for t in pz.terms]
        space = list(itertools.permutations(terms))
        answer = tuple(pz.answer[w] for w in wires)

        def consistent(s):
            return all(sum(1 for a, b in zip(s, h) if a != b) == f for h, f in mem["hist"])

        for _ in range(10):
            cand = [s for s in space if consistent(s)] or space
            g = answer if reveal else self.rng.choice(cand)
            pz.links = dict(zip(wires, g))
            yield 50 * len(wires)
            pz.side, pz.wi = 0, pz.n
            self.press("ok")
            yield 40
            if pz.solved_t:
                return
            k = self.msg_count(pz, r"불일치 (\d+)")
            if k is not None:
                mem["hist"].append((g, k))
            yield 30

    def s_comms(self, pz, mem, reveal):
        n = len(pz.rows)
        space = list(itertools.product(["src", "sig"], repeat=n))
        answer = tuple(r["ans"] for r in pz.rows)

        def consistent(s):
            return all(sum(1 for a, b in zip(s, h) if a != b) == f for h, f in mem["hist"])

        for _ in range(10):
            cand = [s for s in space if consistent(s)] or space
            g = answer if reveal else self.rng.choice(cand)
            changed = sum(1 for r, v in zip(pz.rows, g) if r["mark"] != v)
            for r, v in zip(pz.rows, g):
                r["mark"] = v
            yield 20 + 18 * changed
            pz.sel = n
            self.press("ok")
            yield 40
            if pz.solved_t:
                return
            k = self.msg_count(pz, r"불일치 (\d+)건")
            if k is not None:
                mem["hist"].append((g, k))
            yield 30

    def s_coolant(self, pz, mem, reveal):
        # turn things and watch the two gauges; press check when both needles sit in the green
        states = list(itertools.product([False, True], [False, True], range(1, 6), range(1, 6)))
        self.rng.shuffle(states)
        states.sort(key=lambda s: -(s[0] + s[1]))       # a player opens the valves first
        for a, b, pump, trim in states:
            pz.a, pz.b, pz.pump, pz.trim = a, b, pump, trim
            yield 24
            if pz.ok():
                yield 40
                pz.sel = 4
                self.press("ok")
                yield 30
                return

    def s_sluice(self, pz, mem, reveal):
        for _ in range(40):
            if pz.solved_t:
                return
            pz.pull(self.rng.randrange(4))
            yield 30

    # ------------------------------------------------------------------ what to do next
    def interesting(self):
        w = self.world
        kn = self.known.get(w.map.id, set())
        out = []
        for e in w.events:
            if e.page is None or e.erased or e.monster is not None or e.trigger != "action":
                continue
            img = (e.page or {}).get("img") or ""
            # a sprite set into the wall (elevator, panel) is seen from the room even if its wall tile is not
            if (e.x, e.y) not in kn and not (img and any((e.x + dx, e.y + dy) in kn and w.map.passable(e.x + dx, e.y + dy)
                                                         for dx, dy in ((0, 1), (1, 0), (-1, 0), (0, -1)))):
                continue
            if "locker" in img:
                continue        # lockers are for hiding
            out.append(e)
        return out

    def frontier(self):
        w = self.world
        m = w.map
        kn = self.known.get(m.id, set())
        out = []
        for (x, y) in kn:
            if not m.passable(x, y):
                continue
            for dx, dy in DIRS.values():
                n = (x + dx, y + dy)
                if m.inside(*n) and n not in kn:
                    out.append((x, y))
                    break
        return out

    @classmethod
    def leads_to(cls, cmds, out=None):
        """Maps this page can take you to (transfer commands, through ifs and choices)."""
        out = set() if out is None else out
        for c in cmds or ():
            if not isinstance(c, dict):
                continue
            if c.get("op") == "transfer" and c.get("map"):
                out.add(c["map"])
            for kk in ("then", "else", "cmds", "branches"):
                v = c.get(kk)
                if isinstance(v, list):
                    for b in v:
                        cls.leads_to(b if isinstance(b, list) else [b], out)
        return out

    def choose_target(self):
        """Nearest thing worth doing: new objects first, then unseen space, then things tried before."""
        w = self.world
        me = (w.player.x, w.player.y)
        dist = self.bfs_dist(me)
        best = None
        # the objective line on the HUD is on screen: things whose [Z] label shares a word with it look promising
        try:
            otext = w.current_objective()[1]["text"]
        except Exception:
            otext = ""
        owords = {t for t in re.split(r"[\s·,.()]+", otext) if len(t) >= 2}
        for e in self.interesting():
            k = (w.map.id, e.id, e.page_index)
            n = self.tried.get(k, 0)
            if self.bad_targets.get(k, 0) > 2:
                continue
            spots = [c for c, _ in self.adjacent_spot(e) if c in dist]
            if not spots:
                continue
            d = min(dist[c] for c in spots)
            pen = (0, 70, 260, 900)[min(n, 3)]
            if any(k[:2] == (pk[0], pk[2]) for pk in self.pz_unsolved):
                pen = min(pen, 120)    # an unfinished device keeps nagging at you
            for name, (rx, ry, rw, rh) in self.rooms.get(w.map.id, {}).items():
                if name in otext and rx <= e.x < rx + rw and ry <= e.y < ry + rh:
                    pen = max(0, pen - 150)
            hint = (e.page or {}).get("hint") or ""
            hw = {t for t in re.split(r"[\s·,.()]+", hint) if len(t) >= 2}
            if owords and hw and any(a in b or b in a for a in owords for b in hw):
                pen = max(0, pen - 150)
            if n >= 1 and w.doc_read(e):
                pen += 300        # the label says "읽음": nothing new there
            dest = self.leads_to((e.page or {}).get("cmds"))
            if dest and w.map.id not in dest and all(d in self.known for d in dest):
                pen += 200        # back to a floor already seen: look around this one first
            if "선택" in hint and n >= 1:
                pen += 400        # the label says it is optional: come back only when there is nothing else
            if self.rushing() and self.beyond(e.x, e.y):
                pen = 0
                d -= 400
            cost = d + pen
            for word, (vx, vy) in (("서쪽", (-1, 0)), ("동쪽", (1, 0)), ("북쪽", (0, -1)), ("남쪽", (0, 1))):
                if word in otext:
                    cost -= 1.5 * ((e.x - me[0]) * vx + (e.y - me[1]) * vy)
            if best is None or cost < best[0]:
                best = (cost, "ev", e)
        for c in self.frontier():
            if c in dist and (self.bad_targets.get(("f", w.map.id, c), 0) < 2 or (self.rushing() and self.beyond(*c))):
                cost = dist[c] + 8
                # "서쪽 밸브실": unexplored space on that side of the map looks like where it must be
                for word, (vx, vy) in (("서쪽", (-1, 0)), ("동쪽", (1, 0)), ("북쪽", (0, -1)), ("남쪽", (0, 1))):
                    if word in otext:
                        cost -= 1.5 * ((c[0] - me[0]) * vx + (c[1] - me[1]) * vy)
                if self.rushing() and self.beyond(*c):
                    cost -= 400
                if best is None or cost < best[0]:
                    best = (cost, "tile", c)
        return best

    def bfs_dist(self, start):
        w = self.world
        m = w.map
        kn = self.known.get(m.id, set())
        blk = self.blockers()
        dist = {start: 0}
        q = deque([start])
        while q:
            c = q.popleft()
            for dx, dy in DIRS.values():
                n = (c[0] + dx, c[1] + dy)
                if n in dist or n not in kn or not m.passable(*n) or blk.get(n) in ("solid",):
                    continue
                dist[n] = dist[c] + 1
                q.append(n)
        return dist

    def do_event(self, e):
        w = self.world
        k = (w.map.id, e.id, e.page_index)
        self.cur_ev = e.id
        spots = [c for c, _ in self.adjacent_spot(e) if w.map.passable(*c)]
        self.maybe_lure(e.id, spots)
        if self.world is not w or w.map.id != k[0]:
            return
        try:
            ok = self.walk_to(spots, label=e.id, budget=4000)
        except Stuck:
            ok = False
        if not ok:
            if not self.rushing():
                self.bad_targets[k] = self.bad_targets.get(k, 0) + 1
            return
        w = self.world
        ev = w.event_by_id(e.id)
        if ev is None or ev.page is None:
            return
        here = (w.player.x, w.player.y)
        d = next((dd for c, dd in self.adjacent_spot(ev) if c == here), None)
        if d is not None and here != (ev.x, ev.y) and w.player.direction != d:
            self.press(KEY[d])
            self.tick()
            self.tick()
        self.tried[k] = self.tried.get(k, 0) + 1          # only what we actually pressed Z on counts as tried
        self.press("ok")
        self.tick()
        try:
            self.settle(20000)
        except Stuck:
            pass
        if self.world.map.id != k[0]:
            self.used_exits.add((k[0], e.id))

    def maybe_lure(self, tag, spots):
        """Something stands guard where we need to go and we carry traps (the notice said: G sets one, whatever
        steps on it is stuck for a while): set one on the way in, back off, wait for it to step on it."""
        w = self.world
        if not w.state.has("trap"):
            return
        key = (w.map.id, tag)
        if self.lured.get(key, 0) >= 3:
            return
        guards = [m for m in self.monsters() if not w.monsters._m(m).get("chasing")
                  and w.monsters._m(m).get("stun", 0) <= 0
                  and min(abs(m.x - c[0]) + abs(m.y - c[1]) for c in spots) <= 6]
        if not guards:
            return
        me = (w.player.x, w.player.y)
        pth = self.path(me, set(spots))
        if not pth:
            return
        g = guards[0]
        i = next((j for j, c in enumerate(pth) if abs(g.x - c[0]) + abs(g.y - c[1]) <= 5), None)
        if i is None or i < 2:
            return
        self.lured[key] = self.lured.get(key, 0) + 1
        trap_at = pth[i - 1]
        back = pth[max(0, i - 8)] if i - 8 >= 0 else me
        self.event(f"덫 유인 시도: {tag} 앞 {trap_at}")
        try:
            if not self.walk_to([trap_at], label="trap", budget=2500):
                return
            self.press("trap")
            self.tick()
            self.settle(3000)
            self.walk_to([back], label="trap-back", budget=2500)
        except Stuck:
            return
        d0 = len(self.deaths)
        self.mode = "wait-lure"
        self.wait_until(lambda: w.monsters._m(g).get("stun", 0) > 0 or g.erased or len(self.deaths) > d0
                        or self.world is not w, 1800)

    def objective_text(self):
        try:
            return self.world.current_objective()[1]["text"]
        except Exception:
            return ""

    def follow_footprints(self):
        """The notice says: walk only on the glowing footprints. Step onto the next one, in the order they
        appeared; while none is next to us, stand still and wait for them (they are on screen)."""
        w = self.world
        me = (w.player.x, w.player.y)
        trail = {}
        for x, y, t0, _d in w.trails:
            if w.t - t0 < 620 and (x, y) in self.view:
                trail[(x, y)] = max(trail.get((x, y), -1), t0)
        cur = trail.get(me)
        best = None
        for dx, dy in DIRS.values():
            nb = (me[0] + dx, me[1] + dy)
            if nb not in trail:
                continue
            t0 = trail[nb]
            if cur is None:
                ok = w.t - t0 < 300           # just appeared next to us: that is where he went
            else:
                ok = t0 > cur
            if ok and (best is None or t0 < trail[best]):
                best = nb
        if best is not None:
            self.mode = "footprints"
            self.fp_wait = 0
            self.step_toward(best)
            return True
        if cur is not None or trail:
            self.fp_wait = getattr(self, "fp_wait", 0) + 1
            if self.fp_wait < 900:
                self.tick()                     # on a footprint / they are around: do not step off, wait
                return True
        return False

    def rushing(self):
        return self.frames < self.rush_until and self.world.map.id == self.rush_map

    def beyond(self, x, y):
        """On the far side of the frozen guard (what it was standing in front of)."""
        gx, gy = self.rush_center
        fx, fy = self.rush_from
        vx, vy = gx - fx, gy - fy
        return abs(x - gx) + abs(y - gy) <= 8 and (x - gx) * vx + (y - gy) * vy > 0

    def sneak_step(self, goals):
        """A resting blind one is in the way and we carry traps: drop one right here, back away, wait for it."""
        w = self.world
        p = w.player
        if w.state.has("trap") and w.noise_mask <= 0 and not self.luring and not self.rushing():
            near = [e for e in self.echoes() if (e.x, e.y) in self.view and abs(e.x - p.x) + abs(e.y - p.y) <= 5]
            if near:
                g = near[0]
                key = (w.map.id, "echo", g.id)
                if self.lured.get(key, 0) < 3:
                    self.lured[key] = self.lured.get(key, 0) + 1
                    self.event(f"덫 유인 시도: {g.id} 앞 ({p.x},{p.y})")
                    me = (p.x, p.y)
                    n0 = w.state.count("trap")
                    for _ in range(3):
                        self.press("trap")
                        self.tick()
                        self.tick()
                        if w.state.count("trap") < n0:
                            break
                    if w.state.count("trap") >= n0:
                        self.event(f"   덫 설치 실패: {w.traps.can_place()} moving={p.moving} free={self.free()}")
                        return super().sneak_step(goals)
                    try:
                        self.settle(3000)
                    except Stuck:
                        return True
                    dist = self.bfs_dist(me)
                    far = [c for c, d in dist.items() if 7 <= d <= 12
                           and abs(c[0] - g.x) + abs(c[1] - g.y) > abs(me[0] - g.x) + abs(me[1] - g.y)]
                    if far:
                        # the notice: dry ground is quiet, and the waterway is where they walk - wait on dry floor
                        def wet(c):
                            t = w.map.terr(*c)
                            return 1 if (t is not None and t.key == "f_water") else 0
                        dmin = min(dist[c] for c in far)
                        near_far = [c for c in far if dist[c] <= dmin + 2]     # not so far the 11 s run is lost
                        c = min(near_far, key=lambda c: (wet(c), dist[c]))
                        self.luring = True
                        try:
                            self.walk_to([c], label="trap-back", budget=2500)
                        except Stuck:
                            pass
                        finally:
                            self.luring = False
                    d0 = len(self.deaths)
                    self.mode = "wait-lure"
                    got = self.wait_until(lambda: w.monsters._m(g).get("stun", 0) > 0 or g.erased
                                          or len(self.deaths) > d0 or self.world is not w, 1800)
                    walks = any(str(st) in ("left", "right", "up", "down") for st in ((g.monster or {}).get("route") or ()))
                    if w.monsters._m(g).get("stun", 0) > 0 and walks:
                        # one that walks up and down was not guarding anything: just carry on (dashing past it)
                        self.event(f"   유인 결과: 걸림(순찰하던 것) → 하던 일 계속 나 {(w.player.x, w.player.y)} 그것 {(g.x, g.y)}")
                        return True
                    if w.monsters._m(g).get("stun", 0) > 0:
                        # it is frozen for 11 s: whatever it was guarding is the place to be, now
                        self.rush_until = self.frames + 660
                        self.rush_center = (g.x, g.y)
                        self.rush_from = (w.player.x, w.player.y)
                        self.rush_map = w.map.id
                        self.event(f"   유인 결과: 걸림 → 지키던 쪽으로 달린다 나 {(w.player.x, w.player.y)} 그것 {(g.x, g.y)}")
                        raise Rush()
                    self.event(f"   유인 결과: {'걸림' if w.monsters._m(g).get('stun', 0) > 0 else '실패'}"
                               f" (대기 {'완료' if got else '시간초과'}) 나 {(w.player.x, w.player.y)} 그것 {(g.x, g.y)}")
                    return True
        # it just got zapped (the notice says 11 seconds): run for it now, quietly does not matter any more
        zapped = [e for e in super().monsters() if (e.monster or {}).get("blind")
                  and (w.monsters._m(e).get("stun", 0) > 0 or w.monsters._m(e).get("linger", 0) > 0)
                  and abs(e.x - p.x) + abs(e.y - p.y) <= 14]
        if (zapped or self.rushing()) and not self.chasing():
            pth = self.path((p.x, p.y), goals)
            if pth:
                self.mode = "zap-run"
                self.step_toward(pth[0], dash=True)
                return True
        return super().sneak_step(goals)

    def wander(self):
        """Nothing new in sight: walk somewhere we have not set foot (touch triggers live in corridors)."""
        w = self.world
        me = (w.player.x, w.player.y)
        dist = self.bfs_dist(me)
        st = self.stepped.get(w.map.id, set())
        cands = [c for c in dist if c not in st and dist[c] > 3]
        if not cands:
            cands = [c for c in dist if dist[c] > 6]
        if not cands:
            for _ in range(30):
                self.tick()
            return
        c = self.rng.choice(cands)
        try:
            self.walk_to([c], label="wander", budget=3000)
        except Stuck:
            pass

    def reset_curiosity(self):
        """Stuck for a while: a person goes back and tries everything again."""
        self.tried = {k: min(v, 1) for k, v in self.tried.items()}
        self.bad_targets.clear()
        self.failed_doors.clear()

    def loop(self, cap_min):
        cap = cap_min * 60 * FPS
        last_reset = 0
        while self.frames < cap:
            top = self.app.top
            if type(top).__name__ == "EndingScene":
                return "ending", getattr(top, "eid", "?")
            if not self.free():
                self.tick()
                continue
            w = self.world
            if self.run_for_it():
                continue
            if self.chasing():
                tr = os.environ.get("NAIVE_TRACE")
                if tr and w.map.id in tr.split(",") and self.frames - getattr(self, "_tr", -10**9) > 20 * FPS:
                    self._tr = self.frames
                    self.event(f"[추적] 위치 {(w.player.x, w.player.y)} 쫓기는 중 → 피신")
                try:
                    self.walk_to_safety()
                except Stuck:
                    self.tick()
                continue
            stall = self.frames - self.last_progress
            if stall > STALL_MIN * 60 * FPS:
                pend = sorted(self.pz_unsolved.items(), key=lambda kv: -kv[1])
                pend = [k for k, _ in pend if not self.reveal(k)]
                if pend:
                    k = pend[0]
                    self.revealed.append((k, self.frames))
                    self.event(f"★ 막힘 {STALL_MIN}분 → 정답 공개: {k[1]} ({k[0]} {k[2]})")
                    self.last_progress = self.frames
                    self.reset_curiosity()
                    continue
                if stall > 2 * STALL_MIN * 60 * FPS:
                    return "stuck", None
            if self.frames - last_reset > 8 * 60 * FPS and stall > 6 * 60 * FPS:
                last_reset = self.frames
                self.reset_curiosity()
            if "발자국" in self.objective_text() and self.follow_footprints():
                continue
            t = self.choose_target()
            tr = os.environ.get("NAIVE_TRACE")
            if tr and w.map.id in tr.split(",") and self.frames - getattr(self, "_tr", -10**9) > 20 * FPS:
                self._tr = self.frames
                self.event(f"[추적] 위치 {(w.player.x, w.player.y)} 목표 "
                           f"{(t[1], getattr(t[2], 'id', t[2]), t[0]) if t else None} 추격중 {self.chasing()}")
            if os.environ.get("NAIVE_DEBUG") and self.rushing():
                me = (w.player.x, w.player.y)
                fr = [c for c in self.frontier() if self.beyond(*c)]
                print("   RUSH", me, "target", t[:2] if t else None, getattr(t[2], "id", t[2]) if t else None,
                      "beyond-frontier", fr[:8], "known(8,20..23)", [(8, y) in self.known.get(w.map.id, ()) for y in range(18, 24)],
                      flush=True)
            if t is None or (t[1] == "ev" and t[0] >= 900):
                self.wander()
                continue
            if t[1] == "ev":
                self.do_event(t[2])
            else:
                c = t[2]
                self.maybe_lure(f"tile{c}", [c])
                if self.world is not w or self.free() is False:
                    continue
                try:
                    ok = self.walk_to([c], label="explore", budget=2500)
                except Stuck:
                    ok = False
                if not ok and not self.rushing():
                    k = ("f", w.map.id, c)
                    self.bad_targets[k] = self.bad_targets.get(k, 0) + 1
        return "cap", None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--cap", type=float, default=150, help="game-time limit in minutes")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    print(f"== 처음 하는 플레이어 봇 (seed {a.seed})", flush=True)
    B = Naive(a.seed)
    B.settle(20000)
    res, info = B.loop(a.cap)
    w = B.world
    obj = "-"
    try:
        obj = w.current_objective()[1]["text"]
    except Exception:
        pass
    summary = {
        "seed": a.seed, "result": res, "ending": info, "minutes": round(gmin(B.frames), 1),
        "deaths": len(B.deaths), "death_list": [list(d[:3]) + [d[4]] for d in B.deaths],
        "revealed": [{"puzzle": k[1], "map": k[0], "event": k[2], "at_min": round(gmin(f), 1)} for k, f in B.revealed],
        "objectives": len(w.state.objectives_done), "last_map": w.map.id, "pos": [w.player.x, w.player.y],
        "current_objective": obj, "docs_closed_unread": B.docs_closed, "log": B.log,
        "documents": list(w.state.documents), "items": dict(w.state.items),
        "tried_here": {f"{k[1]}:{k[2]}": v for k, v in B.tried.items() if k[0] == "basement"},
        "bad_here": {str(k): v for k, v in B.bad_targets.items() if "basement" in str(k)},
        "known_core": [(x, y) in B.known.get("basement", set()) for x, y in ((23, 27), (23, 26), (24, 27), (23, 28))],
    }
    print(f"RESULT {res} {info or ''} {summary['minutes']}분 사망 {summary['deaths']} 공개 {len(B.revealed)} "
          f"[{type(B.app.top).__name__} mode={getattr(B, 'mode', None)}] 목표 {summary['objectives']} 위치 {w.map.id}{tuple(summary['pos'])} 현재목표: {obj}", flush=True)
    if a.out:
        json.dump(summary, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
