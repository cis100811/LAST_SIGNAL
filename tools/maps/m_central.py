"""Central zone / B1: lobby (start), security, lounge (safe room), administration, storage, elevator room."""
from builder import *

m = MapB("central", "중앙 구역 · 지하 1층", 52, 36, ambient=(30, 32, 42), bgm="facility", bgs="tone_central",
         bgs_vol=0.8, default_wall="w_concrete")
m.ambient_when("power_on", (92, 92, 104))

# ---------------------------------------------------------------- terrain
SEC = m.room("보안실", 2, 3, 12, 10, "f_carpet", "w_office")
LNG = m.room("휴게실", 17, 3, 14, 10, "f_wood", "w_office", region_extra={"bgm": "safe"})
ADM = m.room("관리실", 34, 3, 14, 10, "f_carpet_red", "w_office")
m.room("중앙 복도", 1, 16, 50, 4, "f_concrete", "w_concrete")
m.room("창고", 2, 23, 12, 10, "f_concrete_dark", "w_metal")
m.room("로비", 17, 23, 14, 10, "f_lab", "w_concrete")
m.room("승강기실", 34, 23, 14, 10, "f_metal", "w_metal")
# doorway slots
for x in (8, 23, 40):
    m.passage(x, 13, 15, "f_concrete", "w_office")
m.passage(8, 20, 22, "f_concrete", "w_metal")
for x in (22, 23, 24, 25):
    m.passage(x, 20, 22, "f_lab", "w_concrete")
m.passage(41, 20, 22, "f_concrete", "w_metal")

# v3.4: three wrong answers on a deduction device (safe, lift panel) and the alarm brings it out of the vent.
SUMMON_C = [se("alarm", 0.6), shake(3, 20),
            note("경보음이 복도까지 울려 퍼진다. 복도 쪽 환풍구에서 철판이 휘는 소리가 났다."),
            me("…소리를 너무 냈어. 그게 온다.", "shocked"),
            sw("noise_c"), wait(2), chase(True, "noise_hunter"),
            notify("그것이 소리를 듣고 온다 · 숨거나 달린다")]
m.ev("noise_hunter", 28, 16, [
    {"trigger": "none"},
    {"cond": {"sw": "noise_c"}, "sheet": "receiver", "priority": "same", "trigger": "none", "footstep": "mstep",
     "jitter": 0.06,
     "monster": {"sight": 8, "speed": 1.5, "chase_speed": 2.3, "idle": "wander", "lose_time": 200, "despawn": True,
                 "recall": "noise_c", "delay": 40, "track": 300}},
])

# ---------------------------------------------------------------- lobby (start)
m.prop("desk_radio", 19, 24)
m.prop("chair_down", 20, 23, solid=False)
m.prop("plant", 17, 23)
m.prop("plant", 30, 23)
m.prop("sofa", 26, 30)
m.prop("table_small", 28, 29)
m.prop("trash", 17, 32)
m.prop("sign_exit", 21, 21)
m.prop("board", 27, 21)
m.prop("clock", 18, 21)
m.prop("terminal_off", 29, 25)
m.decal("blood1", 23, 27, dx=-6)
m.decal("blood_trail", 21, 28, dx=8)
m.decal("papers1", 25, 25)
m.decal("papers0", 19, 30)
m.decal("footprints", 24, 29)
m.light(19, 24, 70, (200, 70, 60), flicker=0.4, nsw="power_on")
m.light(24, 27, 150, (255, 222, 170), sw="power_on", flicker=0.05)
m.light(24, 31, 120, (255, 222, 170), sw="power_on")

m.auto("intro", [
    letterbox(True, wait_=False), fade_in(90), wait(40),
    balloon("..."),
    me("…통제실?", "closed", voice="p_wakeup"),
    wait(20),
    shake(2, 20),
    note("차가운 타일 바닥. 꺼진 형광등. 안내 데스크와 소파. …로비다."),
    me("로비…? 난 격납실에 있었는데.", "worried", voice="i_lobby"),
    note("차단 패널. 손끝에서 튀던 불꽃. 무전기에서 흘러나오던 내 목소리. 그다음은— 아무것도 없다."),
    note("손을 내려다본다. 화상 자국 하나 없다."),
    note("벽시계가 08:16을 가리키고 있다. 여섯 시간이 지났다. 사람 소리는 하나도 들리지 않는다."),
    me("다들 대피한 건가. …여기서 나가야 해.", "determined", voice="p_leave"),
    letterbox(False),
    sw("intro_done"),
    chapter("제1장", "통제팀의 마지막 호출", "중앙 구역 · 지하 1층"),
    controls(),
], cond={"nsw": "intro_done"})

