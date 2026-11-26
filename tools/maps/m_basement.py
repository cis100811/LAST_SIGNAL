"""B-3: lift landing, service tunnel (roaming receiver), relay room (save), coolant station (puzzle),
pipe storage, containment (core key, core door)."""
from builder import *

m = MapB("basement", "지하 B-3", 48, 33, ambient=(22, 24, 30), bgm="basement", bgs="tone_basement", bgs_vol=1.0,
         card=("지하 B-3", "공개 도면에 없는 층"), default_wall="w_block")
m.ambient_when("coolant_ok", (40, 46, 56))

# ---------------------------------------------------------------- terrain
m.room("승강장", 3, 4, 8, 6, "f_metal", "w_metal")
m.room("정비 통로", 3, 13, 42, 3, "f_tunnel", "w_block")
m.room("릴레이실", 14, 4, 8, 6, "f_concrete_dark", "w_metal")
m.room("냉각소", 26, 3, 11, 7, "f_grate", "w_metal")
m.room("배관 창고", 3, 19, 10, 7, "f_tunnel", "w_block")
m.room("격납실", 21, 19, 16, 11, "f_core", "w_core")
m.passage(6, 10, 12, "f_metal", "w_metal")
m.passage(7, 10, 12, "f_metal", "w_metal")
m.passage(17, 10, 12, "f_concrete_dark", "w_metal")
m.passage(31, 10, 12, "f_grate", "w_metal")
m.passage(8, 16, 18, "f_tunnel")
m.passage(29, 16, 18, "f_core", "w_core")

# ---------------------------------------------------------------- landing
m.ev("elevator", 5, 3, [
    {"img": "props/elevator_open", "offset_x": 16, "trigger": "action", "priority": "same", "hint": "승강기",
     "cmds": [choice(["중앙 구역으로 올라간다", "그만둔다"], [
         se("elevator"), fade_out(30), wait(40), transfer("central", 35, 23, "down", se_=None)], [], cancel=1)]},
])
m.blocked(6, 3)
m.auto("arrive", [
    sw("basement_entered"), wait(30),
    chapter("제8장", "도면 아래의 층", "지하 B-3", recap=['«지하에 가지 마»는 나보다 먼저 깨어난 나의 목소리였다.', '모든 것은 B-3 격납실, 02:16에 시작됐다.']),
    se("drip1"), wait(30),
    me("공기가 차갑다. 냉각 회로가 망가졌다고 했지.", "worried"),
    se("mstep1", 0.5), wait(40), se("chitter", 0.6),
    me("…여기 있어. 그것도 여기 있어.", "shocked"),
    me("냉각소부터. 통로 북쪽 어딘가에 있을 거야.", "determined"),
    notify("하나가 정비 통로를 오간다 · 지나가는 걸 사물함에서 기다렸다가 움직인다 · 숨은 채 Shift로 숨을 참는다"),
], cond={"nsw": "basement_entered"})
m.light(6, 6, 90, (200, 70, 50), flicker=0.3)
m.prop("emergency_light", 9, 2)
# v3.4: the landing is a dead end - a first-timer chased back here needs somewhere to go
m.locker("landing_locker", 10, 4)
m.prop("crate", 3, 8)
m.prop("drum_red", 10, 8)
m.decal("hazard", 5, 9)

# ---------------------------------------------------------------- tunnel
for x in (5, 13, 21, 29, 37, 43):
    m.light(x, 14, 46, (190, 50, 40), flicker=0.5)
    m.light(x, 14, 110, (170, 190, 210), sw="coolant_ok", flicker=0.15)
for x in (11, 19, 25, 35, 41):
    m.prop("pipes_h", x, 11)
