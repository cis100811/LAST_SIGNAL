"""v2.5 voice cast: re-record every voiced line with one consistent neural voice per character (Microsoft Edge
neural TTS via edge-tts, free, no key; only the game's own script text is sent), then place each line in its
space so it sounds recorded, not synthesized:

  room   : people speaking in the control room — close mic, small-room early reflections, room tone, breath
  radio  : heard through a handset — band-limited, saturated, squelch clicks, static bed
  tape   : 07's last recording — radio + tape hiss, wow/flutter, dropouts
  pa     : facility announcement — horn band, long hall reverb with pre-delay
  ghost  : the unknown voice on the radio — radio, pitched down, stuttered, heavy static

The previous mixed Typecast/Qwen/Supertonic files are kept in legacy/voice_v23 (not shipped).
"""
from __future__ import annotations

import asyncio
import io
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy import signal

from synth import DST, SR, bp, hp, lp, noise, reverb, save

TMP = Path(__file__).resolve().parent / "_voice_tmp"

# one voice per character (rate / pitch nudges keep the two shared male voices apart)
CAST = {
    # people talk faster than TTS defaults; a slow, even pace is what reads as "AI"
    "hero":     ("ko-KR-InJoonNeural", "+8%", "-2Hz"),              # 정비 기사 07 (you)
    "lead":     ("ko-KR-HyunsuMultilingualNeural", "+4%", "-8Hz"),  # 당직 책임자: lower, clipped
    "comms":    ("ko-KR-HyunsuMultilingualNeural", "+14%", "+3Hz"), # 통신 담당: younger, quicker
    "measure":  ("ko-KR-SunHiNeural", "+12%", "-2Hz"),              # 계측 담당
    "pa":       ("ko-KR-SunHiNeural", "+0%", "-5Hz"),               # 시설 방송 (recorded announcer)
    "staff":    ("ko-KR-SunHiNeural", "+16%", "+8Hz"),              # 대피 중인 직원 (panicking)
    "research": ("ko-KR-InJoonNeural", "+12%", "+6Hz"),             # 연구원 over the radio
    "ghost":    ("ko-KR-InJoonNeural", "-2%", "-16Hz"),             # my own voice, a little wrong
    "nurse":    ("ko-KR-SunHiNeural", "+6%", "-10Hz"),              # 의료동 간호사 (v3 afterimage)
}

