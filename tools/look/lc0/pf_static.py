# -*- coding: utf-8 -*-
"""PRISMFALL の静止の框の前後（xgear.LookProbe の枚）: la_metrics（L-A・L-B と同じ計器）。使い方: py -3 pf_static.py <dir> <札>"""
import glob, os, sys, json, io
import numpy as np
from PIL import Image
sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look")
sys.stdout.reconfigure(encoding="utf-8")
import la_metrics as LM
d, tag = sys.argv[1], sys.argv[2]
def f(st):
    c = glob.glob(os.path.join(d, "look_%s_*_%s.png" % (tag, st)))
    return c[0] if c else None
res = {}
for st in ("base", "base2", "base3", "base4", "lb0", "lbdef"):
    p = f(st)
    if not p:
        continue
    res[st] = LM.measure(p, invalid=None, use_hud_rects=False)
    a = np.asarray(Image.open(p).convert("L")).astype(np.float32)
    res[st]["mean8"] = float(a.mean()); res[st]["bright200"] = float((a >= 200).mean() * 100)
keys = list(LM.KEYS) + ["mean8", "bright200"]
reps = [s for s in ("base", "base2", "base3", "base4", "lbdef") if s in res]
print("枚: " + ", ".join(res.keys()) + " ｜ 繰り返し（同じ既定の撮り直し）= " + ", ".join(reps))
print("| 指標 | 前（xgear.LB 0）| 後（既定・%d 枚の中央）| 差 | 繰り返しの幅（最大 − 最小）| 読み |" % len(reps))
for k in keys:
    vals = [res[s][k] for s in reps]
    af = float(np.median(vals)); w = max(vals) - min(vals)
    b = res["lb0"][k]
    print("| %s | %.3f | %.3f | %+.3f | %.3f | %s |" % (k, b, af, af - b, w, "差なし（幅の内）" if abs(af - b) <= w else "動いた"))
json.dump(res, io.open(os.path.join(d, "pf_static.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
