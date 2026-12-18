# -*- coding: utf-8 -*-
"""HUD4k 手順 3: 遠くの縁の暗い帯。置き場の枚ごとに、帯の箱 (930〜949, 417〜427) の明るさを数える（読むだけ）。
  使い方: py -3 -X utf8 band_stat.py <置き場> [<置き場> ...] [--box x0,y0,x1,y1] [--order]
  --order = 置き場の中の枚を、撮った順（ファイルの時刻）に並べる
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

args = [a for a in sys.argv[1:] if not a.startswith("--")]
box = (930, 417, 950, 428)
for i, a in enumerate(sys.argv):
    if a == "--box":
        box = tuple(int(v) for v in sys.argv[i + 1].split(","))
        args.remove(sys.argv[i + 1])
order = "--order" in sys.argv
x0, y0, x1, y1 = box
for d in args:
    fs = glob.glob(os.path.join(d, "*.png"))
    fs = sorted(fs, key=(os.path.getmtime if order else os.path.basename))
    row = []
    for f in fs:
        im = np.asarray(Image.open(f).convert("RGB"), dtype=np.float32)
        if im.shape[1] != 1920:
            continue
        b = im[y0:y1, x0:x1]
        lum = float((b[..., 0] * 0.2126 + b[..., 1] * 0.7152 + b[..., 2] * 0.0722).mean())
        row.append((os.path.basename(f).replace("_s_1_start.png", "").replace(".png", ""), lum, b.reshape(-1, 3).mean(0)))
    if not row:
        continue
    ls = [r[1] for r in row]
    print("== %s ｜ %d 枚・箱の明るさ 最小 %.1f・最大 %.1f" % (d, len(row), min(ls), max(ls)))
    print("   " + " ".join("%s=%.0f" % (r[0][:14], r[1]) for r in row))
