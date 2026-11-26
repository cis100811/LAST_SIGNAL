"""Final zone: core antechamber (save), signal core (ending choice), emergency exit lock."""
from builder import *

m = MapB("final", "최종 구역", 30, 26, ambient=(36, 32, 42), bgm="core", bgs="tone_final", bgs_vol=1.0,
         card=("최종 구역", "신호 핵심"), default_wall="w_core")

m.room("핵심 전실", 3, 15, 10, 8, "f_core", "w_core")
m.room("신호 핵심", 3, 3, 24, 9, "f_core", "w_core")
m.room("비상 출구", 17, 15, 10, 8, "f_metal", "w_metal")
m.passage(7, 12, 14, "f_core")
m.carve(13, 18, 4, 1, "f_core")

# ---------------------------------------------------------------- antechamber
m.auto("arrive", [
    sw("final_entered"), wait(30),
    chapter("제10장", "마지막 신호", "최종 구역", recap=['11초 앞의 나를 따라 여기까지 왔다.', '이제 정해야 한다. 신호를 남길지, 끊을지, 세상에 알릴지.']),
    me("여기가 끝이야. 신호가 시작된 곳.", "determined"),
], cond={"nsw": "final_entered"})
m.save_point("save_final", 4, 15)
m.prop("server0", 11, 15)
m.prop("server1", 12, 15)
m.prop("cable0", 6, 18)
m.prop("cable2", 9, 20)
m.light(8, 18, 90, (200, 60, 50), flicker=0.2)
m.light(5, 16, 50, (90, 200, 170))
m.door("door_core", 7, 14, "heavy")
m.ev("back", 7, 22, [
    {"trigger": "touch", "priority": "below", "cmds": [note("돌아갈 길은 닫혔다. 앞으로 갈 수밖에 없다.")]},
])

# ---------------------------------------------------------------- emergency exit lock
m.prop("console_off", 18, 15)
m.prop("crate", 26, 21)
m.prop("drum_red", 17, 21)
m.prop("emergency_light", 22, 13)
# v3.4 set dressing: decals only - this room is the escape run
m.decal("crack", 18, 19)
m.decal("puddle0", 23, 20)
m.decal("footprints", 19, 18)
m.decal("papers1", 25, 18)
m.light(22, 18, 90, (200, 70, 50), flicker=0.3)
m.examine("protocol", 18, 15, [doc("transmission_protocol")], hint="외부 전송 절차")
m.examine("exit_door", 22, 14, [note("비상 출구. 기계식 잠금은 핵심 제어 콘솔의 선택에 따라 풀린다.")],
          hint="비상 출구", img="props/door_heavy")
m.examine("send_term", 25, 15, [
    note("외부 전송 단말. 슬롯 네 개: 연구 기록 두 개, 의료 기록 하나, 원본 드라이브."),
    IF({"doc": ["lab_warning", "reversal_log", "patient_zero"], "item": "archive_drive"},
       [me("필요한 기록은 모두 있어. 콘솔에서 «증거 전송 후 차단»을 고를 수 있을 거야.", "determined")],
       [me("아직 빠진 기록이 있어. 이대로는 바깥에서 검증할 수 없어.", "worried")])],
    hint="외부 전송 단말", img="props/terminal", glow="props/terminal_glow")

# ---------------------------------------------------------------- signal core
for (x, y) in ((13, 6), (14, 6), (15, 6), (13, 7), (15, 7)):
    m.blocked(x, y)
m.ev("core", 14, 7, [
    {"img": "props/core", "glow": "props/core_glow", "trigger": "none", "priority": "same",
     "light": {"r": 160, "color": [120, 200, 220], "flicker": 0.2, "dy": -40}},
])
m.prop("pod", 4, 4)
m.prop("pod", 24, 4)
m.prop("console_wide", 9, 3)
m.prop("console_wide", 17, 3)
for (x, y) in ((6, 8), (10, 9), (18, 9), (22, 8), (12, 10), (16, 10)):
    m.prop(f"cable{(x + y) % 3}", x, y)
