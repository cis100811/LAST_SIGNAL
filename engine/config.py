"""Global engine constants."""
from __future__ import annotations

import os
import sys
from pathlib import Path

TITLE = "LAST SIGNAL"
VERSION = "3.4.0"

SCREEN_W, SCREEN_H = 640, 360
TILE = 32
FPS = 60

# Character frame size (RPG-Maker style 3 patterns x 4 directions)
CHAR_W, CHAR_H = 32, 48

# Movement: pixels per frame
WALK_SPEED = 2.6667   # 12 frames per tile
DASH_SPEED = 4.0      # 8 frames per tile

DOWN, LEFT, RIGHT, UP = 2, 4, 6, 8
DIRS = {DOWN: (0, 1), LEFT: (-1, 0), RIGHT: (1, 0), UP: (0, -1)}
DIR_ROW = {DOWN: 0, LEFT: 1, RIGHT: 2, UP: 3}
REVERSE = {DOWN: UP, UP: DOWN, LEFT: RIGHT, RIGHT: LEFT}


def resource_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


ROOT = resource_root()
ASSETS = ROOT / "assets"
DATA = ROOT / "data"


def user_dir() -> Path:
    override = os.environ.get("LAST_SIGNAL_USER_DIR")
    if override:
        p = Path(override)
    elif sys.platform == "win32" and os.environ.get("APPDATA"):
        p = Path(os.environ["APPDATA"]) / "LAST_SIGNAL_RPG"
    else:
        p = Path.home() / ".last_signal_rpg"
    p.mkdir(parents=True, exist_ok=True)
    return p