# id: (role, text as spoken, space).  No added "…" pauses: the synthesizer stretches them into dead air.
LINES = {
    # ---- v2.7 opening: control room, 02:15-02:16 (call sign 07 is read "공칠")
    "o_rising":     ("measure", "비쓰리 코일 출력, 또 올라가요.", "room"),
    "b_howmuch":    ("lead", "얼마나?", "room"),
    "o_double":     ("measure", "십 분 만에 두 배예요. 허용치 거의 다 왔어요.", "room"),
    "o_call07":     ("lead", "공칠 불러 봐.", "room"),
    "o_comms_call": ("comms", "공칠, 통제실. 지금 어디예요?", "room"),
    "o_07_where":   ("hero", "격납실 도착했어요. 차단 패널 열었어요.", "radio"),
    "o_lead_order": ("lead", "회선 끊는 대로 바로 보고해. 다른 건 건드리지 말고.", "room"),
    "o_07_ok":      ("hero", "알겠습니다. 금방 끝나요.", "radio"),
    "p_hear":       ("hero", "통제실, 들립니까?", "radio"),
    "o_comms_yes":  ("comms", "네, 들려요. 말씀하세요.", "room"),
    "o_comms_no":   ("comms", "공칠? 응답이 없어요.", "room"),
    "o_comms_log":  ("comms", "이상한데요. 방금 무전, 송신 기록이 없어요. 수신 기록만 있어요.", "room"),
    "o_lead_what":  ("lead", "무슨 소리야. 다 같이 들었잖아.", "room"),
    "o_same":       ("measure", "방금이랑 똑같아요. 숨소리까지.", "room"),
    "o_eleven":     ("comms", "십일 초요. 수신이 송신보다 십일 초 먼저 들어왔어요.", "room"),
    "o_lead_out":   ("lead", "공칠! 당장 손 놓고 올라와!", "room"),
    "o_over":       ("measure", "코일 출력, 한계치 넘었어요!", "room"),
    "pa_warning":   ("pa", "경고.", "pa"),
    "pa_emergency": ("pa", "시설 내부 비상 상황이 감지되었습니다.", "pa"),
    "pa_evacuate":  ("pa", "모든 인원은 지정된 대피 구역으로 이동하십시오.", "pa"),
    "staff_door":   ("staff", "왜 안 열려!", "room_far"),
    "o_lead_power": ("lead", "주전원이 나가서 잠긴 거야. 수동 개방 키 가져와!", "room"),
    "o_lead_07":    ("lead", "공칠, 응답해. 공칠!", "room"),
    # ---- 02:16:24, B-3 containment: 07 hears the same call through his handset
    "o_lead_07_r":  ("lead", "공칠, 응답해. 공칠!", "radio"),
    "o_07_hurt":    ("hero", "통제실.", "close"),
    "last_listen":  ("hero", "듣고 있다면.", "tape"),
    "last_power":   ("hero", "전력을, 비상 발전기를.", "tape"),
    "last_never":   ("hero", "그리고 절대로.", "tape"),
    "last_dont":    ("hero", "내 목소리에 대답하지 마. 그건 내가 아니야.", "tape"),
    # ---- six hours later, lobby
    "p_wakeup":     ("hero", "통제실?", "close"),
    "i_lobby":      ("hero", "로비? 난 격납실에 있었는데.", "close"),
    "p_leave":      ("hero", "여기서 나가야 해.", "close"),
    # ---- medical: the earlier 07 on the radio
    "unknown_dontgo": ("ghost", "지하에 가지 마.", "ghost"),
    # ---- v3.0 signal afterimages (echo: the facility replaying that night - distant, haunted room)
    "e1_lead1":     ("lead", "공칠! 정신 차려. 거의 다 왔어.", "echo"),
    "e1_07_1":      ("hero", "통제실, 들립니까.", "echo"),
    "e1_lead2":     ("lead", "그래, 들려. 다 들려. 이제 무전기 내려놔.", "echo"),
    "e1_07_2":      ("hero", "대답하지 마. 내 목소리에.", "echo"),
    "e1_lead3":     ("lead", "말하지 마. 숨만 쉬어. 의료동까지만 가면 돼.", "echo"),
    "e2_nurse1":    ("nurse", "심박, 멈췄어요. 두 시 오십일 분.", "echo"),
    "e2_lead1":     ("lead", "공칠.", "echo"),
    "e2_nurse2":    ("nurse", "방금, 무전기에서 공칠 목소리가.", "echo"),
    "e2_lead2":     ("lead", "당장 꺼요. 그리고 아무도 대답하지 마세요.", "echo"),
    "e3_prev1":     ("hero", "누가 듣고 있다면. 의료동에 있는 나한테.", "echo"),
    "e3_prev2":     ("hero", "너도 결국 여기까지 왔구나. 나처럼.", "echo"),
    "e4_07_1":      ("hero", "통제실, 차단 패널 열었어요. 회선 끊을게요.", "echo"),
    "e4_07_2":      ("hero", "들려. 내 목소리가, 먼저 들려.", "echo"),
    # ---- v3.3 chapter 5: the control floor at 03:12, and 07's restored work report
    "e5_comms1":    ("comms", "또 들어와요. 공칠 호출 번호로.", "echo"),
    "e5_lead1":     ("lead", "공칠은 의료동에 있어. 이십일 분 전에, 죽었어.", "echo"),
    "e5_comms2":    ("comms", "그런데 이건, 로비에서 송신된 거예요.", "echo"),
    "e5_measure1":  ("measure", "팀장님, 녹음 장치는요?", "echo"),
    "e5_lead3":     ("lead", "켜 둬. 대답은 하지 말고. 누군가는, 이걸 들어야 하니까.", "echo"),
    "e5_lead2":     ("lead", "전원 철수해.", "echo"),
    "g_lobby1":     ("ghost", "거기, 누구 있어요? 나, 로비에 있어요. 문이 안 열려요.", "radio"),
    "g_lobby2":     ("ghost", "대답해 줘요. 제발.", "radio"),
    "r07_report":   ("hero", "통제실, 정비 공칠. 승강기 회로 패널 정비 끝났습니다. 표식 피복이 다 삭아서 벗겨 냈고요. 노랑하고 파랑, 원래 자리에서 서로 바꿔 물렸습니다. 일지는 내일 쓸게요.", "tape"),
}

