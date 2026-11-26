"""Research wing: lab, observation (broadcast), server room (line isolation), secure lab (signal verification),
experiment room, archive (drive + medical card)."""
from builder import *

m = MapB("research", "연구동", 46, 32, ambient=(50, 58, 66), bgm="research", bgs="tone_research", bgs_vol=0.9,
         card=("연구동", "관찰 · 수신 연구 구역"), default_wall="w_lab")
m.ambient_when("research_isolated", (18, 20, 26))

# ---------------------------------------------------------------- terrain
m.room("연구실", 2, 3, 10, 7, "f_lab", "w_lab")
m.room("서버실", 20, 3, 10, 7, "f_metal", "w_metal")
m.room("보안 연구실", 34, 3, 10, 7, "f_lab_dark", "w_lab")
m.room("연구동 복도", 2, 13, 42, 3, "f_lab", "w_lab")
m.room("관찰실", 2, 19, 10, 8, "f_lab_dark", "w_lab")
m.room("연구동 입구", 14, 19, 8, 10, "f_checker", "w_lab")
m.room("실험실", 25, 19, 7, 8, "f_med", "w_med")
m.room("자료실", 35, 19, 9, 8, "f_carpet", "w_office")
for x in (6, 24, 38):
    m.passage(x, 10, 12, "f_lab")
for x in (16, 17, 18, 19):
    m.passage(x, 16, 18, "f_checker")
m.passage(6, 16, 18, "f_lab")
m.passage(28, 16, 18, "f_med", "w_med")
m.passage(39, 16, 18, "f_carpet", "w_office")

# ---------------------------------------------------------------- entrance
m.ev("door_central", 14, 18, [
    {"img": "props/door_lab", "trigger": "action", "priority": "same", "hint": "중앙 구역",
     "cmds": [transfer("central", 49, 16, "down")]},
])
m.auto("arrive", [
    sw("research_entered"), wait(20),
    chapter("제3장", "살아난 연구 회선", "연구동", recap=['무전기는 11초 뒤의 내 목소리를 먼저 받는다.', '머리 대신 잡음이 끓는 그것이 07의 작업복을 입고 돌아다닌다.']),
    me("연구동은 전원이 살아 있다. 형광등 소리가 귀에 거슬려.", "normal"),
    se("static", 0.7), pa("관찰 세션을 계속하십시오."),
    me("방송은 관찰실 쪽에서 나오는 것 같아.", "worried"),
], cond={"nsw": "research_entered"})
m.prop("plant", 14, 25)
m.prop("plant", 21, 19)
m.prop("sofa", 15, 27)
m.prop("table_small", 19, 27)
m.prop("board", 20, 17)
m.prop("sign_exit", 15, 17)
m.decal("papers0", 18, 23)
m.decal("blood2", 20, 25)
m.light(17, 23, 150, (220, 236, 240), nsw="research_isolated", flicker=0.04)
m.save_point("save_research", 21, 21)
m.examine("res_board", 20, 18, [note("층 안내도. «연구실 · 서버실 · 보안 연구실 / 관찰실 · 실험실 · 자료실»"),
                                note("누군가 «자료실» 위에 빨간 펜으로 동그라미를 쳐 놓았다.")], hint="안내도")

# broadcast reminders
m.parallel("pa_loop", [wait_rand(1500, 2400), se("static", 0.4), notify("방송: …관찰 세션을 계속하십시오…")],
           cond={"nsw": "research_isolated"})

# ---------------------------------------------------------------- corridor
for x in (5, 13, 21, 29, 37):
    m.light(x, 14, 130, (220, 236, 240), nsw="research_isolated", flicker=0.06 if x == 21 else 0)
    m.light(x, 14, 40, (190, 40, 30), sw="research_isolated", flicker=0.2)
m.prop("emergency_light", 10, 11)
m.prop("poster0", 15, 11)
m.prop("vent", 18, 12)
m.prop("poster2", 31, 11)
m.prop("cctv", 20, 11)
m.prop("extinguisher", 33, 11)
m.prop("cooler", 43, 13)
m.decal("footprints", 26, 14)
m.decal("papers2", 33, 14)
m.locker("cor_locker", 12, 13)
m.locker("cor_locker2", 31, 13)
m.door("door_lab", 6, 12, "lab")
m.door("door_srv", 24, 12, "metal")
m.door("door_sec", 38, 12, "security")
m.door("door_obs", 6, 18, "lab")
m.door("door_exp", 28, 18, "med")

