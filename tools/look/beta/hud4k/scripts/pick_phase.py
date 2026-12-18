# -*- coding: utf-8 -*-
"""HUD4k 手順 3: そろえる番号を選ぶ。全部の組（TSR 1〜10 × 陰 0〜3）の枚の、画素ごとの真ん中（中央値）の枚を作り、各組がそこからどれだけ離れているかを数える。
  使い方: py -3 -X utf8 pick_phase.py <置き場> <塊の頭（例 qa）>
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

d, pre = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(os.path.join(d, pre + "*_s_1_start.png")))
names = [os.path.basename(f)[len(pre):].replace("_s_1_start.png", "") for f in fs]
st = np.stack([np.asarray(Image.open(f).convert("L"), dtype=np.int16) for f in fs])
med = np.median(st, axis=0)
rows = []
for nm, im in zip(names, st):
    dd = np.abs(im - med)
    core = im[416:428, 928:1018].astype(np.float32)
    keep = np.ones(core.shape, bool)
    keep[:, 18:46] = False
    rows.append((nm, int((dd > 8).sum()), int((dd > 24).sum()), float(core[keep].mean())))
print("組（陰の番号 a〜d = 0〜3 + TSR の番号）: 真ん中の枚から 差 > 8 の画素・差 > 24 の画素・帯の箱の明るさ")
for m in "abcd":
    print("  陰 %d: " % "abcd".index(m) + " ".join("%s=%d/%d/%.0f" % (r[0][1:], r[1], r[2], r[3]) for r in rows if r[0][0] == m))
best = sorted(rows, key=lambda r: (r[1], r[2]))[:6]
print("真ん中にいちばん近い組: " + " / ".join("%s（>8 %d・>24 %d・帯 %.0f）" % r for r in best))
