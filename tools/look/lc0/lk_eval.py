# -*- coding: utf-8 -*-
"""削る候補の見えの変化（同じ框・同じランの状態どうし）。差 = 状態 − A。床 = A2 − A。"""
import glob, os, sys
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
d = sys.argv[1]
names = {"B1": "AA の質 3 → 2（TSR の履歴 200 → 100%）", "B2": "TSR → TAA", "B3": "SSAO を切る", "B4": "距離場の陰を切る", "B5": "遠景の山並み + 近い台地を消す", "B6": "影を全部切る", "A2": "（床 = 同じ既定の撮り直し）"}
def fr(n, s):
    c = [q for q in glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (n, s))) if os.path.basename(q).split("_", 2)[2] == "%s_%s.png" % (n, s)]
    return c[0] if len(c) == 1 else None
def L(p):
    a = np.asarray(Image.open(p).convert("RGB")).astype(np.float32)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
def sharp(l):
    lap = l[1:-1, 1:-1] * 4 - l[:-2, 1:-1] - l[2:, 1:-1] - l[1:-1, :-2] - l[1:-1, 2:]
    return float(np.abs(lap).mean())
frames = ["d2m", "vf", "xcr", "d3m", "xcv", "va"]
print("| 候補 | 平均の差（絶対値・8 bit）| 8 を超えて動いた画素 | 平均輝度の差 | 細部の鋭さ（隣との差の平均）の比 | 框ごとの「8 を超えて動いた画素」 |")
for s in ("A2", "B1", "B2", "B3", "B4", "B5", "B6"):
    mad, frac, dm, sh, per = [], [], [], [], []
    for n in frames:
        pa, pb = fr(n, "A"), fr(n, s)
        if not pa or not pb:
            continue
        a, b = L(pa), L(pb)
        df = np.abs(b - a)
        mad.append(float(df.mean())); frac.append(float((df > 8).mean() * 100)); dm.append(float(b.mean() - a.mean())); sh.append(sharp(b) / sharp(a))
        per.append("%s %.1f%%" % (n, frac[-1]))
    print("| %s %s | %.2f | %.2f%% | %+.2f | %.3f | %s |" % (s, names[s], np.mean(mad), np.mean(frac), np.mean(dm), np.mean(sh), " / ".join(per)))
