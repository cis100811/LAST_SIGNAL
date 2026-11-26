"""B-2 drainage level (v2.4): the lift dies here. Flooded culvert, blind 'echoes' that hunt by sound,
two valve rooms (one guarded, one flooded), the pump station (sluice puzzle), the flood gate and the stairs to B-3.

Rules taught here: echoes cannot see. Walking on dry ground is quiet, wading splashes, running carries far.
Standing still is silent. Traps and banged pipes pull them away. The pumps roar for 11 seconds: run then.
"""
from builder import *

R = "무전 · 11초 뒤의 나"
ECHO = {"blind": True, "speed": 1.15, "chase_speed": 2.35, "react": 44, "lose_time": 260, "sound": "echo_click0",
        "chase_sheet": "echo_alert", "max_chase": 600}

m = MapB("drain", "지하 B-2", 52, 32, ambient=(16, 24, 28), bgm="drain", bgs="tone_drain", bgs_vol=0.9,
         card=("지하 B-2", "배수 구역"), default_wall="w_block")
m.ambient_when("pumps_on", (30, 42, 46))

# ---------------------------------------------------------------- terrain
m.room("승강장 B-2", 3, 4, 8, 6, "f_metal", "w_metal")
m.room("관리 기록실", 13, 4, 6, 6, "f_concrete_dark", "w_block")
m.room("펌프실", 21, 3, 12, 7, "f_grate", "w_metal")
m.room("비상 계단실", 40, 3, 9, 7, "f_drain", "w_block")
m.room("주 배수로", 2, 13, 48, 5, "f_water", "w_block")
m.floor(2, 13, 48, 1, "f_drain")                 # dry walkway along the north wall
m.room("서쪽 밸브실", 3, 21, 10, 7, "f_drain", "w_block")
m.room("메아리 둥지", 18, 21, 14, 8, "f_water", "w_block")
m.room("동쪽 밸브실", 37, 21, 12, 7, "f_water", "w_block")
m.floor(3, 26, 3, 2, "f_water")
m.passage(7, 10, 12, "f_drain")
m.passage(15, 10, 12, "f_drain")
m.passage(26, 10, 12, "f_grate", "w_metal")
m.passage(44, 10, 12, "f_drain")
m.passage(45, 10, 12, "f_drain")
m.passage(8, 18, 20, "f_drain")
m.passage(24, 18, 20, "f_water")
m.passage(42, 18, 20, "f_water")

