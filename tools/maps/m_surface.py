"""Surface (epilogue): the emergency exit building and the parking lot. One staging per ending."""
from builder import *

m = MapB("surface", "지상 · 비상 출구", 26, 16, ambient=(150, 130, 120), bgm=None, bgs=None, default_wall="w_block")
m.ambient_when("ending_escape", (190, 150, 130))
m.ambient_when("ending_shutdown", (118, 120, 132))
m.ambient_when("ending_witness", (210, 205, 190))

m.room(None, 1, 5, 24, 10, "f_outdoor", "w_block", region=False)
m.ev("exit", 7, 4, [{"img": "props/door_heavy_open", "trigger": "none", "priority": "below"}])
m.prop("sign_exit", 8, 2)
m.prop("emergency_light", 5, 2)
m.prop("drum_blue", 2, 5)
m.prop("crate_stack", 1, 6)
m.prop("crate", 22, 5)
for x in (10, 14, 18, 22):
    m.decal("hazard", x - 1, 9, dx=0)
m.decal("puddle1", 12, 11)
m.decal("crack", 17, 12)
m.light(7, 6, 90, (255, 220, 170))

m.ev("officer", 18, 9, [
    {"trigger": "none"},
    {"cond": {"sw": "ending_witness"}, "sheet": "guard", "dir": "left", "priority": "same", "trigger": "none"},
])
m.ev("officer2", 20, 10, [
    {"trigger": "none"},
    {"cond": {"sw": "ending_witness"}, "sheet": "controller", "dir": "left", "priority": "same", "trigger": "none"},
])

m.auto("ep_escape", [
    letterbox(True, wait_=False), bgs("amb_escape", 0.8), bgm("ending_escape", 2000), fade_in(120), wait(30),
    move("player", ["down", "down", "right", "right", "down", "right", "right", "right", "wait:40"]),
    note("새벽 공기가 폐로 들어온다. 처음으로 숨을 쉬는 것 같다."),
    move("player", ["right", "right", "turn_down", "wait:60"]),
    IF({"var": ["dev", ">=", 2]}, [
        me("…통제실, 들립니까?", "closed", voice="p_hear"),
        wait(90), se("static", 0.5), balloon("!"),
        note("한참 뒤에야, 허리춤의 무전기가 같은 문장을 따라 한다."),
        say("무전기", "…통제실, 들립니까?", face="radio"),
        me("…이번엔 내가 먼저였어.", "sad"),
    ], [
        se("static", 0.5), balloon("!"), wait(20),
        note("허리춤의 무전기가 짧게 울린다."),
        say("무전기", "통제실, 들립니까?", face="radio", voice="p_hear"),
        me("…나는 아직 아무 말도 하지 않았어.", "blank"),
    ]),
    wait(40), fade_out(120), wait(30),
    ending("escape"),
], cond={"sw": "ending_escape", "nsw": "ep_done"})

m.auto("ep_shutdown", [
    letterbox(True, wait_=False), bgs("amb_shutdown", 0.8), bgm("ending_shutdown", 2000), fade_in(120), wait(30),
    move("player", ["down", "down", "right", "right", "wait:40"]),
    note("잿빛 아침. 바람 소리 말고는 아무것도 들리지 않는다."),
    note("무전기를 켠다. 잡음조차 없다."),
    move("player", ["right", "right", "down"]),
    opacity("player", 150, 90),
    me("…가벼워.", "closed"),
    move("player", ["right", "right", "right"], wait_=False), opacity("player", 0, 200),
    wait(60), fade_out(150), wait(30),
    ending("shutdown"),
], cond={"sw": "ending_shutdown", "nsw": "ep_done"})

m.auto("ep_witness", [
    letterbox(True, wait_=False), bgs("amb_witness", 0.8), bgm("ending_witness", 2000), fade_in(120), wait(30),
    move("player", ["down", "down", "right", "right", "right", "right", "right", "right", "wait:30"]),
    face("officer", "left"), balloon("!", target="officer"),
    say("조사원", "LAST SIGNAL 수신 기록, 방금 확인했습니다. …당신이 정비 기사 07입니까?", face="controller_normal"),
    wait(40), balloon("..."),
    me("…07의 마지막 11초요. 그 사람이 끝내 하지 못한 말을, 제가 대신 했어요.", "sad"),
    say("조사원", "무슨 말씀이신지…", face="controller_worried"),
    me("녹음을 들어 보세요. 대답 전에 11초 동안 아무 소리도 없을 거예요.", "closed"),
    opacity("player", 0, 180), wait(40),
    balloon("!", target="officer"), say("조사원", "…방금 여기 누가 서 있지 않았나?", face="controller_worried"),
    wait(60), fade_out(120), wait(30),
    ending("witness"),
], cond={"sw": "ending_witness", "nsw": "ep_done"})

m.save()
