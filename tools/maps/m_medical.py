"""Medical wing: staff room (save, relay memo), examination, patient records, operating room, isolation (twist),
medicine storage (relay coil -> chase)."""
from builder import *

m = MapB("medical", "의료동", 42, 31, ambient=(44, 56, 52), bgm="medical", bgs="tone_medical", bgs_vol=0.9,
         card=("의료동", "격리 · 진료 구역"), default_wall="w_med")

# ---------------------------------------------------------------- terrain
m.room("의료동 연결 통로", 2, 4, 4, 10, "f_med", "w_med")
m.room("의료동 복도", 2, 14, 38, 3, "f_med", "w_med")
m.room("직원실", 9, 3, 9, 8, "f_wood", "w_office")
m.room("진료실", 21, 3, 9, 8, "f_med", "w_med")
m.room("환자 기록 보관실", 33, 3, 7, 8, "f_carpet", "w_office")
m.room("수술실", 9, 20, 9, 8, "f_checker", "w_med")
m.room("격리실", 21, 20, 9, 8, "f_med", "w_med")
m.room("약품 보관실", 33, 20, 7, 8, "f_lab", "w_med")
for x in (13, 25, 36):
    m.passage(x, 11, 13, "f_med")
    m.passage(x, 17, 19, "f_med")

# ---------------------------------------------------------------- entry
m.ev("door_central", 3, 3, [
    {"img": "props/door_med", "trigger": "action", "priority": "same", "hint": "중앙 구역",
     "cmds": [IF({"sw": "med_chase"}, [sw("med_chase_end")]), transfer("central", 15, 16, "down")]},
])
m.auto("arrive", [
    sw("medical_entered"), obj("c4_enter"), wait(20),
    chapter("제4장", "인계란의 서명", "의료동", recap=["연구동 수신기는 사람의 신호로 '무언가'를 다시 만들 수 있었다.", '그날 밤 07은 지하에서 실려 올라왔다. 그 뒤의 기록이 의료동에 있다.']),
    me("소독약 냄새 아래로 다른 냄새가 섞여 있어. …피 냄새.", "worried"),
    me("릴레이 코일은 약품 보관실에 있다고 했지. 직원실 메모부터 확인하자.", "normal"),
], cond={"nsw": "medical_entered"})
for y in (6, 11):
    m.light(3, y, 110, (210, 240, 230), flicker=0.08)
m.prop("wheelchair", 5, 5)
m.prop("iv_stand", 2, 9)
m.prop("poster1", 4, 1)
m.decal("footprints", 3, 8)

# ---------------------------------------------------------------- corridor
for x in (6, 14, 22, 30, 38):
    m.light(x, 15, 120, (210, 240, 230), flicker=0.25 if x in (22, 30) else 0.03)
m.prop("curtain", 19, 14)
m.prop("wheelchair", 31, 16)
m.prop("bed_messy", 38, 14)   # the overturned bed; med_hunter (39,15) rises behind it, not inside it
m.prop("emergency_light", 18, 12)
m.prop("clock", 28, 12)
m.prop("extinguisher", 8, 12)
m.decal("blood_trail", 26, 15, dx=-10)
m.decal("blood0", 24, 16)
m.decal("papers1", 10, 15)
m.locker("cor_locker", 17, 14)
m.locker("cor_locker2", 32, 14)
m.door("door_staff", 13, 13, "office")
m.door("door_exam", 25, 13, "med")
m.door("door_rec", 36, 13, "office")
m.door("door_op", 13, 19, "med")
m.door("door_iso", 25, 19, "heavy")
m.door("door_medst", 36, 19, "med")

m.ev("nurse_ghost", 8, 15, [
    {"trigger": "none"},
    {"cond": {"sw": "nurse_on", "nsw": "nurse_off"}, "sheet": "nurse", "priority": "same", "through": True,
     "dir": "right", "opacity": 150, "jitter": 0.15, "move": {"type": "fixed", "speed": 1.0}},
])
m.touch("nurse_scene", 6, 14, [
    sw("nurse_on"), se("whisper", 0.7), wait(20), balloon("..."),
    move("nurse_ghost", ["right"] * 6 + ["wait:30", "turn_down", "wait:40"]),
    say("간호사", "07번 환자, 또 무전기를 찾네요. 책임자님이 올라오다 로비에 떨어뜨렸대요.", face=None, style="danger"),
    move("nurse_ghost", ["right"] * 5),
    glitch(14, 0.6), sw("nurse_off"),
    me("…방금 그 사람, 나한테 말한 건가?", "shocked"),
], cond={"sw": "medical_entered"}, w=1, h=3)