# ---------------------------------------------------------------- landing
m.ev("elevator", 5, 3, [
    {"img": "props/elevator_open", "offset_x": 16, "trigger": "action", "priority": "same", "hint": "승강기",
     "cmds": [se("device_ng"), note("승강기는 B-2에서 멈춰 있다. 바닥 틈으로 물이 올라와 모터 단자를 적시고 있다."),
              me("배수 펌프를 돌려서 물을 빼야 움직이겠어. 아니면… 비상 계단.", "worried")]},
    {"cond": {"sw": "drain_done"}, "img": "props/elevator_open", "offset_x": 16, "trigger": "action", "priority": "same",
     "hint": "승강기",
     "cmds": [choice(["중앙 구역으로 올라간다", "B-3로 내려간다", "그만둔다"], [
         se("elevator"), fade_out(30), wait(40), transfer("central", 35, 23, "down", se_=None)], [
         se("elevator"), fade_out(30), wait(40), transfer("basement", 6, 7, "down", se_=None)], [], cancel=2)]},
])
m.blocked(6, 3)
m.auto("arrive", [
    sw("drain_entered"), letterbox(True),
    se("rumble_heavy"), shake(6, 50), flash((40, 30, 30), 14), wait(30),
    se("elevator", 0.5), note("덜컹— 승강기가 내려가다 말고 멈춘다. 천장 등이 꺼진다."),
    wait(30), se("metal"), note("비상 해제 레버를 당긴다. 문이 반쯤 열린다. 표시등: «B-2»."),
    se("drip1"), wait(20),
    me("B-3가 아니야. 바닥이… 물에 잠겼어.", "worried"),
    chapter("제7장", "물에 잠긴 층", "지하 B-2 · 배수 구역", recap=["나는 07의 최신 재구성체다. 나보다 먼저 깨어난 '나'들이 있었다.", '누군가 무전으로 경고했다. «지하에 가지 마».']),
    wait(20), se("echo_click0", 0.5), wait(50), se("echo_click1", 0.7), wait(30),
    me("딸깍거리는 소리… 물 위를 걷는 소리도.", "shocked"),
    foresee("…물을 첨벙이며 뛰었어. 그것들이 일제히 고개를 돌렸어. 눈이 없는 얼굴로.",
            short="뛰면 들킨다 · 물속에서는 천천히"),
    me("11초 뒤의 나는 뛰다가 들켰어. …눈이 없다고 했지. 보는 게 아니라 듣는 거야.", "determined"),
    notify("메아리는 소리만 듣는다 · 마른 바닥을 걸으면 조용하다 · 뛰거나 물을 첨벙이면 들킨다 · 멈춰 서면 들리지 않는다", "radio"),
    notify("하나는 배수로 물길 한가운데를 오간다 · 그 길 위에 서 있으면 부딪힌다 · 북쪽 벽 마른 통로는 안전하다", "radio"),
    letterbox(False),
], cond={"nsw": "drain_entered"})
m.light(6, 6, 90, (200, 70, 50), flicker=0.35)
m.light(6, 6, 120, (150, 190, 200), sw="pumps_on", flicker=0.1)
m.prop("emergency_light", 9, 3)
m.prop("crate", 3, 8)
m.prop("drum_blue", 10, 8)
m.decal("puddle0", 7, 8)
m.decal("hazard", 4, 9)
m.locker("land_locker", 10, 4)


trap_pickup = m.trap_pickup


trap_pickup("land_trap", 9, 8, 2, before=[note("벽 쪽에 장치 두 개가 가지런히 놓여 있다. 누군가 일부러 둔 것처럼.")])
m.pickup("land_bat", 4, 8, "battery", hint="배터리")

# ---------------------------------------------------------------- records room
m.prop("filing", 13, 4)
m.prop("shelf", 16, 4)
m.prop("desk_papers", 13, 7)
m.prop("chair_up", 14, 8)
m.light(15, 6, 70, (210, 190, 140), flicker=0.2)
m.examine("echo_record", 14, 7, [doc("echo_record"),
                                 me("목소리만으로 만든 나. …눈이 생기기 전에 버려진 나.", "blank"),
                                 me("보지 못한다면, 소리만 내지 않으면 돼.", "determined")],
          hint="격리 기록", img="props/item_document", priority="below")
trap_pickup("rec_trap", 18, 8)
m.locker("rec_locker", 18, 4)
m.decal("blood1", 16, 8)

# ---------------------------------------------------------------- pump station
m.light(26, 6, 110, (120, 170, 200), flicker=0.15)
m.light(26, 6, 140, (160, 210, 220), sw="pumps_on", flicker=0.05)
m.prop("pipes_h", 21, 1)
m.prop("pipes_h", 22, 1)
m.prop("pipes_h", 30, 1)
m.prop("fuel_tank", 31, 8)
m.prop("drum_yellow", 21, 8)
m.decal("puddle1", 24, 8)
m.save_point("save_b2", 32, 4)
m.ev("pump_l", 22, 4, [
    {"img": "props/drain_pump", "glow": "props/drain_pump_glow", "trigger": "none", "priority": "same", "offset_x": 16},
    {"cond": {"sw": "pumps_on"}, "img": "props/drain_pump_on", "glow": "props/drain_pump_on_glow", "trigger": "none",
     "priority": "same", "offset_x": 16, "step_anime": True},
])
m.blocked(23, 4)
m.examine("sluice_manual", 25, 3, [doc("sluice_manual"),
                                   me("레버 네 개, 수로 다섯 개. 다섯 개가 전부 비어야 펌프가 돈다.", "normal"),
                                   me("그리고 펌프가 돌면… 그것들이 전부 이쪽으로 온다.", "worried")],
             hint="수문 제어반 사용법", img="props/board", priority="same")