m.auto("c5_card", [
    wait(20),
    me("코일을 가져왔어. 그런데 직원실 메모대로라면… 승강기 배선 표식은 07이 다 벗겨 버렸어. 색만 남았다고.", "worried"),
    me("07은 작업할 때마다 통제실에 무전으로 보고했어. 통제층 녹음 장치에 남아 있을 거야.", "determined"),
    notify("복도 북쪽 비상 계단 → 통제층"),
    sw("c5_card"),
], cond={"item": "relay_coil", "nsw": "c5_card"})
m.auto("c6_card", [
    wait(20), chapter("제6장", "B-3 승강 회로", "중앙 구역 · 승강기실",
                      recap=["07은 승강기 배선의 노랑과 파랑을 바꿔 물렸다. 도면은 틀렸다.",
                             "03시 12분, 로비에서 문을 두드리던 '나'에게 아무도 대답하지 않았다."]),
    me("코일을 끼우고, 07이 바꿔 놓은 대로 배선을 맞추면 B-3로 내려갈 수 있어.", "determined"),
    sw("c6_card"),
], cond={"sw": "ctrl_done", "nsw": "c6_card"})

# v3.3: the emergency stairs up to the control floor (chapter 5)
m.ev("door_ctrl", 31, 15, [
    {"img": "props/door_security", "trigger": "action", "priority": "same", "hint": "통제층 비상 계단",
     "cmds": [IF({"sw": "c5_card"},
                 [se("door_unlock"), IF({"nsw": "ctrl_entered"}, [note("정비 열쇠로 비상 계단 문을 연다.")]),
                  transfer("ctrl", 4, 21, "up")],
                 [se("door_locked"), note("«통제층 비상 계단 — 관계자 외 출입 금지». 잠겨 있다.")])]},
])

