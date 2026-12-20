# -*- coding: utf-8 -*-
"""RI1 段 1b: 「機体を隠さない」（基準 S6）を画素で測る（UE なし）。
  場を自機の 16 m 前に出したコマ（fw150 = 段 1b / fo150 = 段 1 / nw150 = 杭なし = 床の板だけ）で、杭の束が重なる左の機体（KLIO）の窓の中を比べる。
  物差し = 「杭なし（板だけ）の枚」との差（= 杭が機体の上に足した変化だけを数える・床の板の色の変化は両方に在るので消える）:
     変わった画素 = どれかの色が 24 以上違う / 強く変わった = 64 以上。機体の窓 = 何も出していない枚で彩度の高い塊（機体の塗り）から決める。
使い方: py -3 -X utf8 mach_win.py <場の一式の dir> [<別の版の dir> …]"""
import sys

import numpy as np
from PIL import Image


def load(d, n):
    return np.asarray(Image.open("%s/%s_s_1_start.png" % (d, n)).convert("RGB"), dtype=np.float32)


for d in sys.argv[1:]:
    off = load(d, "off")
    H, W = off.shape[:2]
    mx, mn = off.max(axis=2), off.min(axis=2)
    sat = (mx - mn) / np.maximum(mx, 1)
    x0, x1, y0, y1 = int(W * 0.06), int(W * 0.22), int(H * 0.40), int(H * 0.52)
    m = sat[y0:y1, x0:x1] > 0.62
    ys, xs = np.nonzero(m)
    bx0, bx1 = x0 + int(np.percentile(xs, 2)), x0 + int(np.percentile(xs, 98))
    by0, by1 = y0 + int(np.percentile(ys, 2)), y0 + int(np.percentile(ys, 98))
    win = (slice(by0, by1), slice(bx0, bx1))
    base = load(d, "nw150")[win]
    print("%s ｜ 左の機体の窓 x %d〜%d・y %d〜%d（%d × %d px）｜ 比べる相手 = 杭なし（板だけ）の枚" % (d[-22:], bx0, bx1, by0, by1, bx1 - bx0, by1 - by0))
    for lab, n in (("段 1b の杭", "fw150"), ("段 1 の杭", "fo150"), ("相手チームの色の杭（段 1b）", "ff150")):
        dd = np.abs(load(d, n)[win] - base).max(axis=2)
        print("    %-22s 変わった画素 %5.1f%%・強く変わった %5.1f%%・差の平均 %5.1f" % (lab, (dd >= 24).mean() * 100, (dd >= 64).mean() * 100, float(dd.mean())))