m.ev("lever_bank", 28, 4, [
    {"img": "props/lever_bank", "glow": "props/lever_bank_glow", "offset_x": 16, "trigger": "action", "priority": "same",
     "hint": "수문 제어반",
     "cmds": [IF({"var": ["handles", ">=", 2]}, [], [
                  note("수문 제어반. 레버 두 개의 손잡이가 빠져 있다. 축만 덩그러니 남았다."),
                  IF({"item": "valve_handle"}, [me("하나는 찾았어. 손잡이가 하나 더 필요해.", "normal")],
                     [me("밸브 핸들… 서쪽과 동쪽 밸브실에 옮겨 뒀다고 했지.", "normal")])]),
              IF({"var": ["handles", ">=", 2]}, [
                  IF({"nsw": "handles_in"}, [take("valve_handle", 2), se("metal"), sw("handles_in"),
                                             note("두 손잡이를 축에 끼워 돌린다. 딸깍, 맞물린다.")]),
                  checkpoint(),
                  puzzle("sluice", ok=[
                      sw("pumps_on"), obj("d_pump"), sw("drain_gate"),
                      letterbox(True), se("pump_roar", 1.0), shake(5, 90),
                      note("다섯 수로가 모두 열린다. 펌프가 굉음을 내며 돌기 시작한다."),
                      camera(44, 11, frames=40), se("gate_open"), wait(60),
                      note("배수로 동쪽 끝, 비상 계단실의 수문이 천천히 들린다."),
                      camera(target="player", frames=20),
                      se("echo_shriek", 0.6), wait(20), se("echo_click1", 0.8),
                      foresee("…그것들이 전부 펌프 소리로 몰려왔어. 펌프가 도는 11초 동안은 뛰어도 안 들렸어. "
                              "배수로에서 하나가 마주 왔어. 물가 쪽으로 붙어서 지나쳤어. 그리고 수문까지 뛰었어.",
                              short="펌프 소리가 발소리를 덮는다 · 11초 안에 수문까지", frames=660),
                      letterbox(False),
                      noise_mask(660), lure(27, 6, r=40, frames=900),
                      me("지금이야. 11초.", "determined"),
                      notify("수문이 열렸다 · 배수로 동쪽 끝 비상 계단실로")],
                      title="수문 제어반 — 배수 수로 5개")])]},
    {"cond": {"sw": "pumps_on"}, "img": "props/lever_bank_on", "glow": "props/lever_bank_on_glow", "offset_x": 16,
     "trigger": "action", "priority": "same", "hint": "수문 제어반",
     "cmds": [note("다섯 수로 모두 배수 중. 펌프가 웅웅 울린다.")]},
])
m.blocked(29, 4)
m.locker("pump_locker", 21, 5)

# ---------------------------------------------------------------- the culvert
for x in (5, 13, 21, 29, 37, 45):
    m.light(x, 14, 60, (60, 110, 120), flicker=0.35)
for x, k in ((10, 0), (19, 1), (33, 0), (40, 1), (48, 0)):
    m.prop("outlet", x, 12)
m.decal("footprints", 20, 13)
m.decal("blood_trail", 35, 13)
m.prop("crate", 2, 13)
m.prop("drum_red", 49, 13)
m.locker("cul_locker0", 5, 13)      # v3.4: somewhere to wait out the culvert patrol near the west valve room
m.locker("cul_locker1", 12, 13)
m.locker("cul_locker2", 31, 13)
m.locker("cul_locker3", 47, 13)
m.parallel("ambience", [wait_rand(200, 480), se_rand(["drip1", "drip2", "echo_click0", "metal", "rumble"], 0.35)])


