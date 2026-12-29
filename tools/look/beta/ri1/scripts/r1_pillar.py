# -*- coding: utf-8 -*-
"""基準 C-10 = 加速パネルの四隅の柱が、26 m（P4）と 40 m（P7）で背景からどれだけ離れて見えるか。
左の手前の柱の周りで、横の 1 行ごとに「柱のいちばん離れた画素 − 左右 10〜18 画素の背景の真ん中」の L* と ΔE を数え、柱の下 6 割の行の真ん中の値を出す。
使い方: r1_pillar.py <撮りの置き場（cap の下）>…   陰性対照 = 柱の無い所（同じ高さの 60 画素 左）を同じ式で数える。
"""
import sys, os
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
C = "D:/xgear_tools/vfx_r1/cap/"
def lab(a):
    a = a.astype(np.float64) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    x = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
def one(p, box):
    x0, y0, x1, y1 = box
    a = lab(np.asarray(Image.open(p).convert("RGB"))[y0:y1, x0:x1]); out = []
    for r in a:
        w = r.shape[0]; best = (0.0, 0.0, 0.0)
        for x in range(18, w - 18):
            b = np.median(np.concatenate([r[x - 18:x - 9], r[x + 10:x + 19]]), 0); d = r[x] - b; e = float(np.sqrt((d ** 2).sum()))
            if e > best[0]: best = (e, float(d[0]), x)
        out.append(best)
    o = np.array(out); return np.median(o[:, 0]), np.median(o[:, 1]), np.median(np.abs(o[:, 1]))
# 箱 = 左の柱 2 本の、地面から高さの下 6 割（26 m: 柱 x 約 850〜880・y 340〜450 ／ 40 m: x 約 885〜905・y 370〜435）
BOX = {"P4": (826, 350, 900, 446), "P7": (862, 372, 926, 430)}
N = 0
for d in sys.argv[1:]:
    for sc, b in BOX.items():
        for k in range(3):
            p = C + d + "/%s_%04d.jpg" % (sc, k)
            if not os.path.exists(p): continue
            N += 1
            e, l, al = one(p, b); n = one(p, (b[0] - 90, b[1], b[2] - 90, b[3]))
            print("%s %s_%d ｜ 柱 ΔE %.1f・ΔL* %+.1f ｜ 対照（柱の無い所）ΔE %.1f・|ΔL*| %.1f ｜ %s" % (d, sc, k, e, l, n[0], n[2], "✅" if max(e, abs(l)) >= 12 and n[0] < 12 else "❌"))
if N == 0: print("❌ 数えた枚が 0 枚（置き場は cap の下の名前だけを渡す）"); sys.exit(2)
