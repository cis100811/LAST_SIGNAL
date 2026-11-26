"""v3.3 chapter 5 «열한 번째 초»: the control floor, six hours after.

The room from the opening, empty now. Monitors still running on the emergency line. The receivers here kept
recording 07's call sign all night - some of it is him, some of it only sounds like him. Sort them (comms
puzzle) and the real channel gives back the work report he radioed in before he went down: the lift panel's
wires were swapped. Then the 03:12 call plays by itself, and something in the corridor hears it.
"""
from builder import *

m = MapB("ctrl", "통제층 · 지상 1층", 40, 28, ambient=(26, 36, 52), bgm="memory", bgs="tone_research", bgs_vol=0.7,
         card=("통제층", "중앙 통제실 · 사고 여섯 시간 뒤"), default_wall="w_lab")
m.ambient_when("ctrl_alarm", (40, 14, 18))

# ---------------------------------------------------------------- terrain
m.room("비상 계단", 2, 20, 6, 6, "f_concrete_dark", "w_concrete")
m.room("통제층 복도", 2, 15, 36, 3, "f_lab_dark", "w_lab")
m.room("중앙 통제실", 8, 3, 18, 9, "f_lab_dark", "w_lab")
m.room("통신실", 29, 3, 9, 9, "f_metal", "w_metal")
m.room("당직실", 10, 20, 10, 6, "f_carpet", "w_office")
m.room("녹음 보관실", 24, 20, 14, 6, "f_carpet_red", "w_office")
m.passage(4, 18, 19, "f_concrete_dark")
m.passage(5, 18, 19, "f_concrete_dark")
for x in (16, 17):
    m.passage(x, 12, 14, "f_lab_dark")
m.passage(33, 12, 14, "f_metal")
# side door control room <-> comms room: a loop, so the room is not a dead end
m.carve(26, 7, 3, 2, "f_lab_dark", "w_lab")
m.passage(14, 18, 19, "f_carpet")
m.passage(30, 18, 19, "f_carpet_red")

# ---------------------------------------------------------------- arrival
m.ev("stairs", 3, 24, [
    {"img": "props/stairs_down", "trigger": "action", "priority": "below", "hint": "중앙 구역으로",
     "cmds": [IF({"sw": "ctrl_chase"}, [sw("ctrl_chase_end"), chase(False)]),
              IF({"sw": "ctrl_report"}, [sw("ctrl_done"), obj("ctrl_escape")]),
              transfer("central", 31, 16, "down", se_="door_open")]},
])
m.auto("arrive", [
    sw("ctrl_entered"), obj("ctrl_enter"), wait(20),
    chapter("제5장", "열한 번째 초", "통제층 · 지상 1층",
            recap=["07은 02:51 의료동에서 죽었다. 나는 그의 신호로 다시 만들어졌다.",
                   "승강기 배선 표식은 07이 벗겨 버렸다. 그는 작업할 때마다 통제실에 무전으로 보고했다."]),
    me("…여기서부터 그날 밤이 시작됐어. 통제실에서 내 목소리를 처음 들었지.", "worried"),
    me("통신실 녹음 장치에 07의 작업 보고가 남아 있을 거야. 배선을 어떻게 바꿨는지.", "determined"),
], cond={"nsw": "ctrl_entered"})
m.prop("emergency_light", 4, 19)
m.light(4, 22, 90, (200, 60, 46), flicker=0.2)
m.decal("footprints", 4, 21)
m.prop("drum_blue", 6, 21)
m.decal("papers0", 3, 23)

# ---------------------------------------------------------------- corridor
for x in (7, 15, 23, 31):
    m.light(x, 16, 100, (110, 190, 200), flicker=0.05 if x != 23 else 0.4, nsw="ctrl_alarm")
    m.light(x, 16, 80, (220, 40, 30), flicker=0.3, sw="ctrl_alarm")
m.prop("window_obs", 9, 14)
m.prop("window_obs", 21, 14)
m.prop("poster0", 26, 14)
m.prop("extinguisher", 12, 14)
m.prop("cctv", 36, 14)
m.prop("crate", 37, 17)
m.decal("crack", 20, 16)
m.decal("blood1", 27, 17)
m.decal("papers2", 11, 17)
m.locker("cor_locker1", 6, 14)
m.locker("cor_locker2", 24, 14)
m.locker("cor_locker3", 35, 14)
m.examine("cor_board", 28, 14, [note("근무 교대표. «야간 — 통제팀 4 / 정비 07». 07 이름 옆에 누군가 빨간 펜으로 동그라미를 쳐 두었다.")],
          hint="교대표")