m.decal("tape_circle", 14, 9)
m.light(14, 9, 120, (200, 60, 50), flicker=0.1)
m.light(9, 5, 90, (90, 180, 200), flicker=0.15)
m.light(19, 5, 90, (90, 180, 200), flicker=0.15)
m.light(5, 9, 70, (200, 60, 50), flicker=0.3)
m.light(24, 9, 70, (200, 60, 50), flicker=0.3)
m.ev("watcher", 20, 7, [
    {"sheet": "receiver", "priority": "same", "trigger": "none", "dir": "left", "jitter": 0.1,
     "move": {"type": "fixed"}},
    {"cond": {"sw": "core_decided"}, "trigger": "none"},
    {"cond": {"sw": "run_escape"}, "trigger": "none"},
])
# v3 escape run: the watcher and a second one from a pod hunt you to the emergency exit
RUN = {"sight": 12, "speed": 1.7, "chase_speed": 2.25, "idle": "stalk", "lose_time": 600, "max_chase": 99999,
       "react": 24, "no_mimic": True}
m.ev("run_a", 20, 7, [
    {"trigger": "none"},
    {"cond": {"sw": "final_run_show"}, "sheet": "receiver_still", "priority": "same", "trigger": "none", "dir": "left"},
    {"cond": {"sw": "final_run"}, "sheet": "receiver", "priority": "same", "trigger": "none", "dir": "left",
     "footstep": "mstep", "monster": dict(RUN, react=150)},
])
m.ev("run_b", 24, 5, [
    {"trigger": "none"},
    {"cond": {"sw": "final_run"}, "sheet": "receiver", "priority": "same", "trigger": "none", "dir": "down",
     "footstep": "mstep", "monster": dict(RUN, speed=1.5, chase_speed=2.15, react=220)},
])
# v3.4: a retry restarts mid-run (the checkpoint is after the alarm): say again where to run
m.parallel("run_hint", [wait(2), notify("비상 출구까지 달려라 — 핵심 전실을 지나 동쪽"), wait(10 ** 7)],
           cond={"sw": "final_run"})
m.parallel("run_rumble", [shake(3, 24), se("rumble", 0.5), glitch(8, 0.4), wait(170)], cond={"sw": "final_run"})
m.touch("exit_run", 20, 15, [
    letterbox(True), se("door_unlock"), note("비상 출구의 기계식 잠금이 풀려 있다. 문을 어깨로 밀어젖힌다."),
    se("door_open"), shake(5, 30), se("door_slam"),
    note("등 뒤에서 문이 닫힌다. 문 너머에서 잡음이 문에 부딪혀 부서진다. 한 번. 두 번. 그리고 조용해진다."),
    sw("final_run", False), sw("ending_escape"), fade_out(90),
    transfer("surface", 7, 5, "down", fade="none", se_=None),
], cond={"sw": "final_run"}, w=5, h=2)
m.touch("watcher_scene", 6, 11, [
    letterbox(True), se("chitter"), camera(target="watcher", frames=60), wait(30),
    note("그것이 코일 옆에 서 있다. 공격하지 않는다. 그저 이쪽을 보고 있다."),
    note("가슴의 이름표가 코일 빛을 받아 반짝인다. «정비 07»."),
    me("너도… 나처럼 깨어난 거구나. 나보다 먼저. 그리고 실패했지.", "blank"),
    move("watcher", ["wait:20"]), se("static", 0.6),
    note("그것의 잡음 머리가 한순간 맑아지며 목소리가 흘러나온다. 내 목소리다."),
    say("수신체", "통제실, 들립니까?", face="unknown", voice="p_hear", style="danger"),
    me("…그건 내 대답이 아니야.", "determined"),
    camera(target="player", frames=40), letterbox(False),
], w=3)

EVIDENCE = {"doc": ["lab_warning", "reversal_log", "patient_zero"], "item": "archive_drive"}


DEVIATE = [var("dev", 1, "+"), se("static_heavy", 0.7), glitch(30, 1.0),
           radio("…지지직… 레버를… 내렸… 아니야… 기록이… 없…", who="무전 · 11초 뒤의 나"),
           me("예고가 끊겼어. 지금부터는 기록에 없는 11초야.", "determined")]


