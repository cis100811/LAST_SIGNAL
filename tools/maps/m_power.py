"""Power zone: maintenance corridor, maintenance room (save), fuel storage (bleed), electrical control (breakers),
generator room, distribution. First chase after the generator starts."""
from builder import *

m = MapB("power", "발전 구역", 44, 35, ambient=(26, 28, 34), bgm="power", bgs="tone_power", bgs_vol=0.9,
         card=("발전 구역", "비상 발전 설비 · 정비 통로"), default_wall="w_metal")
m.ambient_when("power_on", (84, 80, 72))

# ---------------------------------------------------------------- terrain
m.room("정비 통로", 2, 4, 4, 28, "f_grate", "w_metal")
m.room("정비실", 9, 4, 10, 7, "f_concrete", "w_concrete")
m.room("연료 보관실", 9, 14, 10, 7, "f_concrete_dark", "w_metal")
m.room("전기 제어실", 9, 24, 10, 8, "f_metal", "w_metal")
m.room("발전기실", 22, 4, 18, 17, "f_concrete_dark", "w_metal")
m.room("배전반", 22, 24, 18, 8, "f_grate", "w_block")
for (y, f) in ((7, "f_grate"), (17, "f_grate"), (27, "f_grate")):
    m.carve(6, y, 3, 1, f)
m.carve(19, 17, 3, 1, "f_concrete_dark")
m.carve(19, 28, 3, 1, "f_metal")
m.passage(31, 21, 23, "f_concrete_dark", "w_block")

# ---------------------------------------------------------------- corridor
m.ev("door_central", 4, 3, [
    {"img": "props/door_heavy", "trigger": "action", "priority": "same", "hint": "중앙 구역",
     "cmds": [IF({"sw": "power_chase"}, [sw("power_chase_end"), sw("chase_power_done"), obj("c3_escape")]),
              transfer("central", 45, 23, "down")]},
])
m.ev("arrive", 4, 5, [
    {"trigger": "auto", "priority": "below", "cond": {"nsw": "power_arrived"},
     "cmds": [sw("power_arrived"), obj("c2_enter"), wait(20),
              me("기계 기름 냄새. 아직 발전기가 식지 않은 것 같은 냄새야.", "normal"),
              me("순서대로 하자. 연료 라인의 공기를 빼고, 부하를 나누고, 그다음 시동.", "determined")]},
])
for y in (6, 14, 22, 29):
    m.light(3, y, 50, (200, 50, 40), flicker=0.25, nsw="power_on")
    m.light(3, y, 130, (240, 220, 180), sw="power_on")
m.prop("pipes_h", 2, 2)
m.prop("pipes_h", 3, 2)
m.prop("pipes_h", 5, 2)
m.prop("emergency_light", 2, 2)
m.prop("drum_red", 2, 31)
m.prop("crate", 5, 31)
m.prop("cable0", 3, 12)
m.prop("cable2", 4, 20)
m.decal("blood_trail", 2, 24, rot=90)
m.decal("footprints", 3, 10)
m.locker("cor_locker", 5, 13)
m.locker("cor_locker2", 5, 24)
m.parallel("ambience", [wait_rand(200, 520), se_rand(["mstep1", "mstep2", "mstep3", "drip1", "drip2", "metal"], 0.35)])

# ---------------------------------------------------------------- maintenance room (save)
m.save_point("save_power", 10, 4)
m.prop("desk_papers", 13, 4)
m.prop("chair_up", 14, 5, solid=False)
m.prop("shelf", 16, 8)
m.prop("locker", 18, 4)
m.prop("table_small", 10, 9)
m.prop("poster2", 15, 2)
m.light(13, 6, 120, (255, 200, 140), flicker=0.05)
m.examine("shutdown_order", 13, 4, [doc("shutdown_order"),
                                   me("차단기가 떨어진 02:16:21. …그때 내 손은 패널 안에 있었어.", "worried")],
          hint="격리 기록")
m.trap_pickup("pw_trap", 10, 9)
m.pickup("pw_bat", 17, 10, "battery", hint="배터리")

# ---------------------------------------------------------------- fuel storage (bleed)
m.prop("fuel_tank", 9, 14)
m.prop("fuel_tank", 12, 14)
m.prop("drum_yellow", 17, 14)
m.prop("drum_yellow", 18, 15)
m.prop("drum_red", 9, 20)
m.prop("pipes_h", 15, 12)
m.prop("pipes_h", 16, 12)
m.decal("puddle0", 12, 18)
m.decal("hazard", 14, 20)
m.light(13, 17, 50, (200, 60, 40), flicker=0.35, nsw="power_on")
m.light(13, 17, 120, (240, 210, 150), sw="power_on")
m.examine("fuel_hint", 12, 14, [note("탱크의 연료에서 썩은 냄새가 난다. 물이 섞였다."),
                                me("이 보관실의 연료는 쓸 수 없어. 중앙 창고의 밀봉 연료통을 써야 해.", "normal")],
          hint="연료 탱크")
