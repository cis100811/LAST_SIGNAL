import os, sys, time, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["LAST_SIGNAL_USER_DIR"] = tempfile.mkdtemp()
from engine.app import App
from game.scenes.title import new_state, start_game
app = App(headless=True)
for mid, pos, sws in (("central", (23, 18), ["intro_done", "power_on"]), ("research", (17, 14), ["research_entered", "c3_heard"]),
                      ("basement", (20, 14), ["basement_entered"]), ("final", (14, 10), ["final_entered"])):
    st = new_state(); st.map_id = mid; st.x, st.y = pos; st.has_flashlight = True; st.playtime = 1
    for s in sws: st.set_sw(s)
    start_game(app, st)
    for _ in range(60): app.input.update(); app.step(); app.frame += 1
    ts = []
    for i in range(300):
        if i % 40 < 20: app.input.inject("right" if (i // 40) % 2 == 0 else "left")
        t0 = time.perf_counter(); app.input.update(); app.step(); app.present(); ts.append(time.perf_counter() - t0); app.frame += 1
    ts.sort()
    print(f"{mid:9s} mean {1000*sum(ts)/len(ts):5.2f} ms  p95 {1000*ts[int(len(ts)*.95)]:5.2f} ms  max {1000*ts[-1]:5.2f} ms")
