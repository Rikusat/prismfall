# -*- coding: utf-8 -*-
"""HUD4k 手順 3: そろえて撮った枚が 1 通りか。同じ番号の枚どうし（塊 A と塊 B・番号ごと）を画素で比べる。
  使い方: py -3 -X utf8 rep_same.py <置き場 A> <塊の頭 A> <置き場 B> <塊の頭 B> [--th 8]
  例: rep_same.py shot_k2q1 qa shot_k2q1 qb   （同じランの 1 巡目と 2 巡目）/ rep_same.py shot_k2q1 qa shot_k2q2 qa（別のラン）
  塊の頭の後ろに 1 字（陰の番号 a〜d）+ 2 桁（TSR の番号）が続く名前を突き合わせる。p で始まる塊（pin）は番号どうしを全部の組で比べる。
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

da, pa, db, pb = sys.argv[1:5]
th = 8
for i, a in enumerate(sys.argv):
    if a == "--th":
        th = int(sys.argv[i + 1])


def load(d, pre):
    r = {}
    for f in glob.glob(os.path.join(d, pre + "*_s_1_start.png")):
        k = os.path.basename(f)[len(pre):].replace("_s_1_start.png", "")
        r[k] = f
    return r


A, B = load(da, pa), load(db, pb)
keys = sorted(set(A) & set(B))
if not keys:
    print("🔴 突き合う枚が無い")
    sys.exit(1)
tot = []
for k in keys:
    a = np.asarray(Image.open(A[k]).convert("RGB"), dtype=np.int16)
    b = np.asarray(Image.open(B[k]).convert("RGB"), dtype=np.int16)
    d = np.abs(a - b).max(2)
    tot.append((k, int((d > 0).sum()), int((d > th).sum()), int((d > 24).sum()), int(d.max())))
n0 = sum(1 for t in tot if t[1] == 0)
print("突き合わせた %d 組 ｜ 1 画素も違わない組 %d ｜ 差 > %d の画素: 最大 %d・合計 %d ｜ 差 > 24 の画素: 最大 %d ｜ 差のいちばん大きい階調 %d" % (
    len(tot), n0, th, max(t[2] for t in tot), sum(t[2] for t in tot), max(t[3] for t in tot), max(t[4] for t in tot)))
worst = sorted(tot, key=lambda t: -t[2])[:6]
print("  差 > %d の多い順: " % th + " / ".join("%s: 少しでも %d・>%d %d・>24 %d・最大 %d" % (t[0], t[1], th, t[2], t[3], t[4]) for t in worst))
