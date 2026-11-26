"""Opening cutscene (v2.7): the night it happened.

02:15  central control room. Coil output in B-3 keeps climbing; maintenance tech 07 is down there to cut its line.
02:16  07's call reaches the control room 11 seconds before he makes it. The coil overloads, the breaker trips,
       the exits lock. 07 has his hands in the panel.
02:16  B-3 containment: 07 on the floor, his handset already playing the warning he has not said yet.
"""
from builder import *

m = MapB("control", "중앙 통제실", 34, 15, ambient=(70, 82, 96), bgm=None, bgs="opening_normal", bgs_vol=0.8,
         default_wall="w_lab")
m.skip_to("central", 24, 27, 8)

m.room("중앙 통제실", 2, 3, 16, 9, "f_lab_dark", "w_lab", region=False)
m.room("격납실", 21, 3, 12, 9, "f_core", "w_core", region=False)

# control room dressing
m.prop("console_wide", 2, 3)
m.prop("console_wide", 6, 3)
m.prop("console_wide", 10, 3)
m.prop("server0", 14, 3)
m.prop("server1", 15, 3)
m.prop("window_obs", 4, 1)
m.prop("window_obs", 8, 1)
m.prop("speaker", 12, 1)
m.prop("clock", 14, 1)
m.prop("desk_papers", 3, 9)
m.prop("table_small", 12, 9)
m.prop("cooler", 17, 9)
m.prop("emergency_light", 2, 1)
m.decal("papers1", 9, 7)
m.light(5, 5, 110, (120, 200, 210))
m.light(11, 5, 110, (120, 200, 210))
m.light(9, 8, 140, (230, 236, 240), flicker=0.02)
m.door("exit_door", 16, 2, "heavy")

# B-3 containment: the line panel 07 is working on, the coil behind him
m.ev("b3_panel", 23, 2, [{"img": "props/panel_wall", "glow": "props/panel_wall_glow", "trigger": "none",
                          "priority": "same", "offset_y": -6}])
for (x, y) in ((26, 5), (27, 5), (28, 5), (26, 6), (28, 6)):
    m.blocked(x, y)
m.ev("b3_core", 27, 6, [
    {"img": "props/core", "glow": "props/core_glow", "trigger": "none", "priority": "same",
     "light": {"r": 90, "color": [120, 200, 220], "flicker": 0.2, "dy": -40}},
    {"cond": {"sw": "op_coil"}, "img": "props/core", "glow": "props/core_glow", "trigger": "none", "priority": "same",
     "light": {"r": 170, "color": [230, 50, 34], "flicker": 0.45, "dy": -40}},
])
m.prop("pod", 31, 4)
m.prop("pod", 22, 8)
m.prop("console_red", 30, 9)
m.prop("cable0", 24, 6)
m.prop("cable1", 25, 8)
m.prop("cable2", 29, 8)
m.prop("emergency_light", 31, 1)
m.decal("hazard", 23, 5)
m.light(23, 3, 60, (255, 210, 150), flicker=0.6, sw="op_spark")
m.light(31, 3, 50, (200, 50, 40), flicker=0.4)

NPC = lambda eid, x, y, sheet_, d: m.ev(eid, x, y, [{"sheet": sheet_, "dir": d, "priority": "same", "trigger": "none",
                                                     "move": {"type": "fixed", "speed": 2.6}}])
NPC("ctl_a", 4, 5, "controller", "up")      # 운용 담당
NPC("ctl_b", 8, 5, "controller", "up")      # 계측 담당
NPC("ctl_c", 12, 5, "controller", "up")     # 통신 담당
NPC("lead", 9, 10, "guard", "up")           # 당직 책임자
NPC("staff", 15, 9, "researcher", "left")   # 대피 중인 직원

C = lambda who, text, v, face="controller_normal", **kw: say(who, text, face=face, voice=v, **kw)
MEAS, LEAD, COMM = "통제실 · 계측 담당", "통제실 · 당직 책임자", "통제실 · 통신 담당"
R07 = "정비 기사 07 (무전)"

