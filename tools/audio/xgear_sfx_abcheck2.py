# -*- coding: utf-8 -*-
"""音の第 2 段の聴き比べのラン（xgear.CCSoundAB 3 + xgear.CCSfxRec）の出口の録音を 1 つずつ切り分け、書き出した WAV と突き合わせる。
   同じ量を 2 通りで測る = UE の中で鳴った波 ↔ ファイル × 設定の音量 0.8。全体の帯と、300 Hz より下だけの帯の 2 つで倍率を出す
   = 🔴 UE の出口で低音だけが削られていないか（DIAG.md §5 の未測定）。倍率 = 波形の重ね合わせ（いちばん合う位置の最小二乗）。

  py -3 -X utf8 tools/audio/xgear_sfx_abcheck2.py <UE のログ> <録音の WAV> [--md 出力]
  読む行: [CC-SOUND-REC] 録り始め・[CC-SOUND-AB] S2 聴き比べ N / 37  名前（…）  ▶ 第 1 段 / 第 2 段（版 a）
  通り = 第 2 段の 37 個とも「全体の倍率」と「低音の倍率」の差が ± 1.0 dB の内・録音のクリップ 0・鳴らなかった音 0。
"""
import argparse
import datetime as dt
import math
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy.signal import correlate, resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_weight as W  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def wall(line):
    m = TS.match(line)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = map(int, m.groups())
    return dt.datetime(y, mo, d, h, mi, s, ms * 1000)


def fit(seg, z):
    """seg の中で z がいちばん合う位置と最小二乗の倍率（dB）。返り = (倍率 dB, 位置 標本, 相関)"""
    if len(seg) < len(z) + 2 or float(np.sum(z * z)) <= 0:
        return None, 0, 0.0
    c = correlate(seg, z, mode="valid")
    k = int(np.argmax(c))
    g = float(c[k]) / float(np.sum(z * z))
    w = seg[k:k + len(z)]
    r = float(c[k]) / (math.sqrt(float(np.sum(w * w)) * float(np.sum(z * z))) + 1e-20)
    return (20 * math.log10(g) if g > 0 else None), k, r


def low(x, fs):
    pad = int(0.25 * fs)
    return W.band(x, fs, None, 300)[pad:pad + len(x)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("wav")
    ap.add_argument("--md", default="")
    ap.add_argument("--vol", type=float, default=0.8)
    a = ap.parse_args()
    L = open(a.log, encoding="utf-8", errors="replace").read().splitlines()
    t0 = next((wall(l) for l in L if "[CC-SOUND-REC] 録り始め" in l), None)
    if t0 is None:
        print("🔴 録り始めの行が無い")
        return 1
    ev = []
    for l in L:
        if "[CC-SOUND-AB] S2 聴き比べ " not in l or "▶" not in l:
            continue
        m = re.search(r"聴き比べ (\d+) / (\d+)\s+(\w+)（", l)
        if not m:
            continue
        kind = "none" if "無し" in l else ("s1" if "▶ 第 1 段" in l else "s2")
        ev.append(((wall(l) - t0).total_seconds(), int(m.group(1)), m.group(3), kind))
    y, fs = sf.read(a.wav, dtype="float64", always_2d=True)
    mono = y.mean(axis=1)
    clip = int(np.sum(np.abs(y) >= 0.999))
    rows = []
    for i, (t, idx, name, kind) in enumerate(ev):
        if kind == "none":
            continue
        t1 = ev[i + 1][0] if i + 1 < len(ev) else t + 3.0
        seg = mono[int(max(0.0, t - 0.3) * fs): int(min(len(mono) / fs, t1) * fs)]
        src = os.path.join(ROOT, "assets", "audio", "cc", "new2" if kind == "s2" else "new", name + ".wav")
        if not os.path.isfile(src):
            rows.append((idx, name, kind, None, None, None, None))
            continue
        z, zfs = sf.read(src, dtype="float64", always_2d=True)
        z = resample_poly(z.mean(axis=1), fs, zfs) * a.vol
        z = z[: int(min(len(z), 1.2 * fs))]
        g, k, r = fit(seg, z)
        gl, _, rl = fit(low(seg, fs), low(z, fs))
        lag = 1000.0 * (k / fs - 0.3)
        rows.append((idx, name, kind, g, gl, lag, r))
    out = ["# 第 2 段の聴き比べの録音 ↔ 書き出した WAV（%s）" % os.path.basename(a.wav), "",
           "- 倍率 = 録音の中の波 ÷（ファイル × 音量 %.1f）・dB。全体と 300 Hz より下で同じなら、出口で低音は削られていない。" % a.vol, "",
           "| # | 名前 | 段 | 全体の倍率 dB | 300 Hz より下の倍率 dB | 差 dB | 呼び出し → 音の頭 ms | 相関 |", "|---:|---|---|---:|---:|---:|---:|---:|"]
    bad, miss, n2 = 0, 0, 0
    d2 = []
    for idx, name, kind, g, gl, lag, r in rows:
        if g is None or gl is None:
            miss += 1
            out.append("| %d | `%s` | %s | 🔴 鳴っていない・読めない | | | | |" % (idx, name, "第 2 段" if kind == "s2" else "第 1 段"))
            continue
        d = gl - g
        if kind == "s2":
            n2 += 1
            d2.append(d)
            if abs(d) > 1.0:
                bad += 1
        out.append("| %d | `%s` | %s | %.1f | %.1f | %+.1f%s | %.0f | %.2f |" % (idx, name, "第 2 段" if kind == "s2" else "第 1 段", g, gl, d, " 🔴" if (kind == "s2" and abs(d) > 1.0) else "", lag, r))
    g2 = [g for _, _, kind, g, _, _, _ in rows if kind == "s2" and g is not None]
    head = "[SFX2-AB] %s 第 2 段 %d 個・全体の倍率 %.2f〜%.2f dB・低音の倍率 − 全体 = %+.2f〜%+.2f dB（線 ± 1.0）・差が線の外 %d・読めない %d・録音のクリップ %d" % (
        "✅" if (bad == 0 and miss == 0 and clip == 0 and n2 > 0) else "🔴", n2, min(g2) if g2 else 0, max(g2) if g2 else 0, min(d2) if d2 else 0, max(d2) if d2 else 0, bad, miss, clip)
    out.insert(2, "- " + head)
    print(head)
    txt = "\n".join(out) + "\n"
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)
    return 0 if (bad == 0 and miss == 0 and clip == 0 and n2 > 0) else 2


if __name__ == "__main__":
    sys.exit(main())
