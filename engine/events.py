"""RPG-Maker style map events: conditional pages, triggers and a generator-based interpreter."""
from __future__ import annotations

import logging
import random

from . import assets, audio, config
from .character import Character
from .config import DOWN, LEFT, RIGHT, UP

log = logging.getLogger(__name__)

DIRNAME = {"down": DOWN, "left": LEFT, "right": RIGHT, "up": UP, 2: DOWN, 4: LEFT, 6: RIGHT, 8: UP}


# ----------------------------------------------------------------------
# Conditions
# ----------------------------------------------------------------------
def eval_cond(cond, state, map_id: str = "", ev_id: str = "") -> bool:
    if not cond:
        return True
    if isinstance(cond, list):
        return all(eval_cond(c, state, map_id, ev_id) for c in cond)
    for key, val in cond.items():
        if key == "sw":
            names = val if isinstance(val, list) else [val]
            if not all(state.sw(n) for n in names):
                return False
        elif key == "nsw":
            names = val if isinstance(val, list) else [val]
            if any(state.sw(n) for n in names):
                return False
        elif key == "var":
            name, op, ref = val
            v = state.var(name)
            ok = {"==": v == ref, "!=": v != ref, ">=": v >= ref, "<=": v <= ref,
                  ">": v > ref, "<": v < ref}[op]
            if not ok:
                return False
        elif key == "item":
            names = val if isinstance(val, list) else [val]
            if not all(state.has(n) for n in names):
                return False
        elif key == "noitem":
            names = val if isinstance(val, list) else [val]
            if any(state.has(n) for n in names):
                return False
        elif key == "self":
            if not state.self_sw(map_id, ev_id, val):
                return False
        elif key == "nself":
            if state.self_sw(map_id, ev_id, val):
                return False
        elif key == "doc":
            names = val if isinstance(val, list) else [val]
            if not all(n in state.documents for n in names):
                return False
        elif key == "nodoc":
            names = val if isinstance(val, list) else [val]
            if any(n in state.documents for n in names):
                return False
        elif key == "any":
            if not any(eval_cond(c, state, map_id, ev_id) for c in val):
                return False
        elif key == "not":
            if eval_cond(val, state, map_id, ev_id):
                return False
        elif key == "flashlight":
            if bool(state.has_flashlight) != bool(val):
                return False
        elif key == "hp_lt":
            if not state.hp < val:
                return False
        elif key == "visited":
            if val not in state.visited_maps:
                return False
        else:
            log.warning("unknown condition %s", key)
    return True


