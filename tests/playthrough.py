"""Automated story playthrough + map reachability audit.

usage: python tests/playthrough.py [escape|shutdown|witness|reach]
Drives the real engine headless: teleports next to each story event, presses OK, auto-advances
messages/choices, and auto-solves puzzles. Fails loudly if a step does not have its expected effect.
"""
from __future__ import annotations

import os
import sys
import tempfile
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["LAST_SIGNAL_USER_DIR"] = tempfile.mkdtemp(prefix="ls_test_")

from engine import assets, config  # noqa: E402
from engine.app import App, Scene  # noqa: E402
from engine.config import DOWN, LEFT, RIGHT, UP  # noqa: E402

import game.scenes.puzzles as puzzles  # noqa: E402
import game.monsters as monsters  # noqa: E402


class AutoPuzzle(Scene):
    transparent = True

    def update(self):
        self.finish(1)


puzzles.make_puzzle = lambda app, world, kind, args: AutoPuzzle(app)
import game.world  # noqa: E402,F401
SAFE = os.environ.get("LS_SAFE", "1") == "1"
if SAFE:
    monsters.MonsterDirector.catch = lambda self, ev, found=False: None


class Driver:
    def __init__(self):
        self.app = App(headless=True)
        from game.scenes.title import new_state, start_game
        st = new_state()
        start_game(self.app, st)
        self.choice_pick = 0
        self.log = []

    @property
    def world(self):
        from game.world import World
        for s in self.app.scenes:
            if isinstance(s, World):
                return s
        return None

    def frame(self):
        w = self.world
        top = self.app.top
        inp = self.app.input
        if w is not None and self.app.frame % 4 == 0:
            msg = w.message
            if msg.choices is not None:
                if msg.choice_index != self.choice_pick:
                    msg.choice_index = self.choice_pick
                inp.inject("ok")
            elif msg.active and msg.lines:
                inp.inject("ok")
        if top is not None and type(top).__name__ in ("DocumentScene", "ChapterCard", "SaveLoadScene", "ControlsScene"):
            if self.app.frame % 4 == 0:
                inp.inject("ok" if type(top).__name__ in ("ChapterCard", "ControlsScene") else "cancel")
        self.app.input.update()
        self.app.step()
        self.app.frame += 1

    def run(self, n):
        for _ in range(n):
            self.frame()

    def settle(self, limit=3000):
        """Run until no interpreter is busy and no extra scene is on top."""
        for i in range(limit):
            self.frame()
            w = self.world
            if w is None:
                continue
            if not w.busy() and self.app.top is w and not w.message.active and w.screen.fade < 0.01:
                self.run(3)
                if not w.busy() and self.app.top is w:
                    return i
        raise RuntimeError(f"did not settle (top={type(self.app.top).__name__}, map={self.world.map.id if self.world else None})")

    def interact(self, ev_id, choice=0, expect_map=None):
        w = self.world
        ev = w.event_by_id(ev_id)
        if ev is None or ev.page is None:
            raise RuntimeError(f"[{w.map.id}] event {ev_id} missing/inactive")
        spot = self.reachable_spot(ev)
        if spot is None:
            blk = [(e.id, e.x, e.y) for e in w.events if e.blocks()]
            raise RuntimeError(f"[{w.map.id}] event {ev_id} at {(ev.x, ev.y)} has no reachable spot; player "
                               f"{(w.player.x, w.player.y)} reach={len(bfs(w, (w.player.x, w.player.y)))} blockers={blk}")
        (x, y), d = spot
        w.player.moveto(x, y)
        w.player.direction = d
        self.choice_pick = choice
        self.run(2)
        self.app.input.inject("ok")
        self.run(2)
        self.settle()
        self.log.append(f"{w.map.id}:{ev_id}")
        if expect_map and self.world.map.id != expect_map:
            raise RuntimeError(f"after {ev_id} expected map {expect_map}, got {self.world.map.id}")

    def evade(self, ev_id):
        """Simulate hiding until the hunter gives up (AI itself is covered by ai_test)."""
        w = self.world
        ev = w.event_by_id(ev_id)
        w.monsters._m(ev)["chasing"] = False
        w.monsters._m(ev)["was_chasing"] = True
        w.monsters.forced.discard(ev_id)
        self.run(3)
        assert ev.erased, "hunter should despawn after losing the player"

    def touch(self, ev_id):
        w = self.world
        ev = w.event_by_id(ev_id)
        if ev is None:
            raise RuntimeError(f"touch {ev_id} missing")
        w.player.moveto(ev.x, ev.y)
        w.on_player_step()
        self.settle()

    def reachable_spot(self, ev):
        """Cell from which the player can trigger ev (standing on it or facing it), reachable from current pos."""
        w = self.world
        reach = bfs(w, (w.player.x, w.player.y))
        if ev.priority != "same" and (ev.x, ev.y) in reach:
            return (ev.x, ev.y), w.player.direction
        for d, (dx, dy) in ((UP, (0, 1)), (DOWN, (0, -1)), (LEFT, (1, 0)), (RIGHT, (-1, 0))):
            c = (ev.x + dx, ev.y + dy)
            if c in reach:
                return c, d
        return None

    def need(self, switch=None, item=None, objective=None):
        st = self.world.state
        if switch and not st.sw(switch):
            raise RuntimeError(f"switch {switch} not set; log tail {self.log[-4:]}")
        if item and not st.has(item):
            raise RuntimeError(f"item {item} missing; log tail {self.log[-4:]}")
        if objective and objective not in st.objectives_done:
            raise RuntimeError(f"objective {objective} not done; log tail {self.log[-4:]}")


