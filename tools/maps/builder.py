"""Map authoring DSL -> data/maps/<id>.json.

Coordinates are tiles. Rooms are carved out of solid wall. Wall cells take the wall style of
the room they face so 3/4 wall faces match each room's interior.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "maps"

HERO = "정비 기사"


# ----------------------------------------------------------------------
# command helpers
# ----------------------------------------------------------------------
def me(text, face="normal", **kw):
    return {"op": "text", "who": HERO, "face": f"hero_{face}", "text": text, **kw}


def say(who, text, face=None, **kw):
    d = {"op": "text", "who": who, "text": text, **kw}
    if face:
        d["face"] = face
    return d


def note(text, **kw):
    return {"op": "text", "who": "", "text": text, **kw}


def radio(text, voice=None, who="알 수 없는 무전"):
    d = {"op": "text", "who": who, "face": "unknown" if who == "알 수 없는 무전" else "radio", "text": text, "style": "danger" if who == "알 수 없는 무전" else "normal"}
    if voice:
        d["voice"] = voice
    return d


def pa(text, voice=None):
    d = {"op": "text", "who": "시설 방송", "face": "broadcast", "kind": "방송", "text": text}
    if voice:
        d["voice"] = voice
    return d


def choice(options, *branches, cancel=-1, prompt=None):
    d = {"op": "choice", "options": list(options), "branches": [list(b) for b in branches], "cancel": cancel}
    if prompt:
        d["prompt"] = prompt
    return d


def IF(cond, then, els=()):
    return {"op": "if", "cond": cond, "then": list(then), "else": list(els)}


def sw(name, value=True):
    return {"op": "sw", "name": name, "value": value}


def selfsw(key="A", value=True, event=None):
    d = {"op": "self", "key": key, "value": value}
    if event:
        d["event"] = event
    return d


def give(item, n=1, notify=True):
    return {"op": "give", "item": item, "n": n, "notify": notify}


def take(item, n=1):
    return {"op": "take", "item": item, "n": n}


def doc(doc_id):
    return {"op": "doc", "id": doc_id}


def obj(oid):
    return {"op": "objective", "id": oid}


def se(name, vol=1.0):
    return {"op": "se", "name": name, "vol": vol}


def wait(frames):
    return {"op": "wait", "frames": frames}


def balloon(kind, target="player", wait_=True):
    return {"op": "balloon", "kind": kind, "target": target, "wait": wait_}


def move(target, route, wait_=True, repeat=False, skip=True):
    return {"op": "move", "target": target, "route": list(route), "wait": wait_, "repeat": repeat, "skip": skip}


def transfer(map_id, x, y, d=None, fade="black", se_="door_open"):
    c = {"op": "transfer", "map": map_id, "x": x, "y": y, "fade": fade, "se": se_}
    if d:
        c["dir"] = d
    return c


def shake(power=4, frames=30, wait_=False):
    return {"op": "shake", "power": power, "frames": frames, "wait": wait_}


def flash(color=(255, 255, 255), frames=20, wait_=False):
    return {"op": "flash", "color": list(color), "frames": frames, "wait": wait_}


def glitch(frames=20, power=1.0, wait_=False):
    return {"op": "glitch", "frames": frames, "power": power, "wait": wait_}


def tint(color, frames=30, wait_=False):
    return {"op": "tint", "color": list(color), "frames": frames, "wait": wait_}


def fade_out(frames=30):
    return {"op": "fade_out", "frames": frames}


def fade_in(frames=30):
    return {"op": "fade_in", "frames": frames}


def bgm(name, fade=800):
    return {"op": "bgm", "name": name, "fade": fade}


def bgs(name, vol=1.0, fade=800):
    return {"op": "bgs", "name": name, "vol": vol, "fade": fade}


def puzzle(kind, ok=(), fail=(), cancel=(), **args):
    return {"op": "puzzle", "kind": kind, "args": args, "branches": {"ok": list(ok), "fail": list(fail), "cancel": list(cancel)}}


def chapter(num, title, sub="", recap=None):
    a = {"num": num, "title": title, "sub": sub}
    if recap:
        a["recap"] = list(recap)
    return {"op": "scene", "name": "chapter", "args": a}


def card(title, sub=""):
    return {"op": "title_card", "text": title, "sub": sub}


def foresee(text, short=None, then=None, frames=660, show=True):
    """The radio speaks in my voice, 11 seconds ahead. 'then' fires when the countdown hits zero."""
    d = {"op": "foresee", "text": text, "frames": frames, "show": show}
    if short:
        d["short"] = short
    if then:
        d["then"] = list(then)
    return d


def notify(text, icon=None):
    return {"op": "notify", "text": text, "icon": icon}


def erase(target=None, perm=True):
    d = {"op": "erase", "perm": perm}
    if target:
        d["target"] = target
    return d


def camera(x=None, y=None, target=None, frames=60):
    return {"op": "camera", "x": x, "y": y, "target": target, "frames": frames}


def chase(on=True, event=None):
    return {"op": "chase", "on": on, "event": event}


def ambient(color, frames=60):
    return {"op": "ambient", "color": list(color), "frames": frames}


def face(target, d):
    return {"op": "face", "target": target, "dir": d}


def set_pos(target, x, y, d=None, persist=False):
    c = {"op": "set_pos", "target": target, "x": x, "y": y, "persist": persist}
    if d:
        c["dir"] = d
    return c


def pic(pid, img, fade=0, center=True, wait_=False, opacity=255):
    return {"op": "pic", "id": pid, "img": img, "fade": fade, "center": center, "wait": wait_, "opacity": opacity}


def pic_hide(pid, fade=0, wait_=False):
    return {"op": "pic_hide", "id": pid, "fade": fade, "wait": wait_}


def hp(v):
    return {"op": "hp", "value": v}


def save_cmd():
    return {"op": "save"}


def checkpoint():
    return {"op": "checkpoint"}


def flashlight(give_=None, on=None):
    d = {"op": "flashlight"}
    if give_ is not None:
        d["give"] = give_
    if on is not None:
        d["on"] = on
    return d


def player_visible(v=True):
    return {"op": "player_visible", "value": v}


def ending(eid):
    return {"op": "ending", "id": eid}


def hide():
    return {"op": "hide"}


def var(name, value, op="="):
    return {"op": "var", "name": name, "value": value, "set": op}


# ----------------------------------------------------------------------
class MapB:
    def __init__(self, mid, name, w, h, *, ambient=(64, 66, 80), bgm=None, bgs=None, bgs_vol=1.0, card=None,
                 default_wall="w_concrete"):
        self.id, self.name, self.w, self.h = mid, name, w, h
        self.cells: list[list[str | None]] = [[None] * w for _ in range(h)]   # floor key or None (=wall)
        self.owner: list[list[int]] = [[-1] * w for _ in range(h)]
        self.wall_style: list[str] = []
        self.default_wall = default_wall
        self.wall_override: dict[tuple, str] = {}
        self.objects, self.decals, self.events, self.lights, self.regions = [], [], [], [], []
        self.block, self.open = [], []
        self.data = {"ambient": list(ambient), "bgm": bgm, "bgs": bgs, "bgs_vol": bgs_vol}
        if card:
            self.data["card"] = list(card)
        self.ambient_by_sw = []

    def skip_to(self, map_id, x, y, d=2, switches=()):
        self.data["skip"] = {"map": map_id, "x": x, "y": y, "dir": d, "switches": list(switches)}

    # terrain -----------------------------------------------------------
    def room(self, name, x, y, w, h, floor="f_concrete", wall=None, region=True, region_extra=None):
        idx = len(self.wall_style)
        self.wall_style.append(wall or self.default_wall)
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.cells[yy][xx] = floor
                self.owner[yy][xx] = idx
        if region and name:
            r = {"name": name, "rect": [x, y, w, h]}
            if region_extra:
                r.update(region_extra)
            self.regions.append(r)
        return idx

    def carve(self, x, y, w, h, floor="f_concrete", wall=None):
        return self.room(None, x, y, w, h, floor, wall, region=False)

    def floor(self, x, y, w, h, floor):
        """Repaint existing floor cells (keeps ownership)."""
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if self.cells[yy][xx]:
                    self.cells[yy][xx] = floor

    def passage(self, x, y0, y1, floor="f_concrete", wall=None):
        """Vertical doorway slot through a wall band (inclusive rows)."""
        idx = len(self.wall_style)
        self.wall_style.append(wall or self.default_wall)
        for yy in range(min(y0, y1), max(y0, y1) + 1):
            self.cells[yy][x] = floor
            if self.owner[yy][x] < 0:
                self.owner[yy][x] = idx

    def wall_at(self, x, y, style):
        self.wall_override[(x, y)] = style

    def _wall_for(self, x, y):
        if (x, y) in self.wall_override:
            return self.wall_override[(x, y)]
        for k in (1, 2):
            yy = y + k
            if yy < self.h and self.cells[yy][x]:
                o = self.owner[yy][x]
                return self.wall_style[o] if o >= 0 else self.default_wall
            if yy < self.h and self.cells[yy][x] is None:
                continue
        for dx, dy in ((0, -1), (-1, 0), (1, 0), (-1, 1), (1, 1), (0, -2)):
            xx, yy = x + dx, y + dy
            if 0 <= xx < self.w and 0 <= yy < self.h and self.cells[yy][xx]:
                o = self.owner[yy][xx]
                return self.wall_style[o] if o >= 0 else self.default_wall
        return None

    # content -----------------------------------------------------------
    def prop(self, spr, x, y, **kw):
        self.objects.append({"spr": spr, "x": x, "y": y, **kw})

    def decal(self, spr, x, y, **kw):
        self.decals.append({"spr": spr, "x": x, "y": y, **kw})

    def light(self, x, y, r=110, color=(255, 214, 160), flicker=0.0, sw=None, nsw=None, **kw):
        L = {"x": x, "y": y, "r": r, "color": list(color), "flicker": flicker, **kw}
        if sw:
            L["sw"] = sw
        if nsw:
            L["nsw"] = nsw
        self.lights.append(L)

    def ev(self, eid, x, y, pages, name=None):
        self.events.append({"id": eid, "x": x, "y": y, "name": name or eid, "pages": pages})
        return eid

    def blocked(self, x, y):
        self.block.append([x, y])

    def ambient_when(self, switch, color):
        self.ambient_by_sw.append([switch, list(color)])

    # common events ------------------------------------------------------
    def pickup(self, eid, x, y, item, n=1, spr=None, before=(), after=(), hint=None, cond=None):
        spr = spr or f"props/item_{item if item not in ('security_key', 'core_key') else 'key'}"
        page0 = {"img": spr, "trigger": "action", "priority": "below", "hint": hint,
                 "cmds": list(before) + [give(item, n), selfsw("A")] + list(after)}
        if cond:
            page0["cond"] = cond
        pages = [page0, {"cond": {"self": "A"}, "trigger": "none"}]
        if cond:
            pages.insert(0, {"trigger": "none"})
        return self.ev(eid, x, y, pages)

    def trap_pickup(self, eid, x, y, n=1, before=(), hint="잔향 덫"):
        return self.pickup(eid, x, y, "trap", n, hint=hint, before=list(before), after=[
            IF({"nsw": "trap_tut"}, [
                sw("trap_tut"),
                note("무전기 부품과 콘덴서로 만든 손바닥만 한 장치. 스피커 옆에 매직으로 «07»이라고 적혀 있다."),
                me("…내 필체야. 이걸 만든 기억은 없는데.", "worried"),
                notify("잔향 덫: G 키로 발밑에 설치 · 녹음된 목소리로 그것을 끌어들이고, 밟으면 약 11초 동안 쫓지 못한다", "trap")])])

    def examine(self, eid, x, y, cmds, hint=None, img=None, priority="same", pages_after=None, cond=None, glow=None):
        p = {"trigger": "action", "priority": priority if img else "below", "cmds": list(cmds), "hint": hint}
        if img:
            p["img"] = img
        if glow:
            p["glow"] = glow
        if cond:
            p["cond"] = cond
        pages = [p] + list(pages_after or [])
        return self.ev(eid, x, y, pages)

    def door(self, eid, x, y, kind="metal", locked=None, locked_cmds=None, unlock_cmds=(), to=None, open_se="door_open", hint=None):
        """Door in a wall face. locked: condition dict that must hold to open. to: transfer args."""
        closed_cmds = []
        opening = [se(open_se), selfsw("A")] if not to else [se(open_se)]
        if to:
            opening += [transfer(*to, se_=None)]
        if locked:
            closed_cmds = [IF(locked, list(unlock_cmds) + opening,
                              list(locked_cmds or [se("door_locked"), note("잠겨 있다.")]))]
        else:
            closed_cmds = opening
        pages = [{"img": f"props/door_{kind}", "trigger": "action", "priority": "same", "cmds": closed_cmds,
                  "hint": hint}]
        if not to:
            pages.append({"cond": {"self": "A"}, "img": f"props/door_{kind}_open", "trigger": "none",
                          "priority": "below", "through": True})
        return self.ev(eid, x, y, pages)

    def locker(self, eid, x, y):
        return self.ev(eid, x, y, [{"img": "props/locker", "trigger": "action", "priority": "same", "hint": "숨기",
                                     "cmds": [hide()]}])

    def save_point(self, eid, x, y):
        return self.ev(eid, x, y, [{"img": "props/terminal", "glow": "props/terminal_glow", "trigger": "action",
                                     "priority": "same", "hint": "비상 통신기",
                                     "light": {"r": 60, "color": [90, 200, 170]},
                                     "cmds": [se("radio", 0.6),
                                              note("비상 통신기. 화면에 «기록 대기»가 깜빡인다."),
                                              choice(["기록한다", "그만둔다"], [save_cmd()], [], cancel=1)]}])

    def touch(self, eid, x, y, cmds, cond=None, once=True, w=1, h=1):
        """Invisible floor trigger area. once=True fires a single time (shared switch)."""
        flag = f"{self.id}_{eid}_done"
        ids = []
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                page = {"trigger": "touch", "priority": "below", "cmds": ([sw(flag)] if once else []) + list(cmds)}
                c = dict(cond or {})
                if once:
                    c["nsw"] = flag if "nsw" not in c else ([c["nsw"]] if isinstance(c["nsw"], str) else c["nsw"]) + [flag]
                if c:
                    page["cond"] = c
                sub = eid if w * h == 1 else f"{eid}_{xx}_{yy}"
                self.ev(sub, xx, yy, [page])
                ids.append(sub)
        return ids

    def auto(self, eid, cmds, cond):
        return self.ev(eid, 0, 0, [{"trigger": "auto", "priority": "below", "cmds": list(cmds), "cond": cond}])

    def parallel(self, eid, cmds, cond=None):
        p = {"trigger": "parallel", "priority": "below", "cmds": list(cmds)}
        if cond:
            p["cond"] = cond
        return self.ev(eid, 0, 0, [p])

    # output ------------------------------------------------------------
    def save(self):
        keys = {}
        chars = iter("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@$%^&*()-+=[]{};:,<>?/|~")
        legend = {}

        def ch(key):
            if key not in keys:
                c = next(chars)
                keys[key] = c
                legend[c] = key
            return keys[key]
        rows = []
        for y in range(self.h):
            row = []
            for x in range(self.w):
                f = self.cells[y][x]
                if f:
                    row.append(ch(f))
                else:
                    wkey = self._wall_for(x, y)
                    row.append(ch(wkey) if wkey else " ")
            rows.append("".join(row))
        data = {"id": self.id, "name": self.name, "w": self.w, "h": self.h, "legend": legend, "terrain": rows,
                "objects": self.objects, "decals": self.decals, "events": self.events, "lights": self.lights,
                "regions": self.regions, "block": self.block, **self.data}
        if self.ambient_by_sw:
            data["ambient_by_sw"] = self.ambient_by_sw
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{self.id}.json").write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"map {self.id}: {self.w}x{self.h}, {len(self.events)} events, {len(self.objects)} objects")


def wait_rand(lo, hi):
    return {"op": "wait_rand", "min": lo, "max": hi}


def se_rand(names, vol=1.0):
    return {"op": "se_rand", "names": list(names), "vol": vol}


def letterbox(on=True, wait_=True):
    return {"op": "letterbox", "on": on, "wait": wait_}


def opacity(target, value, frames=0):
    return {"op": "opacity", "target": target, "value": value, "frames": frames}


def sheet(target, name):
    return {"op": "sheet", "target": target, "name": name}


def pattern(target, value, anim=None):
    d = {"op": "pattern", "target": target, "value": value}
    if anim is not None:
        d["anim"] = anim
    return d


def controls():
    return {"op": "controls"}


def voice(name):
    return {"op": "voice", "name": name}


def lure(x=None, y=None, r=10, frames=240):
    d = {"op": "lure", "r": r, "frames": frames}
    if x is not None:
        d["x"], d["y"] = x, y
    return d


def noise_mask(frames=660):
    return {"op": "noise_mask", "frames": frames}


# ---------------------------------------------------------------- v3.0: 신호 잔상 (signal afterimages)
# The facility's receivers still hold the signals of that night. At a few places they replay: pale ghosts act out
# what happened there, so the story is seen, not only read in documents.
def echo_ghost(m, gid, x, y, sheet, prefix, d="down", opacity=170):
    return m.ev(gid, x, y, [
        {"trigger": "none"},
        {"cond": {"sw": prefix + "_on", "nsw": prefix + "_off"}, "sheet": sheet, "priority": "same", "through": True,
         "trigger": "none",
         "dir": d, "jitter": 0.15, "opacity": opacity, "move": {"type": "fixed", "speed": 2.0}},
    ])


def echo_begin(prefix, time, place):
    return [letterbox(True), se("tune_in", 0.9), glitch(24, 0.9), tint((20, 60, 110, 70), 30), wait(20),
            card("신호 잔상", f"{time} · {place}"), se("static", 0.4), sw(prefix + "_on"), wait(50)]


def echo_end(prefix, after=()):
    return [wait(20), se("static_heavy", 0.6), glitch(26, 1.1), sw(prefix + "_off"), tint((0, 0, 0, 0), 40), wait(40),
            sw(prefix + "_seen"), *after, letterbox(False)]


def G(who, text, voice=None, face=None):
    """A line spoken inside an afterimage (tinted like the future/radio voice)."""
    d = {"op": "text", "who": who + " · 잔상", "text": text, "style": "future"}
    if voice:
        d["voice"] = voice
    if face:
        d["face"] = face
    return d