# ----------------------------------------------------------------------
# Map event
# ----------------------------------------------------------------------
class GameEvent(Character):
    def __init__(self, data: dict, world):
        super().__init__(data["x"], data["y"])
        self.data = data
        self.id = data["id"]
        self.name = data.get("name", self.id)
        self.world = world
        self.pages = data.get("pages", [])
        self.page: dict | None = None
        self.page_index = -1
        self.erased = False
        self.parallel = None       # running generator for parallel pages
        self.starting = False
        self.locked = False
        self.move_type = "fixed"
        self.move_freq = 3
        self.move_timer = random.randint(0, 120)
        self.chase_path: list = []
        self.light = None
        self.hint = None
        self.monster = None        # monster behaviour dict when present
        st = world.state
        key = f"{world.map.id}:{self.id}"
        if key in st.event_pos:
            px, py, d = st.event_pos[key]
            self.moveto(px, py)
            self.direction = d

    @property
    def trigger(self):
        return self.page.get("trigger", "action") if self.page else None

    def refresh(self):
        st = self.world.state
        new_index = -1
        if not self.erased:
            for i in range(len(self.pages) - 1, -1, -1):
                if eval_cond(self.pages[i].get("cond"), st, self.world.map.id, self.id):
                    new_index = i
                    break
        if new_index != self.page_index:
            self.page_index = new_index
            self.page = self.pages[new_index] if new_index >= 0 else None
            self._setup_page()

    def _setup_page(self):
        p = self.page
        self.parallel = None
        self.route = None
        if p is None:
            self.sheet = None
            self.image = None
            self.through = True
            self.light = None
            self.hint = None
            self.monster = None
            return
        self.sheet = p.get("sheet")
        img = p.get("img")
        self.image = assets.image(img) if img else None
        if "dir" in p:
            self.direction = DIRNAME.get(p["dir"], DOWN)
        self.pattern = p.get("pattern", 1)
        self.priority = p.get("priority", "same" if (self.sheet or self.image) else "below")
        self.through = p.get("through", False)
        self.walk_anime = p.get("walk_anime", True)
        self.step_anime = p.get("step_anime", False)
        self.direction_fix = p.get("dir_fix", False)
        self.opacity = p.get("opacity", 255)
        self.visible = True
        self.offset_y = p.get("offset_y", 0)
        self.offset_x = p.get("offset_x", 0)
        self.footstep = p.get("footstep")
        self.jitter = p.get("jitter", 0.0)
        mv = p.get("move", {})
        self.move_type = mv.get("type", "fixed")
        self.speed = mv.get("speed", config.WALK_SPEED * 0.75)
        self.move_freq = mv.get("freq", 3)
        if self.move_type == "route":
            self.set_route(mv.get("route", []), repeat=mv.get("repeat", True), skip=True)
        self.light = p.get("light")
        self.hint = p.get("hint")
        self.monster = p.get("monster")
        if self.trigger == "parallel":
            self.parallel = None  # created lazily in update

    def erase(self):
        self.erased = True
        self.refresh()

    def blocks(self) -> bool:
        return self.page is not None and self.priority == "same" and not self.through and not self.erased

    def update(self):
        super().update()
        if self.page is None:
            return
        if self.locked:
            return
        if self.monster is None and self.move_type in ("random", "approach") and not self.moving and self.route is None:
            self.move_timer -= 1
            if self.move_timer <= 0:
                self.move_timer = [240, 160, 110, 70, 40, 20][max(0, min(5, self.move_freq - 1))] + random.randint(0, 30)
                if self.move_type == "random":
                    self.move(random.choice((UP, DOWN, LEFT, RIGHT)))
                else:
                    p = self.world.player
                    self.move_toward(p.x, p.y)

    def on_step(self):
        super().on_step()
        if self.page and self.trigger == "touch" and self.priority == "same":
            p = self.world.player
            if (p.x, p.y) == self.front():
                self.world.start_event(self, from_event_touch=True)

    def on_bump(self, d):
        if self.page and self.trigger == "touch" and self.world:
            p = self.world.player
            if (p.x, p.y) == self.front(d):
                self.world.start_event(self, from_event_touch=True)


# ----------------------------------------------------------------------
# Interpreter
# ----------------------------------------------------------------------
class _Break(Exception):
    pass


class _Exit(Exception):
    pass