def bfs(w, start, doors_open=False):
    """Reachable cells; events that block but are doors (image door_*) count as passable when doors_open."""
    m = w.map
    blocked_ev = set()
    for e in w.events:
        if e.blocks():
            img = (e.page or {}).get("img", "") or ""
            if doors_open and ("door_" in img):
                continue
            blocked_ev.add((e.x, e.y))
    seen = {start}
    q = deque([start])
    while q:
        x, y = q.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n in seen or not m.passable(*n) or n in blocked_ev:
                continue
            seen.add(n)
            q.append(n)
    return seen


# ----------------------------------------------------------------------
def story(ending):
    D = Driver()
    D.settle(12000)
    D.need(switch="opening_done")
    D.need(switch="intro_done")
    # chapter 1
    D.interact("flashlight"); D.need(item="flashlight", objective="c1_light")
    D.interact("radio"); D.need(item="radio")
    D.interact("memo")
    D.interact("exit"); D.need(switch="c1_radio_call", objective="c1_exit")
    # chapter 2
    D.interact("door_sec")
    D.interact("sec_key"); D.need(item="security_key", switch="got_key")
    D.interact("cctv_console")
    D.interact("sec_shift")
    D.interact("door_sec")  # closed->open already; harmless
    D.touch("first_sight_8_17"); D.need(switch="rcv_intro_gone")
    D.interact("door_adm")
    D.interact("calendar")
    D.interact("safe"); D.need(item="battery")
    D.interact("door_sto")
    D.interact("fuse"); D.interact("fuel"); D.need(objective="c2_supplies")
    D.interact("panel_storage")
    D.interact("door_elv")
    D.interact("maint_door", expect_map="power"); D.need(objective="c2_enter")
    D.settle()
    D.interact("bleed"); D.need(switch="bled")
    D.interact("loads"); D.need(switch="loads_ok")
    D.interact("generator"); D.need(switch="power_on")
    D.need(switch="power_chase")
    D.interact("door_dist")
    D.interact("door_central", expect_map="central"); D.need(switch="chase_power_done", objective="c3_escape")
    # chapter 3
    D.interact("door_res", expect_map="research"); D.settle()
    D.need(switch="research_entered")
    D.interact("door_obs")
    D.interact("obs_bc"); D.need(objective="c3_broadcast")
    D.touch("ghost_scene_6_20")
    D.interact("door_lab")
    D.interact("lab_warning")
    D.interact("door_sec")
    D.interact("receiver_term"); D.need(switch="c3_verified")
    if ending == "shutdown":
        D.interact("door_arch", choice=0); D.need(switch="arch_alarm")
    else:
        D.interact("door_srv")
        D.interact("isolate", choice=0); D.need(switch="research_isolated")
        D.interact("door_arch")
    D.interact("archive_unit"); D.need(item="medical_card", objective="c3_drive")
    if ending == "shutdown":
        D.evade("arch_hunter")
    D.interact("door_central", expect_map="central")
    # chapter 4
    D.interact("door_med", expect_map="medical"); D.settle()
    D.interact("door_staff")
    D.interact("staff_relay"); D.need(objective="c4_memo")
    D.interact("door_iso")
    if ending == "witness":
        D.interact("patient_zero")
    D.interact("body", choice=0); D.need(objective="c4_record")
    D.interact("door_medst")
    D.interact("coil"); D.need(item="relay_coil", switch="med_chase")
    D.interact("door_central", expect_map="central")
    # chapter 5 (v3.3): the control floor
    D.interact("door_ctrl", expect_map="ctrl"); D.settle()
    D.need(switch="ctrl_entered", objective="ctrl_enter")
    D.touch("ctl_echo_trig_15_10"); D.need(switch="ctrl_echo_seen", objective="ctrl_echo")
    D.interact("comms_rules")
    D.interact("comms_console"); D.need(switch="ctrl_report", objective="ctrl_report")
    D.interact("stairs", expect_map="central"); D.need(switch="ctrl_done", objective="ctrl_escape")
    # chapter 6
    D.interact("lift_panel"); D.need(switch="lift_online")
    D.interact("elevator", choice=0, expect_map="drain"); D.settle()
    # chapter 5.5 (B-2)
    D.interact("echo_record")
    D.interact("valve_w"); D.need(objective="d_valve_w")
    D.interact("tape"); D.need(switch="heard_tape")
    D.interact("valve_e"); D.need(objective="d_valve_e")
    D.interact("lever_bank"); D.need(switch="pumps_on", objective="d_pump")
    D.settle()
    D.touch("stairs_43_5"); assert D.world.map.id == "basement", D.world.map.id; D.settle()
    # chapter 6
    D.interact("door_relay")
    D.interact("valve_order")
    D.interact("door_cool")
    D.interact("coolant"); D.need(switch="coolant_ok")
    D.interact("door_cont")
    D.interact("core_shutdown")
    D.interact("core_key"); D.need(item="core_key")
    D.interact("door_core", expect_map="hall"); D.settle()
    # chapter 8: the echo corridor (walk the footprint path, then the core gate)
    D.touch("hall_end_40_8"); D.need(switch="hall_done")
    D.interact("core_gate", expect_map="final"); D.settle()
    # chapter 7
    D.touch("watcher_scene_7_11")
    pick = {"escape": 0, "shutdown": 1, "witness": 2}[ending]
    w = D.world
    if ending == "witness":
        ev_ok = all(d in w.state.documents for d in ("lab_warning", "reversal_log", "patient_zero")) and w.state.has("archive_drive")
        assert ev_ok, "evidence incomplete for witness"
    D.choice_pick = pick
    ev = w.event_by_id("console")
    (x, y), d = D.reachable_spot(ev)
    w.player.moveto(x, y)
    w.player.direction = d
    D.run(2)
    D.app.input.inject("ok")
    ran = False
    for _ in range(6000):
        D.frame()
        if ending == "escape" and not ran and w.state.sw("final_run") and not w.busy():
            ran = True
            ex = w.event_by_id("exit_run_22_16")
            w.player.moveto(ex.x, ex.y)
            w.on_player_step()
        if type(D.app.top).__name__ == "EndingScene":
            break
    else:
        raise RuntimeError("ending scene not reached")
    end = D.app.top
    assert end.eid == ending, (end.eid, ending)
    # run through ending pages/credits
    for _ in range(9000):
        if D.app.frame % 10 == 0:
            D.app.input.inject("ok")
        D.app.input.update()
        D.app.step()
        D.app.frame += 1
        if type(D.app.top).__name__ == "TitleScene":
            break
    else:
        raise RuntimeError("did not return to title after ending")
    print(f"ENDING {ending}: OK  ({len(D.log)} interactions, playtime {w.state.playtime:.0f}s sim)")