m.auto("opening", [
    letterbox(True, wait_=False), player_visible(False), camera(9, 7, frames=1), fade_in(80),
    card("02:15:41", "중앙 통제실 · 야간 근무"), wait(120),
    # ---- the coil is climbing; 07 is down there to cut its line
    se("beep", 0.5), face("ctl_b", "down"), balloon("!", target="ctl_b"),
    C(MEAS, "B-3 코일 출력, 또 올라가요.", "o_rising", "controller_worried"),
    move("lead", ["up", "up", "up", "turn_up"]),
    C(LEAD, "얼마나?", "b_howmuch", "controller_determined"),
    C(MEAS, "10분 만에 두 배예요. 허용치 거의 다 왔어요.", "o_double", "controller_worried"),
    face("lead", "right"),
    C(LEAD, "07 불러 봐.", "o_call07", "controller_determined"),
    C(COMM, "07, 통제실. 지금 어디예요?", "o_comms_call"),
    se("radio", 0.5),
    radio("격납실 도착했어요. 차단 패널 열었어요.", "o_07_where", who=R07),
    C(LEAD, "회선 끊는 대로 바로 보고해. 다른 건 건드리지 말고.", "o_lead_order", "controller_determined"),
    radio("알겠습니다. 금방 끝나요.", "o_07_ok", who=R07),
    bgs("opening_unsettling", 0.85), wait(40),
    # ---- the call that arrives before it is made
    card("02:16:08", ""), wait(30),
    se("static", 0.6), glitch(8, 0.3),
    radio("통제실, 들립니까?", "p_hear", who=R07),
    C(COMM, "네, 들려요. 말씀하세요.", "o_comms_yes"),
    wait(80), balloon("...", target="ctl_c"),
    C(COMM, "07? 응답이 없어요.", "o_comms_no", "controller_worried"),
    se("beep", 0.6), note("통신 콘솔: «02:16:08 수신 — 정비 07» · 송신 기록 없음"),
    C(COMM, "이상한데요. 방금 무전, 송신 기록이 없어요. 수신 기록만 있어요.", "o_comms_log", "controller_worried"),
    face("lead", "up"),
    C(LEAD, "무슨 소리야. 다 같이 들었잖아.", "o_lead_what", "controller_determined"),
    wait(60), se("static", 0.6),
    radio("통제실, 들립니까?", "p_hear", who=R07),
    se("beep", 0.6), note("통신 콘솔: «02:16:19 송신 — 정비 07»"),
    face("ctl_a", "right"), face("ctl_b", "right"), balloon("!", target="ctl_b"),
    C(MEAS, "방금이랑 똑같아요. 숨소리까지.", "o_same", "controller_worried"),
    C(COMM, "11초요. 수신이 송신보다 11초 먼저 들어왔어요.", "o_eleven", "controller_worried"),
    balloon("!", target="lead"),
    C(LEAD, "07! 당장 손 놓고 올라와!", "o_lead_out", "controller_determined", style="danger"),
    # ---- overload: breaker trips, the building locks itself
    se("rumble_heavy"), shake(5, 50), se("spark"), flash((255, 255, 255), 10),
    face("ctl_a", "down"), face("ctl_b", "down"), face("ctl_c", "down"),
    C(MEAS, "코일 출력, 한계치 넘었어요!", "o_over", "controller_worried", style="danger"),
    se("flicker"), ambient((14, 14, 20), 4), wait(14), ambient((70, 82, 96), 6), wait(10),
    ambient((10, 10, 14), 3), wait(30),
    se("alarm", 0.8), bgs("opening_warning", 0.9), sw("op_alarm"), tint((150, 0, 0, 60), 20),
    ambient((90, 30, 30), 20),
    pa("경고.", "pa_warning"),
    pa("시설 내부 비상 상황이 감지되었습니다.", "pa_emergency"),
    pa("모든 인원은 지정된 대피 구역으로 이동하십시오.", "pa_evacuate"),
    bgs("opening_chaos", 1.0),
    # everyone runs for the fire door, each in a separate lane so nobody blocks anybody; the lead goes last
    move("staff", ["speed:4", "right", "up", "up", "up", "up", "up", "up", "turn_up"], wait_=False),
    move("ctl_c", ["speed:4", "wait:14", "turn_right", "wait:6", "up", "right", "right", "right", "right", "right", "turn_left"], wait_=False),
    move("lead", ["speed:4", "wait:6", "right", "right", "right", "right", "right", "right", "right", "up", "up", "turn_up"], wait_=False),
    move("ctl_b", ["speed:4", "wait:24", "turn_down", "wait:8", "down", "right", "right", "right", "right", "right", "right", "up", "turn_up"], wait_=False),
    move("ctl_a", ["speed:4", "wait:38", "turn_down", "wait:6", "down", "down", "right", "right", "right", "right", "right", "right", "right", "right", "right", "up", "up", "turn_up"], wait_=True),
    se("door_locked"), wait(10), se("door_locked"), balloon("anger", target="staff"), shake(2, 20),
    say("대피 중인 직원", "왜 안 열려!", voice="staff_door", style="danger"),
    face("lead", "left"),
    C(LEAD, "주전원이 나가서 잠긴 거야. 수동 개방 키 가져와!", "o_lead_power", "controller_determined"),
    face("lead", "down"), wait(20),
    C(LEAD, "07, 응답해. 07!", "o_lead_07", "controller_worried"),
    se("static_heavy", 0.5), wait(40),
    fade_out(40), tint((0, 0, 0, 0), 0), sw("op_alarm", False), bgs(None), wait(30),
    # ---- 02:16:24, B-3 containment: 07
    set_pos("player", 23, 4, "up"), player_visible(True), camera(target="player", frames=1),
    ambient((12, 12, 18), 1), sw("op_spark"),
    fade_in(30), card("02:16:24", "지하 B-3 · 격납실 · 정비 기사 07"),
    se("spark"), flash((255, 236, 190), 6), shake(2, 12), wait(40), se("spark", 0.5), wait(40),
    balloon("..."),
    se("static", 0.6),
    radio("07, 응답해. 07!", "o_lead_07_r", who="당직 책임자 (무전)"),
    me("…통제실…", "hurt", voice="o_07_hurt"),
    note("손끝이 타는 듯이 저리다. 몸이 말을 듣지 않는다. 열어 둔 패널 안에서 아직 불꽃이 튄다."),
    sw("op_coil"), se("core", 0.7), glitch(16, 0.6), face("player", "right"),
    note("격납실 안쪽에서 코일이 붉게 맥동한다. 무전기에 잡음이 차오른다."),
    se("static_heavy", 0.6),
    radio("듣고 있다면…", "last_listen", who="무전기"),
    note("내 목소리다. 나는 아직 아무 말도 하지 않았다."),
    radio("전력을… 비상 발전기를…", "last_power", who="무전기"),
    balloon("!"),
    radio("그리고 절대로…", "last_never", who="무전기"),
    se("stinger"), flash((160, 0, 0), 18), glitch(30, 1.4), wait(12),
    fade_out(6), letterbox(False, wait_=False), sw("op_spark", False), wait(40),
    # ---- six hours later
    card("여섯 시간 후", ""), bgs("opening_wakeup", 0.8), wait(150),
    sw("opening_done"),
    transfer("central", 24, 27, "up", fade="none", se_=None),
], cond={"nsw": "opening_done"})

m.save()
