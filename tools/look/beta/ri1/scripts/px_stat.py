# -*- coding: utf-8 -*-
"""RI1 段 1: 枚の画素の数え（UE なし）。
  白飛び = 3 色とも 250 以上の画素の割合（%）・明るい = L* ≥ 90 の割合・平均の明るさ（0〜255）
  差 = 2 枚の間で、どれかの色が 24 以上違う画素の割合（%）と、その画素の箱
使い方:
  py -3 -X utf8 px_stat.py stat <枚>…                 1 枚ずつの数
  py -3 -X utf8 px_stat.py diff <枚 A> <枚 B> [x0,y0,x1,y1（割合）]   2 枚の差（窓を付けられる）"""
import sys
import numpy as np
from PIL import Image


def load(p, win=None):
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)
    if win:
        h, w = a.shape[:2]
        x0, y0, x1, y1 = win
        a = a[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)]
    return a


def lstar(a):
    c = a / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return np.where(y > 0.008856, 116.0 * np.cbrt(y) - 16.0, 903.3 * y)


mode = sys.argv[1]
if mode == "stat":
    for p in sys.argv[2:]:
        a = load(p)
        clip = float((a.min(axis=2) >= 250).mean() * 100)
        br = float((lstar(a) >= 90).mean() * 100)
        print("%-44s 白飛び %.2f%% ｜ L* ≥ 90 %.2f%% ｜ 平均 %.1f" % (p[-44:], clip, br, float(a.mean())))
elif mode == "diff":
    win = tuple(float(v) for v in sys.argv[4].split(",")) if len(sys.argv) > 4 else None
    a, b = load(sys.argv[2], win), load(sys.argv[3], win)
    d = np.abs(a - b).max(axis=2)
    m = d >= 24
    n = int(m.sum())
    box = ""
    if n:
        ys, xs = np.nonzero(m)
        box = " ｜ 箱 x %d〜%d・y %d〜%d" % (xs.min(), xs.max(), ys.min(), ys.max())
    print("差の画素（どれかの色が 24 以上）= %d（%.3f%%）｜ 差の平均 %.2f%s" % (n, m.mean() * 100, float(d.mean()), box))
