# -*- coding: utf-8 -*-
"""状態の色が遠くから読めるかを画素で数える（同じランの中の 中立の枚 と 状態の枚 の差）。
   数える物 = 状態の枚でチームの色相（青 / 赤）で、中立の枚ではその色相でなかった画素（= 状態で色が付いた画素: 樹・コア・光の環・床の線）。
   🔴 物差しは測る前に書く（docs/78 §5o-3）: 遠くから色が分かる = その色の画素が 150 以上（1600 × 900 で 12 × 12 画素ぶん）。
   py -3 -X utf8 state_px.py <dir> <框> <中立の状態> <状態:札> ... [--win x0,y0,x1,y1]"""
import colorsys
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load(d, fr, st):
    g = glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (fr, st)))
    return np.asarray(Image.open(g[0]).convert("RGB")).astype(np.float32) / 255.0


def hsv(im):
    mx = im.max(2); mn = im.min(2); df = mx - mn
    h = np.zeros_like(mx)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    m = df > 1e-6
    hr = (((g - b) / np.where(m, df, 1)) % 6) * 60
    hg = (((b - r) / np.where(m, df, 1)) + 2) * 60
    hb = (((r - g) / np.where(m, df, 1)) + 4) * 60
    h = np.where(mx == r, hr, np.where(mx == g, hg, hb))
    h = np.where(m, h, 0)
    s = np.where(mx > 1e-6, df / np.where(mx > 1e-6, mx, 1), 0)
    return h, s, mx


def masks(im):
    h, s, v = hsv(im)
    blue = (h >= 185) & (h <= 225) & (s >= 0.25) & (v >= 0.45)
    red = ((h >= 318) | (h <= 12)) & (s >= 0.22) & (v >= 0.45)
    return blue, red


def main():
    a = sys.argv[1:]
    win = None
    if "--win" in a:
        i = a.index("--win"); win = [float(x) for x in a[i + 1].split(",")]; a = a[:i] + a[i + 2:]
    d, fr, neu = a[0], a[1], a[2]
    n = load(d, fr, neu)
    if win:
        H, W = n.shape[:2]
        sl = (slice(int(win[1] * H), int(win[3] * H)), slice(int(win[0] * W), int(win[2] * W)))
    else:
        sl = (slice(None), slice(None))
    nb, nr = masks(n[sl])
    print("框 %s（中立 = %s: 青の色相 %d 画素・赤の色相 %d 画素%s）" % (fr, neu, nb.sum(), nr.sum(), "・窓 %s" % win if win else ""))
    for it in a[3:]:
        st, lab = (it.split(":") + [""])[:2]
        x = load(d, fr, st)
        b, r = masks(x[sl])
        nb_new, nr_new = int((b & ~nb).sum()), int((r & ~nr).sum())
        print("  %-4s %-14s 色が付いた画素: 青 %6d %s ｜ 赤 %6d %s" % (st, lab, nb_new, "✅" if nb_new >= 150 else "—", nr_new, "✅" if nr_new >= 150 else "—"))


if __name__ == "__main__":
    main()