rng = np.random.default_rng(11)


async def _tts(text, voice, rate, pitch, path):
    c = __import__("edge_tts").Communicate(text, voice, rate=rate, pitch=pitch)
    await c.save(str(path))


def tts(lid, text, role):
    TMP.mkdir(exist_ok=True)
    p = TMP / f"{lid}.mp3"
    if not p.exists() or p.stat().st_size == 0:
        v, rate, pitch = CAST[role]
        for attempt in range(5):
            try:
                asyncio.run(_tts(text, v, rate, pitch, p))
                break
            except Exception as e:      # transient service hiccups
                print("  retry", lid, type(e).__name__)
                import time
                time.sleep(2 + attempt * 2)
        else:
            raise RuntimeError(f"tts failed: {lid}")
    x, sr = sf.read(str(p), dtype="float64")
    if x.ndim > 1:
        x = x.mean(axis=1)
    x = signal.resample_poly(x, SR, sr)
    return squeeze(trim(x))


def squeeze(x, thr=0.006, keep=0.08, longest=0.13):
    """Shorten silent gaps between words: synthesized speech leaves even, over-long pauses."""
    env = np.convolve(np.abs(x), np.ones(240) / 240, "same")
    quiet = env < thr * np.max(np.abs(x))
    out, i, n = [], 0, len(x)
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            gap = j - i
            if gap > longest * SR:
                k = int(keep * SR)
                h = k // 2
                fade = np.linspace(1, 0, h)
                out.append(x[i:i + h] * fade)
                out.append(x[j - h:j] * fade[::-1])
            else:
                out.append(x[i:j])
            i = j
        else:
            j = i
            while j < n and not quiet[j]:
                j += 1
            out.append(x[i:j])
            i = j
    return np.concatenate(out)


def trim(x, thr=0.012):
    env = np.convolve(np.abs(x), np.ones(256) / 256, "same")
    idx = np.where(env > thr)[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(0.03 * SR))
    b = min(len(x), idx[-1] + int(0.08 * SR))
    return x[a:b]


def compress(x, thr=0.25, ratio=3.0):
    env = np.maximum.accumulate(np.abs(x)[::-1])[::-1] * 0 + np.abs(signal.lfilter([0.02], [1, -0.98], np.abs(x)))
    g = np.where(env > thr, (thr + (env - thr) / ratio) / (env + 1e-9), 1.0)
    return x * g


def early(x, taps):
    out = np.copy(x)
    for d, a in taps:
        n = int(d * SR)
        out[n:] += x[:-n] * a
    return out


def breath(dur=0.28, amp=0.025):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.sin(np.pi * t / dur) ** 2
    return bp(noise(n), 500, 3200) * env * amp


def room_tone(n, amp):
    return lp(noise(n), 900) * amp + bp(noise(n), 100, 160) * amp * 0.6


def pad(x, a=0.03, b=0.12):
    return np.concatenate([np.zeros(int(a * SR)), x, np.zeros(int(b * SR))])


def radio_chain(x, lo=320, hi=3300, drive=2.2, static=0.02):
    y = bp(x, lo, hi, 3)
    y = np.tanh(y * drive / (np.max(np.abs(y)) + 1e-9)) * 0.7
    n = len(y)
    y = y + hp(noise(n), 2000) * static
    click = hp(noise(int(0.012 * SR)), 1500) * 0.5
    sq = np.concatenate([click, hp(noise(int(0.06 * SR)), 1800) * 0.12])
    return np.concatenate([sq, y, sq[::-1] * 0.8])


