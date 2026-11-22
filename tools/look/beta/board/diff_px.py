# -*- coding: utf-8 -*-
"""同じランの 2 枚の差を窓の中で数える（見えの機能は画素の差で確かめる = CLAUDE.md §8）。
   py -3 -X utf8 diff_px.py <dir> <框> <状態 a> <状態 b> [--win x0,y0,x1,y1] [--thr 10] [--save out.png]
   出力: 差のある画素の数・その画素の b の側の平均の色と色相"""
import colorsys
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load(d, fr, st):
    g = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (fr, st)))
    if not g:
        raise SystemExit("無い: %s %s %s" % (d, fr, st))
    return np.asarray(Image.open(g[0]).convert("RGB")).astype(np.int32)


def main():
    a = sys.argv[1:]
    win, thr, save = None, 10, None
    for k in ("--win", "--thr", "--save"):
        if k in a:
            i = a.index(k); v = a[i + 1]; a = a[:i] + a[i + 2:]
            if k == "--win":
                win = [float(x) for x in v.split(",")]
            elif k == "--thr":
                thr = int(v)
            else:
                save = v
    d, fr, sa, sb = a[:4]
    A, B = load(d, fr, sa), load(d, fr, sb)
    H, W = A.shape[:2]
    if win:
        y0, y1, x0, x1 = int(win[1] * H), int(win[3] * H), int(win[0] * W), int(win[2] * W)
    else:
        y0, y1, x0, x1 = 0, H, 0, W
    da = np.abs(A - B).max(2)[y0:y1, x0:x1]
    m = da > thr
    n = int(m.sum())
    msg = "%s %s ↔ %s: 差のある画素 %d（しきい値 %d / 255・窓 %d × %d）" % (fr, sa, sb, n, thr, x1 - x0, y1 - y0)
    if n:
        c = B[y0:y1, x0:x1][m].mean(0)
        h, s, v = colorsys.rgb_to_hsv(c[0] / 255, c[1] / 255, c[2] / 255)
        ys, xs = np.nonzero(m)
        msg += " ｜ %s の側の平均の色 (%.0f, %.0f, %.0f)・色相 %.0f°・彩度 %.2f ｜ 差の箱 x %d〜%d・y %d〜%d" % (sb, c[0], c[1], c[2], h * 360, s, xs.min() + x0, xs.max() + x0, ys.min() + y0, ys.max() + y0)
    print(msg)
    if save:
        out = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
        out[m] = (255, 255, 255)
        Image.fromarray(out).save(save)


if __name__ == "__main__":
    main()
