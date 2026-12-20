# -*- coding: utf-8 -*-
"""RI1 段 1b: 回復の弾の 1 拍（0.05 秒刻みの止めた姿 13 コマ）で、傘の幅・高さ・位置を画素で数える（UE なし）。
  弾の画素 = 「同じ秒の、弾を出していない枚（off）」との差が 20 以上で、緑が赤と青より強い画素（ロックの角は窓の外 = 窓は弾の通る所だけ）。
使い方: py -3 -X utf8 pulse_px.py <1 拍の撮りの dir> <頭 pn|pk|po> [窓 x0,y0,x1,y1（割合）= 0.40,0.10,0.80,0.52]"""
import sys

import numpy as np
from PIL import Image

d, head = sys.argv[1], sys.argv[2]
win = tuple(float(v) for v in (sys.argv[3] if len(sys.argv) > 3 else "0.40,0.10,0.80,0.52").split(","))


def load(n):
    a = np.asarray(Image.open("%s/%s_s_1_start.png" % (d, n)).convert("RGB"), dtype=np.float32)
    h, w = a.shape[:2]
    return a[int(win[1] * h):int(win[3] * h), int(win[0] * w):int(win[2] * w)]


off = load("off")
rows = []
for i in range(13):
    tt = 0.60 + 0.05 * i
    a = load("%s%03d" % (head, round(tt * 100)))
    dif = np.abs(a - off).max(axis=2) >= 20
    green = (a[..., 1] > a[..., 0] + 6) & (a[..., 1] > a[..., 2] + 6)
    m = dif & green
    if m.sum() < 30:
        rows.append((tt, 0, 0, 0, 0, 0))
        continue
    ys, xs = np.nonzero(m)
    # 外れた点を除く: 5〜95 % の幅
    x0, x1 = np.percentile(xs, [3, 97])
    y0, y1 = np.percentile(ys, [3, 97])
    rows.append((tt, int(m.sum()), x1 - x0, y1 - y0, float(np.median(xs)), float(np.median(ys))))
print("撃ってからの秒 ｜ 弾の画素 ｜ 幅 px ｜ 高さ px ｜ 中心 x・y px（窓の中）")
for r in rows:
    print("%.2f ｜ %6d ｜ %5.0f ｜ %5.0f ｜ %5.0f・%5.0f" % r)
ws = [r[2] for r in rows if r[1] > 0]
hs = [r[3] for r in rows if r[1] > 0]
ar = [r[1] for r in rows if r[1] > 0]
print("幅 最大 ÷ 最小 = %.2f（%.0f / %.0f px）｜ 高さ 最大 ÷ 最小 = %.2f ｜ 画素の数 最大 ÷ 最小 = %.2f" % (max(ws) / max(min(ws), 1), max(ws), min(ws), max(hs) / max(min(hs), 1), max(ar) / max(min(ar), 1)))
