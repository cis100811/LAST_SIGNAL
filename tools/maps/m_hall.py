"""v3.0 Chapter 8 - 반향 회랑 (the echo corridor) between B-3 and the core.

The corridor in front of the core is full of failed reconstructions standing asleep, heads of static hanging.
The me 11 seconds ahead walks through first; for 11 seconds his footprints glow on the floor.
Step only where he stepped. Step anywhere else and the nearest sleeper lifts its head.
"""
from builder import *

m = MapB("hall", "반향 회랑", 48, 16, ambient=(26, 24, 34), bgm="core", bgs="tone_final", bgs_vol=0.7,
         card=("반향 회랑", "핵심 전실 앞"), default_wall="w_core")

m.room("회랑 입구", 2, 5, 7, 6, "f_core", "w_core")
m.room("반향 회랑", 10, 2, 28, 12, "f_core", "w_core")
m.room("핵심 문 앞", 40, 6, 6, 5, "f_metal", "w_metal")
m.carve(9, 8, 1, 1, "f_core")
m.carve(38, 8, 2, 1, "f_core")

# ---------------------------------------------------------------- the path the future me walks
START = (10, 8)
MOVES = (["right"] * 3 + ["up"] * 4 + ["right"] * 5 + ["down"] * 7 + ["right"] * 5 + ["up"] * 5 + ["right"] * 4 +
         ["down"] * 3 + ["right"] * 4 + ["up"] * 4 + ["right"] * 3 + ["down"] * 3 + ["right"] * 3)
D = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}
path = [START]
x, y = START
for mv in MOVES:
    x, y = x + D[mv][0], y + D[mv][1]
    path.append((x, y))
SAFE = set(path) | {(9, 8), (38, 8), (39, 8)}
HALL = (10, 2, 28, 12)
assert all(HALL[0] <= px < HALL[0] + HALL[2] and HALL[1] <= py < HALL[1] + HALL[3] for px, py in path)
m.data["echo_hall"] = {"rect": list(HALL), "safe": sorted([list(t) for t in SAFE]), "sw": "hall_live"}

# ---------------------------------------------------------------- arrival
m.auto("arrive", [
    sw("hall_entered"), wait(30),
    chapter("제9장", "반향 회랑", "핵심 전실 앞", recap=['07의 마지막 녹음: «내 목소리에 대답하지 마. 그건 내가 아니야.»', "핵심 코일이 도는 한, 신호는 계속 '나'를 만든다."]),
    letterbox(True),
    note("좁은 회랑에 사람 키를 훌쩍 넘는 형체들이 줄지어 서 있다. 모두 고개를 늘어뜨린 채 움직이지 않는다."),
    note("머리가 있어야 할 자리마다 잡음이 낮게 끓고 있다. 잠든 숨소리처럼."),
    me("…실패한 재구성체들이야. 나보다 먼저 만들어지고, 여기 버려진.", "shocked"),
    camera(x=24, y=8, frames=90), wait(40),
    foresee("…바닥에 내 발자국이 빛났어. 11초 앞의 내가 지나간 자리만 밟았어. 한 칸이라도 벗어나자, 그것들이 고개를 들었어.",
            short="빛나는 발자국만 밟는다 — 벗어나면 깨어난다"),
    camera(target="player", frames=60),
    me("11초 앞의 나를 따라가라는 거야. …지금까지 내가 해 온 것처럼.", "determined"),
    letterbox(False),
    notify("미래의 내가 남긴 발자국은 11초 뒤에 사라진다 · 발자국 위만 걸을 것", "radio"),
    sw("hall_live"), checkpoint(),
], cond={"nsw": "hall_entered"})
m.save_point("save_hall", 3, 5)
m.locker("hall_locker", 8, 5)
m.light(5, 8, 80, (90, 200, 170))
m.light(5, 6, 50, (200, 60, 50), flicker=0.3)
m.prop("cable0", 6, 9)
m.prop("drum_red", 2, 10)