# the listener: walks the corridor once you have seen the afterimage (it came up the stairs after you)
m.ev("listener", 36, 16, [
    {"trigger": "none"},
    {"cond": {"sw": "ctrl_echo_seen", "nsw": "ctrl_done"}, "sheet": "receiver", "priority": "same", "trigger": "none",
     "footstep": "mstep", "jitter": 0.05,
     "monster": {"sight": 5, "speed": 1.3, "chase_speed": 2.4, "idle": "route", "lose_time": 260, "hear": 1.0,
                 "route": ["left"] * 14 + ["wait:70", "turn_up", "wait:50"] + ["left"] * 14 + ["wait:90", "turn_down",
                           "wait:40"] + ["right"] * 28 + ["wait:80"]}},
    # the alarm: it hunts you; once it loses you it goes back down the stairs (the way out opens)
    {"cond": {"sw": ["ctrl_echo_seen", "ctrl_chase"], "nsw": "ctrl_done"}, "sheet": "receiver", "priority": "same",
     "trigger": "none", "footstep": "mstep", "jitter": 0.06,
     "monster": {"sight": 6, "speed": 1.4, "chase_speed": 2.4, "idle": "wander", "lose_time": 220, "despawn": True,
                 "track": 150, "delay": 30, "on_gone": "ctrl_listener_gone"}},
])

# ---------------------------------------------------------------- control room (the opening, after)
for x in (9, 13, 17):
    m.prop("console_wide", x, 3)
m.prop("server0", 21, 3)
m.prop("server1", 22, 3)
m.prop("server2", 23, 3)
m.prop("window_obs", 10, 1)
m.prop("window_obs", 15, 1)
m.prop("speaker", 19, 1)
m.prop("clock", 24, 1)
m.prop("chair_up", 10, 5, solid=False)
m.prop("chair_up", 14, 5, solid=False)
m.prop("obs_chair", 18, 5, solid=False)
m.prop("desk_papers", 9, 9)
m.prop("table_small", 20, 9)
m.prop("cooler", 25, 10)
m.locker("ctl_locker1", 8, 6)
m.locker("ctl_locker2", 25, 6)
m.prop("trash", 24, 4)
m.decal("papers1", 12, 8)
m.decal("papers2", 19, 7)
m.decal("blood_trail", 15, 10)
m.light(11, 5, 70, (90, 210, 200), flicker=0.1)
m.light(15, 5, 70, (90, 210, 200), flicker=0.1)
m.light(19, 5, 70, (90, 210, 200), flicker=0.35)
m.light(16, 8, 120, (150, 170, 200), flicker=0.05, nsw="ctrl_alarm")
m.examine("ctl_clock", 24, 2, [note("벽시계가 03:12에서 멈춰 있다. 초침만 제자리에서 떨린다.")], hint="벽시계")
m.examine("ctl_console", 13, 3, [
    se("beep", 0.5),
    note("계측 콘솔. «B-3 코일 출력 — 기록 중단 02:16:21». 그 아래로 같은 줄이 계속 찍히고 있다."),
    note("«수신: 호출 번호 07» «수신: 호출 번호 07» «수신: 호출 번호 07» …"),
], hint="계측 콘솔")
m.examine("ctl_desk", 9, 9, [doc("ctrl_log")], hint="근무 일지")

