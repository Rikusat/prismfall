# -*- coding: utf-8 -*-
"""HUD4k 手順 3: 同じランの「明るい枚」と「暗い枚」（HUD の設定は同じ）を引いて、違う所の箱を全部書く + 帯のまわりを 4 倍で並べる。
  使い方: py -3 -X utf8 band_pair.py <明るい枚> <暗い枚> <出す png> [しきい値 = 10]
"""
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

a = np.asarray(Image.open(sys.argv[1]).convert("RGB"), dtype=np.int16)
b = np.asarray(Image.open(sys.argv[2]).convert("RGB"), dtype=np.int16)
th = int(sys.argv[4]) if len(sys.argv) > 4 else 10
d = np.abs(a - b).max(2)
m = d > th
print("違う画素（差 > %d）= %d ｜ 差 > 24 = %d" % (th, int(m.sum()), int((d > 24).sum())))
lab, n = ndimage.label(m, structure=np.ones((3, 3)))
objs = ndimage.find_objects(lab)
rows = []
for i, sl in enumerate(objs):
    cnt = int((lab[sl] == i + 1).sum())
    if cnt >= 6:
        y, x = sl
        sub = (lab[sl] == i + 1)
        da = (b[sl].astype(np.float32).mean(2) - a[sl].astype(np.float32).mean(2))[sub].mean()
        rows.append((cnt, x.start, y.start, x.stop, y.stop, da))
rows.sort(reverse=True)
for r in rows[:25]:
    print("  塊 %5d 画素 x %d〜%d・y %d〜%d ｜ 暗い枚 − 明るい枚 = %+.1f" % r)
# 4 倍の並べ
x0, y0, x1, y1 = 820, 380, 1100, 450
ca = Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8)).resize(((x1 - x0) * 4, (y1 - y0) * 4), Image.NEAREST)
cb = Image.fromarray(b[y0:y1, x0:x1].astype(np.uint8)).resize(((x1 - x0) * 4, (y1 - y0) * 4), Image.NEAREST)
dm = np.clip(d[y0:y1, x0:x1] * 6, 0, 255).astype(np.uint8)
cd = Image.fromarray(np.dstack([dm, dm, dm])).resize(((x1 - x0) * 4, (y1 - y0) * 4), Image.NEAREST)
out = Image.new("RGB", (ca.width, ca.height * 3 + 8), (20, 20, 20))
out.paste(ca, (0, 0)); out.paste(cb, (0, ca.height + 4)); out.paste(cd, (0, ca.height * 2 + 8))
out.save(sys.argv[3])
print("画 =", sys.argv[3], "（上 = 明るい枚・中 = 暗い枚・下 = 差 × 6 ｜ x %d〜%d・y %d〜%d の 4 倍）" % (x0, x1, y0, y1))
