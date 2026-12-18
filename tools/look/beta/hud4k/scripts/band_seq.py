# -*- coding: utf-8 -*-
"""HUD4k 手順 3: 測りのランの枚を、項目の順（名前の字 + 番号）に並べて、帯の箱の明るさを条件ごとに数える。
  使い方: py -3 -X utf8 band_seq.py <置き場> [--box x0,y0,x1,y1] [--dark 168]
  帯の箱 = (928〜1018, 416〜427)（HUD4k で、同じ HUD の明るい枚と暗い枚の差から取り直した範囲）。印（コアの方向の印）の中心 946〜974 は除く。
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

d = sys.argv[1]
box = (928, 416, 1018, 428)
dark = 168.0
for i, a in enumerate(sys.argv):
    if a == "--box":
        box = tuple(int(v) for v in sys.argv[i + 1].split(","))
    if a == "--dark":
        dark = float(sys.argv[i + 1])
x0, y0, x1, y1 = box
rows = {}
for f in glob.glob(os.path.join(d, "*_s_1_start.png")):
    nm = os.path.basename(f).replace("_s_1_start.png", "")
    m = re.match(r"^([a-zA-Z_]+?)(\d+)$", nm)
    if not m or nm.startswith("sl_w"):
        continue
    im = np.asarray(Image.open(f).convert("RGB"), dtype=np.float32)
    b = im[y0:y1, x0:x1]
    lum = b[..., 0] * 0.2126 + b[..., 1] * 0.7152 + b[..., 2] * 0.0722
    keep = np.ones(lum.shape, bool)
    keep[:, max(0, 946 - x0):max(0, 974 - x0)] = False   # 印の絵の柱を除く
    rows.setdefault(m.group(1), {})[int(m.group(2))] = float(lum[keep].mean())
if not rows:
    print("🔴 枚が無い")
    sys.exit(1)
for k in sorted(rows):
    v = [rows[k][i] for i in sorted(rows[k])]
    a = np.array(v)
    nd = int((a < dark).sum())
    print("条件 %-6s %3d 枚 ｜ 明るさ 平均 %.1f・最小 %.1f・最大 %.1f ｜ 暗い（< %.0f）= %d 枚（%.0f%%）" % (k, len(v), a.mean(), a.min(), a.max(), dark, nd, 100.0 * nd / len(v)))
    print("   " + " ".join("%.0f" % x for x in v))