# afterimage: 03:12, the call from the lobby (an earlier me)
echo_ghost(m, "c5_g_comms", 17, 4, "ghost_controller", "ctl_echo", "up")
echo_ghost(m, "c5_g_meas", 13, 4, "ghost_controller", "ctl_echo", "up")
echo_ghost(m, "c5_g_lead", 15, 7, "ghost_controller", "ctl_echo", "up")
m.touch("ctl_echo_trig", 9, 8, [
    *echo_begin("ctl_echo", "03:12", "중앙 통제실"),
    se("radio", 0.8), wait(20),
    G("통신 담당", "또 들어와요. 공칠 호출 번호로.", "e5_comms1"),
    move("c5_g_lead", ["turn_up", "up", "wait:10"], wait_=True),
    G("당직 책임자", "공칠은 의료동에 있어. 이십일 분 전에… 죽었어.", "e5_lead1", "controller_worried"),
    G("통신 담당", "그런데 이건 로비에서 송신된 거예요.", "e5_comms2"),
    {"op": "text", "who": "통신 콘솔 · 잔상", "face": "radio", "text": "…거기 누구 있어요? 나, 로비에 있어요. 문이 안 열려요.",
     "voice": "g_lobby1", "style": "danger"},
    G("계측 담당", "팀장님… 녹음 장치는요?", "e5_measure1"),
    G("당직 책임자", "켜 둬. 대답은 하지 말고. 누군가는… 이걸 들어야 하니까.", "e5_lead3", "controller_worried"),
    G("당직 책임자", "전원 철수해.", "e5_lead2", "controller_worried"),
    move("c5_g_comms", ["opacity:120", "wait:10", "opacity:50", "wait:8", "hide"], wait_=False),
    move("c5_g_meas", ["opacity:120", "wait:12", "opacity:50", "wait:8", "hide"], wait_=False),
    move("c5_g_lead", ["opacity:120", "wait:14", "opacity:50", "wait:10", "hide"], wait_=True),
    *echo_end("ctl_echo", after=[
        sw("ctrl_echo_seen"), obj("ctrl_echo"),
        me("03시 12분. 로비에서 문을 두드리던 건… 나보다 먼저 깨어난 나였어.", "shocked"),
        me("아무도 대답하지 않았어. 그리고 그 녹음이 아직 저 장치에 있어.", "worried"),
        wait(30), se("far_steps", 0.8), wait(40), se("mstep2", 0.5),
        me("……계단 쪽에서 발소리. 따라 올라왔어.", "worried"),
        notify("복도를 도는 그것 · 뛰면 소리를 듣고 온다"),
    ]),
], w=16, h=4, cond={"nsw": "ctrl_echo_seen"})   # v3.4: the whole south half of the room - nobody misses it

