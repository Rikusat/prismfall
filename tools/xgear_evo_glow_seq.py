# -*- coding: utf-8 -*-
"""xgear_evo_glow_seq.py — 🔴 v197 §3: 光量 = 段（docs/74 §2.4）を**同じランの中で**画素で測る。

  なぜ同じランか: 別ランの枚は PE / ドローン / 文字が動いて画素が揃わない（v197 実測 = 陰性対照の方が差が大きく出た）。
  → `xgear.InspectStageSeq "1;3;1;2"` で 1 ランの中で段を切り替え、各段の枚を撮る（A-B-A' で揺らぎを A'/A から読む）。

  窓は人が決めない: `[KSPT-WIN]`（機体の幾何中心の射影と画面上の高さ）を毎秒ログから読んで、その周りに置く。
  測るもの = 窓の平均輝度 / 発光画素（輝度 > --thresh）/ 発光画素の平均輝度 / 発光画素の色相（彩度重み）/
            窓の外側（同じ大きさの額縁）との輝度差 = 遠くから「読める」かの指標。

  使い方:
    py -3 tools/xgear_evo_glow_seq.py --log <log> --dir <png dir> --tag k_d3 [--thresh 110]
"""
from __future__ import annotations

import argparse
import colorsys
import glob
import io
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_practice_light import read_png_rgb

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

RE_SEQ = re.compile(r"\[INSPECT-SEQ\] t=([\d.]+)s 段の系列 (\d+)/(\d+) → 段 (\d)")
RE_WIN = re.compile(r"\[KSPT-WIN\] t=([\d.]+) 原点=\(([-\d.]+),([-\d.]+)\) / \*\*幾何中心=\(([-\d.]+),([-\d.]+)\)\*\*"
                    r" 正規化\(([-\d.]+),([-\d.]+)\) / 画面上の高さ≒\*\*([-\d.]+)px\*\* / 画面 (\d+)x(\d+)")
RE_GLOW = re.compile(r"EvoGlow=([\d.]+)/([\d.]+)/([\d.]+)")
RE_ARM = re.compile(r"xgear\.InspectArmM = \"([\d.]+)\"")


def parse_log(path):
    seq, wins, glow, arm = [], [], None, None
    with io.open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_SEQ.search(line)
            if m:
                seq.append((float(m.group(1)), int(m.group(4))))
                continue
            m = RE_WIN.search(line)
            if m:
                wins.append((float(m.group(1)), float(m.group(4)), float(m.group(5)), float(m.group(8)),
                             int(m.group(9)), int(m.group(10))))
                continue
            m = RE_GLOW.search(line)
            if m and glow is None:
                glow = tuple(float(v) for v in m.groups())
            m = RE_ARM.search(line)
            if m:
                arm = float(m.group(1))
    return seq, wins, glow, arm


def stage_at(seq, t):
    st = None
    for ts, s in seq:
        if ts <= t + 0.05:
            st = s
    return st


def win_at(wins, t):
    best = None
    for w in wins:
        if w[0] <= t + 0.6:
            best = w
    return best


