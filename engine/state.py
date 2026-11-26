"""Persistent game state: switches, variables, self-switches, inventory, records, save/load."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

from . import config

SAVE_VERSION = 1
SAVE_SLOTS = 6


@dataclass
class GameState:
    switches: dict[str, bool] = field(default_factory=dict)
    variables: dict[str, float] = field(default_factory=dict)
    self_switches: dict[str, bool] = field(default_factory=dict)   # "map:event:A"
    items: dict[str, int] = field(default_factory=dict)
    item_order: list[str] = field(default_factory=list)
    documents: list[str] = field(default_factory=list)
    quests_done: list[str] = field(default_factory=list)
    objectives_done: list[str] = field(default_factory=list)
    visited_maps: list[str] = field(default_factory=list)
    map_id: str = ""
    x: int = 0
    y: int = 0
    direction: int = config.DOWN
    hp: int = 100
    max_hp: int = 100
    battery: float = 100.0
    flashlight: bool = True
    has_flashlight: bool = False
    playtime: float = 0.0
    deaths: int = 0
    chapter: str = ""
    ending: str = ""
    erased: list[str] = field(default_factory=list)    # erased events "map:event"
    event_pos: dict[str, list] = field(default_factory=dict)  # persisted moved events

    # --- switches & vars -------------------------------------------------
    def sw(self, name: str) -> bool:
        return bool(self.switches.get(name, False))

    def set_sw(self, name: str, value: bool = True):
        self.switches[name] = bool(value)

    def var(self, name: str) -> float:
        return self.variables.get(name, 0)

    def set_var(self, name: str, value):
        self.variables[name] = value

    def self_sw(self, map_id: str, ev_id: str, key: str) -> bool:
        return self.self_switches.get(f"{map_id}:{ev_id}:{key}", False)

    def set_self_sw(self, map_id: str, ev_id: str, key: str, value: bool = True):
        self.self_switches[f"{map_id}:{ev_id}:{key}"] = bool(value)

    # --- inventory -------------------------------------------------------
    def count(self, item: str) -> int:
        return self.items.get(item, 0)

    def has(self, item: str) -> bool:
        return self.items.get(item, 0) > 0

    def give(self, item: str, n: int = 1, max_stack: int = 99):
        cur = self.items.get(item, 0)
        new = max(0, min(max_stack, cur + n))
        if new <= 0:
            self.items.pop(item, None)
            if item in self.item_order:
                self.item_order.remove(item)
        else:
            self.items[item] = new
            if item not in self.item_order:
                self.item_order.append(item)

    def take(self, item: str, n: int = 1):
        self.give(item, -n)

    def add_document(self, doc_id: str) -> bool:
        if doc_id in self.documents:
            return False
        self.documents.append(doc_id)
        return True

    # --- persistence -----------------------------------------------------
    def to_dict(self) -> dict:
        d = asdict(self)
        d["_version"] = SAVE_VERSION
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "GameState":
        d = dict(d)
        d.pop("_version", None)
        known = {f for f in cls.__dataclass_fields__}
        st = cls(**{k: v for k, v in d.items() if k in known})
        # v2.4: first-aid kits became echo traps (one hit kills; healing meant nothing)
        if st.items.get("medicine"):
            n = st.items.pop("medicine")
            st.items["trap"] = min(5, st.items.get("trap", 0) + n)
            st.item_order = ["trap" if i == "medicine" else i for i in st.item_order]
            st.item_order = list(dict.fromkeys(st.item_order))
        # v2.4: B-2 chapter inserted between the lift and B-3; runs already past it skip it
        if "basement" in st.visited_maps and "c55" not in st.quests_done:
            for o in ("d_valve_w", "d_valve_e", "d_pump", "d_stairs"):
                if o not in st.objectives_done:
                    st.objectives_done.append(o)
            st.quests_done.append("c55")
            st.switches["drain_done"] = True
        return st


def save_dir() -> Path:
    p = config.user_dir() / "saves"
    p.mkdir(parents=True, exist_ok=True)
    return p


def slot_path(slot: int) -> Path:
    return save_dir() / f"slot{slot}.json"


def write_save(slot: int, state: GameState, meta: dict, thumb_png: bytes | None = None):
    payload = {"meta": {**meta, "time": time.time(), "version": config.VERSION}, "state": state.to_dict()}
    path = slot_path(slot)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
    if thumb_png:
        path.with_suffix(".png").write_bytes(thumb_png)


def read_save(slot: int) -> tuple[dict, GameState] | None:
    path = slot_path(slot)
    if not path.exists():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload["meta"], GameState.from_dict(payload["state"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def latest_slot() -> int | None:
    best, best_t = None, -1
    for s in range(SAVE_SLOTS):
        r = read_save(s)
        if r and r[0].get("time", 0) > best_t:
            best, best_t = s, r[0]["time"]
    return best