def pipe(eid, x, y, lx, ly, r):
    m.ev(eid, x, y, [{"img": "props/pipes_h", "trigger": "action", "priority": "same", "hint": "배관 두드리기",
                      "cmds": [note("녹슨 배관이다. 렌치로 세게 두드리면 소리가 배수로 전체로 퍼질 것 같다."),
                               choice(["두드린다", "그만둔다"], [
                                   se("metal", 1.0), shake(2, 10), wait(14), se("knock", 1.0), shake(2, 10),
                                   lure(lx, ly, r=r, frames=900),
                                   me("…온다. 여기서 비켜야 해. 조용히.", "worried")], [], cancel=1)]}])


pipe("pipe_w", 14, 12, 14, 13, 16)
pipe("pipe_c", 34, 12, 34, 13, 18)
m.ev("echo_culvert", 30, 15, [
    {"trigger": "none"},
    {"cond": {"sw": "drain_entered"}, "sheet": "echo", "priority": "same", "trigger": "none", "footstep": "step_water",
     "jitter": 0.05,
     "monster": {**ECHO, "idle": "route",
                 "route": ["left"] * 14 + ["wait:120", "turn_up", "wait:60"] + ["right"] * 28
                          + ["wait:120", "turn_down", "wait:60"] + ["left"] * 14}},
])
m.touch("warn_west", 4, 13, [foresee("…밸브실 안에 하나가 서 있었어. 문에서 몇 걸음 떨어진 물길에 덫을 두고 물러나서 기다렸어. "
                                     "그게 걸어 나와서 덫을 밟고 멈췄어. 그 틈에 뛰었어. 기다릴 땐 물길 한가운데에 서 있으면 안 돼. "
                                     "배수로를 도는 다른 하나가 거길 지나가.",
                                     short="물길에 덫 · 북쪽 벽 마른 통로로 물러나 멈춰서 기다린다 · 걸리면 뛴다"),
                             me("문 바로 앞이 아니라 물길 쪽에. 기다리는 건 북쪽 벽 마른 바닥에서. 걸리면 11초. 그때 뛴다.",
                                "determined"),
                             IF({"item": "trap"}, [notify("G 키: 발밑에 잔향 덫 설치 · 밟은 그것은 잠시 움직이지 못한다", "trap")],
                                [me("덫… 승강장 옆 벽에 장치가 놓여 있었어. 그걸 가져와야 해.", "worried")])],
        cond={"sw": "drain_entered"}, w=8, h=1)

