# -*- coding: utf-8 -*-
"""前の仮の音（XGearCCSound の合成 33 個）を、C++ と同じ式で WAV に書き出す。

- 表は tools/ue/cpp_src/XGear/XGearCCSound.cpp の GR[] を読む（写しを持たない = 真実源は C++）。
- 式は UXGearCCSfxSynth::OnGenerateAudio と同じ（声 1 本・枠 0・最後に tanh）。
- 音量 = 呼び出しの Gain 1 × 設定の既定（全体 0.8 × 効果 / 知らせ 1.0）= 試合で鳴る大きさ。
- 出力 = assets/audio/cc/old/<名前>.wav（48 kHz・モノ・float32）。git には入れない（.gitignore）。

使い方: py -3 -X utf8 tools/audio/xgear_sfx_old_render.py [--out DIR] [--vol 0.8]
"""
import argparse
import math
import os
import re
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear", "XGearCCSound.cpp")
SR = 48000

ROW = re.compile(
    r'\{\s*TEXT\("(?P<name>[a-z0-9_]+)"\),\s*TEXT\("(?P<label>[^"]*)"\),\s*'
    r'(?P<cat>\d+),\s*(?P<wave>\d+),\s*(?P<f0>[-\d.]+)f,\s*(?P<f1>[-\d.]+)f,\s*(?P<dur>[-\d.]+)f,\s*'
    r'(?P<atk>[-\d.]+)f,\s*(?P<noise>[-\d.]+)f,\s*(?P<gain>[-\d.]+)f,\s*(?P<n0>-?\d+),\s*(?P<n1>-?\d+),\s*'
    r'(?P<n2>-?\d+),\s*(?P<ns>[-\d.]+)f\s*\}'
)


def read_table(path):
    text = open(path, encoding="utf-8").read()
    start = text.index("const FRecipe GR[] = {")
    end = text.index("};", start)
    rows = []
    for m in ROW.finditer(text[start:end]):
        d = m.groupdict()
        rows.append({
            "name": d["name"], "label": d["label"], "cat": int(d["cat"]), "wave": int(d["wave"]),
            "f0": float(d["f0"]), "f1": float(d["f1"]), "dur": float(d["dur"]), "atk": float(d["atk"]),
            "noise": float(d["noise"]), "gain": float(d["gain"]),
            "notes": (int(d["n0"]), int(d["n1"]), int(d["n2"])), "note_sec": float(d["ns"]),
        })
    return rows


def render(idx, rc, vol):
    """UXGearCCSfxSynth の声 1 本（枠 0）。返り = float64 の配列（tanh の前）。"""
    dt = 1.0 / SR
    n_max = int(math.ceil(rc["dur"] * SR)) + 2
    out = np.zeros(n_max, dtype=np.float64)
    rng = (22222 + idx * 7919 + 0 * 104729) & 0xFFFFFFFF
    t = 0.0
    ph = 0.0
    lp = 0.0
    f0, f1, dur, atk = rc["f0"], rc["f1"], rc["dur"], rc["atk"]
    ns = rc["note_sec"]
    notes = rc["notes"]
    for n in range(n_max):
        if t >= dur:
            out = out[:n]
            break
        if ns > 0.0:
            ni = min(int(t / ns), 2)
            f = f0 * math.pow(2.0, notes[ni] / 12.0)
            tn = t - ni * ns
            span = ns if ni < 2 else max(0.05, dur - 2.0 * ns)
            env = min(1.0, tn / 0.004) * math.exp(-4.0 * tn / span)
        else:
            f = f0 * math.pow(f1 / f0, t / dur)
            env = (t / atk) if t < atk else math.exp(-4.0 * (t - atk) / max(0.01, dur - atk))
        ph += f * dt
        ph -= math.floor(ph)
        w = rc["wave"]
        if w == 1:
            osc = 1.0 - 4.0 * abs(ph - 0.5)
        elif w == 2:
            osc = 0.8 * math.tanh(3.0 * math.sin(2.0 * math.pi * ph))
        elif w == 3:
            osc = 2.0 * ph - 1.0
        else:
            osc = math.sin(2.0 * math.pi * ph)
        rng ^= (rng << 13) & 0xFFFFFFFF
        rng ^= rng >> 17
        rng ^= (rng << 5) & 0xFFFFFFFF
        nz = rng / 4294967295.0 * 2.0 - 1.0
        lp += 0.25 * (nz - lp)
        out[n] = vol * rc["gain"] * env * ((1.0 - rc["noise"]) * osc + rc["noise"] * 2.0 * lp)
        t += dt
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "assets", "audio", "cc", "old"))
    ap.add_argument("--vol", type=float, default=0.8, help="設定の既定 = 全体 0.8 × 効果 / 知らせ 1.0")
    a = ap.parse_args()
    rows = read_table(SRC)
    if len(rows) != 33:
        print(f"🔴 表の行が 33 ではない: {len(rows)}（XGearCCSound.cpp の GR[] の書式が変わった？）")
        return 2
    os.makedirs(a.out, exist_ok=True)
    for i, rc in enumerate(rows):
        y = np.tanh(render(i, rc, a.vol)).astype(np.float32)   # C++ の最後の tanh（重なっても割れない）
        sf.write(os.path.join(a.out, rc["name"] + ".wav"), y, SR, subtype="FLOAT")
    print(f"✅ 前の音 {len(rows)} 個 → {a.out}（音量 {a.vol}・48 kHz・モノ・float32）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
