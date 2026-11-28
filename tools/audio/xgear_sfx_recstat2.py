# -*- coding: utf-8 -*-
"""試合 1 本の出口の録音（xgear.CCSfxRec）と記録の行（[CC-SOUND-EV]）から、全体の数を読む（音の第 2 段の 7 の確かめ）。

  py -3 -X utf8 tools/audio/xgear_sfx_recstat2.py <UE のログ> <録音の WAV> [--label 名前] [--md 出力]（2 組まで並べられる: --log2 --wav2 --label2）
  出す数: 鳴った数（段ごと・版ごと・音ごとの上位）・同時に鳴っていた数の最大（記録の「声=」）・🔴 音割れ（|x| ≥ 0.999 の標本）・最大 dBFS・
          全体の大きさ（400 ms 窓の最大 / 中央・3 秒窓の最大・LUFS）・全体の低音の溜まり（300 Hz より下の 3 秒の RMS の最大 / 中央・dBFS = 出口の録音のまま）・
          300 Hz より下の力の割合（録音の全体）
"""
import argparse
import math
import os
import re
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight  # noqa: E402
import xgear_sfx_weight as W  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

EV = re.compile(r"\[CC-SOUND-EV\] t=([0-9.]+) (\w+) 音量=([0-9.]+) .*? 声=(\d+) 新(?:\s+段=(\d) 版=(\d))?")


def stat(log, wav):
    n_ev, by, st, voices = 0, {}, {}, 0
    for l in open(log, encoding="utf-8", errors="replace"):
        m = EV.search(l)
        if m:
            n_ev += 1
            by[m.group(2)] = by.get(m.group(2), 0) + 1
            voices = max(voices, int(m.group(4)))
            k = ("段 %s・版 %s" % (m.group(5), "abc"[int(m.group(6))])) if m.group(5) else "段の欄なし（第 1 段の版のビルド）"
            st[k] = st.get(k, 0) + 1
    y, fs = sf.read(wav, dtype="float64", always_2d=True)
    mono = y.mean(axis=1)
    R = {"events": n_ev, "by": by, "stage": st, "voices": voices, "sec": len(mono) / fs, "clip": int(np.sum(np.abs(y) >= 0.999)), "peak_db": W.db(np.abs(y).max())}
    k = kweight(mono, fs)
    for win, key in ((0.4, "mom"), (3.0, "st")):
        n = int(win * fs)
        c = np.concatenate([[0.0], np.cumsum(k * k)])
        v = -0.691 + 10 * np.log10(np.maximum((c[n::n // 4] - c[:-n:n // 4]) / n, 1e-20))
        R[key + "_max"], R[key + "_med"] = float(v.max()), float(np.median(v))
    pad = int(0.25 * fs)
    low = W.band(mono, fs, None, 300)[pad:pad + len(mono)]
    n3 = int(3.0 * fs)
    c = np.concatenate([[0.0], np.cumsum(low * low)])
    v = 10 * np.log10(np.maximum((c[n3::n3 // 4] - c[:-n3:n3 // 4]) / n3, 1e-20))
    R["low3_max"], R["low3_med"] = float(v.max()), float(np.median(v))
    R["low_pct"] = 100.0 * float(np.sum(low * low)) / max(float(np.sum(mono * mono)), 1e-20)
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("wav")
    ap.add_argument("--label", default="第 2 段")
    ap.add_argument("--log2", default="")
    ap.add_argument("--wav2", default="")
    ap.add_argument("--label2", default="第 1 段")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    sets = [(a.label, stat(a.log, a.wav))]
    if a.log2 and a.wav2:
        sets.append((a.label2, stat(a.log2, a.wav2)))
    L = ["## 試合 1 本の出口の録音（設定の音量 0.8 と出口の差 約 −9 dB を含む = 録音のまま）", "", "| 数 | " + " | ".join(s[0] for s in sets) + " |", "|---|" + "---:|" * len(sets)]

    def row(name, f):
        L.append("| %s | %s |" % (name, " | ".join(f(s[1]) for s in sets)))
    row("録音の長さ 秒", lambda r: "%.0f" % r["sec"])
    row("鳴った数（出来事）", lambda r: "%d" % r["events"])
    row("同時に鳴っていた数の最大", lambda r: "%d" % r["voices"])
    row("🔴 音割れ（|x| ≥ 0.999 の標本）", lambda r: "%d" % r["clip"])
    row("最大 dBFS", lambda r: "%.1f" % r["peak_db"])
    row("全体の大きさ 400 ms 窓 最大 / 中央 LUFS", lambda r: "%.1f / %.1f" % (r["mom_max"], r["mom_med"]))
    row("全体の大きさ 3 秒窓 最大 / 中央 LUFS", lambda r: "%.1f / %.1f" % (r["st_max"], r["st_med"]))
    row("全体の低音の溜まり（300 Hz より下・3 秒の RMS）最大 / 中央 dBFS", lambda r: "%.1f / %.1f" % (r["low3_max"], r["low3_med"]))
    row("300 Hz より下の力の割合（録音の全体）", lambda r: "%.0f%%" % r["low_pct"])
    for lab, r in sets:
        L += ["", "%s: 段と版 = %s" % (lab, "・".join("%s %d" % kv for kv in sorted(r["stage"].items()))),
              "%s: 多い順 = %s" % (lab, "・".join("%s %d" % kv for kv in sorted(r["by"].items(), key=lambda kv: -kv[1])[:16]))]
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)
    return 0 if all(s[1]["clip"] == 0 for s in sets) else 2


if __name__ == "__main__":
    sys.exit(main())