# ---------------------------------------------------------------- west valve room (guarded)
m.light(7, 24, 70, (90, 150, 160), flicker=0.3)
m.prop("valve_red", 11, 22)
m.prop("pipes_h", 4, 20)
m.prop("pipes_h", 5, 20)
m.prop("shelf_empty", 11, 26)
m.decal("puddle1", 9, 25)
m.locker("west_locker", 3, 21)
m.ev("valve_w", 4, 26, [
    {"img": "props/item_valve", "trigger": "action", "priority": "below", "hint": "밸브 핸들",
     "cmds": [give("valve_handle"), var("handles", 1, "+"), obj("d_valve_w"), selfsw("A"),
              me("밸브 핸들. 하나.", "determined")]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.ev("echo_west", 8, 23, [
    {"trigger": "none"},
    {"cond": {"sw": "drain_entered"}, "sheet": "echo", "priority": "same", "trigger": "none", "footstep": "step",
     "dir": "up",
     "monster": {**ECHO, "idle": "route", "route": ["wait:200", "turn_left", "wait:160", "turn_right", "wait:160", "turn_up"]}},
])

# ---------------------------------------------------------------- the nest (optional)
for x, y in ((20, 23), (27, 25), (22, 27)):
    m.prop("nest", x, y)
m.light(25, 25, 80, (50, 90, 100), flicker=0.4)
m.decal("blood2", 29, 23)
trap_pickup("nest_trap", 30, 27, 2)
m.pickup("nest_bat", 19, 27, "battery", hint="배터리")
m.examine("nest_tapes", 25, 22, [note("녹음테이프가 물 위에 실처럼 엉켜 떠 있다. 감다 만 얼굴 크기의 고리들."),
                                 me("…저걸로 눈을 감아 둔 거야.", "blank")], hint="엉킨 테이프")
for eid, x, y in (("echo_nest1", 21, 25), ("echo_nest2", 28, 23)):
    m.ev(eid, x, y, [
        {"trigger": "none"},
        {"cond": {"sw": "drain_entered"}, "sheet": "echo", "priority": "same", "trigger": "none", "footstep": "step_water",
         "dir": "down",
         "monster": {**ECHO, "hear": 0.6, "idle": "route", "route": ["wait:300", "turn_left", "wait:240", "turn_down"]}},
    ])

# ---------------------------------------------------------------- east valve room (flooded) + the tape
m.light(42, 24, 80, (90, 150, 160), flicker=0.3)
m.prop("valve_blue", 38, 22)
m.prop("pump", 45, 22)
m.prop("crate_stack", 47, 26)
m.locker("east_locker", 48, 22)
m.ev("valve_e", 47, 25, [
    {"img": "props/item_valve", "trigger": "action", "priority": "below", "hint": "밸브 핸들",
     "cmds": [give("valve_handle"), var("handles", 1, "+"), obj("d_valve_e"), selfsw("A"),
              me("두 번째 손잡이.", "determined")]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.ev("tape", 38, 26, [
    {"img": "props/desk_radio", "glow": "props/desk_radio_glow", "trigger": "action", "priority": "same", "hint": "녹음기",
     "cmds": [letterbox(True), se("beep"), note("물에 반쯤 잠긴 휴대용 녹음기. 테이프가 들어 있다. 재생 단추를 누른다."),
              se("static", 0.5),
              say("테이프", "이걸 듣고 있다면 너는 로비에서 깨어났겠지. 무전기는 바닥에, 손전등은 안내 데스크에.", face="radio"),
              say("테이프", "나도 그랬어. …나는 너보다 먼저 만들어진 나야.", face="radio"),
              me("…내 목소리야.", "shocked"),
              say("테이프", "덫은 내가 만들었다. 죽이지는 못해. 죽이고 싶지도 않았고. 저것들도 우리니까.", face="radio"),
              say("테이프", "무전기가 먼저 말해 줄 거다. 그 말을 들어. 그리고— 할 수 있으면, 그 말보다 먼저 움직여.", face="radio"),
              say("테이프", "나는 끝까지 그러지 못했어.", face="radio"),
              say("테이프", "의료동에서 ‘지하에 가지 마’라는 무전 들었지? 그것도 나야. …그래도 넌 내려오겠지. 나도 그랬으니까.", face="radio"),
              se("static_heavy", 0.4), wait(40), note("테이프 끝에는 11초 동안 아무 소리도 녹음되어 있지 않다."),
              doc("tape_prev"), sw("heard_tape"),
              me("공구함. 덫. 다 나보다 먼저 온 내가 남긴 거였어.", "blank"),
              me("그럼 그 나는… 어디까지 갔던 거지.", "worried"), letterbox(False)]},
    {"cond": {"sw": "heard_tape"}, "img": "props/desk_radio", "trigger": "action", "priority": "same", "hint": "녹음기",
     "cmds": [doc("tape_prev")]},
])
m.ev("echo_east", 43, 24, [
    {"trigger": "none"},
    {"cond": {"sw": "drain_entered"}, "sheet": "echo", "priority": "same", "trigger": "none", "footstep": "step_water",
     "monster": {**ECHO, "hear": 0.8, "idle": "route",
                 "route": ["right"] * 3 + ["wait:140"] + ["left"] * 5 + ["wait:140"] + ["right"] * 2}},
])
m.touch("warn_east", 42, 18, [foresee("…물에 잠긴 방에 들어갔어. 한 걸음마다 물소리가 났어. 그게 바로 돌아섰어. "
                                      "배관을 두드려서 먼저 끌어냈어야 했어.", short="물에 잠긴 방 · 배관으로 먼저 끌어낸다"),
                              me("물속에선 걸어도 들려. 배수로 가운데 배관… 저걸 두드려서 끌어내자.", "determined")],
        cond={"sw": "drain_entered"}, w=1, h=1)

# ---------------------------------------------------------------- flood gate + stairs
m.ev("gate", 44, 12, [
    {"img": "props/sluice", "offset_x": 16, "trigger": "action", "priority": "same", "hint": "수문",
     "cmds": [se("door_locked"), note("두꺼운 수문이 비상 계단실을 막고 있다. 수위가 내려가야 열린다고 적혀 있다."),
              IF({"nsw": "handles_in"}, [me("펌프실에서 배수를 돌려야 해.", "normal")])]},
    {"cond": {"sw": "drain_gate"}, "img": "props/sluice_open", "offset_x": 16, "trigger": "none", "priority": "below",
     "through": True},
])
m.ev("gate_r", 45, 12, [
    {"trigger": "none", "priority": "same"},          # v3.4: the gate's right half only blocks (one thing to try, not two)
    {"cond": {"sw": "drain_gate"}, "trigger": "none", "priority": "below", "through": True},
])
m.prop("stairs_down", 43, 6, layer="below")
echo_ghost(m, "b2_g_prev", 44, 5, "ghost_hero", "b2_echo", d="down", opacity=160)
m.touch("b2_echo_t", 43, 8, [
    *echo_begin("b2_echo", "05:40", "비상 계단실"),
    se("radio", 0.5),
    G("먼저 깨어난 나", "누가 듣고 있다면. 의료동에 있는 나한테.", "e3_prev1"),
    G("먼저 깨어난 나", "지하에 가지 마.", "unknown_dontgo"),
    move("b2_g_prev", ["wait:30", "face_player", "wait:30"], wait_=True),
    G("먼저 깨어난 나", "너도 결국 여기까지 왔구나. 나처럼.", "e3_prev2"),
    move("b2_g_prev", ["turn_up", "wait:20", "up", "opacity:90", "wait:10", "opacity:40", "wait:8", "hide"], wait_=True),
    *echo_end("b2_echo", after=[
        me("…저건 나야. 나보다 먼저 깨어난 나. 의료동에서 들은 목소리도 저 사람이었어.", "blank"),
        me("그는 경고하고도 결국 내려갔어. 그리고 돌아오지 못했어.", "sad")]),
], cond={"sw": "drain_gate"}, w=4)
m.light(44, 5, 90, (200, 70, 50), flicker=0.3)
m.prop("emergency_light", 47, 3)
m.decal("hazard", 46, 8)
m.prop("drum_red", 40, 4)
for xx in (43, 44):
    for yy in (5, 6):
        m.ev(f"stairs_{xx}_{yy}", xx, yy, [{"trigger": "touch", "priority": "below", "cmds": [
            IF({"nsw": "drain_done"}, [
                letterbox(True), se("step_metal1"), wait(16), se("step_metal2"),
                me("비상 계단. 아래로 이어져 있어. 한 층만 더.", "determined"),
                se("echo_click1", 0.4), note("등 뒤, 물 위에서 딸깍거리는 소리가 멀어진다."),
                obj("d_stairs"), sw("drain_done"), letterbox(False)]),
            se("step_metal1"), fade_out(30), wait(30), transfer("basement", 8, 7, "down", se_=None)]}])

m.save()