def space(x, kind):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.8
    if kind == "room_nb":       # very short line: no breath in front (it reads as a laugh)
        x = early(compress(hp(x, 90)), [(0.007, 0.18), (0.016, 0.12)])
        x = reverb(x, 0.6, 0.14, 5000, 0.008)
        return pad(x + room_tone(len(x), 0.004))
    if kind in ("room", "room_far", "close"):
        x = hp(x, 90)
        x = compress(x)
        if kind == "room_far":
            x = lp(x, 6000)
            x = early(x, [(0.011, 0.2), (0.023, 0.12)])
            x = reverb(x, 0.8, 0.22, 4000, 0.01)
        elif kind == "room":
            x = early(x, [(0.007, 0.18), (0.016, 0.12), (0.029, 0.07)])
            x = reverb(x, 0.45, 0.12, 5000, 0.006)
        else:   # close, alone in a concrete lobby: dry, a slight slap off the walls
            x = early(x, [(0.019, 0.1), (0.041, 0.05)])
            x = reverb(x, 1.0, 0.1, 3500, 0.015)
        x = x + room_tone(len(x), 0.004)
        return pad(x)
    if kind == "radio":
        return pad(radio_chain(hp(x, 120)), 0.03, 0.2)
    if kind == "tape":
        n = len(x)
        t = np.arange(n) / SR
        wow = 1 + 0.004 * np.sin(2 * np.pi * 0.7 * t) + 0.0015 * np.sin(2 * np.pi * 6.3 * t)
        idx = np.clip(np.cumsum(wow) - 1, 0, n - 1)
        x = np.interp(idx, np.arange(n), x)
        y = radio_chain(x, 260, 3600, 1.8, 0.012)
        y = y + lp(noise(len(y)), 5000) * 0.012               # tape hiss
        drop = np.ones(len(y))
        for _ in range(2):
            s = rng.integers(len(y) // 4, len(y) - 2000)
            drop[s:s + int(0.03 * SR)] = 0.35
        return pad(y * drop, 0.05, 0.25)
    if kind in ("pa", "pa_cut"):
        y = bp(x, 260, 5200, 2)
        y = np.tanh(y * 1.6 / (np.max(np.abs(y)) + 1e-9))
        if kind == "pa_cut":
            cut = int(len(y) * 0.92)
            y = y[:cut] * np.concatenate([np.ones(cut - 400), np.linspace(1, 0, 400)])
            y = np.concatenate([y, hp(noise(int(0.08 * SR)), 1200) * 0.4])
        y = reverb(pad(y, 0.02, 0.2), 1.6, 0.4, 3200, 0.05)
        return trim(y, 0.004)
    if kind == "echo":
        # a memory replayed by the facility's receivers: the room is there, but far, washed and slightly detuned
        n = len(x)
        t = np.arange(n) / SR
        wob = 1 + 0.003 * np.sin(2 * np.pi * 0.45 * t)
        idx = np.clip(np.cumsum(wob) - 1, 0, n - 1)
        y = np.interp(idx, np.arange(n), hp(compress(x), 160))
        y = bp(y, 180, 6500)
        y = early(y, [(0.013, 0.22), (0.031, 0.15), (0.052, 0.08)])
        y = reverb(y, 1.9, 0.32, 3200, 0.02)
        y = y + bp(noise(len(y)), 800, 5000) * 0.006
        return pad(y, 0.05, 0.25)
    if kind == "ghost":
        y = np.copy(x)
        # one signal dropout instead of stutter, so the words stay clear
        y = radio_chain(y, 330, 3200, 2.0, 0.025)
        y = y + bp(noise(len(y)), 600, 4000) * 0.015 * (rng.random(len(y)) > 0.6)
        return pad(reverb(y, 0.8, 0.18, 2800), 0.05, 0.2)
    raise ValueError(kind)


def tail_trim(y, thr=0.006, keep=0.35):
    """Let the room ring out briefly, then stop: the game waits for a line to finish before the next one."""
    env = np.convolve(np.abs(y), np.ones(512) / 512, "same")
    idx = np.where(env > thr * np.max(np.abs(y)) / 0.8)[0]
    if not len(idx):
        return y
    end = min(len(y), idx[-1] + int(keep * SR))
    out = y[:end].copy()
    f = min(int(0.12 * SR), len(out))
    out[-f:] *= np.linspace(1, 0, f)
    return out


def main(only=None):
    for lid, (role, text, kind) in LINES.items():
        if only and lid not in only:
            continue
        x = tts(lid, text, role)
        y = space(x, kind)
        y = tail_trim(y)
        save("voice", lid, y, 0.82 if kind not in ("pa", "pa_cut") else 0.78)
        print(f"voice {lid:24s} {role:9s} {kind:8s} {len(y) / SR:4.1f}s")


if __name__ == "__main__":
    main(set(sys.argv[1:]) or None)