m.ev("bleed", 16, 15, [
    {"img": "props/valve_red", "trigger": "action", "priority": "same", "hint": "압력 배출기",
     "cmds": [note("연료 라인 압력 배출기. 계기 바늘이 붉은 구간에 걸려 있다."),
              puzzle("bleed", ok=[sw("bled"), obj("c2_bleed"), se("valve"),
                                  me("라인의 공기가 빠졌다. 압력 안정.", "normal")],
                     title="연료 라인 압력 배출기")]},
    {"cond": {"sw": "bled"}, "img": "props/valve_blue", "trigger": "action", "priority": "same",
     "cmds": [note("압력은 안정 구간에 머물러 있다.")]},
])

# ---------------------------------------------------------------- electrical control (breakers)
m.prop("console_off", 9, 24)
m.prop("server0", 12, 24)
m.prop("server1", 13, 24)
m.prop("filing", 17, 24)
m.prop("chair_up", 10, 25, solid=False)
m.prop("cable1", 14, 28)
m.light(10, 25, 50, (100, 160, 150), flicker=0.2)
m.light(13, 28, 130, (220, 230, 240), sw="power_on")
m.ev("loads", 15, 23, [
    {"img": "props/panel_wall", "glow": "props/panel_wall_glow", "trigger": "action", "priority": "same", "offset_y": -6,
     "hint": "부하 배전반",
     "cmds": [note("비상 회선 부하 배전반. 명판: «출력 제한 6A — 냉각 보호 없이는 시동 불가»"),
              puzzle("breakers", ok=[sw("loads_ok"), obj("c2_loads"),
                                     me("냉각 보호와 연구 회선만 남겼다. 5A. 제한 안쪽이야.", "normal")],
                     title="비상 회선 부하 배전반",
                     hint="스위치를 켜고 끈 뒤 «시동 검증»을 누른다. 냉각 보호는 필수, 연구 회선도 다시 살려야 한다.")]},
    {"cond": {"sw": "loads_ok"}, "img": "props/panel_wall_on", "glow": "props/panel_wall_on_glow", "trigger": "action",
     "priority": "same", "offset_y": -6, "cmds": [note("부하 배분 완료. 냉각 보호 2A · 연구 회선 3A.")]},
])
m.examine("fuse_label", 17, 24, [doc("fuse_label")], hint="퓨즈 표찰")

# ---------------------------------------------------------------- generator room
for (x, y) in ((29, 9), (30, 9), (31, 9), (29, 10), (31, 10)):
    m.blocked(x, y)