m.prop("pipes_h", 12, 11)
m.prop("pipes_h", 36, 11)
m.prop("cable0", 15, 14)
m.prop("cable1", 26, 13)
m.prop("cable2", 39, 15)
m.prop("drum_blue", 44, 13)
m.prop("crate_stack", 3, 13)
m.decal("puddle0", 10, 14)
m.decal("puddle1", 33, 14)
m.decal("blood_trail", 22, 14)
m.decal("footprints", 40, 14)
m.decal("crack", 28, 15)
m.locker("tun_locker1", 12, 13)
m.locker("tun_locker2", 24, 13)
m.locker("tun_locker3", 36, 13)
m.locker("tun_locker4", 43, 15)
m.parallel("ambience", [wait_rand(160, 420), se_rand(["drip1", "drip2", "mstep2", "chitter", "metal", "rumble"], 0.4)])
m.ev("tunnel_rcv", 40, 14, [
    {"trigger": "none"},
    {"cond": {"sw": "basement_entered", "nsw": "core_open"}, "sheet": "receiver", "priority": "same", "trigger": "none",
     "footstep": "mstep", "jitter": 0.07,
     "monster": {"sight": 6, "speed": 1.5, "chase_speed": 2.55, "idle": "route", "lose_time": 300, "sound": "chitter",
                 "route": ["left"] * 16 + ["wait:80", "turn_up", "wait:30"] + ["left"] * 12 + ["wait:100"]
                          + ["right"] * 28 + ["wait:80", "turn_down", "wait:40"]}},
])

# ---------------------------------------------------------------- relay room (save)
m.save_point("save_b3", 15, 4)
m.prop("console_off", 18, 4)
m.prop("server2", 21, 4)
m.prop("filing", 14, 8)
m.prop("cable1", 19, 7)
m.light(17, 6, 110, (240, 200, 150), flicker=0.08)
m.examine("valve_order", 18, 4, [doc("valve_order"),
                                 me("A는 공급, B는 복귀. 둘 다 열고 펌프와 복귀 조절로 압력을 맞춘다.", "normal")],
          hint="냉각 회로 표")
m.pickup("rel_bat", 21, 9, "battery", hint="배터리")
m.door("door_relay", 17, 12, "metal", hint="릴레이실 · 기록")

# ---------------------------------------------------------------- coolant station
m.prop("pump", 27, 3)
m.prop("valve_red", 30, 4)
m.prop("valve_blue", 32, 4)
m.prop("fuel_tank", 34, 3)
m.prop("drum_blue", 36, 8)
m.prop("pipes_h", 27, 1)
m.prop("pipes_h", 28, 1)
m.prop("pipes_h", 33, 1)
m.decal("puddle0", 29, 6)
m.decal("puddle1", 33, 7)
m.light(30, 6, 70, (90, 160, 220), flicker=0.3)
m.door("door_cool", 31, 12, "heavy", hint="냉각소")
m.ev("coolant", 28, 4, [
    {"trigger": "action", "priority": "below", "hint": "냉각 펌프와 차압 계기",
     "cmds": [note("냉각소 펌프와 차압 계기. 공급 압력이 붉은 구간에서 떨고 있다."),
              puzzle("coolant", ok=[sw("coolant_ok"), obj("c6_cool"), se("generator", 0.6),
                                    me("순환 확인. 격납실의 냉각 안전 잠금이 풀렸을 거야.", "determined")],
                     title="냉각소 펌프와 차압 계기")]},
    {"cond": {"sw": "coolant_ok"}, "trigger": "action", "priority": "below",
     "cmds": [note("공급 52kPa · 복귀 48kPa. 순환 정상.")]},
])

# ---------------------------------------------------------------- pipe storage
m.door("door_store", 8, 18, "metal", hint="배관 창고")
m.prop("shelf", 3, 19)
m.prop("shelf_empty", 6, 19)
m.prop("crate_stack", 11, 19)
m.prop("drum_yellow", 12, 24)
m.prop("crate", 3, 24)
m.decal("blood1", 7, 22)
m.light(7, 22, 60, (200, 70, 50), flicker=0.4)
m.examine("b3_log", 9, 23, [doc("basement_log"), me("같은 목소리. 같은 숨소리. 수신이 먼저.", "blank")],
          hint="출입 기록", img="props/item_document", priority="below")
