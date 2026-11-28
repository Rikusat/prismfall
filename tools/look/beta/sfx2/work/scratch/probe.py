# -*- coding: utf-8 -*-
"""scratch: per-layer look at one candidate. usage: probe.py name cand   -> each layer alone (after make_layer, before bus/post) + whole (after post)
prints 1-ms env max (dB), time of max, 10-ms peak time, flat, centroid, lo share, and 20-ms env sketch."""
import sys, os, json, hashlib
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import warnings
warnings.filterwarnings("ignore")
import xgear_sfx_analyze as A
import xgear_sfx_render2 as R2
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
name, ck = sys.argv[1], sys.argv[2]
D = json.load(open(os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json"), encoding="utf-8"))
s = [x for x in D["sounds"] if x["name"] == name][0]
cand = s["cands"][ck]
FS = R2.FS
seed = int(hashlib.sha256(name.encode()).hexdigest()[:6], 16) % 9973


def show(tag, y):
    if np.abs(y).max() < 1e-9:
        print(tag, "silent"); return
    m = A.metrics(y, FS)
    e1 = A.env_db(y, FS, 1)
    e20 = A.env_db(y, FS, 20)
    print("%-44s max1ms %6.1f dB @%4d ms | pk10 %4.0f att %3.0f sus %2.0f%% flat %.2f cen %4.0f lo %2.0f%% hi2k %2.0f%%" % (
        tag[:44], e1.max(), int(np.argmax(e1)), m["peak_ms"], m["attack_ms"], 100 * m["sustain"], m["flat"], m["centroid"], 100 * m["lo"], 100 * (m["harsh"] + m["hi"])))
    print("      env20: " + " ".join("%d" % round(v) for v in e20[:60]))


rng = np.random.default_rng(seed + 17)
n = 0
parts = []
for Lr in cand["layers"]:
    y, off = R2.make_layer(Lr, 0, rng)
    z = np.concatenate([np.zeros(off), y])
    parts.append(z)
    show("%s %s g%+.0f off%d" % (Lr.get("role"), Lr.get("src") or ("syn:" + Lr["syn"]), Lr.get("gain_db", 0), Lr.get("off_ms", 0)), z)
y, info = R2.finish(s, cand, 0)
show("== whole (after post)", y)
if len(sys.argv) > 3:   # drop layers by index: probe.py name cand 0,2
    drop = set(int(i) for i in sys.argv[3].split(","))
    c2 = dict(cand, layers=[Lr for i, Lr in enumerate(cand["layers"]) if i not in drop])
    y, info = R2.finish(s, c2, 0)
    show("== whole without %s" % sorted(drop), y)