# the future me: walks the path over and over, 11 seconds ahead of you
ROUTE = ["opacity:0", "warp:%d,%d" % START, "turn_right", "wait:30", "opacity:120", "wait:6", "opacity:190", "wait:20"]
ROUTE += MOVES
ROUTE += ["wait:20", "opacity:110", "wait:10", "opacity:0", "wait:200"]
m.ev("future_me", START[0], START[1], [
    {"trigger": "none"},
    {"cond": {"sw": "hall_live", "nsw": "hall_done"}, "sheet": "ghost_hero", "priority": "below", "through": True,
     "dir": "right", "opacity": 190, "jitter": 0.1, "trail": True,
     "move": {"type": "route", "route": ROUTE, "repeat": True, "speed": 2.0}},
])

# the sleepers: dormant receivers just off the path
SLEEPERS = [(15, 6), (16, 9), (21, 7), (20, 12), (25, 9), (26, 4), (29, 7), (33, 9), (29, 11), (35, 4)]
for i, (sx, sy) in enumerate(SLEEPERS):
    assert (sx, sy) not in SAFE, (sx, sy)
    m.ev(f"sleeper{i}", sx, sy, [
        {"cond": {"nsw": "hall_done"}, "sheet": "receiver_still", "priority": "same", "trigger": "none",
         "dir": ("down", "left", "right", "up")[i % 4], "jitter": 0.05, "footstep": "mstep",
         "monster": {"dormant": True, "sight": 6, "speed": 1.3, "chase_speed": 2.45, "idle": "route",
                     "route": ["wait:400", f"turn_{('down', 'left', 'right', 'up')[i % 4]}"], "react": 40,
                     "lose_time": 200, "max_chase": 360, "sound": "static_breath", "no_mimic": True,
                     "chase_sheet": "receiver_chase", "stun_sheet": "receiver_still"}},
    ])

# clutter: pods, cables, tanks (never on the path)
CLUTTER = [("pod", 12, 3), ("pod", 36, 12), ("tank_broken", 20, 3), ("cable0", 12, 11), ("cable1", 16, 3),
           ("cable2", 24, 12), ("cable0", 28, 3), ("cable1", 32, 12), ("console_red", 30, 2), ("drum_red", 37, 3)]
for spr, cx_, cy_ in CLUTTER:
    assert (cx_, cy_) not in SAFE, (spr, cx_, cy_)
    m.prop(spr, cx_, cy_)
for i in range(0, len(path), 6):
    px_, py_ = path[i]
    m.light(px_, py_, 60, (60, 120, 140), flicker=0.25)
for (lx, ly) in ((14, 12), (22, 3), (30, 12), (36, 6)):
    m.light(lx, ly, 70, (200, 50, 40), flicker=0.35)

# ---------------------------------------------------------------- the far end
m.light(42, 8, 90, (200, 70, 50), flicker=0.3)
m.prop("emergency_light", 41, 5)
m.decal("hazard", 41, 9)
m.touch("hall_end", 40, 7, [
    sw("hall_done"), sw("hall_live", False), obj("h_cross"), se("static_heavy", 0.5), glitch(20, 0.8),
    note("등 뒤에서 잡음이 한꺼번에 잦아든다. 돌아보니 형체들은 처음처럼 고개를 늘어뜨리고 서 있다."),
    me("…통과했어. 11초 앞의 내가 없었다면 못 했을 거야.", "determined"),
    me("그런데 그는… 저 문 너머까지는 가지 않았어. 발자국이 여기서 끊겨.", "worried"),
], w=1, h=3)
m.ev("core_gate", 43, 5, [
    {"img": "props/door_heavy", "trigger": "action", "priority": "same", "hint": "핵심 전실",
     "cmds": [se("door_open"), fade_out(30), transfer("final", 7, 20, "up", se_=None)]},
])

m.save()