def ending_seq(eid):
    if eid == "escape":
        # v3: the rerouted power also unlocks the containment pods. Run.
        return DEVIATE + [letterbox(True), note("출구 회로로 전력을 우회한다. 핵심 코일은 그대로 돈다."), se("switch"),
                se("door_unlock"), shake(2, 30), wait(30),
                me("…나가자. 내가 누구든, 여기서는 확인할 수 없어.", "sad"),
                sw("core_decided"), obj("c7_console"), sw("run_escape"),
                se("alarm"), ambient((90, 30, 34), 40), shake(4, 40), glitch(30, 1.0), wait(30),
                note("코일이 비명처럼 울린다. 우회된 전력이 격납 캡슐의 잠금까지 풀어 버렸다."),
                se("metal"), wait(20), se("mstep2", 0.9),
                camera(target="run_a", frames=50), sw("final_run_show"), wait(30), se("signal_lock"), glitch(20, 1.2),
                note("코일 옆에 서 있던 그것이 고개를 든다. 잡음이 붉게 끓어오른다. 캡슐 하나가 안에서 열린다."),
                camera(target="player", frames=30),
                me("…뛰어!", "shocked"),
                sw("final_run"), checkpoint(), letterbox(False)]     # the run notice: parallel run_hint
    if eid == "shutdown":
        return [IF({"var": ["dev", ">=", 1]},
                   [me("예고는 레버를 내린다고 했지. …예고 때문이 아니야. 내가 정해서 내리는 거야.", "determined")],
                   [note("11초 전에 들은 그대로, 레버에 손을 얹는다.")]),
                letterbox(True), note("차단 레버를 내린다."), se("switch"), se("generator", 0.4),
                ambient((60, 50, 60), 60), flash((255, 255, 255), 40), glitch(40, 1.0), wait(40),
                note("코일의 빛이 하나씩 꺼진다. 반복되던 잡음이 멎는다."),
                move("watcher", ["turn_down"]), note("그것이 천천히 무릎을 꿇는다. 이름표가 바닥에 떨어진다."),
                opacity("watcher", 0, 120), wait(20),
                note("손끝이 저리다. 코일의 빛이 꺼질수록 내 몸도 가벼워진다."),
                me("…그렇구나. 나도 이 신호였어.", "closed"),
                sw("core_decided"), sw("ending_shutdown"), obj("c7_console"), fade_out(120),
                transfer("surface", 7, 5, "down", fade="none", se_=None)]
    return DEVIATE + [letterbox(True), note("기록 세 개와 원본 드라이브를 전송 단말에 꽂는다."), se("beep"),
            pic("cg", "pictures/cg_transmit", fade=40, wait_=True), wait(60), se("radio"),
            say("외부 수신기", "수신 확인. 기록을 보존합니다.", face="terminal"),
            pic_hide("cg", fade=30, wait_=True),
            me("…처음으로, 내가 말한 뒤에 대답이 왔어.", "sad"), wait(20),
            note("차단 레버를 내린다."), se("switch"), flash((255, 255, 255), 40), ambient((60, 50, 60), 60), wait(40),
            move("watcher", ["turn_down"]), opacity("watcher", 0, 90),
            sw("core_decided"), sw("ending_witness"), obj("c7_console"), fade_out(120),
            transfer("surface", 7, 5, "down", fade="none", se_=None)]


CHOICES_ALL = ["출구에 전력 우회 공급", "핵심 회로 차단", "증거 전송 후 차단", "아직 정하지 않는다"]
CHOICES_BASE = ["출구에 전력 우회 공급", "핵심 회로 차단", "아직 정하지 않는다"]
m.ev("console", 14, 9, [
    {"trigger": "action", "priority": "below", "hint": "핵심 제어 콘솔",
     "cmds": [
         se("beep"), note("마지막 신호 제어 콘솔. «반복 신호 활성 — 외부 송신 대기 — 비상 출구 잠김»"),
         note("화면에 입력 대기 문장이 떠 있다. «통제실, 들립니까?» 그 아래 커서가 11초마다 깜빡인다."),
         IF({"nsw": "heard_last"}, [me("핵심을 끄면 신호가 멈춘다. 신호로 만들어진 것들도… 아마.", "worried")],
            [me("07은 대답하지 말라고 했어. 그 목소리에. 그리고 나는 그 목소리로 만들어졌어.", "blank")]),
         foresee("…레버를 내렸어. 코일이 꺼지고… 나도 같이 꺼졌어. 기록대로.", short="나는 핵심 회로를 차단한다 — 기록대로라면"),
         me("11초 뒤의 나는 레버를 내린다고 해. …정말 그래야 할까.", "worried"),
         IF(EVIDENCE,
            [choice(CHOICES_ALL, ending_seq("escape"), ending_seq("shutdown"), ending_seq("witness"), [],
                    cancel=3, prompt="신호를 어떻게 처리할까.")],
            [note("외부 전송에 필요한 기록이 모자라다. 증거 전송은 선택할 수 없다."),
             choice(CHOICES_BASE, ending_seq("escape"), ending_seq("shutdown"), [],
                    cancel=2, prompt="신호를 어떻게 처리할까.")])]},
])

m.save()
