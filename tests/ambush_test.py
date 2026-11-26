"""v3.3 first-death scene in central: scripted catch -> 11 s rewind -> live ambush you survive by hiding + holding breath.
usage: python tests/ambush_test.py [OUTDIR]   (OUTDIR: optional screenshots)"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import systems_test as T  # noqa: E402  (sets the dummy drivers)

import pygame  # noqa: E402

from engine.app import App  # noqa: E402
from engine.config import RIGHT, UP  # noqa: E402

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def shot(app, name):
    if OUT:
        OUT.mkdir(parents=True, exist_ok=True)

        pygame.image.save(app.canvas, str(OUT / f"{name}.png"))


def run(app, hide=True, hold=True):
    from game.scenes.title import new_state, start_game
    st = new_state()
    st.map_id, st.x, st.y, st.direction = "central", 5, 17, RIGHT
    for s in ("intro_done", "got_key", "lead_learned"):
        st.set_sw(s)
    st.has_flashlight = True
    st.items["radio"] = 1
    start_game(app, st)
    T.step(app, 60)
    w = T.world_of(app)
    w.player.move(RIGHT)                       # step onto the trigger
    seen = {"catch": False, "armed": False, "on": False, "listen": False}
    for i in range(6000):
        if w.message.active or (w.interpreter and not w.interpreter.done and not w.state.sw("ambush_armed")):
            if i % 6 == 0:
                app.input.inject("ok")
        if w.pictures and any(k == "scare" for k in getattr(w.pictures, "pics", {})) and not seen["catch"]:
            seen["catch"] = True
            shot(app, "1_catch")
        if w.state.sw("ambush_armed") and not seen["armed"]:
            seen["armed"] = True
        if w.foresight and i % 50 == 0 and seen["armed"] and not seen.get("fs"):
            seen["fs"] = True
            shot(app, "2_foresight")
        top = type(app.top).__name__
        if w.state.sw("ambush_on") and not seen["on"]:
            seen["on"] = True
            T.step(app, 30)
            shot(app, "3_drop")
        if hide and seen["armed"] and top == "World" and not w.player.hidden and not w.busy() and not w.message.active:
            # walk to the hall locker at (13,16): stand at (13,17), face up, press ok
            p = w.player
            if not p.moving:
                if (p.x, p.y) != (13, 17):
                    d = 6 if p.x < 13 else (4 if p.x > 13 else (2 if p.y < 17 else 8))
                    app.input.inject({6: "right", 4: "left", 2: "down", 8: "up"}[d])
                else:
                    p.direction = UP
                    app.input.inject("ok")
        if top == "HideScene":
            lk = w.monsters.listening_at_player()
            if lk > 0:
                if not seen["listen"]:
                    seen["listen"] = True
                    T.step(app, 40, press="dash", every=1)
                    shot(app, "4_door")
                if hold:
                    app.input.inject("dash")
        if top == "GameOverScene":
            return "dead", seen
        if w.state.sw("ambush_done"):
            return "survived", seen
        T.step(app)
    return "timeout", seen


def main():
    app = App(headless=True)
    r, seen = run(app)
    print("hide+hold:", r, seen)
    assert seen["catch"] and seen["armed"] and seen["on"] and seen["listen"], seen
    assert r == "survived", r
    r2, seen2 = run(app, hide=True, hold=False)
    print("hide, breathing:", r2)
    assert r2 == "dead", r2
    r3, _ = run(app, hide=False)
    print("no hide:", r3)
    assert r3 == "dead", r3
    print("AMBUSH OK")


if __name__ == "__main__":
    main()
