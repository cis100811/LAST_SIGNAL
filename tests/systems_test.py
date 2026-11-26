"""System tests: monster catch -> game over -> retry, hiding, save/load, title/opening, menu, real puzzle solving."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["LAST_SIGNAL_USER_DIR"] = tempfile.mkdtemp(prefix="ls_sys_")

from engine.app import App  # noqa: E402
from engine.config import DOWN, LEFT, RIGHT, UP  # noqa: E402
from engine.state import read_save  # noqa: E402

PASS = []


def ok(name):
    PASS.append(name)
    print("PASS", name)


def step(app, n=1, press=None, every=4):
    for i in range(n):
        if press and i % every == 0:
            app.input.inject(press)
        app.input.update()
        app.step()
        app.frame += 1


def world_of(app):
    from game.world import World
    for s in app.scenes:
        if isinstance(s, World):
            return s


def fresh_world(app, map_id, x, y, switches=(), flashlight=True):
    from game.scenes.title import new_state, start_game
    st = new_state()
    st.map_id, st.x, st.y = map_id, x, y
    for s in ("intro_done", "power_arrived", "research_entered", "medical_entered", "basement_entered", "final_entered"):
        st.set_sw(s)
    for s in switches:
        st.set_sw(s)
    st.has_flashlight = flashlight
    start_game(app, st)
    step(app, 80)
    return world_of(app)


def test_catch_and_retry(app):
    w = fresh_world(app, "power", 30, 15, switches=("power_on", "power_chase", "bled", "loads_ok"))
    w.checkpoint_save()
    hunter = w.event_by_id("hunter")
    assert hunter.monster, "hunter inactive"
    hunter.moveto(30, 18)
    w.set_chase(True, "hunter")
    for _ in range(900):
        step(app)
        if type(app.top).__name__ == "GameOverScene":
            break
    else:
        raise AssertionError("monster never caught the idle player")
    ok("monster catches idle player -> game over")
    go = app.top
    step(app, 100)
    go.menu.index = 0
    step(app, 2, press="ok", every=1)
    step(app, 60)
    w2 = world_of(app)
    assert type(app.top).__name__ == "World", type(app.top).__name__
    assert (w2.player.x, w2.player.y) == (30, 15), (w2.player.x, w2.player.y)
    assert w2.state.deaths == 1
    ok("retry restores checkpoint")


def test_hide(app):
    w = fresh_world(app, "basement", 12, 14, switches=("coolant_ok",))
    rcv = w.event_by_id("tunnel_rcv")
    rcv.moveto(30, 14)
    rcv.route = None
    w.set_chase(True, "tunnel_rcv")
    step(app, 30)
    # player hides in the locker at (12,13) (face up)
    w.player.moveto(12, 14)
    w.player.direction = UP
    step(app, 2)
    app.input.inject("ok")
    step(app, 30)
    assert type(app.top).__name__ == "HideScene", type(app.top).__name__
    for _ in range(1600):
        if w.monsters.listening_at_player() > 0:
            app.input.inject("dash")      # it is at the door: hold your breath
        step(app)
        mm = w.monsters._m(rcv)
        if app.frame % 100 == 0 and os.environ.get("DBG"):
            print("dbg", (rcv.x, rcv.y), {k: mm[k] for k in ("chasing", "last", "search", "lost")}, "seen", w.monsters.hide_seen,
                  "hidden", w.player.hidden, "top", type(app.top).__name__, "busy", w.busy(), "erased", rcv.erased, "page", rcv.page_index)
        if not mm["chasing"]:
            break
    assert not w.monsters._m(rcv)["chasing"], "monster should lose a hidden player"
    assert type(app.top).__name__ == "HideScene"
    step(app, 25, press="ok", every=1)
    step(app, 30)
    assert w.player.visible and not w.player.hidden
    ok("hiding + holding breath at the door makes the monster lose track")


def test_hide_breathe(app):
    """v3.3: it checks the lockers near where it lost you; breathing while it listens at your door = found."""
    w = fresh_world(app, "basement", 12, 14, switches=("coolant_ok",))
    rcv = w.event_by_id("tunnel_rcv")
    rcv.moveto(30, 14)
    rcv.route = None
    w.set_chase(True, "tunnel_rcv")
    step(app, 30)
    w.player.moveto(12, 14)
    w.player.direction = UP
    step(app, 2)
    app.input.inject("ok")
    step(app, 30)
    assert type(app.top).__name__ == "HideScene", type(app.top).__name__
    listened = False
    for _ in range(1600):
        listened = listened or w.monsters.listening_at_player() > 0
        step(app)
        if type(app.top).__name__ == "GameOverScene":
            break
    assert listened, "it never came to listen at the locker"
    assert type(app.top).__name__ == "GameOverScene", type(app.top).__name__
    ok("breathing while it listens at the door gets you found")


def test_search_no_shuttle(app):
    """v3.4: a locker 2+ tiles from where it lost you: it used to shuttle between the two spots for minutes."""
    w = fresh_world(app, "basement", 9, 4, switches=("coolant_ok",))
    rcv = w.event_by_id("tunnel_rcv")
    rcv.moveto(20, 14)
    rcv.route = None
    w.player.moveto(10, 5)
    w.player.direction = UP
    step(app, 2)
    app.input.inject("ok")                  # into the landing locker (10,4), far from the search
    step(app, 30)
    assert type(app.top).__name__ == "HideScene", type(app.top).__name__
    mm = w.monsters._m(rcv)
    mm.update(chasing=True, last=(16, 14), lost=0, path=[])
    xs = set()
    for i in range(1500):
        step(app)
        if i > 300:
            xs.add(rcv.x)
        if not mm["chasing"]:
            break
    assert not mm["chasing"], ("still hunting a hidden player", (rcv.x, rcv.y), mm.get("lockers"))
    ok("a locker search that leads away from the last-seen spot still finishes (no back-and-forth)")


def test_save_load(app):
    w = fresh_world(app, "central", 24, 27)
    w.state.give("battery", 2)
    w.player.moveto(20, 26)
    w.state.x, w.state.y = 20, 26
    from engine.state import write_save
    write_save(3, w.state, w.save_meta(), w.thumbnail_png())
    meta, st = read_save(3)
    assert st.count("battery") == 2 and (st.x, st.y) == (20, 26) and meta["map"]
    from game.scenes.title import start_game
    start_game(app, st)
    step(app, 30)
    w2 = world_of(app)
    assert (w2.player.x, w2.player.y) == (20, 26) and w2.state.count("battery") == 2
    ok("save/load roundtrip")


def test_title_opening(app):
    from game.scenes.title import TitleScene
    app.replace(TitleScene(app))
    step(app, 60)
    t = app.top
    t.menu.index = 0
    step(app, 1, press="ok", every=1)
    step(app, 120)
    w = world_of(app)
    assert w is not None and w.map.id == "control", (type(app.top).__name__, w and w.map.id)
    step(app, 200)
    assert w.letterbox > 0.5, "opening should be letterboxed"
    for _ in range(300):                      # hold Esc to skip the cutscene
        app.input._injected.add("cancel")
        step(app)
        if world_of(app).map.id == "central":
            break
    step(app, 60)
    w = world_of(app)
    assert w.map.id == "central"
    # the opening hides the player (through=True for the camera); skipping must not leave you walking through walls
    from engine.config import UP
    p = w.player
    x0, y0 = p.x, p.y
    for _ in range(60):                       # walk straight north until something stops us
        if not p.move(UP):
            break
        p.moveto(p.x, p.y)
    stopped_at = (p.x, p.y)
    p.moveto(x0, y0)
    p.direction = UP
    assert w.map.passable(*stopped_at), f"walked into a wall at {stopped_at} after skipping the opening"
    assert not p.through, "player is left in walk-through mode after skipping the opening"
    ok("title -> in-engine opening (hold Esc skips) -> central, and walls still block")
    # menu
    for _ in range(3000):
        step(app, 1, press="ok", every=1) if app.frame % 4 == 0 else step(app)
        w = world_of(app)
        if app.top is w and not w.busy() and not w.message.active:
            break
    step(app, 5)
    app.input.inject("menu")
    step(app, 3)
    assert type(app.top).__name__ == "MenuScene", type(app.top).__name__
    for tab in range(4):
        app.top.tab.index = tab
        step(app, 3)
    app.input.inject("cancel")
    step(app, 3)
    assert type(app.top).__name__ == "World"
    ok("pause menu opens/draws all tabs/closes")


def solve_puzzles(app):
    from game.scenes import puzzles as P
    w = fresh_world(app, "central", 24, 27)

    def run(scene, script, limit=2000):
        app.push(scene)
        for i in range(limit):
            script(scene, i)
            app.input.update()
            app.step()
            app.frame += 1
            if scene.done:
                return scene.result
        raise AssertionError(f"{type(scene).__name__} not finished")

    # keypad 0216
    seq = []
    pos = {"1": 0, "2": 1, "3": 2, "4": 3, "5": 4, "6": 5, "7": 6, "8": 7, "9": 8, "C": 9, "0": 10, "OK": 11}
    for k in ["0", "2", "1", "6", "OK"]:
        seq.append(pos[k])

    def kp(s, i):
        if i % 6 == 0 and seq and not s.solved_t:
            s.sel = seq.pop(0)
            app.input.inject("ok")
    assert run(P.Keypad(app, w, {"code": "0216"}), kp) == 1
    ok("keypad solvable")

    def br(s, i):
        if i % 6 or s.solved_t:
            return
        want = {"cool": True, "research": True, "lift": False, "light": False}
        for idx, l in enumerate(s.lines):
            if s.on[l["id"]] != want[l["id"]]:
                s.sel = idx
                app.input.inject("ok")
                return
        s.sel = len(s.lines)
        app.input.inject("ok")
    assert run(P.Breakers(app, w, {}), br) == 1
    ok("breakers solvable")

    def bl(s, i):
        if s.solved_t:
            return
        if s.p > 46:
            app.input._injected.add("ok")
    assert run(P.Bleed(app, w, {}), bl) == 1
    ok("bleed solvable by holding")

    def sg(s, i):
        if i % 4 or s.solved_t:
            return
        if s.sel == 0 and s.freq != s.target_f:
            app.input.inject("right" if s.freq < s.target_f else "left")
        elif s.sel == 0:
            app.input.inject("down")
        elif s.delay != s.target_d:
            app.input.inject("right" if s.delay < s.target_d else "left")
        else:
            app.input.inject("ok")
    assert run(P.Signal(app, w, {}), sg) == 1
    ok("signal solvable")

    plan = [("w", 0), ("t", 0), ("w", 1), ("t", 1), ("w", 2), ("t", 2), ("w", 3)]

    def wr(s, i):
        if i % 6 or s.solved_t or not plan:
            return
        kind, idx = plan.pop(0)
        if kind == "w":
            s.side, s.wi = 0, idx
        else:
            s.side, s.ti = 1, idx
        app.input.inject("ok")
    assert run(P.Wiring(app, w, {}), wr) == 1
    ok("wiring solvable")

    # v3.3: the four colour-only wires of the lift panel, exactly as the map passes them
    import json
    cen = json.load(open(ROOT / "data" / "maps" / "central.json", encoding="utf-8"))
    args = None

    def find(o):
        nonlocal args
        if isinstance(o, dict):
            if o.get("op") == "puzzle" and o.get("kind") == "wiring" and "answer" in o.get("args", o):
                args = o.get("args", o)
            for v in o.values():
                find(v)
        elif isinstance(o, list):
            for v in o:
                find(v)
    find(cen)
    assert args and len(args["wires"]) == 4, args
    names = [wv[0] for wv in args["wires"]]
    terms = [t[0] for t in args["terms"]]
    # deduction from the clues: darkest = earth; coil is red or yellow; 07 swapped yellow/blue from the drawing
    drawing = {"노랑": "motor", "파랑": "guard"}
    swapped = {"노랑": drawing["파랑"], "파랑": drawing["노랑"]}
    deduced = {"검정": "earth", **swapped}
    deduced["빨강" if deduced["노랑"] != "coil" else "노랑"] = "coil"
    assert deduced == args["answer"], (deduced, args["answer"])
    wrong_try = [("w", names.index("빨강")), ("t", terms.index("coil")), ("w", names.index("노랑")), ("t", terms.index("motor")),
                 ("w", names.index("파랑")), ("t", terms.index("guard")), ("w", names.index("검정")), ("t", terms.index("earth")),
                 ("w", 4)]
    plan2 = list(wrong_try)
    for wname, term in deduced.items():
        plan2 += [("w", names.index(wname)), ("t", terms.index(term))]
    plan2.append(("w", 4))
    state = {"fail_seen": False}

    def wr4(s, i):
        if i % 6 or s.solved_t or not plan2:
            return
        if s.fails and not state["fail_seen"]:
            state["fail_seen"] = True
            assert "불일치 2회선" in s.msg, s.msg
        kind, idx = plan2.pop(0)
        if kind == "w":
            s.side, s.wi = 0, idx
        else:
            s.side, s.ti = 1, idx
        app.input.inject("ok")
    assert run(P.Wiring(app, w, args), wr4) == 1 and state["fail_seen"]
    ok("4-wire lift panel: the drawing fails (2 mismatches), the deduced wiring works")

    # v3.3: the comms reconciliation, solved by its three written rules only
    ctrl = json.load(open(ROOT / "data" / "maps" / "ctrl.json", encoding="utf-8"))
    cargs = None

    def findc(o):
        nonlocal cargs
        if isinstance(o, dict):
            if o.get("op") == "puzzle" and o.get("kind") == "comms":
                cargs = o.get("args", o)
            for v in o.values():
                findc(v)
        elif isinstance(o, list):
            for v in o:
                findc(v)
    findc(ctrl)
    rows = cargs["rows"]
    death = P.Comms.secs("02:51:00")
    marks = []
    for r in rows:
        t = P.Comms.secs(r["t"])
        later_twin = any(o["text"] == r["text"] and P.Comms.secs(o["t"]) - t == 11 for o in rows)
        marks.append("sig" if later_twin or t > death else "src")
    assert marks == [r["ans"] for r in rows], marks
    seq3 = [("all_src",), ("check",)] + [("set", i, m) for i, m in enumerate(marks)] + [("check",)]
    st3 = {"fail": None}

    def cm(s, i):
        if i % 4 or s.solved_t or not seq3:
            return
        op = seq3[0]
        if op[0] == "all_src":
            for r in s.rows:
                r["mark"] = "src"
            seq3.pop(0)
        elif op[0] == "check":
            if st3["fail"] is None and s.fails:
                st3["fail"] = s.msg
            s.sel = len(s.rows)
            app.input.inject("ok")
            seq3.pop(0)
        else:
            _, idx, m = op
            s.sel = idx
            if s.rows[idx]["mark"] == m:
                seq3.pop(0)
            else:
                app.input.inject("right")
    assert run(P.Comms(app, w, cargs), cm, 4000) == 1
    ok("comms reconciliation: 11-second twins + calls after 02:51 are signals; solvable from the rules")

    c = P.Coolant(app, w, {})
    sols = []
    for a in (False, True):
        for b in (False, True):
            for pump in range(1, 6):
                for trim in range(1, 6):
                    c.a, c.b, c.pump, c.trim = a, b, pump, trim
                    if c.ok():
                        sols.append((a, b, pump, trim))
    assert sols, "coolant has no solution"
    a, b, pump, trim = sols[0]
    c = P.Coolant(app, w, {})

    def cl(s, i):
        if i % 5 or s.solved_t:
            return
        if s.a != a:
            s.sel = 0; app.input.inject("ok")
        elif s.b != b:
            s.sel = 1; app.input.inject("ok")
        elif s.pump != pump:
            s.sel = 2; app.input.inject("right" if s.pump < pump else "left")
        elif s.trim != trim:
            s.sel = 3; app.input.inject("right" if s.trim < trim else "left")
        else:
            s.sel = 4; app.input.inject("ok")
    assert run(c, cl) == 1
    ok(f"coolant solvable ({len(sols)} solutions, e.g. {sols[0]})")


def test_trap(app):
    """G sets a trap at my feet; a hunting receiver that reaches it is frozen (no catch) and loses me."""
    w = fresh_world(app, "basement", 20, 14, switches=("coolant_ok",))
    w.state.give("trap", 2)
    rcv = w.event_by_id("tunnel_rcv")
    rcv.moveto(30, 14)
    rcv.route = None
    step(app, 5)
    app.input.inject("trap")
    step(app, 3)
    assert len(w.traps.traps) == 1 and w.state.count("trap") == 1, (w.traps.traps, w.state.count("trap"))
    w.player.moveto(12, 14)
    w.set_chase(True, "tunnel_rcv")
    mm = w.monsters._m(rcv)
    for _ in range(900):
        step(app)
        if mm.get("stun", 0) > 0:
            break
    assert mm.get("stun", 0) > 0, "trap never fired"
    assert not w.traps.traps, "trap not consumed"
    assert not mm["chasing"], "stunned monster still chasing"
    x0 = rcv.x
    step(app, 120)
    assert rcv.x == x0 and type(app.top).__name__ == "World", "stunned monster moved / caught"
    ok("echo trap: set with G, stuns a chasing receiver, it loses track")


def test_echo_hearing(app):
    """Blind echo: standing still next to its beat is safe, running nearby is heard."""
    st_sw = ("drain_entered", "trap_tut")
    w = fresh_world(app, "drain", 6, 6, switches=st_sw)
    step(app, 30, press="ok")
    ec = w.event_by_id("echo_culvert")
    ec.route = None
    ec.moveto(20, 15)
    w.player.moveto(20, 13)
    mm = w.monsters._m(ec)
    step(app, 200)
    assert not mm["chasing"], "echo heard a player standing still 2 tiles away"
    from engine.config import RIGHT as R_
    for _ in range(60):
        app.input.inject("right")
        app.input.inject("dash")
        step(app)
        if mm["chasing"]:
            break
    assert mm["chasing"], "echo did not hear running"
    ok("echo: silent when still, hears running")


def _use(app, w, x, y, d):
    """Stand on (x, y), face d, press Z."""
    from engine.config import UP  # noqa: F401
    w.player.moveto(x, y)
    w.player.direction = d
    step(app, 4)
    app.input.inject("ok")
    step(app, 2)


def _talk_through(app, limit=900):
    from game.scenes import puzzles as P
    for _ in range(limit):
        if isinstance(app.top, P.Puzzle):
            return app.top
        w = world_of(app)
        if w is not None and app.frame % 4 == 0 and w.message.active:
            app.input.inject("ok")
        step(app, 1)
    return None


def test_v34(app):
    from engine.config import UP
    from game.scenes import puzzles as P
    # 1. no going around the radio: the key drawer waits for the call at the exit
    w = fresh_world(app, "central", 9, 7)
    _use(app, w, 9, 7, UP)
    for _ in range(400):
        if w.message.active and app.frame % 4 == 0:
            app.input.inject("ok")
        step(app, 1)
    assert not w.state.has("security_key"), "key before the radio call"
    w.state.set_sw("c1_radio_call")
    w.refresh_needed = True
    step(app, 4)
    _use(app, w, 9, 7, UP)
    for _ in range(400):
        if w.message.active and app.frame % 4 == 0:
            app.input.inject("ok")
        step(app, 1)
    assert w.state.has("security_key")
    ok("sequence: security key only after the radio call at the exit")

    # 2. three wrong answers bring it; it goes back and can be called again
    w = fresh_world(app, "central", 47, 10, switches=("ambush_done",))
    for rnd in range(2):
        _use(app, w, 47, 10, UP)
        pz = _talk_through(app)
        assert isinstance(pz, P.Keypad), app.top
        for k in range(3):
            pz.entry = "1111"
            pz.sel = 11
            app.input.inject("ok")
            step(app, 3)
            if k < 2:
                assert f"오답 {k + 1}/3" in pz.msg and "그것이 온다" in pz.msg, pz.msg
        for _ in range(300):
            if app.top is w and "noise_hunter" in w.monsters.forced:
                break
            if w.message.active and app.frame % 4 == 0:
                app.input.inject("ok")
            step(app, 1)
        h = w.event_by_id("noise_hunter")
        assert w.state.sw("noise_c") and h.monster is not None and "noise_hunter" in w.monsters.forced, rnd
        # it loses us and withdraws
        w.monsters.forced.discard("noise_hunter")
        mm = w.monsters._m(h)
        mm["chasing"], mm["was_chasing"] = False, True
        mm["lost"] = 10 ** 6
        for _ in range(60):
            step(app, 1)
            if not w.state.sw("noise_c"):
                break
        assert not w.state.sw("noise_c") and not h.erased, "hunter did not withdraw"
        w.player.moveto(47, 10)
        step(app, 10)
    w.state.set_sw("noise_c")
    w.load_map("central", 31, 16)
    assert not w.state.sw("noise_c"), "summoned hunter waits after leaving the map"
    ok("strikes: 3 wrong answers summon the hunter (warned on screen); it withdraws and can come again")

    # 3. comms: the comparator waits for the control-room echo; its third miss sends the listener
    w = fresh_world(app, "ctrl", 33, 4, switches=("ctrl_entered", "c5_card"))
    _use(app, w, 33, 4, UP)
    assert _talk_through(app, 300) is None, "comms before the echo"
    for _ in range(200):
        if w.message.active and app.frame % 4 == 0:
            app.input.inject("ok")
        step(app, 1)
    w.state.set_sw("ctrl_echo_seen")
    w.refresh_needed = True
    step(app, 4)
    _use(app, w, 33, 4, UP)
    pz = _talk_through(app)
    assert isinstance(pz, P.Comms)
    for k in range(3):
        for r in pz.rows:
            r["mark"] = "src"
        pz.sel = len(pz.rows)
        app.input.inject("ok")
        step(app, 3)
    for _ in range(300):
        if "listener" in w.monsters.forced:
            break
        if w.message.active and app.frame % 4 == 0:
            app.input.inject("ok")
        step(app, 1)
    assert "listener" in w.monsters.forced
    ok("comms gated on the 03:12 echo; third miss sends the listener")

    # 5. a zapped one is frozen and harmless: the player can squeeze past it (it no longer plugs a doorway)
    w = fresh_world(app, "drain", 8, 21, switches=("drain_entered",))
    g = w.event_by_id("echo_west")
    mm = w.monsters._m(g)
    mm["stun"], mm["linger"] = 0, 0
    assert w.char_blocking(g.x, g.y, w.player)
    mm["stun"] = 200
    assert not w.char_blocking(g.x, g.y, w.player)
    ok("trap: a stunned monster can be squeezed past")

    # 4. HUD: a finished later chapter closes earlier ones (never points back at a step gone around)
    w = fresh_world(app, "central", 24, 27)
    for o in ("c1_light", "c1_radio", "c1_exit", "c2_key", "c2_supplies", "c2_enter", "c2_bleed", "c2_loads", "c2_start",
              "c3_escape", "c3_enter", "c3_broadcast", "c3_verify", "c3_drive", "c4_enter", "c4_memo", "c4_record",
              "c4_coil", "ctrl_enter", "ctrl_match", "ctrl_report", "ctrl_escape", "c5_wire", "c5_ride"):
        w.complete_objective(o)
    q, o = w.current_objective()
    assert q["id"] == "c55", (q["id"], o)
    ok("HUD: a completed later chapter closes skipped steps (objective moves on)")


def main():
    app = App(headless=True)
    test_catch_and_retry(app)
    test_hide(app)
    test_hide_breathe(app)
    test_search_no_shuttle(app)
    test_save_load(app)
    solve_puzzles(app)
    test_title_opening(app)
    test_trap(app)
    test_echo_hearing(app)
    test_v34(app)
    print(f"ALL {len(PASS)} SYSTEM TESTS PASSED")


if __name__ == "__main__":
    main()