# corridor stalker (after the broadcast was checked)
m.ev("stalker", 26, 14, [
    {"trigger": "none"},
    {"cond": {"sw": "c3_heard"}, "sheet": "receiver", "priority": "same", "trigger": "none", "footstep": "mstep",
     "jitter": 0.05,
     "monster": {"sight": 5, "speed": 1.3, "chase_speed": 2.45, "idle": "route", "lose_time": 280,
                 # paces the middle of the corridor; the east doors (security, archive) stay clear unless it hunts
                 # and every round it crawls into the duct above the west end for a while (a window to slip by)
                 "route": ["left"] * 8 + ["wait:50", "turn_up", "wait:30", "se:metal", "through:on", "hide", "wait:480",
                                          "show", "through:off", "se:metal", "turn_right", "wait:30"]
                          + ["right"] * 16 + ["wait:60", "turn_down", "wait:30"] + ["left"] * 8 + ["wait:40"]}},
    {"cond": {"sw": "c3_done"}, "trigger": "none"},
])

# ---------------------------------------------------------------- laboratory
m.prop("lab_table0", 2, 4)
m.prop("lab_table1", 6, 4)
m.prop("lab_table0", 2, 8)
m.prop("shelf", 9, 8)
m.prop("filing", 11, 3)
m.prop("tank", 10, 4)
m.prop("window_obs", 4, 1)
m.decal("papers1", 5, 7)
m.decal("crack", 8, 6)
m.light(6, 6, 120, (210, 236, 236), nsw="research_isolated")
m.light(10, 4, 50, (60, 200, 140))
m.examine("lab_warning", 6, 4, [doc("lab_warning"), obj("ev_lab_warning"),
                                me("다음 질문을… 먼저 재생했다고?", "shocked")], hint="관찰 로그")
m.pickup("lab_bat", 8, 9, "battery", hint="배터리")

# ---------------------------------------------------------------- server room (isolation switch)
for x in range(20, 30, 2):
    m.prop(f"server{x % 3}", x, 3)
m.prop("server1", 20, 8)
m.prop("server2", 21, 8)
m.prop("console", 26, 8)
m.prop("cable0", 23, 6)
m.prop("cable1", 26, 5)
m.light(25, 6, 110, (120, 180, 220), nsw="research_isolated")
m.ev("isolate", 29, 7, [
    {"img": "props/panel_wall_on", "glow": "props/panel_wall_on_glow", "trigger": "action", "priority": "same",
     "hint": "연구 회선 격리 스위치",
     "cmds": [note("연구 회선 격리 스위치. 내리면 연구동 주회선이 0V가 된다. 조명과 자동문도 꺼진다."),
              choice(["회선을 격리한다", "그대로 둔다"], [
                  se("switch"), shake(2, 20), sw("research_isolated"), se("generator", 0.3),
                  note("주회선 전압이 0으로 떨어졌다. 비상등만 남았다."),
                  me("방송이 멎었어. 그런데… 독립 수신기는 별도 전원이라고 했지.", "worried"),
                  IF({"sw": "arch_foreseen", "nsw": "dev_research"}, [
                      sw("dev_research"), var("dev", 1, "+"), se("static_heavy", 0.7), glitch(24, 0.8),
                      radio("…지지직… 문을… 열었… 아니… 기록과… 다르…", who="무전 · 11초 뒤의 나"),
                      me("무전이 엉켰어. 내가 예고와 다르게 움직이니까, 신호가 나를 못 따라와.", "shocked"),
                      notify("기록 이탈 — 예고와 다르게 움직였다", "radio")])], [], cancel=1)]},
    {"cond": {"sw": "research_isolated"}, "img": "props/panel_wall", "glow": "props/panel_wall_glow",
     "trigger": "action", "priority": "same",
     "cmds": [note("연구 회선: 격리. 자료실 자동문은 수동으로 열어야 한다."),
              choice(["다시 통전한다", "그대로 둔다"], [se("switch"), sw("research_isolated", False)], [], cancel=1)]},
])
m.ev("srv_bc", 26, 8, [
    {"trigger": "action", "priority": "below", "hint": "서버실 방송기",
     "cmds": [se("beep"), note("서버실 지정 방송기. 송출 원본: «관찰실 단말 07»."),
              me("07…? 내 호출 번호랑 같아.", "shocked")]},
])

