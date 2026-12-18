# -*- coding: utf-8 -*-
"""HUD4i: 1 本のランの中で値を振った枚を、基準の枚 1 つと比べる（全画面・覆いなし・生の画素の数と、道具と同じ数え方 = 差 > 24・塊 ≥ 16）。
  使い方: py -3 -X utf8 scan_cmp.py <基準の枚> <ランの置き場> <名前の頭> [--rect x0,y0,x1,y1]"""
import glob
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def main():
    base, run, pre = sys.argv[1], sys.argv[2], sys.argv[3]
    rect = None
    if "--rect" in sys.argv:
        rect = tuple(int(v) for v in sys.argv[sys.argv.index("--rect") + 1].split(","))
    A = load(base)
    for p in sorted(glob.glob(os.path.join(run, pre + "*_s_1_start.png"))):
        B = load(p)
        d = np.abs(A - B).max(axis=2)
        if rect:
            x0, y0, x1, y1 = rect
            m = np.zeros(d.shape, bool); m[y0:y1, x0:x1] = True
            d = np.where(m, d, 0)
        if "--annulus" in sys.argv:   # 合図の輪 2 本の帯だけ（中心 960, 275.4・半径 78〜91 と 129〜142）
            yy, xx = np.mgrid[0:d.shape[0], 0:d.shape[1]]
            rr = np.hypot(xx + 0.5 - 960.0, yy + 0.5 - 275.4)
            d = np.where(((rr >= 78) & (rr <= 91)) | ((rr >= 129) & (rr <= 142)), d, 0)
        ch = d > 24
        lab, n = ndimage.label(ch, structure=np.ones((3, 3), bool))
        sz = ndimage.sum(ch, lab, range(1, n + 1)) if n else np.array([])
        big = sz[sz >= 16] if n else np.array([])
        print("%-26s 違う画素（差 > 0）%7d・差 > 8 %6d・差 > 24 %6d ｜ 塊（≥ 16）の和 %5d・最大 %4d ｜ 差の最大 %3d" % (os.path.basename(p).replace("_s_1_start.png", ""), int((d > 0).sum()), int((d > 8).sum()), int(ch.sum()), int(big.sum()) if big.size else 0, int(big.max()) if big.size else 0, int(d.max())))


if __name__ == "__main__":
    main()
