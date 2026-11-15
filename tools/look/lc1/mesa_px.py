# -*- coding: utf-8 -*-
"""近い台地の前後（同じランの A = 後・B = 前）: 変わった画素（台地）の色を比べる。py -3 mesa_px.py <dir> <A の札> <B の札> <框…>"""
import sys, glob, os
import numpy as np
from PIL import Image

def lab_L(rgb):
    c = rgb / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    Y = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
    return np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)

d, sa, sb = sys.argv[1], sys.argv[2], sys.argv[3]
print("| 框 | 変わった画素 % | 前: L* 平均 / p5 / p95 | 後: L* 平均 / p5 / p95 | 前: 彩度 | 後: 彩度 | 前 RGB | 後 RGB |")
for f in sys.argv[4:]:
    pa = [p for p in glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (f, sa))) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (f, sa)]
    pb = [p for p in glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (f, sb))) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (f, sb)]
    if len(pa) != 1 or len(pb) != 1:
        print("| %s | 🔴 枚が無い |" % f); continue
    A = np.asarray(Image.open(pa[0]).convert("RGB")).astype(np.float32)
    B = np.asarray(Image.open(pb[0]).convert("RGB")).astype(np.float32)
    m = np.abs(A - B).max(-1) > 10
    if m.sum() < 50:
        print("| %s | %.2f | — |" % (f, 100.0 * m.mean())); continue
    def st(X):
        px = X[m]
        L = lab_L(px)
        mx, mn = px.max(-1), px.min(-1)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
        return L.mean(), np.percentile(L, 5), np.percentile(L, 95), sat.mean(), px.mean(0)
    b, a = st(B), st(A)
    print("| %s | %.2f | %.1f / %.1f / %.1f | %.1f / %.1f / %.1f | %.3f | %.3f | %d,%d,%d | %d,%d,%d |" % (
        f, 100.0 * m.mean(), b[0], b[1], b[2], a[0], a[1], a[2], b[3], a[3], *[int(v) for v in b[4]], *[int(v) for v in a[4]]))
