# -*- coding: utf-8 -*-
import sys, os, glob
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_analyze as A
import xgear_sfx_weight as W
import xgear_sfx_judge2 as J
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d = sys.argv[1]
names = sys.argv[2:]
fs_ = sorted(glob.glob(os.path.join(d, "*.wav")))
for p in fs_:
    n = os.path.basename(p)[:-4]
    if names and not any(k in n for k in names):
        continue
    y, fs = A.load(p)
    m = A.metrics(y, fs)
    w = W.measure(J.norm(y, fs), fs, n)
    e = A.env_db(y, fs, 50)
    e = e - e.max()
    env = " ".join("%d" % round(v) for v in e[:30])
    print("%-52s %4.0fms att %3.0f pk %4.0f sus %2.0f%% | low %5.1f sub %5.1f oct %s | lo/mid/h/hi %2.0f/%2.0f/%2.0f/%2.0f cen %4.0f flat %.2f pure %.2f\n      env50: %s" % (
        n[:52], m["audible_ms"], m["attack_ms"], m["peak_ms"], 100 * m["sustain"], w["low_db"], w["sub_db"], " ".join("%d" % round(v) for v in w["oct_db"]),
        100 * m["lo"], 100 * m["mid"], 100 * m["harsh"], 100 * m["hi"], m["centroid"], m["flat"], w["pure"], env))