# ---------------------------------------------------------------- staff room (save + memo)
m.save_point("save_medical", 10, 3)
m.prop("sofa", 13, 8)
m.prop("table", 13, 6)
m.prop("locker", 16, 3)
m.prop("locker", 17, 3)
m.prop("cooler", 9, 8)
m.prop("board", 12, 1)
m.light(14, 6, 130, (255, 210, 150), flicker=0.03)
m.examine("staff_relay", 13, 2, [doc("staff_relay"), obj("c4_memo"),
                                 me("R은 코일 전원, L은 승강 모터, C는 냉각 보호 신호. 외워 두자.", "normal")],
          hint="릴레이 메모", img="props/poster0")
m.pickup("st_bat", 9, 6, "battery", hint="배터리")

# ---------------------------------------------------------------- examination
m.prop("bed", 21, 4)
m.prop("bed_messy", 23, 4)
m.prop("curtain", 25, 4)
m.prop("desk_pc", 27, 8)
m.prop("med_cabinet", 29, 3)
m.prop("iv_stand", 22, 9)
m.decal("blood3", 24, 8)
m.light(25, 6, 120, (210, 240, 230), flicker=0.1)
m.trap_pickup("ex_trap", 28, 4)
m.examine("exam_pc", 27, 8, [se("beep", 0.5), note("진료 기록 화면. «07 — 이송 중 잠시 의식 회복. 무전기를 찾음. ‘대답하지 마’를 반복.»"),
                             me("07… 또 07이야.", "worried")], hint="진료 기록")

# ---------------------------------------------------------------- patient records
m.prop("shelf", 33, 3)
m.prop("shelf_b", 35, 3)
m.prop("filing", 38, 3)
m.prop("filing", 39, 3)
m.prop("desk_papers", 34, 8)
m.decal("papers0", 37, 6)
m.decal("papers2", 36, 8)
m.light(36, 6, 100, (240, 220, 180), flicker=0.2)
m.examine("rec_doc", 34, 8, [doc("medical_ghost"), me("정비 기사는 그 시각 로비에 있었다… 그건 나잖아.", "shocked")],
          hint="간호 기록")
m.pickup("rec_bat", 39, 9, "battery", hint="배터리")

# ---------------------------------------------------------------- operating room
m.prop("op_table", 12, 23)
m.prop("iv_stand", 15, 22)
m.prop("med_cabinet", 9, 20)
m.prop("med_cabinet", 10, 20)
m.prop("table_small", 16, 25)
m.prop("curtain", 17, 20)
m.decal("blood1", 13, 25)
m.decal("blood2", 11, 26)
m.decal("handprint", 15, 24)
m.light(13, 23, 140, (230, 245, 240), flicker=0.35)
m.locker("op_locker", 9, 26)
m.trap_pickup("op_trap", 16, 25)
m.examine("op_table_ex", 12, 23, [note("수술대 위에 묶는 끈이 끊어져 있다. 끈 끝이 안쪽에서 뜯겨 나갔다.")], hint="수술대")

# ---------------------------------------------------------------- isolation (the twist)
echo_ghost(m, "iso_g_nurse", 24, 23, "ghost_nurse", "iso_echo", d="right")
echo_ghost(m, "iso_g_lead", 26, 24, "ghost_controller", "iso_echo", d="left")
m.touch("iso_echo_t", 23, 21, [
    *echo_begin("iso_echo", "02:51", "격리실"),
    G("간호사", "심박… 멈췄어요. 02시 51분.", "e2_nurse1"),
    G("당직 책임자", "…공칠.", "e2_lead1", "controller_worried"),
    wait(50), se("radio", 0.7), glitch(12, 0.6),
    {"op": "text", "who": "책상 위 무전기 · 잔상", "face": "radio", "text": "통제실, 들립니까?", "voice": "p_hear", "style": "danger"},
    move("iso_g_nurse", ["turn_down", "wait:20"], wait_=True),
    G("간호사", "방금… 무전기에서 공칠 목소리가….", "e2_nurse2"),
    G("당직 책임자", "당장 꺼요. 그리고 아무도 대답하지 마세요.", "e2_lead2", "controller_worried"),
    move("iso_g_lead", ["opacity:120", "wait:10", "opacity:60", "wait:10", "hide"], wait_=False),
    move("iso_g_nurse", ["opacity:120", "wait:14", "opacity:60", "wait:10", "hide"], wait_=True),
    *echo_end("iso_echo", after=[
        me("02시 51분. 저 침대에서 07은 죽었어. 그런데 그 뒤에도… 무전은 왔어.", "shocked"),
        me("…침대에 아직 누군가 누워 있어.", "worried")]),
], w=5)
m.prop("bed_body", 25, 22)
m.prop("iv_stand", 24, 22)
m.prop("curtain", 21, 20)
m.prop("curtain", 29, 20)
m.prop("desk_papers", 21, 26)
m.prop("camera_cctv" if False else "cctv", 27, 18)
m.decal("tape_circle", 25, 24)
m.decal("blood_trail", 26, 25)
m.light(25, 23, 90, (180, 220, 210), flicker=0.5)
m.examine("patient_zero", 21, 26, [doc("patient_zero"), obj("ev_patient")], hint="관찰 기록")
m.ev("body", 25, 23, [
    {"trigger": "action", "priority": "below", "hint": "침대",
     "cmds": [note("침대 위의 시트 아래에 누군가 누워 있다. 시트 끝으로 작업복 소매가 보인다."),
              choice(["시트를 걷는다", "그만둔다"], [
                  letterbox(True), se("paper"), wait(20), glitch(20, 1.0), se("stinger"),
                  note("주황색 반사띠. 그을린 소매. 시트 아래의 사람은 숨을 쉬지 않는다."),
                  pic("cg", "pictures/cg_tag", fade=40, wait_=True), wait(30),
                  note("가슴의 이름표: «정비 07»."),
                  pic_hide("cg", fade=30, wait_=True),
                  note("그 얼굴은 내 얼굴이다."),
                  me("…이건 나야.", "blank"),
                  doc("player_record"), obj("c4_record"), sw("c4_signed"),
                  me("02:51 사망 확인. 격납실에서 끝난 기억은… 이 사람의 기억이었어. 그런데 나는 로비에서 깨어났어.", "blank"),
                  me("그럼 지금 여기 서 있는 나는… 뭐지?", "blank"),
                  shake(3, 30), se("static_heavy"),
                  radio("…지하에… 가지 마…", "unknown_dontgo"),
                  letterbox(False),
                  me("…아니. 끝까지 확인해야 해. B-3에서 무슨 일이 있었는지.", "determined"),
                  selfsw("A")], [], cancel=1)]},
    {"cond": {"self": "A"}, "trigger": "action", "priority": "below",
     "cmds": [note("다시 시트를 걷을 용기가 나지 않는다.")]},
])