# flashlight on the reception desk
m.ev("flashlight", 19, 24, [
    {"img": "props/item_flashlight", "trigger": "action", "priority": "same", "through": True, "offset_y": 18,
     "hint": "손전등",
     "cmds": [se("item"), give("flashlight", notify=False), flashlight(give_=True, on=True), se("flashlight"),
              notify("손전등 획득 — F 키로 켜고 끈다", "flashlight"),
              me("정비용 손전등이다. 아직 배터리가 남아 있다.", "normal"),
              obj("c1_light"), selfsw("A")]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.examine("memo", 20, 24, [doc("lobby_memo"), me("발전기… 승강기실 정비 출입문 쪽이군.", "normal"), obj("c1_light")],
          hint="안내 메모")
m.ev("radio", 23, 26, [
    {"img": "props/radio_floor", "glow": "props/radio_floor_glow", "trigger": "action", "priority": "below",
     "hint": "무전기",
     "cmds": [se("static", 0.8), pic("cg", "pictures/cg_radio", fade=30, wait_=True),
              note("바닥에 무전기가 떨어져 있다. 잡음 사이로 숫자 하나가 반복된다. …07. …07."),
              pic_hide("cg", fade=20),
              me("내 무전기다. 호출 번호 07. …격납실에서 쓰던 건데, 왜 로비 바닥에 있지?", "worried"),
              give("radio"), obj("c1_radio"), me("통제실, 들립니까? …응답하세요.", "worried"),
              se("static_heavy", 0.6), note("…지지직……"), selfsw("A"),
              wait(20),
              foresee("…방금 그 소리. 복도 쪽에서 뭔가 떨어졌어.", short="복도 쪽에서 무언가 떨어진다",
                      then=[se("debris", 0.9), shake(3, 18), balloon("!"),
                            me("…방금 그 소리. 복도 쪽에서 뭔가 떨어졌어.", "shocked"),
                            wait(30), balloon("..."),
                            me("…잠깐. 이건 방금 무전에서 나온 말이야. 한 글자도 안 틀리고.", "shocked"),
                            se("beep", 0.6), note("무전기 화면: «수신 08:16:31 · 발신 08:16:42». 수신이 11초 먼저다."),
                            me("무전기가 11초 뒤의 내 목소리를 먼저 받고 있어.", "worried"),
                            me("…그럼 무전이 들리면, 11초 안에 그 일이 일어난다는 거야. 미리 피할 수 있어.", "determined"),
                            notify("선행 신호: 무전기는 11초 뒤의 내 목소리를 먼저 받는다 · 우측 상단에 남은 시간 표시", "radio"),
                            sw("lead_learned")]),
              me("무전기 화면에 초가 줄어들고 있어. …뭐지?", "worried")]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.examine("lobby_terminal", 29, 25, [note("안내 단말기. 전원이 꺼져 있다.")], hint="안내 단말기",
          pages_after=[{"cond": {"sw": "power_on"}, "trigger": "action", "priority": "below", "hint": "안내 단말기",
                        "cmds": [se("beep"), note("«시설 안내 — 중앙: 지하 1층 / 발전: 동측 정비 통로 / 연구동: 동쪽 끝 / 의료동: 서쪽 연결 통로 / B-3: 공개 도면에 없음»")]}])
m.examine("lobby_board", 27, 22, [note("게시판. 야간 근무표가 붙어 있다. «정비: 07 — B-3 원격 폐쇄 점검». 내 번호다.")],
          hint="게시판")

# ---------------------------------------------------------------- hallway
for x in (6, 14, 22, 30, 38, 46):
    m.light(x, 16, 54, (190, 40, 30), flicker=0.15, nsw="power_on")
    m.light(x, 17, 140, (235, 230, 215), sw="power_on", flicker=0.08 if x == 30 else 0)
m.prop("emergency_light", 12, 14)
m.prop("emergency_light", 36, 14)
m.prop("extinguisher", 20, 14)
m.prop("vent", 28, 14)
m.prop("poster1", 44, 14)
m.prop("cctv", 26, 14)
m.prop("locker", 2, 16)
m.prop("drum_red", 50, 19)
m.prop("crate", 50, 16)
m.prop("blood_writing", 1, 14)
m.decal("hazard", 31, 16)
m.decal("blood0", 3, 18)
m.decal("crack", 17, 18)
m.decal("papers2", 34, 19)
m.decal("puddle0", 44, 18)
m.locker("hall_locker", 13, 16)
m.locker("hall_locker2", 33, 16)
m.examine("hall_writing", 1, 15, [note("벽에 손가락으로 쓴 숫자. «11». 그 옆에 다섯 줄씩 묶은 표식이 끝없이 이어진다.")],
          hint="벽의 글씨")

# doors to upper rooms
m.door("door_sec", 8, 15, "office")
m.door("door_lng", 23, 15, "office")
m.door("door_adm", 40, 15, "office")
m.door("door_sto", 8, 22, "metal")
m.door("door_elv", 41, 22, "security")
m.prop("sign_exit", 31, 14)

# surface exit
m.ev("exit", 32, 15, [
    {"img": "props/door_heavy", "trigger": "action", "priority": "same", "hint": "지상 출입문",
     "cmds": [se("door_locked"), note("두꺼운 방화문. 잠금 표시등이 붉게 깜빡인다."),
              me("열리지 않는다. 전력이 들어오지 않고 있어.", "worried"),
              IF({"noitem": "radio"}, [me("통제실에 연락해야 해. …무전기. 깨어난 자리 근처에 떨어뜨렸나?", "worried")]),
              IF({"nsw": "c1_radio_call", "item": "radio"}, [
                  obj("c1_exit"), wait(30), se("static_heavy"), glitch(20, 0.6),
                  radio("듣고 있다면…", "last_listen"),
                  radio("전력을… 비상 발전기를…", "last_power"),
                  me("…이 목소리. 격납실에서 무전기로 들었던 그거야.", "shocked"),
                  radio("그리고 절대로…", "last_never"),
                  se("static"), note("…무전은 거기서 끊겼다."),
                  me("내 목소리야. 그런데 나는 이 말을 한 기억이 없어.", "worried"),
                  me("…일단 시키는 대로 하자. 출구가 잠긴 건 주전원이 나가서야. 비상 발전기를 돌리면 열릴 거야.", "determined"),
                  me("발전 구역은 승강기실 정비 출입문 너머. 열쇠와 퓨즈, 연료가 필요해.", "determined"),
                  sw("c1_radio_call"),
                  chapter("제2장", "비상 회선 복구", "중앙 구역", recap=['나는 B-3 격납실에서 감전됐다. 그런데 여섯 시간 뒤 로비에서 깨어났다.', '무전기에서 내 목소리가 들린다. 내가 말하기 11초 전에.'])])]},
    {"cond": {"sw": "core_decided"}, "img": "props/door_heavy_open", "trigger": "action", "priority": "below",
     "cmds": [note("출구가 열려 있다.")]},
])

# doors to other wings (transfers)
m.ev("door_med", 15, 15, [
    {"img": "props/door_med", "trigger": "action", "priority": "same", "hint": "의료동 연결 통로",
     "cmds": [IF({"item": "medical_card"},
                 [se("card_ok"), transfer("medical", 3, 4, "down")],
                 [se("card_ng"), note("카드 판독기. «의료동 — 승인된 출입 카드 필요»")])]},
])
m.prop("sign_exit", 16, 14)
m.ev("door_res", 49, 15, [
    {"img": "props/door_lab", "trigger": "action", "priority": "same", "hint": "연구동 통로",
     "cmds": [se("door_locked"), note("연구동으로 가는 자동문. 전원이 끊겨 움직이지 않는다.")]},
    {"cond": {"sw": "power_on"}, "img": "props/door_lab", "trigger": "action", "priority": "same", "hint": "연구동 통로",
     "cmds": [se("door_open"), obj("c3_enter"), transfer("research", 14, 19, "down")]},
])

# first sighting (after the key)
m.ev("rcv_intro", 45, 18, [
    {"trigger": "none"},
    {"cond": {"sw": "rcv_intro_on"}, "sheet": "receiver", "priority": "same", "through": True, "dir": "left",
     "move": {"type": "fixed", "speed": 1.0}, "jitter": 0.1},
    {"cond": {"sw": "rcv_intro_gone"}, "trigger": "none"},
])
m.touch("first_sight", 6, 16, [
    se("flicker"), glitch(12, 0.5), wait(20), se("mstep1", 0.6), wait(30), se("mstep2", 0.7),
    balloon("!"), me("…방금, 발소리?", "worried"),
    letterbox(True), sw("rcv_intro_on"), camera(target="rcv_intro", frames=70),
    se("chitter", 0.7), wait(30),
    note("복도 끝, 비상등 아래에 누군가 서 있다. 키가 너무 크다. 목이 비정상적으로 길다."),
    note("그리고 머리가 있어야 할 자리에는… 아무것도 없다. 꺼진 텔레비전 같은 잡음만 지지직거리며 끓고 있다."),
    move("rcv_intro", ["turn_left", "wait:50"], wait_=True), se("monster_breath", 0.9), glitch(10, 0.5),
    note("잡음 속에서 붉은 점 하나가 떠올라 이쪽을 향한다. 긴 목이 천천히 기울어진다. 마치 주파수를 맞추는 것처럼."),
    move("rcv_intro", ["turn_right", "right", "right", "right", "through", "right"], wait_=True),
    sw("rcv_intro_gone"), wait(20), camera(target="player", frames=50), letterbox(False),
    me("…작업복을 입고 있었어. 우리 팀 거야. 정비팀은 나 혼자일 텐데.", "shocked"),
    note("심장이 빠르게 뛴다. 무언가가 이 층에 있다."),
    # v3.3 - the first death. It is already behind you. (scripted: everyone dies here once)
    wait(50), se("flicker"), ambient((10, 10, 16), 20), wait(30),
    se("static_breath", 1.0), wait(60),
    note("…등 뒤에서, 지지직거리는 소리가 난다. 아주 가까이에서."),
    me("……", "worried"),
    wait(10), {"op": "catch_scene"},
    # the rewind: 11 seconds back
    se("rewind", 1.0), glitch(70, 1.8), tint((60, 0, 0), 20), wait(70),
    fade_out(10), wait(30), ambient((30, 32, 42), 1), tint((0, 0, 0, 0), 1),
    card("11초 전", "되감기"), wait(60), fade_in(30),
    me("……!! 하아, 하아…", "shocked"),
    me("나… 방금 죽었어. 목이, 그 손이… 분명히 느꼈어.", "shocked"),
    note("손목의 무전기가 지지직거린다. 내 목소리다. 아까보다 훨씬 다급하다."),
    sw("ambush_armed"), checkpoint(),
], cond={"sw": "got_key"}, w=6, h=4)

# v3.3: the 11 seconds you got back. It drops out of the vent; hide, and hold your breath when it stands at the door.
m.ev("ambush_run", 0, 0, [
    {"trigger": "none"},
    {"cond": {"sw": "ambush_armed", "nsw": "ambush_done"}, "trigger": "auto", "priority": "below", "cmds": [
        foresee("…그게 환풍구에서 내려와. 뛰지 말고 사물함에 숨어. 문 앞에 서면 숨 참아. 숨소리를 들어.",
                short="환풍구에서 내려온다 · 사물함에 숨어 · 문 앞에선 숨 참기",
                then=[se("metal", 1.0), shake(4, 20), sw("ambush_on"), wait(2), se("signal_lock", 1.0), chase(True, "ambusher")]),
        notify("문 앞에 서면 Shift: 숨 참기"),
        selfsw("A"),
    ]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.ev("ambusher", 28, 16, [
    {"trigger": "none"},
    {"cond": {"sw": "ambush_on", "nsw": "ambush_done"}, "sheet": "receiver", "priority": "same", "trigger": "none",
     "footstep": "mstep", "jitter": 0.06,
     "monster": {"sight": 8, "speed": 1.5, "chase_speed": 2.3, "idle": "wander", "lose_time": 200, "despawn": True,
                 "delay": 40, "track": 240, "on_gone": "ambush_done"}},
])

# patrol after power (central becomes dangerous until research)
m.ev("stalker", 44, 18, [
    {"trigger": "none"},
    {"cond": {"sw": ["power_on", "chase_power_done"], "nsw": "research_entered"}, "sheet": "receiver", "priority": "same",
     "trigger": "none", "footstep": "mstep", "jitter": 0.05,
     "monster": {"sight": 5, "speed": 1.4, "chase_speed": 2.5, "idle": "route", "lose_time": 300,
                 "route": ["left", "left", "left", "left", "left", "left", "left", "left", "wait:60", "turn_up", "wait:40",
                           "left", "left", "left", "left", "left", "left", "left", "left", "wait:80",
                           "right", "right", "right", "right", "right", "right", "right", "right", "wait:50",
                           "right", "right", "right", "right", "right", "right", "right", "right", "wait:60"]}},
])

# ---------------------------------------------------------------- security
m.prop("console_wide", 3, 4)
m.prop("desk_pc_err", 9, 6)
m.prop("chair_up", 10, 7, solid=False)
m.prop("desk_papers", 3, 9)
m.prop("chair_up", 4, 10, solid=False)
m.prop("filing", 12, 3)
m.prop("filing", 13, 3)
m.prop("locker", 2, 12)
m.prop("cctv", 7, 1)
m.prop("poster0", 10, 1)
m.decal("papers0", 7, 10)
m.light(5, 4, 80, (90, 150, 140), flicker=0.3)
m.light(7, 8, 150, (240, 230, 210), sw="power_on")
m.locker("sec_locker", 3, 12)
m.examine("cctv_console", 4, 4, [
    se("glitch", 0.6), note("감시 화면 대부분은 잡음뿐이다. 마지막 화면 하나에 «B-3 / 격납» 표시가 남아 있다."),
    glitch(16, 0.5),
    note("화면 속 복도 끝에 누군가 서 있다. 이쪽을 보고 있다. …카메라를 보고 있다."),
    me("저 작업복… 우리 팀 거야.", "shocked"), se("static_heavy", 0.5), note("화면이 꺼졌다."),
], hint="감시 화면")
m.ev("sec_key", 9, 6, [
    # v3.4: the key only after the radio call at the exit (no going around the radio - it teaches the 11 seconds)
    {"trigger": "action", "priority": "below", "hint": "책상 서랍",
     "cmds": [note("책상 서랍이 반쯤 열려 있다. 열쇠고리 하나가 걸려 있다. «정비 출입 · 승강기실»"),
              IF({"noitem": "radio"},
                 [me("정비 열쇠… 그보다 연락부터 해야 해. 무전기가 깨어난 자리 근처에 있을 거야.", "worried")],
                 [me("정비 열쇠. 나가는 길이 막혔다면 필요하겠지. …먼저 출입문부터 확인하자.", "normal")])]},
    {"cond": {"sw": "c1_radio_call"}, "trigger": "action", "priority": "below", "hint": "책상 서랍",
     "cmds": [se("drop", 0.5), note("책상 서랍이 반쯤 열려 있다. 열쇠고리 하나가 걸려 있다."),
              give("security_key"), me("정비 출입 열쇠. 승강기실 정비 출입문에 맞을 거야.", "normal"),
              obj("c2_key"), sw("got_key"), selfsw("A")]},
    {"cond": {"self": "A"}, "trigger": "action", "priority": "below", "cmds": [note("빈 서랍이다.")]},
])
m.examine("sec_shift", 3, 9, [doc("security_shift")], hint="출입 기록")
m.pickup("sec_battery", 12, 11, "battery", hint="배터리")

# ---------------------------------------------------------------- lounge (safe room)
m.save_point("save_lounge", 19, 4)
m.prop("sofa", 22, 9)
m.prop("table", 22, 7)
m.prop("vending", 28, 3)
m.prop("cooler", 30, 3)
m.prop("plant", 17, 12)
m.prop("table_small", 26, 11)
m.prop("chair_down", 27, 10, solid=False)
m.prop("filing", 25, 3)
m.prop("poster2", 22, 1)
m.prop("clock", 26, 1)
m.decal("papers1", 24, 6)
m.light(23, 7, 150, (255, 196, 130), flicker=0.02)
m.light(28, 4, 50, (120, 140, 200))
m.examine("lounge_note", 25, 3, [doc("lounge_diary"), me("…내 질문에 묻기도 전에 대답한다고?", "worried")], hint="냉장고 메모")
m.trap_pickup("lng_trap", 26, 11, before=[note("탁자 위에 낯선 장치가 놓여 있다. 무전기 스피커에 콘덴서가 엮여 있다.")])
m.pickup("lng_bat", 17, 6, "battery", hint="배터리")
m.examine("vending", 28, 3, [se("beep", 0.5), note("자판기 불빛만 살아 있다. 동전 투입구에 누군가 숫자를 긁어 놓았다. «07»")], hint="자판기")
m.touch("lounge_enter", 23, 12, [
    note("휴게실. 이곳만은 이상하게 조용하다. 비상 통신기의 초록 불빛이 깜빡인다."),
    notify("비상 통신기에서 진행을 기록할 수 있다", "radio"),
])

# ---------------------------------------------------------------- administration
m.prop("desk_pc", 35, 5)
m.prop("desk_pc_off", 39, 5)
m.prop("desk_papers", 43, 5)
for x in (36, 40, 44):
    m.prop("chair_up", x, 6, solid=False)
m.prop("shelf", 35, 9)
m.prop("shelf_b", 38, 9)
m.prop("filing", 46, 9)
m.prop("filing", 47, 9)
m.prop("board", 41, 1)
m.prop("poster1", 37, 1)
m.prop("clock", 45, 1)
m.decal("papers2", 41, 8)
m.decal("blood2", 44, 11)
m.light(41, 7, 140, (240, 230, 210), sw="power_on")
m.light(36, 5, 50, (90, 150, 140))
m.examine("calendar", 45, 2, [doc("admin_code"), me("통제팀의 마지막 정상 기록 시각이라… 시설 시계 기준이겠지.", "normal")],
          hint="달력")
m.ev("safe", 47, 9, [
    {"trigger": "action", "priority": "below", "hint": "소형 금고 (선택)",
     "cmds": [note("서류함 맨 아래 칸에 작은 금고가 붙어 있다. 네 자리 번호 잠금."),
              me("꼭 열어야 하는 건 아니야. 번호를 알게 되면 그때 와도 돼.", "normal"),
              puzzle("keypad", ok=[se("door_unlock"), note("금고가 열렸다."), doc("safe_note"), give("battery"),
                                   me("…11초 전에 녹음되어 있었다고?", "shocked"), selfsw("A")],
                     fail=SUMMON_C, code="0209", title="소형 금고 (선택 · 진행에 필요 없음)", strike_var="strike_safe", strike_if="ambush_done", hint="네 자리 번호. 달력 뒤 쪽지: '정상'이었던 마지막 출입 기록의 시각.",
                     fail_text="번호가 맞지 않는다. '정상'이었던 마지막 기록… 보안실 출입 기록을 다시 떠올린다.")]},
    {"cond": {"self": "A"}, "trigger": "action", "priority": "below", "cmds": [note("비어 있는 금고.")]},
])
m.examine("adm_pc", 35, 5, [se("beep", 0.5), note("화면에 메일 하나가 열려 있다."),
                            note("«수신: 통제팀 / 제목: 07번 무전 녹취 — 같은 문장이 두 번 녹음됨. 첫 번째가 11초 먼저.»")],
          hint="컴퓨터")

# ---------------------------------------------------------------- storage
m.prop("shelf", 2, 24)
m.prop("shelf_b", 5, 24)
m.prop("shelf_empty", 10, 24)
m.prop("crate_stack", 2, 30)
m.prop("crate", 3, 31)
m.prop("crate", 12, 31)
m.prop("drum_yellow", 13, 28)
m.prop("drum_blue", 12, 28)
m.prop("fuel_tank", 7, 31)
m.prop("pipes_h", 4, 21)
m.prop("pipes_h", 5, 21)
m.prop("pipes_h", 6, 21)
m.decal("puddle1", 6, 27)
m.prop("cable1", 9, 29)
m.light(7, 27, 60, (200, 60, 50), flicker=0.5, nsw="power_on")
m.light(7, 27, 150, (230, 230, 220), sw="power_on")
m.ev("panel_storage", 11, 22, [
    {"img": "props/panel_wall", "glow": "props/panel_wall_glow", "trigger": "action", "priority": "same", "offset_y": -6,
     "hint": "비상 배전반",
     "cmds": [note("창고 비상 배전반. 덮개 안쪽에 정비 진입로 도면이 붙어 있다."),
              note("«승강기실 정비 출입문 → 발전 구역. 시동: 압력 배출 → 부하 배분 → 퓨즈·연료 투입 → 열쇠로 시동»"),
              doc("generator_manual")]},
])
m.ev("fuse", 6, 26, [
    {"img": "props/item_fuse", "trigger": "action", "priority": "below", "hint": "퓨즈",
     "cmds": [give("fuse"), selfsw("A"),
              IF({"item": "fuel_can"}, [obj("c2_supplies"), me("퓨즈와 연료. 이제 발전 구역으로.", "determined")])]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.ev("fuel", 9, 30, [
    {"img": "props/item_fuel", "trigger": "action", "priority": "below", "hint": "연료통",
     "cmds": [give("fuel_can"), selfsw("A"),
              IF({"item": "fuse"}, [obj("c2_supplies"), me("퓨즈와 연료. 이제 발전 구역으로.", "determined")])]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.pickup("toolbox", 13, 25, "toolbox", spr="props/item_tools", hint="공구함",
         after=[me("내 공구함이다. 손잡이에 이름이 새겨져 있어. …내가 여기 둔 기억이 없는데.", "worried")])
m.locker("sto_locker", 9, 24)

# ---------------------------------------------------------------- elevator room
m.ev("elevator", 35, 22, [
    {"img": "props/elevator", "offset_x": 16, "trigger": "action", "priority": "same", "hint": "지하 승강기",
     "cmds": [se("device_ng"), note("지하 승강기. 공개 도면에는 B-2까지만 표시되어 있지만, 호출 버튼 옆에 B-3 단추가 있다."),
              note("회로 패널의 표시등이 꺼져 있다. 릴레이가 빠져 있는 것 같다.")]},
    {"cond": {"sw": "lift_online"}, "img": "props/elevator_open", "offset_x": 16, "trigger": "action", "priority": "same",
     "hint": "지하 승강기 · 탑승",
     "cmds": [se("ding"), note("승강기가 도착했다. 문 너머로 차가운 공기가 올라온다."),
              choice(["B-3로 내려간다", "그만둔다"], [
                  se("elevator"), fade_out(40), obj("c5_ride"), wait(60),
                  IF({"sw": "drain_done"}, [transfer("basement", 6, 7, "down", se_=None)],
                     [transfer("drain", 6, 6, "down", se_=None)])],
                     [], cancel=1)]},
])
m.ev("lift_panel", 38, 22, [
    {"img": "props/panel_wall", "glow": "props/panel_wall_glow", "trigger": "action", "priority": "same", "offset_y": -6,
     "hint": "승강기 회로 패널",
     "cmds": [IF({"item": "relay_coil"}, [
         note("빈 릴레이 소켓에 코일을 끼운다."), take("relay_coil"), se("metal"), sw("relay_installed"),
         IF({"sw": "ctrl_report"},
            [puzzle("wiring", ok=[sw("lift_online"), obj("c5_wire"), se("generator", 0.5), wait(30), se("ding"),
                                  note("승강기 쪽에서 «딩» 소리. 문이 열려 있다."),
                                  notify("승강기가 도착했다 · 승강기 앞에서 Z"),
                                  me("냉각, 릴레이, 승강, 접지. 회로가 안정됐다. B-3로 내려갈 수 있어.", "determined")],
                    fail=SUMMON_C, **dict(
    wires=[("빨강", (200, 60, 50)), ("노랑", (220, 200, 80)), ("파랑", (80, 150, 220)), ("검정", (58, 58, 64))],
    terms=[("coil", "릴레이 코일 구동"), ("motor", "승강 모터"), ("guard", "냉각 보호 감지"), ("earth", "비상 접지")],
    answer={"빨강": "coil", "파랑": "motor", "노랑": "guard", "검정": "earth"},
    title="지하 승강기 회로 패널 · 표식 없음", strike_var="strike_lift",
    hint="표식 피복이 벗겨져 색만 남았다. 패널 도면: 노랑=승강 모터, 파랑=냉각 보호 감지. 07이 손대기 전의 도면이다.",
    fail_text="검전 실패. 단락 흔적이 남았다."))],
            [note("출력선 네 가닥. 표식 피복이 전부 벗겨져 색만 남았다. 빨강, 노랑, 파랑, 검정."),
             me("도면대로 꽂았다간 회로가 탈 거야. 07이 뭘 바꿨는지부터 알아야 해.", "worried")])],
         [note("지하 승강기 회로 패널. 릴레이 소켓이 비어 있다."),
          IF({"sw": "c3_done"}, [me("릴레이 코일… 의료동에 분리 보관했다고 했지.", "normal")])])]},
    {"cond": {"sw": "relay_installed"}, "img": "props/panel_wall", "glow": "props/panel_wall_glow", "trigger": "action",
     "priority": "same", "offset_y": -6, "hint": "승강기 회로 패널",
     "cmds": [IF({"sw": "ctrl_report"},
                 [puzzle("wiring", ok=[sw("lift_online"), obj("c5_wire"), se("generator", 0.5), wait(30), se("ding"),
                                  note("승강기 쪽에서 «딩» 소리. 문이 열려 있다."),
                                  notify("승강기가 도착했다 · 승강기 앞에서 Z"),
                                       me("회로가 안정됐다. B-3로 내려갈 수 있어.", "determined")],
                         fail=SUMMON_C, **dict(
    wires=[("빨강", (200, 60, 50)), ("노랑", (220, 200, 80)), ("파랑", (80, 150, 220)), ("검정", (58, 58, 64))],
    terms=[("coil", "릴레이 코일 구동"), ("motor", "승강 모터"), ("guard", "냉각 보호 감지"), ("earth", "비상 접지")],
    answer={"빨강": "coil", "파랑": "motor", "노랑": "guard", "검정": "earth"},
    title="지하 승강기 회로 패널 · 표식 없음", strike_var="strike_lift",
    hint="표식 피복이 벗겨져 색만 남았다. 패널 도면: 노랑=승강 모터, 파랑=냉각 보호 감지. 07이 손대기 전의 도면이다.",
    fail_text="검전 실패. 단락 흔적이 남았다."))],
                 [note("표식 없는 출력선 네 가닥. 색만 남았다."),
                  me("07의 작업 보고를 먼저 찾아야 해. 통제층 녹음 장치에.", "worried")])]},
    {"cond": {"sw": "lift_online"}, "img": "props/panel_wall_on", "glow": "props/panel_wall_on_glow", "trigger": "action",
     "priority": "same", "offset_y": -6, "cmds": [note("네 회로 모두 정상.")]},
])
m.ev("maint_door", 45, 22, [
    {"img": "props/door_heavy", "trigger": "action", "priority": "same", "hint": "정비 출입문",
     "cmds": [IF({"item": "security_key"},
                 [se("door_unlock"), note("정비 열쇠로 기계식 잠금을 돌린다."), wait(10),
                  IF({"not": {"item": ["fuse", "fuel_can"]}},
                     [me("발전기를 돌리려면 퓨즈와 연료가 있어야 해. 창고부터 들르자.", "normal")]),
                  transfer("power", 4, 5, "down")],
                 [se("door_locked"), note("정비 출입문. 정전으로 기계식 잠금이 걸렸다. 열쇠가 필요하다.")])]},
])
m.prop("crate_stack", 34, 31)
m.prop("crate", 35, 32)
m.prop("drum_blue", 47, 31)
m.prop("shelf_empty", 43, 31)
m.prop("emergency_light", 43, 21)
m.prop("cable0", 38, 26)
m.prop("cable2", 39, 26)
m.decal("hazard", 35, 24)
m.decal("blood3", 44, 28)
# v3.4 set dressing (walk-through only)
m.prop("speaker", 39, 21)
m.prop("cctv", 46, 21)
m.decal("hazard", 37, 24)
m.decal("footprints", 42, 26)
m.decal("papers2", 45, 26)
m.decal("crack", 41, 30)
m.decal("puddle1", 38, 30)
m.light(36, 24, 70, (200, 60, 50), flicker=0.3, nsw="power_on")
m.light(40, 27, 150, (220, 230, 240), sw="power_on")
m.locker("elv_locker", 47, 24)
echo_ghost(m, "elv_g_lead", 36, 23, "ghost_controller", "elv_echo", d="down")
echo_ghost(m, "elv_g_07", 35, 23, "ghost_hero", "elv_echo", d="down", opacity=150)
m.examine("elv_note", 44, 28, [note("핏자국이 승강기 앞에서 시작해 로비 쪽으로 이어진다. 누군가를 업거나 끌고 간 흔적이다."),
                               note("그을린 작업복 천 조각이 문틀에 걸려 있다. 주황색 반사띠."),
                               me("…우리 팀 작업복이야. 누가 다친 사람을 데리고 지하에서 올라왔어.", "worried"),
                               IF({"nsw": "elv_echo_seen"}, [
    *echo_begin("elv_echo", "02:29", "승강기실"),
    camera(x=38, y=24, frames=40),
    G("당직 책임자", "공칠! 정신 차려. 거의 다 왔어.", "e1_lead1", "controller_worried"),
    G("정비 07", "통제실… 들립니까….", "e1_07_1"),
    G("당직 책임자", "그래, 들려. 다 들려. 이제 무전기 내려놔.", "e1_lead2", "controller_worried"),
    move("elv_g_lead", ["right", "right", "right", "right", "right"], wait_=False),
    move("elv_g_07", ["wait:8", "right", "right", "right", "right", "right"], wait_=True),
    G("정비 07", "대답하지 마. 내 목소리에….", "e1_07_2"),
    G("당직 책임자", "말하지 마. 숨만 쉬어. 의료동까지만 가면 돼.", "e1_lead3", "controller_worried"),
    move("elv_g_lead", ["up", "opacity:110", "up", "opacity:50", "up", "hide"], wait_=False),
    move("elv_g_07", ["right", "up", "opacity:100", "up", "opacity:40", "up", "hide"], wait_=True),
    *echo_end("elv_echo", after=[camera(target="player", frames=40),
        me("…02시 29분. 저 사람이 07을… 나를 부축해서 지하에서 올라왔어.", "shocked"),
        me("이 시설의 수신기들이 그날 밤의 신호를 아직 붙잡고 있어. 그게 지금 내 눈앞에서 다시 재생된 거야.", "worried")])])],
          hint="핏자국")

m.save()
