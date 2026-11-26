"""Convert reusable legacy v1.9.0 audio (made for this game) into the new layout as OGG."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "legacy" / "v190" / "assets" / "audio" / "cinematic"
DST = ROOT / "assets" / "audio"

SE = {
    "step1": "gameplay_step_concrete_1", "step2": "gameplay_step_concrete_2",
    "step_tile1": "gameplay_step_tile_1", "step_tile2": "gameplay_step_tile_2",
    "step_metal1": "gameplay_step_metal_1", "step_metal2": "gameplay_step_metal_2",
    "step_soft1": "gameplay_step_soft_1", "step_soft2": "gameplay_step_soft_2",
    "mstep1": "distant_metal_step_01", "mstep2": "distant_metal_step_02", "mstep3": "distant_metal_step_03",
    "item": "gameplay_pickup", "objective": "objective_update", "paper": "gameplay_paper",
    "door_open": "gameplay_door_open", "door_close": "gameplay_door_close", "door_locked": "gameplay_door_locked",
    "door_unlock": "gameplay_door_unlock", "locker_open": "gameplay_hide_enter", "locker_close": "gameplay_hide_exit",
    "hurt": "gameplay_hurt", "monster_alert": "gameplay_threat_alert", "monster_search": "gameplay_threat_search",
    "heartbeat": "gameplay_heartbeat", "elevator": "gameplay_lift", "generator": "gameplay_generator",
    "valve": "gameplay_valve", "device_ok": "gameplay_device_accept", "device_ng": "gameplay_device_denied",
    "static": "radio_static_light", "static_heavy": "radio_static_heavy", "radio": "radio_signal",
    "spark": "electric_spark", "flicker": "light_flicker", "glitch": "monitor_glitch", "drop": "metal_object_drop",
    "debris": "debris_fall", "drip1": "water_drop_01", "drip2": "water_drop_02", "alarm": "alarm_main",
    "card_ok": "card_access", "card_ng": "card_denied", "beep": "computer_beep",
    "rumble": "facility_rumble_light", "rumble_heavy": "facility_rumble_heavy", "security_door": "security_door_close",
    "core": "gameplay_core", "metal": "gameplay_metal", "breath_wake": "human_wakeup_breath_130",
    "warning": "warning_soft", "title_reveal": "title_reveal", "ending_hit": "gameplay_ending",
}
BGM = {
    "title": "title_theme", "ambient": "gameplay_music_ambient", "tension": "gameplay_music_tension",
    "chase": "gameplay_music_chase", "ending_escape": "ending170_escape_music",
    "ending_shutdown": "ending170_shutdown_music", "ending_witness": "ending170_witness_music",
}
BGS = {
    "tone_central": "gameplay_room_tone_central", "tone_power": "gameplay_room_tone_power",
    "tone_research": "gameplay_room_tone_research", "tone_medical": "gameplay_room_tone_medical",
    "tone_basement": "gameplay_room_tone_basement", "tone_final": "gameplay_room_tone_final",
    "hum": "opening_electric_hum", "vent": "opening_ventilation",
    "amb_escape": "ending170_escape_ambience", "amb_shutdown": "ending170_shutdown_ambience",
    "amb_witness": "ending170_witness_ambience",
}
VOICE = ["researcher_b3", "control_check", "a_rising", "b_howmuch", "a_allowed", "a_continues", "b_report",
         "c_wait", "b_why", "c_signal", "c_internal_notoutside", "b_where", "c_inside", "a_tremor", "pa_warning",
         "pa_emergency", "pa_evacuate", "staff_door", "p_control", "p_hear", "p_answer", "unknown_dontgo",
         "pa_interrupted", "last_listen", "last_power", "last_never", "p_wakeup", "p_what", "p_leave", "player_wakeup"]
OPENING = ["opening_chaos", "opening_normal", "opening_unsettling", "opening_wakeup", "opening_warning"]


def convert(src: Path, dst: Path, quality=0.5):
    data, sr = sf.read(str(src), always_2d=True)
    dst.parent.mkdir(parents=True, exist_ok=True)
    peak = np.abs(data).max() or 1
    if peak > 1:
        data = data / peak
    write_ogg(dst, data, sr)
    return data.shape[0] / sr


def write_ogg(dst: Path, data, sr):
    """libsndfile's vorbis encoder can crash on very large single writes: stream in chunks."""
    if data.ndim == 1:
        data = data[:, None]
    with sf.SoundFile(str(dst), "w", sr, data.shape[1], format="OGG", subtype="VORBIS") as fh:
        for i in range(0, data.shape[0], 8192):
            fh.write(data[i:i + 8192])


def main():
    n = 0
    for group, table in (("se", SE), ("bgm", BGM), ("bgs", BGS)):
        for new, old in table.items():
            src = SRC / f"{old}.wav"
            if not src.exists():
                print("missing", src.name)
                continue
            dur = convert(src, DST / group / f"{new}.ogg")
            n += 1
            if group != "se":
                print(f"{group}/{new}: {dur:.1f}s")
    for v in VOICE:
        src = SRC / f"{v}.wav"
        if src.exists():
            convert(src, DST / "voice" / f"{v}.ogg")
            n += 1
    for o in OPENING:
        src = SRC / f"{o}.wav"
        if src.exists():
            dur = convert(src, DST / "bgs" / f"{o}.ogg")
            print(f"bgs/{o}: {dur:.1f}s")
            n += 1
    print("converted", n)


if __name__ == "__main__":
    sys.exit(main())