# ---------------------------------------------------------------- medicine storage (coil -> chase)
m.prop("med_cabinet", 33, 20)
m.prop("med_cabinet", 34, 20)
m.prop("med_cabinet", 35, 20)
m.prop("shelf_b", 37, 20)
m.prop("crate", 39, 26)
m.prop("drum_blue", 33, 26)
m.light(36, 23, 110, (230, 240, 240), flicker=0.15)
m.locker("st_locker", 39, 21)
m.ev("coil", 38, 24, [
    # v3.4: the cabinet opens only after the handover signature in isolation (no going around the body)
    {"img": "props/item_coil", "trigger": "action", "priority": "below", "hint": "릴레이 코일",
     "cmds": [se("door_locked"), note("잠긴 약품장 유리 너머에 릴레이 코일이 보인다. 잠금 패널: «격리실 인계 서명 확인 후 개방»"),
              me("격리실에서 누가 인계 서명을 했는지부터 봐야 하나 봐.", "worried")]},
    {"cond": {"sw": "c4_signed"}, "img": "props/item_coil", "trigger": "action", "priority": "below", "hint": "릴레이 코일",
     "cmds": [checkpoint(),
              give("relay_coil"), obj("c4_coil"), selfsw("A"),
              me("승강기 릴레이 코일. 이걸 중앙 승강기실 패널에 끼우면 돼.", "determined"),
              foresee("…복도 동쪽 끝에서 그게 일어났어. 서쪽 출구까지 멈추지 않고 뛰었어. 그래서 살았어.",
                      short="동쪽 끝에서 그것이 깨어난다 · 서쪽 출구까지 달린다"),
              me("무전이 길을 알려 줬어. 서쪽 출구까지, 멈추지 말고.", "determined"),
              wait(10), se("rumble"), se("security_door", 0.9), shake(3, 20),
              note("복도 동쪽 끝에서 쇠붙이가 찢어지는 소리가 났다."),
              sw("med_chase"), letterbox(True), wait(10),
              camera(target="med_hunter", frames=50), se("monster_alert"),
              note("복도 끝, 엎어진 침대 너머로 그것이 몸을 일으킨다. 붉은 빛이 이쪽을 향한다."),
              camera(target="player", frames=30), letterbox(False),
              balloon("!"), me("놈이 복도 끝에 있어. 먼저 빠져나가야 해!", "shocked"),
              notify("Shift: 달리기 · 복도 서쪽 끝 출구로 · 막히면 사물함에 숨는다"),
              chase(True, "med_hunter")]},
    {"cond": {"self": "A"}, "trigger": "none"},
])
m.ev("med_hunter", 39, 15, [
    {"trigger": "none"},
    {"cond": {"sw": "med_chase", "nsw": "med_chase_end"}, "sheet": "receiver", "priority": "same", "trigger": "none",
     "footstep": "mstep", "jitter": 0.08, "dir": "left",
     "monster": {"sight": 8, "speed": 1.6, "chase_speed": 2.4, "idle": "wander", "lose_time": 240, "despawn": True,
                 "delay": 150, "track": 150}},
])

m.save()
