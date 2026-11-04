# -*- coding: utf-8 -*-
"""xgear_evo_glow_px.py — 🔴 v197 §3: 光量 = 段（docs/74 §2.4）を**画素で**測る。

  INSPECT（同一框・同一露出・角度固定 xgear.InspectFixYaw・アーム固定/系列 xgear.InspectArmSeq）で
  段 1 / 2 / 3 を撮った枚を並べ、被写体の窓の中で:
    発光被覆 = 輝度 > --thresh の画素数 / 平均輝度（窓・発光画素）/ 発光画素の平均色相（彩度重み）
  を出す。陰性対照 = 倍率を全部 1.0 にした段 3 の枚（段 1 と差が出ないこと）。
  色相は**段で変わらない**こと（docs/74 §5 = 色相は変えず輝度だけ）= 発光画素の色相差 ≤ --hue-tol。

  使い方:
    py -3 tools/xgear_evo_glow_px.py --box 0.30,0.25,0.70,0.85 \\
        s1=<png> s2=<png> s3=<png> neg=<png> [d1_8=<png> ...]
  ラベル = 任意（表の行名）。
"""
from __future__ import annotations

import argparse
import colorsys
import io
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_practice_light import read_png_rgb   # PNG 読みは 1 箇所（2 実装にしない）

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")


def measure(path, box, thresh, step=1):
    w, h, nch, px = read_png_rgb(path)
    x0, y0, x1, y1 = int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h)
    n = 0; lum_sum = 0.0
    glow = 0; glow_lum = 0.0
    hx = hy = 0.0; hw = 0.0
    minx = miny = 10 ** 9; maxx = maxy = -1
    for y in range(y0, y1, step):
        row = y * w * nch
        for x in range(x0, x1, step):
            i = row + x * nch
            r, g, b = px[i], px[i + 1], px[i + 2]
            L = 0.2126 * r + 0.7152 * g + 0.0722 * b
            n += 1; lum_sum += L
            if L > thresh:
                glow += 1; glow_lum += L
                hh, ss, vv = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
                wgt = ss
                hx += wgt * math.cos(2 * math.pi * hh); hy += wgt * math.sin(2 * math.pi * hh); hw += wgt
                minx = min(minx, x); maxx = max(maxx, x); miny = min(miny, y); maxy = max(maxy, y)
    hue = (math.degrees(math.atan2(hy, hx)) % 360.0) if hw > 1e-6 else float("nan")
    sat = (math.hypot(hx, hy) / hw) if hw > 1e-6 else 0.0
    return dict(w=w, h=h, n=n, mean=lum_sum / max(1, n), glow=glow, glow_mean=glow_lum / max(1, glow),
                hue=hue, hue_coh=sat, bbox=(minx, miny, maxx, maxy) if maxx >= 0 else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--box", default="0.30,0.25,0.70,0.85")
    ap.add_argument("--thresh", type=float, default=110.0)
    ap.add_argument("--hue-tol", type=float, default=12.0)
    ap.add_argument("items", nargs="+", help="label=path.png")
    a = ap.parse_args()
    box = tuple(float(v) for v in a.box.split(","))
    print("[EVO-GLOW-PX] 窓 = %s（画面比）/ 発光 = 輝度 > %.0f" % (a.box, a.thresh))
    print("  %-10s %9s %9s %9s %9s %9s  %s" % ("ラベル", "窓平均", "発光画素", "発光平均", "色相°", "まとまり", "発光の bbox"))
    rows = {}
    for it in a.items:
        lab, path = it.split("=", 1)
        m = measure(path, box, a.thresh)
        rows[lab] = m
        print("  %-10s %9.1f %9d %9.1f %9.1f %9.2f  %s" % (lab, m["mean"], m["glow"], m["glow_mean"],
                                                         m["hue"], m["hue_coh"], m["bbox"]))
    if "s1" in rows and "s3" in rows:
        r1, r3 = rows["s1"], rows["s3"]
        print("  段 3 / 段 1: 発光画素 ×%.2f / 発光平均 ×%.2f / 色相差 %.1f°（許容 %.0f°）→ %s"
              % (r3["glow"] / max(1, r1["glow"]), r3["glow_mean"] / max(1e-6, r1["glow_mean"]),
                 abs((r3["hue"] - r1["hue"] + 180) % 360 - 180), a.hue_tol,
                 "✅ 輝度↑・色相不変" if (r3["glow"] > r1["glow"] and abs((r3["hue"] - r1["hue"] + 180) % 360 - 180) <= a.hue_tol)
                 else "🔴 条件を満たさない"))
    if "s1" in rows and "neg" in rows:
        r1, rn = rows["s1"], rows["neg"]
        print("  陰性対照（倍率 1.0 の段 3）/ 段 1: 発光画素 ×%.2f / 発光平均 ×%.2f → %s"
              % (rn["glow"] / max(1, r1["glow"]), rn["glow_mean"] / max(1e-6, r1["glow_mean"]),
                 "✅ 差が出ない" if abs(rn["glow"] - r1["glow"]) <= max(30, 0.08 * r1["glow"]) else "🔴 差が出ている"))


if __name__ == "__main__":
    main()
