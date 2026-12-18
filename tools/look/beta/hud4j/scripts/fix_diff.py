# -*- coding: utf-8 -*-
"""HUD4i: 基準の枚と今の枚の、生の画素の差（覆いの外・差 > しきい値）を場面ごとにまとまりで出す（道具の「塊 ≥ 16 画素」に届かない小さな変化を見る）。
  使い方: py -3 -X utf8 fix_diff.py <組> <ランの置き場> [--th 24] [--sheet <出す画の頭>]
  まとまり = 3 px の内でつなぐ。行 = 画素の数・差の最大・箱。"""
import glob
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

BASE = "C:/UE/XGear5/Saved/Screenshots/XGearCCHudBaseline"


def main():
    grp, run = sys.argv[1], sys.argv[2]
    th = int(sys.argv[sys.argv.index("--th") + 1]) if "--th" in sys.argv else 24
    tot_s = 0
    for pb in sorted(glob.glob(os.path.join(run, "*_s_1_start.png"))):
        scene = os.path.basename(pb).replace("_s_1_start.png", "")
        pa = os.path.join(BASE, "%s_%s.png" % (grp, scene))
        if not os.path.exists(pa):
            continue
        A = np.asarray(Image.open(pa).convert("RGB")).astype(np.int16)
        B = np.asarray(Image.open(pb).convert("RGB")).astype(np.int16)
        mk = np.asarray(Image.open(os.path.join(BASE, "mask_%s_%s.png" % (grp, scene))).convert("L")) > 127
        d = np.abs(A - B).max(axis=2)
        ch = (d > th) & ~mk
        lab, n = ndimage.label(ndimage.binary_dilation(ch, iterations=3))
        rows = []
        for i, sl in enumerate(ndimage.find_objects(lab), start=1):
            m = ch[sl] & (lab[sl] == i)
            ys, xs = np.nonzero(m)
            rows.append((int(m.sum()), int(d[sl][m].max()), sl[1].start + int(xs.min()), sl[0].start + int(ys.min()), sl[1].start + int(xs.max()) + 1, sl[0].start + int(ys.max()) + 1))
        rows.sort(key=lambda r: (r[3], r[2]))
        tot_s += int(ch.sum())
        print("%s/%s: 覆いの外で差 > %d の画素 %d 個・まとまり %d 個" % (grp, scene, th, int(ch.sum()), len(rows)))
        for r in rows:
            print("    %3d 画素・差の最大 %3d・箱 (%d, %d)-(%d, %d)" % r)
    print("[FIX-DIFF] %s: 合計 %d 画素" % (grp, tot_s))


if __name__ == "__main__":
    main()
