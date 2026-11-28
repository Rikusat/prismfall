# -*- coding: utf-8 -*-
"""音の第 3 段: Ric が聴く用のフォルダ（第 2 段 ↔ 第 3 段）と、出来事の表・数の表を作る。

  py -3 -X utf8 tools/audio/xgear_sfx_listen3.py [--out-dir tools/look/beta/sfx3/final]
  聴く用 = assets/audio/cc/listen/stage3/（git の外・前の聴く用 listen/*.wav・listen/stage2/ は触らない）:
     NN_<名前>_1_stage2.wav（第 2 段の口で鳴る音 = 芯は第 2 段・残りは第 1 段）→ NN_<名前>_2_stage3.wav（→ _3_stage3_b.wav・_4_stage3_c.wav = 版）。
     番号 = 聴く順（影響度の高い順 = cc_sfx_specs3.json の listen_first = xgear.CCSoundAB 6 と同じ）。第 3 段だけの音（橋の軋み・中立・風・結晶の鳴り）は _2_stage3 だけ。
     🔴 大きさは試合と同じ（ファイル × 設定の既定の音量 0.8）。ループ（4 つの空・風・灯・飛行）は頭の 12 秒（尻 1 秒で消す）。
     連打する音には 3 秒の連打（試合の速さ・揺らしつき）も置く: NN_<名前>_9_train_stage2.wav・_9_train_stage3.wav
  出来事の表 = <out-dir>/event_table.md・数の表 = sound_table.md
"""
import argparse
import json
import os
import shutil
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_weight as W  # noqa: E402
import xgear_sfx_judge3 as J3  # noqa: E402
import xgear_sfx_listen2 as L2  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

AUD = os.path.join(ROOT, "assets", "audio", "cc")
OUT = os.path.join(AUD, "listen", "stage3")
RATE3 = {"ui_move": 10.0, "ui_tick": 8.0, "cap_tick": 2.0, "countdown": 1.0, "bridge_creak": 1.2}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "tools", "look", "beta", "sfx3", "final"))
    a = ap.parse_args()
    _s1, S1, S2, S3, s3 = J3.spec_of()
    order = [n for n in s3.get("listen_first", []) if n in S3 and S3[n].get("pick") and S3[n]["pick"] in (S3[n].get("cands") or {})]
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    os.makedirs(a.out_dir, exist_ok=True)
    nfile = 0
    miss = []
    rows = []
    for i, n in enumerate(order, 1):
        s = S3[n]
        p3 = os.path.join(AUD, "new3", n + ".wav")
        if not os.path.isfile(p3):
            miss.append(n)
            continue
        y3, fs = L2.rd(p3)
        p2 = os.path.join(AUD, "new2", n + ".wav") if n in S2 else (os.path.join(AUD, "new", n + ".wav") if n in S1 else None)
        loop = bool(s.get("loop"))

        def cut(y):
            if not loop:
                return y
            z = y[: int(12.0 * fs)].copy()
            k = int(1.0 * fs)
            z[-k:] *= np.linspace(1, 0, k)
            z[: int(0.3 * fs)] *= np.linspace(0, 1, int(0.3 * fs))
            return z
        y2 = None
        if p2 and os.path.isfile(p2):
            y2, _ = L2.rd(p2)
            L2.wr(os.path.join(OUT, "%02d_%s_1_stage2.wav" % (i, n)), cut(y2), fs); nfile += 1
        L2.wr(os.path.join(OUT, "%02d_%s_2_stage3.wav" % (i, n)), cut(y3), fs); nfile += 1
        nv = int(s.get("variants", 1))
        vs = [y3]
        for k, sfx in ((3, "_b"), (4, "_c"))[: max(0, nv - 1)]:
            pv = os.path.join(AUD, "new3", n + sfx + ".wav")
            if os.path.isfile(pv):
                v, _ = L2.rd(pv)
                vs.append(v)
                L2.wr(os.path.join(OUT, "%02d_%s_%d_stage3_%s.wav" % (i, n, k, sfx[1:])), v, fs); nfile += 1
        rate = s.get("rate_hz") or RATE3.get(n)
        if rate and not loop:
            j = s.get("jitter") or {}
            if y2 is not None:
                L2.wr(os.path.join(OUT, "%02d_%s_9_train_stage2.wav" % (i, n)), L2.train_wave([y2], fs, float(rate), float(j.get("pitch_pct", 0)), float(j.get("vol_db", 0))), fs); nfile += 1
            L2.wr(os.path.join(OUT, "%02d_%s_9_train_stage3.wav" % (i, n)), L2.train_wave(vs, fs, float(rate), float(j.get("pitch_pct", 0)), float(j.get("vol_db", 0))), fs); nfile += 1
        f3 = W.measure(y3, fs, n)
        f2 = W.measure(y2, fs, n) if y2 is not None else None
        rows.append((i, n, s.get("label", n), s.get("event", ""), loop, f2, f3, len(y2) / fs * 1000 if y2 is not None else None, len(y3) / fs * 1000))
    L = ["# 出来事の表（第 3 段・聴く順）", "", "| 番 | 名前 | 日本語の名 | 鳴らす出来事 |", "|---:|---|---|---|"]
    L += ["| %d | `%s` | %s | %s |" % (i, n, lab, ev) for i, n, lab, ev, *_ in rows]
    open(os.path.join(a.out_dir, "event_table.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    L = ["# 数の表（第 2 段の口の音 → 第 3 段・ファイルのまま）", "", "| 番 | 名前 | 長さ ms | 大きさ LUFS | low_db（段）| punch（段）|", "|---:|---|---|---|---|---|"]
    for i, n, lab, ev, loop, f2, f3, ms2, ms3 in rows:
        def ab(k):
            return ("%.1f → %.1f" % (f2[k], f3[k])) if f2 else ("— → %.1f" % f3[k])
        L.append("| %d | `%s`%s | %s | %s | %s | %s |" % (i, n, "（ループ）" if loop else "", ("%.0f → %.0f" % (ms2, ms3)) if ms2 else "— → %.0f" % ms3, ab("lufs"), ab("low_db"), ab("punch_db")))
    open(os.path.join(a.out_dir, "sound_table.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("[SFX3-LISTEN] %s 聴く用 %d 個（音 %d）→ %s ｜ 表 → %s%s" % ("✅" if not miss else "🔴", nfile, len(rows), os.path.relpath(OUT, ROOT), os.path.relpath(a.out_dir, ROOT),
                                                         ("・🔴 第 3 段の WAV が無い %s" % miss) if miss else ""))
    return 1 if miss else 0


if __name__ == "__main__":
    sys.exit(main())
