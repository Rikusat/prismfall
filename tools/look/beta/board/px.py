# -*- coding: utf-8 -*-
"""枚の決まった点（0〜1 の座標）の周りの平均の色を読む。py -3 -X utf8 px.py <枚> x,y[,半径 px] ..."""
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float64)
H, W = im.shape[:2]
for a in sys.argv[2:]:
    p = a.split(",")
    x, y = float(p[0]) * W, float(p[1]) * H
    r = int(p[2]) if len(p) > 2 else 6
    blk = im[int(max(y - r, 0)):int(y + r + 1), int(max(x - r, 0)):int(x + r + 1)].reshape(-1, 3)
    m = blk.mean(0)
    lin = ((blk / 255.0) ** 2.2).mean(0)
    Y = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    L = 116 * Y ** (1 / 3) - 16 if Y > 0.008856 else 903.3 * Y
    print("%s → RGB (%.0f, %.0f, %.0f)  L* %.1f  sd %.1f" % (a, m[0], m[1], m[2], L, blk.std(0).mean()))