# ---------------------------------------------------------------- secure lab (signal verification)
m.prop("console_wide", 35, 3)
m.prop("desk_papers", 40, 6)
m.prop("chair_up", 41, 7, solid=False)
m.prop("server0", 43, 3)
m.prop("filing", 34, 8)
m.prop("cable2", 37, 7)
m.light(37, 5, 90, (120, 220, 190))
m.light(40, 7, 110, (220, 236, 240), nsw="research_isolated")
m.ev("receiver_term", 36, 3, [
    {"trigger": "action", "priority": "below", "hint": "독립 수신기",
     "cmds": [IF({"nodoc": "lab_schedule"}, [doc("lab_schedule")]),
              note("독립 수신기 / 현장 검증 단말. 별도 전원으로 동작한다."),
              puzzle("signal", ok=[sw("c3_verified"), obj("c3_verify"), wait(20), glitch(20, 0.8),
                                   doc("reversal_log"), obj("ev_reversal"),
                                   me("수신 02:16:08, 발신 02:16:19. 내가 말하기 11초 전에… 이미 내 목소리가 들어와 있었어.", "shocked"),
                                   doc("lead_theory"),
                                   me("…나는 악보를 따라 연주되는 소리야. 07이 끝내 말하지 못한 11초를, 11초 늦게 따라가고 있어.", "blank"),
                                   me("그래도 예고와 다르게 움직이면 신호가 흔들린다고 했어. 그럼 나는… 녹음이 아닐 수 있어.", "determined"),
                                   me("원본은 자료실 기록 드라이브에 있다고 했지.", "determined")],
                     title="독립 수신기 / 현장 검증 단말", ok_text="파형 일치 · 수신 선행 11초")]},
    {"cond": {"sw": "c3_verified"}, "trigger": "action", "priority": "below",
     "cmds": [note("화면에 두 파형이 겹쳐 있다. 수신 선행 11초.")]},
])
m.examine("sec_desk", 40, 6, [note("책상 위에 녹음기가 놓여 있다. 재생 버튼을 누른다."), se("static"),
                              radio("…통제실, 들립니까?", who="녹음기"),
                              note("내 목소리다. 그런데 나는 이걸 녹음한 기억이 없다.")], hint="녹음기")

# ---------------------------------------------------------------- observation (broadcast)
m.prop("obs_chair", 6, 22)
m.prop("console", 2, 19)
m.prop("terminal", 10, 19)
m.prop("window_obs", 3, 17)
m.prop("speaker", 9, 17)
m.prop("cable0", 5, 24)
m.prop("cable1", 7, 23)
m.decal("tape_circle", 6, 22)
m.light(6, 22, 90, (230, 240, 240), flicker=0.15, nsw="research_isolated")
m.light(10, 20, 50, (90, 220, 170))
m.examine("obs_bc", 10, 19, [
    se("static", 0.8), pa("관찰 세션을 계속하십시오. 관찰 세션을… 계속하십시오."),
    note("관찰실 방송 단말. 송출 버튼이 눌린 채 고정되어 있다. 마이크 앞에는 아무도 없다."),
    me("누가 지금 대답하는 걸까. 독립 기록과 실제 회선 반응을 비교해 봐야 해.", "worried"),
    note("화면 구석: «독립 수신기 — 보안 연구실»"),
    obj("c3_broadcast"), sw("c3_heard"),
    se("mstep2", 0.6), wait(30), me("…복도에서 무슨 소리가.", "shocked")], hint="방송 단말")
m.ev("ghost", 6, 24, [
    {"trigger": "none"},
    {"cond": {"sw": "ghost_obs_on", "nsw": "ghost_obs_off"}, "sheet": "ghost_researcher", "priority": "same",
     "through": True, "dir": "up", "jitter": 0.2, "opacity": 180},
])
m.touch("ghost_scene", 6, 20, [
    sw("ghost_obs_on"), se("whisper", 0.8), glitch(10, 0.4), wait(30),
    say("연구원", "…다음 질문을 준비했어요. 그런데 수신기가 먼저 말해 버려요.", face="researcher_worried",
        style="danger"),
    say("연구원", "제 목소리로요. 제가 아직 하지 않은 말을.", face="researcher_sad", style="danger"),
    balloon("!"), me("거기 누구…!", "shocked"),
    glitch(16, 0.8), sw("ghost_obs_off"), se("static_heavy", 0.6),
    me("…사라졌어. 환각인가.", "worried"),
], cond={"sw": "c3_broadcast"}, w=3)

# ---------------------------------------------------------------- experiment room
m.prop("pod", 25, 20)
m.prop("pod_broken", 29, 20)
m.prop("tank", 31, 19)
m.prop("op_table", 26, 24)
m.prop("iv_stand", 30, 24)
m.prop("cable2", 28, 22)
m.decal("blood_trail", 26, 22)
m.decal("blood1", 29, 23)
m.decal("handprint", 31, 25)
m.light(27, 21, 80, (60, 200, 150))
m.light(28, 24, 100, (230, 240, 240), flicker=0.4, nsw="research_isolated")
m.examine("experiment", 26, 24, [doc("experiment_report"),
                                 me("관측 장치와 복도의 형체… 같은 주기의 금속음.", "worried")], hint="실험 기록")