def measure(path, cx, cy, hpx, thresh):
    w, h, nch, px = read_png_rgb(path)
    hw = max(28.0, 1.6 * hpx)      # 機体は円盤 = 横に広い
    hh = max(18.0, 1.0 * hpx)
    x0, x1 = int(max(0, cx - hw)), int(min(w, cx + hw))
    y0, y1 = int(max(0, cy - hh)), int(min(h, cy + hh))

    def region(ax0, ax1, ay0, ay1):
        n = 0; sl = 0.0; g = 0; gl = 0.0; hx = hy = hwgt = 0.0
        for y in range(ay0, ay1):
            row = y * w * nch
            for x in range(ax0, ax1):
                i = row + x * nch
                r, gg, b = px[i], px[i + 1], px[i + 2]
                L = 0.2126 * r + 0.7152 * gg + 0.0722 * b
                n += 1; sl += L
                if L > thresh:
                    g += 1; gl += L
                    hh_, ss, vv = colorsys.rgb_to_hsv(r / 255.0, gg / 255.0, b / 255.0)
                    hx += ss * math.cos(2 * math.pi * hh_); hy += ss * math.sin(2 * math.pi * hh_); hwgt += ss
        hue = (math.degrees(math.atan2(hy, hx)) % 360.0) if hwgt > 1e-6 else float("nan")
        return dict(n=n, mean=sl / max(1, n), glow=g, glow_mean=gl / max(1, g), hue=hue)

    inner = region(x0, x1, y0, y1)
    # 額縁（窓の外側・同じ厚み）= 背景の明るさ
    bx0, bx1 = int(max(0, x0 - (x1 - x0) * 0.5)), int(min(w, x1 + (x1 - x0) * 0.5))
    by0, by1 = int(max(0, y0 - (y1 - y0) * 0.5)), int(min(h, y1 + (y1 - y0) * 0.5))
    outer_all = region(bx0, bx1, by0, by1)
    # 額縁の平均 = (外枠の和 − 内側の和) / (外枠の画素 − 内側の画素)
    on = outer_all["n"] - inner["n"]
    omean = (outer_all["mean"] * outer_all["n"] - inner["mean"] * inner["n"]) / max(1, on)
    inner["frame_mean"] = omean
    inner["contrast"] = inner["mean"] - omean
    inner["box"] = (x0, y0, x1, y1)
    return inner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--thresh", type=float, default=110.0)
    a = ap.parse_args()
    seq, wins, glow, arm = parse_log(a.log)
    shots = sorted(glob.glob(os.path.join(a.dir, "%s_shot_*_t*.png" % a.tag)))
    print("[EVO-GLOW-SEQ] %s ｜ アーム %s m ｜ EvoGlow=%s ｜ 系列 %s ｜ KSPT-WIN %d 行 ｜ 枚 %d"
          % (a.tag, arm, glow, [(t, s) for t, s in seq], len(wins), len(shots)))
    print("  %-8s %4s %6s %8s %8s %8s %8s %7s %6s  %s" % ("t", "段", "倍率", "窓平均", "額縁", "差", "発光px", "発光平均", "色相", "窓(px)"))
    rows = []
    for sh in shots:
        m = re.search(r"_t([\d.]+)\.png$", sh)
        t = float(m.group(1)) if m else -1
        st = stage_at(seq, t)
        wn = win_at(wins, t)
        if st is None or wn is None:
            print("  %-8.1f 🔴 段または窓が読めない（系列 %s / 窓 %s）" % (t, st, wn))
            continue
        mul = glow[st - 1] if glow else float("nan")
        r = measure(sh, wn[1], wn[2], wn[3], a.thresh)
        r.update(t=t, stage=st, mul=mul)
        rows.append(r)
        print("  %-8.1f %4d %6.2f %8.1f %8.1f %8.1f %8d %7.1f %6.1f  %s" % (
            t, st, mul, r["mean"], r["frame_mean"], r["contrast"], r["glow"], r["glow_mean"], r["hue"], r["box"]))
    by = {}
    for r in rows:
        by.setdefault(r["stage"], []).append(r)
    if 1 in by and 3 in by:
        a1 = by[1][0]; b3 = by[3][0]
        print("  段 3 / 段 1（同じラン）: 窓平均 ×%.2f / 差（対額縁）%.1f → %.1f / 発光px ×%.2f / 発光平均 ×%.2f / 色相差 %.1f°"
              % (b3["mean"] / max(1e-6, a1["mean"]), a1["contrast"], b3["contrast"],
                 b3["glow"] / max(1, a1["glow"]), b3["glow_mean"] / max(1e-6, a1["glow_mean"]),
                 abs((b3["hue"] - a1["hue"] + 180) % 360 - 180)))
        if len(by[1]) >= 2:
            a2 = by[1][1]
            print("  揺らぎ（段 1 → 段 1'）: 窓平均 ×%.2f / 発光px ×%.2f（これより小さい差は読まない）"
                  % (a2["mean"] / max(1e-6, a1["mean"]), a2["glow"] / max(1, a1["glow"])))
    if 2 in by and 1 in by:
        a1 = by[1][0]; s2 = by[2][0]
        print("  段 2 / 段 1: 窓平均 ×%.2f / 発光px ×%.2f / 発光平均 ×%.2f"
              % (s2["mean"] / max(1e-6, a1["mean"]), s2["glow"] / max(1, a1["glow"]), s2["glow_mean"] / max(1e-6, a1["glow_mean"])))


if __name__ == "__main__":
    main()
