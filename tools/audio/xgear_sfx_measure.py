# -*- coding: utf-8 -*-
"""効果音の WAV を測る（CC は耳で聞けない = 数で確かめる）。

測る物（1 ファイルごと）:
  len_ms      ファイルの長さ
  lead_ms     頭の無音 = 最初に |x| が -60 dBFS（0.001）を越えるまで
  audible_ms  鳴っている長さ = 頭から、最後に -60 dBFS を越えた所まで
  peak_db     標本の最大（dBFS）
  tpeak_db    4 倍に上げて読んだ最大（標本の間で 0 dBFS を越えるか = 真の最大の近似）
  rms_db      鳴っている所の RMS（dBFS）
  lufs_k      鳴っている所の K 重みの平均（BS.1770 の式・短い音もゲートなしで 1 窓）= 種類ごとに揃える物差し
  lufs_i      BS.1770 の積分（0.4 秒窓・ゲートあり）。0.4 秒より短い音は空
  tail_db     最後の 2 ms の最大（dBFS）= 尻の切れ。-60 より大きい = 鳴っている途中で切れる（プチ音）
  clip_n      |x| ≥ 0.999 の標本の数
  dc          直流のずれ（平均）
  loop_seam_db  ループの音だけ: 終わり → 始めのつなぎ目の跳び（dBFS・小さいほど良い）

使い方:
  py -3 -X utf8 tools/audio/xgear_sfx_measure.py DIR_or_WAV [...] [--csv out.csv] [--md out.md] [--loops a,b,...]
"""
import argparse
import csv
import glob
import math
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import lfilter, resample_poly

SIL = 1e-3   # -60 dBFS


def db(x):
    return 20.0 * math.log10(max(float(x), 1e-12))


def kweight(y, fs):
    """BS.1770 の K 重み（高域の棚 + 低域の切り）。pyloudnorm と同じ係数の作り方。"""
    G, Q, fc = 3.999843853973347, 0.7071752369554196, 1681.974450955533
    A = 10.0 ** (G / 40.0)
    w0 = 2.0 * math.pi * fc / fs
    al = math.sin(w0) / (2.0 * Q)
    cw = math.cos(w0)
    sa = math.sqrt(A)
    b = [A * ((A + 1) + (A - 1) * cw + 2 * sa * al), -2 * A * ((A - 1) + (A + 1) * cw), A * ((A + 1) + (A - 1) * cw - 2 * sa * al)]
    a = [(A + 1) - (A - 1) * cw + 2 * sa * al, 2 * ((A - 1) - (A + 1) * cw), (A + 1) - (A - 1) * cw - 2 * sa * al]
    y = lfilter(np.array(b) / a[0], np.array(a) / a[0], y)
    fc2, Q2 = 38.13547087602444, 0.5003270373238773
    w0 = 2.0 * math.pi * fc2 / fs
    al = math.sin(w0) / (2.0 * Q2)
    cw = math.cos(w0)
    b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]
    a = [1 + al, -2 * cw, 1 - al]
    return lfilter(np.array(b) / a[0], np.array(a) / a[0], y)


def lufs_integrated(yk, fs):
    blk, hop = int(0.4 * fs), int(0.1 * fs)
    if len(yk) < blk:
        return None
    zs = np.array([np.mean(yk[s:s + blk] ** 2) for s in range(0, len(yk) - blk + 1, hop)])
    ls = -0.691 + 10 * np.log10(np.maximum(zs, 1e-20))
    g1 = zs[ls > -70.0]
    if len(g1) == 0:
        return None
    rel = -0.691 + 10 * math.log10(np.mean(g1)) - 10.0
    g2 = zs[(ls > -70.0) & (ls > rel)]
    if len(g2) == 0:
        return None
    return -0.691 + 10 * math.log10(np.mean(g2))