def reach_audit():
    """For every map: events with action triggers must be reachable from the arrival point (doors open)."""
    D = Driver()
    D.settle(12000)
    arrivals = {"central": (24, 27), "power": (4, 5), "research": (14, 19), "medical": (3, 4),
                "basement": (6, 7), "final": (7, 20), "drain": (6, 6), "hall": (4, 8), "ctrl": (4, 21)}
    w = D.world
    problems = 0
    for mid, start in arrivals.items():
        w.load_map(mid, *start)
        # turn every page to its 'opened' state where doors are concerned
        reach = bfs(w, start, doors_open=True)
        for ev in w.events:
            if not ev.pages:
                continue
            triggers = {p.get("trigger", "action") for p in ev.pages}
            if not ({"action"} & triggers):
                continue
            ok = (ev.x, ev.y) in reach or any((ev.x + dx, ev.y + dy) in reach for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if not ok:
                problems += 1
                print(f"  UNREACHABLE {mid}:{ev.id} at {(ev.x, ev.y)}")
        print(f"map {mid}: {len(reach)} reachable cells")
    print("REACH:", "OK" if problems == 0 else f"{problems} problems")
    return problems


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("reach", "all"):
        if reach_audit():
            sys.exit(1)
    if what in ("escape", "shutdown", "witness"):
        story(what)
    elif what == "all":
        for e in ("escape", "shutdown", "witness"):
            story(e)
