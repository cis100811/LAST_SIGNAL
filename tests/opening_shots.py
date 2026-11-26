import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["LAST_SIGNAL_USER_DIR"] = tempfile.mkdtemp()
import pygame
from engine.app import App
from game.scenes.title import start_game
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
app = App(headless=True)
start_game(app)
want = {"control_a": 330, "control_b": 1500, "control_c": 2600, "lobby": 3150, "shadow": 3420}
from game.world import World
n = 0; shots = []
for f in range(1, 4200):
    w = app.top
    if isinstance(w, World) and w.message.active and w.message.waiting and f % 50 == 0:
        app.input.inject("ok")
    app.input.update(); app.step(); app.frame += 1
    if f % 150 == 0:
        pygame.image.save(app.canvas, str(OUT / f"op_{f:05d}.png"))
