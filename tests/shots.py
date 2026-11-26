"""Render review screenshots of every UI scene. usage: python tests/shots.py OUTDIR"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["LAST_SIGNAL_USER_DIR"] = tempfile.mkdtemp(prefix="ls_shots_")

import pygame  # noqa: E402

from engine.app import App  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "shots")
OUT.mkdir(parents=True, exist_ok=True)


def step(app, n=1):
    for _ in range(n):
        app.input.update()
        app.step()
        app.frame += 1


def shot(app, name):
    pygame.image.save(app.canvas, str(OUT / f"{name}.png"))


def main():
    app = App(headless=True)
    from game.scenes.title import TitleScene, OpeningScene, new_state, start_game
    app.replace(TitleScene(app))
    step(app, 120)
    shot(app, "01_title")
    st = new_state()
    op = OpeningScene(app, st)
    app.replace(op)
    step(app, 400)
    shot(app, "02_opening")
    st = new_state()
    for s in ("intro_done", "c1_radio_call"):
        st.set_sw(s)
    st.has_flashlight = True
    for it in ("flashlight", "radio", "security_key", "battery", "medicine", "fuse"):
        st.give(it)
    st.add_document("lobby_memo")
    st.add_document("security_shift")
    st.objectives_done += ["c1_light", "c1_exit"]
    st.quests_done.append("c1")
    st.x, st.y = 22, 18
    start_game(app, st)
    step(app, 80)
    from game.world import World
    w = app.top
    from game.scenes.menu import MenuScene
    m = MenuScene(app, w)
    app.push(m)
    step(app, 10)
    m.tab.index = 0
    m._open_sub()
    m.focus = "sub"
    step(app, 5)
    shot(app, "03_menu_items")
    m.sub = None
    m.focus = "tabs"
    m.tab.index = 2
    step(app, 5)
    shot(app, "04_menu_goals")
    m.finish()
    step(app, 3)
    from game.scenes.document import DocumentScene
    app.push(DocumentScene(app, "security_shift"))
    step(app, 20)
    shot(app, "05_document")
    app.top.finish()
    step(app, 3)
    from game.scenes import puzzles as P
    for kind, name in (("breakers", "06_puzzle_breakers"), ("coolant", "07_puzzle_coolant"), ("signal", "08_puzzle_signal"),
                       ("wiring", "09_puzzle_wiring"), ("keypad", "10_puzzle_keypad"), ("bleed", "11_puzzle_bleed")):
        args = {"code": "0216"} if kind == "keypad" else {}
        p = P.make_puzzle(app, w, kind, args)
        app.push(p)
        step(app, 30)
        shot(app, name)
        p.finish(-1)
        step(app, 2)
    from game.scenes.saveload import SaveLoadScene
    w.checkpoint_save()
    app.push(SaveLoadScene(app, "save", w))
    step(app, 10)
    shot(app, "12_save")
    app.top.finish()
    step(app, 2)
    # dialogue with choices
    w.run_common([{"op": "text", "who": "시설 방송", "face": "broadcast", "kind": "방송", "text": "관찰 세션을 계속하십시오. 관찰 세션을… 계속하십시오."}])
    step(app, 120)
    shot(app, "13_dialogue")
    step(app, 3)
    app.input.inject("ok")
    step(app, 20)
    w.run_common([{"op": "choice", "options": ["시트를 걷는다", "그만둔다"], "branches": [[], []], "prompt": "침대 위의 시트 아래에 누군가 누워 있다."}])
    step(app, 30)
    shot(app, "14_choice")
    w.interpreter = None
    w.message.active = False
    w.message.choices = None
    w.message.prompt_lines = None
    step(app, 5)
    from game.scenes.hide import HideScene
    w.player.visible = False
    w.player.hidden = True
    app.push(HideScene(app, w, None))
    step(app, 30)
    shot(app, "15_hide")
    app.top.finish()
    w.player.visible = True
    w.player.hidden = False
    step(app, 3)
    from game.scenes.gameover import GameOverScene
    app.push(GameOverScene(app, w, "그것에게 붙잡혔다."))
    step(app, 120)
    shot(app, "16_gameover")
    app.top.finish()
    step(app, 2)
    from game.scenes.chapter import ChapterCard
    app.push(ChapterCard(app, {"num": "제4장", "title": "인계란의 서명", "sub": "의료동"}))
    step(app, 90)
    shot(app, "17_chapter")
    app.top.finish()
    step(app, 2)
    from game.scenes.ending import EndingScene
    e = EndingScene(app, w, "witness")
    app.push(e)
    step(app, 90)
    shot(app, "18_ending_page")
    e.phase, e.t = "card", 80
    step(app, 2)
    shot(app, "19_ending_card")
    e.phase, e.t, e.scroll = "credits", 0, 200
    step(app, 2)
    shot(app, "20_credits")
    print("shots ->", OUT)


if __name__ == "__main__":
    main()
