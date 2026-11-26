"""LAST SIGNAL — RPG-Maker style survival horror. Entry point."""
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="LAST SIGNAL")
    ap.add_argument("--frames", type=int, default=0, help="exit after N frames")
    ap.add_argument("--screenshot", type=Path)
    ap.add_argument("--headless", action="store_true")
    ap.add_argument("--map", help="debug: start directly on a map id")
    ap.add_argument("--pos", help="debug: x,y")
    ap.add_argument("--state", help="debug: JSON of state overrides")
    ap.add_argument("--user-data", type=Path)
    args = ap.parse_args()
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    if args.user_data:
        os.environ["LAST_SIGNAL_USER_DIR"] = str(args.user_data.resolve())
    if args.headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ["SDL_AUDIODRIVER"] = "dummy"
    from engine import config
    log_path = config.user_dir() / "last_signal.log"
    logging.basicConfig(filename=str(log_path), level=logging.INFO, filemode="w",
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        from engine.app import App
        app = App(headless=args.headless)
        if args.map:
            import json
            from game.scenes.title import new_state, start_game
            st = new_state()
            st.map_id = args.map
            if args.pos:
                st.x, st.y = map(int, args.pos.split(","))
            if args.state:
                for k, v in json.loads(args.state).items():
                    setattr(st, k, v)
            st.playtime = 0.01
            start_game(app, st)
        else:
            from game.scenes.title import TitleScene
            app.replace(TitleScene(app))
        app.run(max_frames=args.frames, screenshot=args.screenshot)
        return 0
    except Exception:
        logging.exception("fatal")
        import traceback
        traceback.print_exc()
        if getattr(sys, "frozen", False) and sys.platform == "win32":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, f"게임을 실행하지 못했습니다.\n로그: {log_path}", "LAST SIGNAL", 0x10)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