m.trap_pickup("sto_trap", 4, 22)
m.pickup("sto_bat", 11, 23, "battery", hint="배터리")
m.locker("sto_locker", 10, 19)
m.locker("cool_locker", 36, 3)
m.locker("relay_locker", 20, 4)
m.locker("cont_locker", 31, 19)

# ---------------------------------------------------------------- containment
m.ev("door_cont", 29, 18, [
    {"img": "props/door_security", "trigger": "action", "priority": "same", "hint": "격납실",
     "cmds": [IF({"sw": "coolant_ok"}, [se("door_open"), selfsw("A")],
                 [se("door_locked"), note("«냉각 안전 잠금 — 순환 검증 후 개방»")])]},
    {"cond": {"self": "A"}, "img": "props/door_security_open", "trigger": "none", "priority": "below", "through": True},
])
m.prop("pod", 22, 20)
m.prop("pod_broken", 25, 20)
m.prop("pod", 33, 20)
m.prop("tank_broken", 36, 19)
m.prop("console_red", 22, 27)
m.prop("cable0", 27, 24)
m.prop("cable1", 30, 25)
m.prop("cable2", 33, 26)
m.prop("cable0", 25, 28)
m.decal("tape_circle", 29, 24)
m.decal("blood_trail", 29, 26)
m.decal("blood2", 31, 22)
m.light(29, 24, 120, (200, 60, 50), flicker=0.2)
m.light(23, 21, 70, (60, 160, 180))
m.light(34, 21, 70, (60, 160, 180))
m.examine("core_shutdown", 23, 27, [doc("core_shutdown")], hint="차단 절차")
echo_ghost(m, "b3_g_07", 29, 23, "ghost_hero", "b3_echo", d="up", opacity=170)
m.touch("b3_echo_t", 28, 20, [
    *echo_begin("b3_echo", "02:16:21", "격납실"),
    camera(x=29, y=23, frames=40),
    G("정비 07", "통제실, 차단 패널 열었어요. 회선 끊을게요.", "e4_07_1"),
    se("radio", 0.6),
    {"op": "text", "who": "당직 책임자 (무전) · 잔상", "face": "radio", "text": "공칠! 당장 손 놓고 올라와!", "voice": "o_lead_out",
     "style": "future"},
    se("spark"), flash((220, 230, 255), 16), shake(6, 30), glitch(30, 1.4), se("rumble_heavy", 0.8),
    move("b3_g_07", ["jump:8", "opacity:90", "wait:10", "opacity:200", "wait:6", "opacity:70", "wait:20"], wait_=True),
    wait(40), se("static", 0.6),
    G("정비 07", "들려. 내 목소리가… 먼저 들려.", "e4_07_2"),
    move("b3_g_07", ["opacity:40", "wait:16", "hide"], wait_=True),
    *echo_end("b3_echo", after=[camera(target="player", frames=40),
        me("여기야. 내 기억이 끝나는 곳.", "blank"),
        me("…저 기록기. 그 사람이 쓰러진 채 마지막에 남긴 말이 저기 있어.", "worried")]),
], w=3)
m.ev("last_rec", 22, 27, [
    {"trigger": "action", "priority": "below", "hint": "격납실 무전 기록기",
     "cmds": [letterbox(True), se("beep"), note("격납실 무전 기록기. 마지막 파일: 02:16:35 — 정비 07. 같은 녹음이 두 개다. 첫 번째 파일이 11초 먼저 시작된다."),
              se("static", 0.7),
              radio("듣고 있다면…", "last_listen", who="정비 07 (녹음)"),
              radio("전력을… 비상 발전기를…", "last_power", who="정비 07 (녹음)"),
              radio("그리고 절대로…", "last_never", who="정비 07 (녹음)"),
              se("static_heavy", 0.6), glitch(10, 0.5),
              radio("…내 목소리에 대답하지 마. 그건 내가 아니야.", "last_dont", who="정비 07 (녹음)"),
              wait(30), doc("last_recording"), sw("heard_last"),
              me("…끝까지 들은 건 처음이야. 패널 앞에 쓰러져서, 그 사람은 이걸 남겼어.", "blank"),
              me("그리고 그 뒤로 나한테 들려온 목소리는 전부… 그 말을 되풀이한 거였어.", "sad"),
              letterbox(False)]},
    {"cond": {"sw": "heard_last"}, "trigger": "action", "priority": "below", "hint": "격납실 무전 기록기",
     "cmds": [doc("last_recording")]},
])
m.ev("core_key", 35, 27, [
    {"img": "props/item_key", "trigger": "action", "priority": "below", "hint": "핵심 제어 열쇠",
     "cmds": [give("core_key"), obj("c6_key"), selfsw("A"),
              me("핵심 제어 열쇠. 이걸로 핵심 전실에 들어갈 수 있어.", "determined"),
              wait(20), se("chitter"), glitch(20, 0.8),
              note("격납 캡슐 하나가 안쪽에서 두드려진다. 쿵. 쿵. 쿵."), se("knock"), shake(2, 40),
              me("…서두르자.", "shocked")]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.ev("hollow", 29, 21, [
    {"sheet": "hollow", "priority": "same", "trigger": "action", "dir": "down", "hint": "…",
     "cmds": [letterbox(True), balloon("...", target="this"),
              note("작업복 차림의 사람이 서 있다. 얼굴이… 내 얼굴이다. 눈이 없다."),
              say("??", "통제실, 들립니까?", face="hero_blank", style="danger", voice="p_hear"),
              foresee("…들려. 나는 대답했어. 그 입이 내 입 모양을 따라 움직였어.", short="나는 대답한다 — 기록대로라면"),
              choice(["«…들려.» 대답한다", "대답하지 않는다"], [
                  me("…들려.", "blank"), glitch(40, 1.4), se("static_heavy"),
                  note("그것의 입이 내 입 모양을 따라 움직인다. 아니— 내가 그것을 따라 움직이고 있다."),
                  me("…대답하지 말라고 했는데. 예고 그대로야.", "blank"), sw("answered_echo")],
                 [balloon("..."), wait(60), note("입을 다문다. 그것이 고개를 기울인다. 다음 말을 기다리는 것처럼."),
                  se("static_heavy", 0.6), radio("…지지직… 다음… 문장이… 없…", who="무전 · 11초 뒤의 나"),
                  var("dev", 1, "+"), sw("dev_hollow"),
                  me("기록에 없는 침묵. 이번엔 내가 먼저야.", "determined"),
                  notify("기록 이탈 — 예고와 다르게 움직였다", "radio")], cancel=1),
              glitch(30, 1.2), se("static_heavy"), erase(),
              me("…신호가 만든 또 하나의 나. 끝까지 만들어지지 못한.", "blank"),
              me("그럼 나는 얼마나 완성된 거지?", "blank"), letterbox(False)]},
])
m.ev("door_core", 34, 18, [
    {"img": "props/door_heavy", "trigger": "action", "priority": "same", "hint": "핵심 출입문",
     "cmds": [IF({"item": "core_key", "doc": "core_shutdown"},
                 [se("door_unlock"), note("핵심 제어 열쇠를 꽂고 돌린다. 두꺼운 문이 천천히 열린다."),
                  obj("c6_door"), sw("core_open"), se("door_open"), transfer("hall", 4, 8, "right", se_=None)],
                 [IF({"item": "core_key"},
                     [note("열쇠는 맞는다. 그런데 문 옆 명판에 «차단 절차 확인 후 개방»이라고 적혀 있다."),
                      me("격납실 어딘가에 차단 절차 문서가 있을 거야.", "normal")],
                     [se("door_locked"), note("핵심 출입문. 기계식 열쇠 구멍이 있다.")])])]},
])

m.save()
