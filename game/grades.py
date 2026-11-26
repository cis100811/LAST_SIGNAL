"""v3.3 colour grading: every area gets its own light, so the facility stops being one grey corridor.

Applied to the lit scene (after lighting, before UI): a multiply tint (what colour the light is) and a small
additive lift (what colour the shadows lean to). A map's json may override with "grade": [[mul], [add]].
"""
from __future__ import annotations

GRADES = {
    #            multiply (light colour)   add (shadow colour)
    "central":  ((222, 232, 255), (0, 2, 7)),     # cold fluorescent office blue
    "power":    ((255, 222, 172), (13, 6, 0)),     # sodium lamps, oil, rust: amber
    "research": ((196, 244, 250), (0, 6, 9)),     # clinical cyan, glass and monitors
    "medical":  ((212, 250, 204), (2, 8, 3)),     # sickly green, disinfectant
    "ctrl":     ((188, 212, 255), (0, 4, 13)),    # CRT blue: the room is lit by screens
    "drain":    ((176, 232, 226), (0, 7, 9)),     # deep teal water
    "basement": ((255, 192, 176), (11, 0, 0)),    # rust and old blood
    "hall":     ((222, 196, 255), (7, 0, 13)),    # violet: the echoes
    "final":    ((255, 186, 212), (11, 0, 6)),    # crimson / magenta core
}
# when a switch changes the place (central with power back on: warmer, steadier light)
GRADES_SW = {
    ("central", "power_on"): ((236, 238, 255), (0, 2, 5)),
    ("ctrl", "ctrl_alarm"): ((255, 170, 170), (12, 0, 0)),
}


def grade_for(map_id, data, state):
    g = data.get("grade") if isinstance(data, dict) else None
    if g:
        return tuple(g[0]), tuple(g[1])
    for (mid, sw), val in GRADES_SW.items():
        if mid == map_id and state.sw(sw):
            return val
    return GRADES.get(map_id)
