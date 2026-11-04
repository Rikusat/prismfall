# -*- coding: utf-8 -*-
"""f1_stall_map.py — 🔴 v197 §1b: F-1 で「走ろうとして動けなかった地点」を地図に描く（UE ログから・推測なし）。

  入力 = UE ログ（XGear5.log のコピー）:
    [F1-GRIDPT] x,y,z,slope ...   = 実トレースの走行面（10m 格子・XG_DECK）… 背景（高さ色分け）
    [STALL] #n <Pawn> at(x,y) z=…  正体=…  = 引っかかりの地点（赤丸・番号）
  出力 = PNG（上 = +Y / 右 = +X の UE 世界座標・1px = 0.5m）と、地点の一覧（標準出力）。

  使い方:
    py -3 tools/f1_stall_map.py --log <log> --out assets/preview/F1/v197_f1_stalls.png --label before
"""
from __future__ import annotations

import argparse
import io
import math
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

RE_GRID = re.compile(r"\[F1-GRIDPT\] (.*)$")
RE_STALL = re.compile(r"\[STALL\] #(\d+) (\S+) at\(([-\d.]+),([-\d.]+)\) z=(-?\d+)cm 速度 ([\d.]+) m/s "
                      r"スロットル ([-\d.]+) 連続 ([\d.]+)s ｜ 正体=(.*?) ｜ 足元勾配 ([-\d.]+)° ｜ (\S+)")
RE_SUM = re.compile(r"\[STALL\] 集計 t=(\d+)s ｜ 機体 (\d+) ｜ 引っかかり \*\*(\d+) 回\*\*（接触あり (\d+) / 接触なし (\d+)）")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="")
    ap.add_argument("--half", type=float, default=215.0)
    ap.add_argument("--ppm", type=float, default=2.0, help="px / m")
    a = ap.parse_args()
    pts, stalls, sums = [], [], []
    with io.open(a.log, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m = RE_GRID.search(line)
            if m:
                for tok in m.group(1).split():
                    try:
                        x, y, z, sl = (float(v) for v in tok.split(","))
                        pts.append((x, y, z, sl))
                    except ValueError:
                        pass
                continue
            m = RE_STALL.search(line)
            if m:
                stalls.append(dict(n=int(m.group(1)), pawn=m.group(2), x=float(m.group(3)), y=float(m.group(4)),
                                   zcm=int(m.group(5)), sp=float(m.group(6)), thr=float(m.group(7)),
                                   dur=float(m.group(8)), who=m.group(9), slope=float(m.group(10)), kind=m.group(11)))
                continue
            m = RE_SUM.search(line)
            if m:
                sums.append(tuple(int(v) for v in m.groups()))
    print("[STALL-MAP] %s: 格子 %d 点 / 引っかかり %d 件 / 集計行 %d" % (a.label or a.log, len(pts), len(stalls), len(sums)))
    if sums:
        t, np_, ne, nc, nn = sums[-1]
        print("  最終集計 t=%ds: 機体 %d / 引っかかり **%d 回**（接触あり %d / なし %d）" % (t, np_, ne, nc, nn))
    for s in stalls:
        print("  #%d %-13s at(%7.1f,%7.1f) z=%5dcm 速度 %.2f スロットル %.2f 勾配 %5.1f° %s ｜ %s"
              % (s["n"], s["pawn"], s["x"], s["y"], s["zcm"], s["sp"], s["thr"], s["slope"], s["kind"], s["who"]))
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        print("  ⚠ PIL なし: PNG は出さない")
        return
    W = int(2 * a.half * a.ppm)
    im = Image.new("RGB", (W, W), (0, 0, 0))
    d = ImageDraw.Draw(im)

    def to_px(x, y):
        return (x + a.half) * a.ppm, (a.half - y) * a.ppm   # 上 = +Y

    if pts:
        zs = sorted(p[2] for p in pts)
        # 最頻の高さ（5cm）を基準に色分け: 基準 ±0.5m = 緑 / 高い = 白〜紫 / 低い = 青
        hist = {}
        for z in zs:
            k = round(z / 0.05)
            hist[k] = hist.get(k, 0) + 1
        mode = max(hist, key=hist.get) * 0.05
        cell = 10.0 * a.ppm
        for x, y, z, sl in pts:
            px, py = to_px(x, y)
            dz = z - mode
            if abs(dz) <= 0.5:
                col = (40, 160, 90)
            elif dz > 0:
                t = min(1.0, dz / 30.0)
                col = (int(120 + 135 * t), int(60 + 100 * t), int(160 + 95 * t))
            else:
                t = min(1.0, -dz / 30.0)
                col = (int(20 + 20 * t), int(40 + 60 * t), int(120 + 135 * t))
            d.rectangle([px - cell / 2, py - cell / 2, px + cell / 2, py + cell / 2], fill=col)
        d.text((8, 8), "%s  F-1 走行面（実トレース 10m 格子）最頻 z=%.2fm  緑=±0.5m / 紫=高い / 青=低い" % (a.label, mode),
               fill=(255, 255, 255))
    for r in (90, 150, 210):
        cx, cy = to_px(0, 0)
        d.ellipse([cx - r * a.ppm, cy - r * a.ppm, cx + r * a.ppm, cy + r * a.ppm], outline=(90, 90, 90))
    for s in stalls:
        px, py = to_px(s["x"], s["y"])
        rr = 7
        d.ellipse([px - rr, py - rr, px + rr, py + rr], outline=(255, 60, 60), width=2)
        d.text((px + rr + 2, py - 6), "#%d %s" % (s["n"], "自" if s["kind"] == "自機" else "b"), fill=(255, 120, 120))
    d.text((8, 24), "赤丸 = [STALL] 引っかかり %d 件（スロットルありで 1 m/s 未満が 1.0s）" % len(stalls), fill=(255, 150, 150))
    im.save(a.out)
    print("  PNG: %s" % a.out)


if __name__ == "__main__":
    main()