# ---------------------------------------------------------------- comms room: the puzzle
m.prop("server2", 29, 3)
m.prop("server0", 30, 3)
m.prop("desk_radio", 32, 3)
m.prop("server1", 36, 3)
m.prop("server2", 37, 3)
m.prop("speaker", 34, 1)
m.prop("cable0", 31, 7)
m.prop("cable1", 35, 8)
m.prop("chair_up", 33, 5, solid=False)
m.prop("filing", 37, 9)
m.locker("comms_locker", 36, 10)
m.light(33, 5, 90, (80, 220, 170), flicker=0.08)
m.light(36, 9, 60, (200, 120, 60), flicker=0.2)
m.examine("comms_rules", 29, 9, [doc("comms_rules")], hint="벽 안내문", img="props/board")
ROWS = [
    {"t": "02:09:40", "text": "격납실 도착했어요. 차단 패널 열었어요.", "ans": "src"},
    {"t": "02:16:08", "text": "통제실, 들립니까?", "ans": "sig"},
    {"t": "02:16:19", "text": "통제실, 들립니까?", "ans": "src"},
    {"t": "02:16:33", "text": "…통제실…", "ans": "sig"},
    {"t": "02:16:44", "text": "…통제실…", "ans": "src"},
    {"t": "02:29:10", "text": "업혀 가는 중이에요. 괜찮아요.", "ans": "src"},
    {"t": "03:12:05", "text": "통제실, 들립니까?", "ans": "sig"},
]
m.ev("comms_console", 33, 3, [
    # v3.4: the comparator waits for the session the control room opened at 03:12 (no going around the echo)
    {"img": "props/console", "trigger": "action", "priority": "same", "hint": "송수신 대조기",
     "light": {"r": 50, "color": [90, 220, 180]},
     "cmds": [se("beep", 0.5), note("송수신 대조기. 화면: «세션 대기 — 중앙 통제실 주 콘솔에서 마지막 세션을 불러오는 중…»"),
              me("통제실 쪽에서 뭔가 돌아가고 있어. 먼저 통제실을 둘러보자.", "normal")]},
    {"cond": {"sw": "ctrl_echo_seen"}, "img": "props/console", "trigger": "action", "priority": "same", "hint": "송수신 대조기",
     "light": {"r": 50, "color": [90, 220, 180]},
     "cmds": [IF({"nodoc": "comms_rules"}, [note("벽에 대조기 사용 안내문이 붙어 있다. 먼저 읽어 두는 게 좋겠다.")]),
              note("송수신 대조기. 사고 이후 호출 번호 07로 들어온 수신 일곱 건이 올라와 있다."),
              puzzle("comms", ok=[sw("ctrl_matched"), obj("ctrl_match")] + [
                  se("tune_in", 0.9), glitch(20, 0.6), wait(30),
                  note("신호로 판정된 세 건이 격리되자, 그 아래에 묻혀 있던 수신 한 건이 떠오른다. «02:12:30 — 정비 07 · 작업 보고»"),
                  {"op": "text", "who": "정비 기사 07 (녹음)", "face": "radio", "voice": "r07_report",
                   "text": "통제실, 정비 공칠. 승강기 회로 패널 정비 끝났습니다. 표식 피복이 다 삭아서 벗겨 냈고요… "
                           "노랑하고 파랑, 원래 자리에서 서로 바꿔 물렸습니다. 일지는 내일 쓸게요."},
                  doc("ctrl_report"), sw("ctrl_report"), obj("ctrl_report"),
                  me("노랑과 파랑을 바꿨어. 도면이 틀린 거야. …내일 쓰겠다던 일지는 끝내 못 썼고.", "sad"),
                  wait(40), se("radio", 1.0), glitch(14, 0.8), shake(2, 20),
                  note("대조기가 혼자 다음 기록을 재생한다. 격리한 기록 중 하나. «03:12:05»"),
                  {"op": "text", "who": "대조기 스피커", "face": "radio", "voice": "g_lobby2", "style": "danger",
                   "text": "…대답해 줘요. 제발."},
                  se("signal_lock", 1.0), sw("ctrl_alarm"), se("alarm", 0.6), ambient((40, 14, 18), 30),
                  me("소리를 키워 버렸어. 복도에 있는 그게—", "shocked"),
                  sw("ctrl_chase"), wait(2), chase(True, "listener"),
                  notify("비상 계단으로 · 막히면 사물함에 숨어 숨을 참는다"),
              ], fail=[se("alarm", 0.6), shake(3, 20), note("대조기 스피커가 오답 경보를 복도까지 울린다."),
                       me("…너무 시끄러웠어. 복도의 그게 들었어.", "shocked"),
                       chase(True, "listener"), notify("그것이 소리를 듣고 온다 · 숨거나 달린다")],
                 cancel=[], rows=ROWS, title="송수신 대조기 / 호출 번호 07", strike_var="strike_comms")]},
    {"cond": {"sw": "ctrl_matched"}, "img": "props/console", "trigger": "action", "priority": "same",
     "light": {"r": 50, "color": [200, 60, 50]},
     "cmds": [note("대조 완료. 화면에 «02:12:30 작업 보고»가 남아 있다."), doc("ctrl_report")]},
])

# ---------------------------------------------------------------- duty office (save, the lead's note)
m.save_point("save_duty", 11, 20)
m.prop("desk_pc_off", 15, 21)
m.prop("chair_up", 16, 22, solid=False)
m.prop("bed_messy", 18, 23)
m.prop("filing", 12, 20)
m.prop("plant", 10, 25)
m.prop("clock", 14, 19)
m.decal("papers0", 13, 24)
m.light(15, 22, 120, (255, 200, 140), flicker=0.03)
m.examine("duty_note", 15, 21, [doc("ctrl_duty"),
                                me("…팀장은 끝까지 대답하지 않았어. 나한테도.", "sad")], hint="당직 책임자 책상")
m.trap_pickup("duty_trap", 12, 24)

# ---------------------------------------------------------------- recording archive
for x in (24, 26, 33, 35):
    m.prop("shelf_b", x, 20)
m.prop("desk_radio", 26, 24)
m.prop("crate_stack", 36, 24)
m.prop("radio_floor", 33, 23)
m.light(30, 22, 100, (210, 120, 90), flicker=0.12)
m.light(34, 24, 50, (90, 200, 170))
m.examine("tape_index", 26, 24, [doc("tape_index"),
                                 me("…테이프마다 07이야. 전부 내 목소리야.", "worried")], hint="녹음 색인")
m.pickup("arch_battery", 36, 22, "battery", hint="배터리")
m.locker("arch_locker", 28, 25)
m.examine("radio_floor", 33, 23, [se("static", 0.5),
                                  note("바닥에 떨어진 휴대 무전기. 꺼져 있는데도, 귀를 대면 숨소리가 들린다."),
                                  me("…내 숨소리야.", "blank")], hint="떨어진 무전기")

m.save()
