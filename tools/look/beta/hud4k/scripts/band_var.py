# -*- coding: utf-8 -*-
"""HUD4k 手順 3: 時間を止めた同じ瞬間の枚の束で、画素ごとの「最大 − 最小」を数えて、動いている所の箱を書く。条件の塊ごとに比べる。
  使い方: py -3 -X utf8 band_var.py <置き場> <塊の名前,塊の名前,…> [--skip 3] [--th 12] [--png 出す画]
  --skip = 塊の頭の何枚を捨てるか（cvar を替えた直後の揺れ）
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

d = sys.argv[1]
names = sys.argv[2].split(",")
skip, th, png = 3, 12, None
for i, a in enumerate(sys.argv):
    if a == "--skip":
        skip = int(sys.argv[i + 1])
    if a == "--th":
        th = int(sys.argv[i + 1])
    if a == "--png":
        png = sys.argv[i + 1]


def load(nm):
    fs = {}
    for f in glob.glob(os.path.join(d, nm + "[0-9]*_s_1_start.png")):
        m = re.match(r"^%s(\d+)_s_1_start\.png$" % re.escape(nm), os.path.basename(f))
        if m:
            fs[int(m.group(1))] = f
    ks = sorted(fs)[skip:]
    return np.stack([np.asarray(Image.open(fs[k]).convert("L"), dtype=np.int16) for k in ks]), ks


ref_blobs = None
for nm in names:
    st, ks = load(nm)
    rng = st.max(0) - st.min(0)
    m = rng > th
    print("== 塊 %s（%d 枚・頭の %d 枚を捨てた）: 動いた画素（最大 − 最小 > %d）= %d ｜ 画面全体の 最大 − 最小 の平均 %.3f" % (nm, len(ks), skip, th, int(m.sum()), float(rng.mean())))
    if ref_blobs is None:
        lab, n = ndimage.label(ndimage.binary_dilation(m, iterations=2))
        objs = ndimage.find_objects(lab)
        rows = []
        for i, sl in enumerate(objs):
            cnt = int((m[sl] & (lab[sl] == i + 1)).sum())
            if cnt >= 12:
                rows.append((cnt, sl))
        rows.sort(key=lambda r: -r[0])
        ref_blobs = rows[:14]
        if png:
            v = np.clip(rng * 8, 0, 255).astype(np.uint8)
            Image.fromarray(v).save(png)
    for cnt, sl in ref_blobs:
        y, x = sl
        sub = st[:, y, x].reshape(len(ks), -1).mean(1)
        print("   箱 x %4d〜%4d・y %4d〜%4d（基の塊で %4d 画素）: この塊で動いた画素 %4d・箱の平均の明るさ 最小 %.1f 最大 %.1f" % (x.start, x.stop, y.start, y.stop, cnt, int(m[sl].sum()), sub.min(), sub.max()))