m.examine("pod_broken_ex", 29, 20, [note("깨진 관측 캡슐. 안쪽 유리에 손자국이 가득하다. 안에서 밖으로 밀어낸 자국이다.")],
          hint="깨진 캡슐")
m.trap_pickup("exp_trap", 31, 26)

# ---------------------------------------------------------------- archive
ARCH_OPEN = [selfsw("A")]
m.ev("door_arch", 39, 18, [
    {"img": "props/door_lab", "trigger": "action", "priority": "same", "hint": "자료실",
     "cmds": [IF({"nsw": "c3_verified"},
                 [se("door_locked"), note("자료실 자동문. «검증 절차 완료 후 개방»"),
                  me("먼저 호출을 검증해야 열리는 것 같아.", "normal")],
                 [IF({"sw": "research_isolated"},
                     [se("door_unlock"), note("회선이 격리되어 자동문이 풀려 있다. 손으로 조용히 밀어 연다."), se("door_open", 0.4)] + ARCH_OPEN,
                     [note("자동문이 통전 중이다. 열면 경보음이 울릴 것 같다."),
                      IF({"nsw": "arch_foreseen"}, [
                          foresee("…문을 그대로 열었어. 경보가 울렸고, 복도 동쪽 끝에서 그게 왔어.",
                                  short="문을 열면 경보 · 동쪽 끝에서 그것이 온다"),
                          sw("arch_foreseen"),
                          me("예고대로라면 문을 열자마자 놈이 와. …예고와 다르게 할 수도 있어. 서버실에서 회선을 끊으면.", "worried")]),
                      choice(["그대로 연다 (예고대로)", "그만둔다 (서버실에서 회선을 격리할 수 있다)"], [
                          se("door_open"), se("alarm", 0.7), shake(2, 20),
                          note("경보음이 복도를 따라 울려 퍼진다."), sw("arch_alarm")] + ARCH_OPEN, [], cancel=1)])])]},
    {"cond": {"self": "A"}, "img": "props/door_lab_open", "trigger": "none", "priority": "below", "through": True},
])
m.prop("shelf", 35, 19)
m.prop("shelf_b", 37, 19)
m.prop("shelf", 41, 19)
m.prop("shelf_b", 35, 23)
m.prop("filing", 43, 23)
m.prop("desk_pc", 39, 24)
m.prop("chair_up", 40, 25, solid=False)
m.decal("papers0", 37, 22)
m.decal("papers2", 42, 26)
m.light(39, 22, 120, (240, 220, 180), nsw="research_isolated", flicker=0.05)
m.ev("archive_unit", 39, 24, [
    {"trigger": "action", "priority": "below", "hint": "원본 기록 장치",
     "cmds": [IF({"sw": "arch_alarm"}, [checkpoint()]),
              se("beep"), note("원본 기록 장치 / 인계함. 드라이브와 카드 한 장이 함께 봉인되어 있다."),
              give("archive_drive"), obj("ev_drive"), give("medical_card"), doc("log_basement"), obj("c3_drive"),
              sw("c3_done"),
              me("의료동 출입 카드… 그리고 B-3로 내려가는 릴레이는 의료동에 있다.", "determined"),
              IF({"sw": "arch_alarm"}, [
                  se("monster_alert"), sw("arch_hunter"), letterbox(True), wait(10),
                  camera(target="arch_hunter", frames=50),
                  note("경보를 따라 복도 동쪽 끝에 그것이 나타났다."),
                  camera(target="player", frames=30), letterbox(False),
                  balloon("!"), me("…온다! 놈이 문 앞에 닿기 전에 서쪽으로!", "shocked"),
                  notify("Shift: 달리기 · 복도 서쪽으로 · 막히면 사물함에 숨는다"),
                  chase(True, "arch_hunter")]),
              selfsw("A")]},
    {"cond": {"self": "A"}, "trigger": "action", "priority": "below", "cmds": [note("인계함은 비어 있다.")]},
])
m.ev("arch_hunter", 43, 14, [
    {"trigger": "none"},
    {"cond": {"sw": "arch_hunter"}, "sheet": "receiver", "priority": "same", "trigger": "none", "footstep": "mstep",
     "dir": "left",
     "monster": {"sight": 9, "speed": 1.6, "chase_speed": 2.4, "idle": "wander", "lose_time": 240, "despawn": True,
                 "delay": 120, "track": 150}},
])
m.locker("arch_locker", 43, 19)
# every room you have to visit has somewhere to hide
m.locker("srv_locker", 29, 3)
m.locker("sec_locker", 42, 3)
m.locker("exp_locker", 25, 19)
m.locker("lab_locker", 10, 3)
m.locker("obs_locker", 3, 19)

m.save()