def measure(path, is_loop=False):
    y, fs = sf.read(path, dtype="float64", always_2d=True)
    ch = y.shape[1]
    m = y.mean(axis=1) if ch > 1 else y[:, 0]
    n = len(m)
    ab = np.abs(m)
    on = np.nonzero(ab >= SIL)[0]
    r = {"name": os.path.splitext(os.path.basename(path))[0], "sr": fs, "ch": ch, "len_ms": 1000.0 * n / fs}
    if len(on) == 0:
        r.update({"lead_ms": None, "audible_ms": 0.0, "peak_db": db(ab.max() if n else 0), "tpeak_db": None, "rms_db": None,
                  "lufs_k": None, "lufs_i": None, "tail_db": None, "clip_n": 0, "dc": 0.0, "loop_seam_db": None})
        return r
    i0, i1 = int(on[0]), int(on[-1]) + 1
    act = m[i0:i1]
    up = resample_poly(m, 4, 1)
    yk = kweight(m, fs)[i0:i1]
    tail = ab[max(0, n - int(0.002 * fs)):]
    seam = None
    if is_loop and n > 8:
        jump = abs(m[0] - m[-1])
        step = float(np.median(np.abs(np.diff(m)))) + 1e-12
        seam = db(jump)
        r["loop_seam_ratio"] = jump / step   # つなぎ目の跳び ÷ 普段の 1 標本の差（1〜3 なら目立たない）
    r.update({
        "lead_ms": 1000.0 * i0 / fs,
        "audible_ms": 1000.0 * (i1 - i0) / fs,
        "peak_db": db(ab.max()),
        "tpeak_db": db(np.abs(up).max()),
        "rms_db": db(math.sqrt(float(np.mean(act ** 2)))),
        "lufs_k": -0.691 + 10 * math.log10(max(float(np.mean(yk ** 2)), 1e-20)),
        "lufs_i": lufs_integrated(kweight(m, fs), fs),
        "tail_db": db(tail.max()) if len(tail) else None,
        "clip_n": int(np.sum(ab >= 0.999)),
        "dc": float(np.mean(m)),
        "loop_seam_db": seam,
    })
    return r


def fmt(v, nd=1):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


COLS = ["name", "len_ms", "lead_ms", "audible_ms", "peak_db", "tpeak_db", "rms_db", "lufs_k", "lufs_i", "tail_db", "clip_n", "loop_seam_db"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--csv")
    ap.add_argument("--md")
    ap.add_argument("--loops", default="", help="ループとして読む名前（カンマ区切り）。名前に _loop を含む物は自動")
    a = ap.parse_args()
    loops = set(x for x in a.loops.split(",") if x)
    files = []
    for p in a.paths:
        files += sorted(glob.glob(os.path.join(p, "*.wav"))) if os.path.isdir(p) else [p]
    rows = []
    for f in files:
        nm = os.path.splitext(os.path.basename(f))[0]
        rows.append(measure(f, is_loop=(nm in loops or "_loop" in nm or nm.startswith("amb_"))))
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as fp:
            w = csv.DictWriter(fp, fieldnames=COLS + ["sr", "ch", "dc", "loop_seam_ratio"], extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow(r)
    lines = ["| 名前 | 長さ ms | 頭の無音 ms | 鳴る長さ ms | 最大 dBFS | 真の最大 dBTP | RMS dBFS | 大きさ LUFS(K) | LUFS-I | 尻 dBFS | クリップ | つなぎ目 dBFS |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        lines.append("| " + " | ".join(fmt(r.get(c)) for c in COLS) + " |")
    out = "\n".join(lines)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(out + "\n")
    print(out)
    bad_tail = [r["name"] for r in rows if r.get("tail_db") is not None and r["tail_db"] > -60.0 and not ("_loop" in r["name"] or r["name"].startswith("amb_") or r["name"] in loops)]
    bad_clip = [r["name"] for r in rows if r.get("clip_n", 0) > 0 or (r.get("tpeak_db") is not None and r["tpeak_db"] > 0.0)]
    print(f"\n[SFX-MEASURE] ファイル {len(rows)}・尻が切れている（最後の 2 ms > -60 dBFS）{len(bad_tail)} {bad_tail[:12]}・クリップ / 真の最大 > 0 dBTP {len(bad_clip)} {bad_clip[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