m.ev("generator", 30, 10, [
    {"img": "props/generator", "glow": "props/generator_glow", "trigger": "action", "priority": "same",
     "hint": "발전기 제어함",
     "cmds": [
         IF({"sw": ["bled", "loads_ok"], "item": ["fuse", "fuel_can", "security_key"]}, [
             checkpoint(),
             foresee("…발전기가 돌았어. 서쪽 통로에서 그게 왔어. 남쪽 배전반 쪽으로 돌아서 정비 통로로 뛰었어.",
                     short="서쪽 통로에서 그것이 온다 · 남쪽으로 돌아 정비 통로로"),
             me("…11초 뒤의 나야. 서쪽에서 온다. 남쪽으로 돌아서 정비 통로. 기억해.", "determined"),
             note("제어함을 열고 퓨즈를 꽂는다. 밀봉 연료를 투입구에 붓는다."),
             take("fuse"), take("fuel_can"), se("metal"), wait(20),
             note("정비 열쇠를 꽂고 돌린다."), se("generator"), shake(3, 90), wait(90),
             sw("power_on"), obj("c2_start"), flash((255, 240, 200), 30), bgs("tone_power", 1.0),
             wait(60), me("…돌아간다. 비상 전원이 들어왔어.", "determined"),
             wait(30), se("static_heavy"), glitch(20, 0.7),
             pa("관찰 세션을 계속하십시오. 관찰 세션을… 계속하십시오."),
             me("연구동 방송? 누가 거기 있는 건가?", "shocked"),
             wait(30), se("mstep1"), wait(25), se("mstep2"), wait(20), se("mstep3"),
             sw("power_chase"), balloon("!"), letterbox(True),
             camera(target="hunter", frames=50), se("monster_alert"),
             note("서쪽 통로에 그것이 서 있다. 잡음으로 된 머리가 붉게 물들며 거세게 끓어오른다."),
             camera(target="player", frames=30), letterbox(False),
             me("저건…! 도망쳐야 해!", "shocked"),
             notify("Shift: 달리기 · 남쪽 배전반으로 돌아 정비 통로로 · 막히면 사물함에 숨는다"),
             chase(True, "hunter"), selfsw("A"),
         ], [
             note("비상 발전기. 제어함이 잠겨 있다."),
             IF({"nsw": "bled"}, [note("· 연료 라인에 공기가 차 있다. 연료 보관실의 압력 배출기부터.")]),
             IF({"nsw": "loads_ok"}, [note("· 부하가 정리되지 않았다. 전기 제어실의 배전반을 확인한다.")]),
             IF({"noitem": "fuse"}, [note("· 퓨즈가 없다.")]),
             IF({"noitem": "fuel_can"}, [note("· 밀봉 연료가 없다.")]),
         ])]},
    {"cond": {"sw": "power_on"}, "img": "props/generator_on", "glow": "props/generator_on_glow", "trigger": "action",
     "priority": "same", "hint": "발전기", "cmds": [note("발전기가 일정한 소리로 돌고 있다.")]},
])
m.prop("fuel_tank", 23, 4)
m.prop("drum_blue", 38, 4)
m.prop("drum_blue", 39, 5)
m.prop("crate_stack", 22, 19)
m.prop("crate", 23, 20)
m.prop("shelf_empty", 36, 18)
m.prop("console", 34, 4)
m.prop("pipes_h", 25, 2)
m.prop("pipes_h", 26, 2)
m.prop("pipes_h", 27, 2)
m.prop("pipes_h", 33, 2)
m.prop("emergency_light", 30, 2)
m.prop("sign_exit", 22, 2)
m.prop("cable0", 28, 13)
m.prop("cable1", 32, 13)
m.prop("cable2", 30, 15)
m.decal("hazard", 28, 12)
m.decal("hazard", 30, 12)
m.decal("blood0", 36, 14)
m.decal("handprint", 37, 13)
# v3.4 set dressing: walk-through only (wall fixtures, floor cables, stains) so chase routes are unchanged
m.prop("speaker", 28, 2)
m.prop("panel_wall", 35, 2)
m.prop("vent", 37, 2)
m.prop("cctv", 39, 2)
m.prop("cable0", 31, 7)
m.prop("cable2", 33, 6)
m.prop("cable1", 36, 12)
m.decal("crack", 25, 8)
m.decal("crack", 37, 9)
m.decal("puddle0", 26, 15)
m.decal("papers1", 32, 6)
m.decal("footprints", 26, 17)
m.light(30, 12, 60, (220, 60, 40), flicker=0.5, nsw="power_on")
m.light(30, 12, 220, (255, 220, 160), sw="power_on", flicker=0.03)
m.light(25, 6, 120, (255, 220, 160), sw="power_on")
m.light(37, 17, 120, (255, 220, 160), sw="power_on", flicker=0.2)
m.locker("gen_locker", 39, 10)
m.examine("gen_console", 34, 4, [se("beep", 0.5), note("회선 감시 콘솔. «연구 회선: 분리 / 냉각 보호: 대기 / B-3: 응답 없음»"),
                                 IF({"sw": "power_on"}, [note("«연구 회선: 통전 — 응답 수신 중»"), glitch(10, 0.4)])],
          hint="감시 콘솔")

# the hunter (spawns blocking the west passage once power is on)
m.ev("hunter", 21, 17, [
    {"trigger": "none"},
    {"cond": {"sw": "power_chase", "nsw": "power_chase_end"}, "sheet": "receiver", "priority": "same", "trigger": "none",
     "footstep": "mstep", "jitter": 0.06,
     "monster": {"sight": 8, "speed": 1.6, "chase_speed": 2.35, "idle": "wander", "lose_time": 260, "despawn": True,
                 "delay": 50, "track": 150}},
])

# ---------------------------------------------------------------- distribution
m.door("door_dist", 31, 23, "metal")
m.prop("pipes_h", 23, 22)
m.prop("pipes_h", 24, 22)
m.prop("pipes_h", 36, 22)
m.prop("pipes_h", 37, 22)
m.prop("server2", 24, 24)
m.prop("server0", 25, 24)
m.prop("drum_red", 39, 30)
m.prop("crate_stack", 38, 24)
m.prop("cable0", 28, 27)
m.prop("cable1", 33, 29)
m.decal("puddle1", 30, 29)
m.decal("blood3", 35, 27)
# v3.4 set dressing: a distribution room should look like one (breaker panels on the wall, cable runs)
m.prop("panel_wall", 26, 22)
m.prop("panel_wall", 28, 22)
m.prop("cctv", 38, 22)
m.prop("cable2", 29, 26)
m.prop("cable0", 26, 28)
m.decal("hazard", 30, 25)
m.decal("tape_circle", 27, 29)
m.decal("papers0", 23, 28)
m.decal("crack", 36, 26)
m.decal("crack", 25, 30)
m.light(31, 27, 50, (200, 50, 40), flicker=0.4, nsw="power_on")
m.light(31, 27, 150, (220, 230, 240), sw="power_on", flicker=0.1)
m.locker("dist_locker", 27, 24)
m.locker("dist_locker2", 35, 24)
m.examine("power_panel", 33, 23, [
    se("static", 0.5),
    me("비상 전원은 별도다. 정비 열쇠로 제어함을 열고 연료와 퓨즈를 넣으면 된다.", "normal"),
    me("통제팀은 무엇을 막으려고 회선을 분리했을까. 발전기실부터 확인하자.", "worried")], hint="연구 회선 배전반",
          img="props/panel_wall")

m.save()