class Interpreter:
    """Runs a list of event commands as a Python generator. ctx is the MapScene."""

    def __init__(self, ctx, event: GameEvent | None, cmds: list, parallel=False):
        self.ctx = ctx
        self.event = event
        self.cmds = cmds
        self.parallel = parallel
        self.gen = self._main()
        self.done = False

    def update(self):
        if self.done:
            return
        try:
            next(self.gen)
        except StopIteration:
            self.done = True
        except Exception:  # never crash the game because of a script bug
            log.exception("event script error in %s", self.event.id if self.event else "common")
            self.done = True

    def _main(self):
        try:
            yield from self.run(self.cmds)
        except (_Exit, _Break):
            pass

    def run(self, cmds):
        for c in cmds:
            yield from self.exec(c)

    # helpers ---------------------------------------------------------
    @property
    def st(self):
        return self.ctx.state

    def target(self, t):
        if t in (None, "this"):
            return self.event
        if t == "player":
            return self.ctx.player
        return self.ctx.event_by_id(t)

    def wait(self, frames):
        for _ in range(int(frames)):
            yield

    # dispatcher -------------------------------------------------------
    def exec(self, c: dict):
        op = c["op"]
        fn = getattr(self, "c_" + op, None)
        if fn is None:
            log.warning("unknown op %s", op)
            return
        r = fn(c)
        if r is not None:
            yield from r

    # --- flow ---------------------------------------------------------
    def c_if(self, c):
        ev_id = self.event.id if self.event else ""
        if eval_cond(c["cond"], self.st, self.ctx.map.id, ev_id):
            yield from self.run(c.get("then", []))
        else:
            yield from self.run(c.get("else", []))

    def c_loop(self, c):
        try:
            while True:
                yield from self.run(c["body"])
                yield
        except _Break:
            pass

    def c_break(self, c):
        raise _Break

    def c_exit(self, c):
        raise _Exit

    def c_common(self, c):
        common = assets.load_json("db/common.json")
        yield from self.run(common[c["name"]])

    def c_wait(self, c):
        yield from self.wait(c.get("frames", 30))

    # --- messages -------------------------------------------------------
    def c_text(self, c):
        yield from self.ctx.message.show(c, self.ctx)

    def c_choice(self, c):
        idx = yield from self.ctx.message.choose(c["options"], c.get("cancel", -1), self.ctx, c.get("prompt"))
        branches = c.get("branches", [])
        if 0 <= idx < len(branches):
            yield from self.run(branches[idx])

    def c_notify(self, c):
        self.ctx.notify(c["text"], c.get("icon"))

    def c_balloon(self, c):
        t = self.target(c.get("target"))
        if t:
            self.ctx.balloon(t, c.get("kind", "!"))
            if c.get("wait", True):
                yield from self.wait(48)

    def c_title_card(self, c):
        self.ctx.title_card(c["text"], c.get("sub", ""))

    def c_doc(self, c):
        new = self.st.add_document(c["id"])
        self.ctx.refresh_needed = True
        yield from self.ctx.read_document(c["id"], new)

    # --- state ----------------------------------------------------------
    def c_sw(self, c):
        self.st.set_sw(c["name"], c.get("value", True))
        self.ctx.refresh_needed = True

    def c_var(self, c):
        name, opv, val = c["name"], c.get("set", "="), c["value"]
        cur = self.st.var(name)
        nv = {"=": val, "+": cur + val, "-": cur - val, "*": cur * val}[opv]
        self.st.set_var(name, nv)
        self.ctx.refresh_needed = True

    def c_self(self, c):
        ev = self.event.id if c.get("event") is None else c["event"]
        self.st.set_self_sw(self.ctx.map.id, ev, c.get("key", "A"), c.get("value", True))
        self.ctx.refresh_needed = True

    def c_give(self, c):
        items = assets.load_json("db/items.json")
        it = items.get(c["item"], {})
        self.st.give(c["item"], c.get("n", 1), it.get("max_stack", 99))
        self.ctx.refresh_needed = True
        if c.get("notify", True):
            audio.se("item")
            n = c.get("n", 1)
            name = it.get("name", c["item"])
            self.ctx.notify(f"{name}" + (f" ×{n}" if n > 1 else "") + " 획득", it.get("icon"))
            yield from self.wait(10)

    def c_take(self, c):
        self.st.take(c["item"], c.get("n", 1))
        self.ctx.refresh_needed = True

    def c_objective(self, c):
        self.ctx.complete_objective(c["id"])

    def c_chapter(self, c):
        self.st.chapter = c["id"]
        self.ctx.refresh_needed = True

    def c_hp(self, c):
        self.st.hp = max(0, min(self.st.max_hp, self.st.hp + c["value"]))
        if c["value"] < 0:
            self.ctx.hurt_flash()

    def c_flashlight(self, c):
        if "give" in c:
            self.st.has_flashlight = bool(c["give"])
        if "on" in c:
            self.st.flashlight = bool(c["on"])

    # --- movement -------------------------------------------------------
    def c_transfer(self, c):
        yield from self.ctx.transfer(c["map"], c["x"], c["y"], DIRNAME.get(c.get("dir"), None),
                                     c.get("fade", "black"), c.get("se", "door_open"))
        if c.get("exit", False):
            raise _Exit

    def c_move(self, c):
        t = self.target(c.get("target"))
        if not t:
            return
        t.set_route(c["route"], repeat=c.get("repeat", False), skip=c.get("skip", True))
        if c.get("wait", True):
            while t.route_running or t.moving:
                yield

    def c_wait_move(self, c):
        t = self.target(c.get("target"))
        while t and (t.route_running or t.moving):
            yield

    def c_set_pos(self, c):
        t = self.target(c.get("target"))
        if t:
            t.moveto(c["x"], c["y"])
            if "dir" in c:
                t.direction = DIRNAME[c["dir"]]
            if c.get("persist") and t is not self.ctx.player:
                self.st.event_pos[f"{self.ctx.map.id}:{t.id}"] = [t.x, t.y, t.direction]

    def c_face(self, c):
        t = self.target(c.get("target"))
        if t:
            d = c["dir"]
            if d == "player":
                t.turn_toward(self.ctx.player.x, self.ctx.player.y)
            else:
                t.direction = DIRNAME[d]

    def c_player_visible(self, c):
        self.ctx.player.visible = c.get("value", True)
        # an invisible player (cutscene camera) must not stand in anyone's way
        self.ctx.player.through = not self.ctx.player.visible

    def c_erase(self, c):
        t = self.target(c.get("target"))
        if t:
            t.erase()
            if c.get("perm"):
                self.st.erased.append(f"{self.ctx.map.id}:{t.id}")

    def c_camera(self, c):
        yield from self.ctx.camera_to(c.get("x"), c.get("y"), c.get("target"), c.get("frames", 60))

    # --- audio/visual -----------------------------------------------
    def c_se(self, c):
        audio.se(c["name"], c.get("vol", 1.0))

    def c_bgm(self, c):
        audio.bgm(c.get("name"), c.get("fade", 800))

    def c_bgs(self, c):
        audio.bgs(c.get("name"), c.get("fade", 800), c.get("vol", 1.0))

    def c_voice(self, c):
        audio.voice(c.get("name"))

    def c_shake(self, c):
        self.ctx.screen.shake(c.get("power", 4), c.get("frames", 30))
        if c.get("wait"):
            yield from self.wait(c.get("frames", 30))

    def c_flash(self, c):
        self.ctx.screen.flash(tuple(c.get("color", (255, 255, 255))), c.get("frames", 20))
        if c.get("wait"):
            yield from self.wait(c.get("frames", 20))

    def c_tint(self, c):
        self.ctx.screen.tint_to(tuple(c.get("color", (0, 0, 0, 0))), c.get("frames", 30))
        if c.get("wait"):
            yield from self.wait(c.get("frames", 30))

    def c_fade_out(self, c):
        yield from self.ctx.screen.fade_out(c.get("frames", 30), tuple(c.get("color", (0, 0, 0))))

    def c_fade_in(self, c):
        yield from self.ctx.screen.fade_in(c.get("frames", 30))

    def c_pic(self, c):
        self.ctx.pictures.show(c["id"], c.get("img"), c.get("x", 0), c.get("y", 0),
                               c.get("opacity", 255), c.get("fade", 0), c.get("center", False))
        if c.get("wait") and c.get("fade"):
            yield from self.wait(c["fade"])

    def c_pic_hide(self, c):
        self.ctx.pictures.hide(c["id"], c.get("fade", 0))
        if c.get("wait") and c.get("fade"):
            yield from self.wait(c["fade"])

    def c_ambient(self, c):
        self.ctx.lighting.set_ambient(tuple(c["color"]), c.get("frames", 60))

    def c_glitch(self, c):
        self.ctx.screen.glitch(c.get("frames", 20), c.get("power", 1.0))
        if c.get("wait"):
            yield from self.wait(c.get("frames", 20))

    # --- systems --------------------------------------------------------
    def c_save(self, c):
        yield from self.ctx.open_save()

    def c_foresee(self, c):
        """Lead signal: the radio plays my own voice from 11 seconds ahead. Starts the HUD countdown;
        'then' runs when it reaches zero (the moment the radio described)."""
        audio.se("foresee", 0.8)
        audio.se("static", 0.35)
        self.ctx.screen.glitch(8, 0.35)
        self.ctx.start_foresight(c.get("short") or c["text"], c.get("then"), c.get("frames", 660))
        if c.get("show", True):
            yield from self.ctx.message.show({"who": "무전 · 11초 뒤의 나", "face": "radio", "text": c["text"],
                                              "style": "future"}, self.ctx)

    def c_checkpoint(self, c):
        """Retry point: a death after this restarts here (state as it is right now)."""
        self.ctx.checkpoint_save()

    def c_heal_all(self, c):
        self.st.hp = self.st.max_hp

    def c_lure(self, c):
        """A noise that idle monsters walk toward (banged pipe, dropped can). x/y default to this event."""
        x = c.get("x", self.event.x if self.event else self.ctx.player.x)
        y = c.get("y", self.event.y if self.event else self.ctx.player.y)
        self.ctx.traps.lure(x, y, c.get("r", 10), c.get("frames", 240))

    def c_noise_mask(self, c):
        """Something loud (pumps) covers my footsteps for a while: blind things hear nothing."""
        self.ctx.noise_mask = c.get("frames", 660)

    def c_chase(self, c):
        self.ctx.set_chase(c.get("on", True), c.get("event"))

    def c_game_over(self, c):
        yield from self.ctx.game_over(c.get("reason", ""))
        raise _Exit

    def c_ending(self, c):
        yield from self.ctx.ending(c["id"])
        raise _Exit

    def c_puzzle(self, c):
        result = yield from self.ctx.puzzle(c["kind"], c.get("args", {}))
        if c.get("var"):
            self.st.set_var(c["var"], result)
        branches = c.get("branches")
        if branches:
            key = "ok" if result == 1 else "fail" if result == 0 else "cancel"
            yield from self.run(branches.get(key, []))
        self.ctx.refresh_needed = True

    def c_hide(self, c):
        yield from self.ctx.hide_in(self.event, c.get("text"))

    def c_letterbox(self, c):
        self.ctx.letterbox_target = 1.0 if c.get("on", True) else 0.0
        if c.get("wait", True):
            yield from self.wait(24)

    def c_pattern(self, c):
        t = self.target(c.get("target"))
        if t:
            t.pattern = c.get("value", 1)
            t.walk_anime = c.get("anim", t.walk_anime)

    def c_opacity(self, c):
        t = self.target(c.get("target"))
        if not t:
            return
        frames = c.get("frames", 0)
        start = t.opacity
        for i in range(frames):
            t.opacity = int(start + (c["value"] - start) * (i + 1) / frames)
            yield
        t.opacity = c["value"]

    def c_sheet(self, c):
        t = self.target(c.get("target"))
        if t:
            t.sheet = c.get("name")
            t.image = None

    def c_controls(self, c):
        yield from self.ctx.show_controls()

    def c_catch_scene(self, c):
        """The catch animation (jump scare) without the game over - for scripted deaths that rewind."""
        from game.monsters import MonsterDirector
        yield from self.run(MonsterDirector.catch_cmds(c.get("blind", False)))

    def c_cutscene(self, c):
        yield from self.ctx.cutscene(c["id"])

    def c_scene(self, c):
        yield from self.ctx.call_scene(c["name"], c.get("args", {}))

    def c_monster(self, c):
        ev = self.target(c.get("target"))
        if ev:
            self.ctx.monsters.command(ev, c)

    # --- randomness -------------------------------------------------------
    def c_wait_rand(self, c):
        yield from self.wait(random.randint(c.get("min", 60), c.get("max", 240)))

    def c_se_rand(self, c):
        names = c["names"]
        vol = c.get("vol", 1.0)
        audio.se(random.choice(names), vol * random.uniform(0.6, 1.0))
