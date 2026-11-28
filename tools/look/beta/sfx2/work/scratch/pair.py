# -*- coding: utf-8 -*-
"""scratch: C8 between two candidates with what-if edits. usage: pair.py n1 c1 n2 c2 ["exec on first (c, Ls, sp)" "exec on second"] ...
sp = the sound spec copy (to change lpf_hz). prints r_spec, r_env, len ratio + coarse mel profiles (dB rel. max)."""
import sys, os, json, copy
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import warnings
warnings.filterwarnings("ignore")
import xgear_sfx_analyze as A
import xgear_sfx_render2 as R2
import xgear_sfx_judge2 as J
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
n1, c1, n2, c2 = sys.argv[1:5]
D = json.load(open(os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json"), encoding="utf-8"))
SP = {x["name"]: x for x in D["sounds"]}
S1 = {s["name"]: s for s in json.load(open(A.SPECS, encoding="utf-8"))["sounds"]}
look_d, look_m = A.load_reflook()


def make(name, ck, ex):
    sp = copy.deepcopy(SP[name])
    c = sp["cands"][ck]
    Ls = c["layers"]
    exec(ex)
    y, info = R2.finish(sp, c, 0)
    y = np.round(np.clip(y, -1, 1) * 32767) / 32767
    m = A.metrics(y, R2.FS)
    roles, rec = R2.n_layers(c)
    w, res = J.judge_one(name, y, R2.FS, roles, len(rec), sp.get("jitter"))
    s1 = dict(S1[name]); s1["target_lufs"] = sp["target_lufs"]
    F = A.judge(name, s1, m, look_d["looks"].get(look_m.get(name)) if look_m.get(name) else None)
    bad = [r[0] for r in res if not r[1]] + ["%s:%s" % (k, ";".join(v)) for k, v in F.items() if v]
    return y, m, w, bad


args = sys.argv[5:]
pairs = [("pass", "pass")] + [(args[i], args[i + 1]) for i in range(0, len(args) - 1, 2)]
for e1, e2 in pairs:
    y1, m1, w1, b1 = make(n1, c1, e1)
    y2, m2, w2, b2 = make(n2, c2, e2)
    p1, p2 = A.mel_profile(y1, R2.FS), A.mel_profile(y2, R2.FS)
    rs = float(np.corrcoef(p1, p2)[0, 1]); re_ = float(np.corrcoef(A.env600(y1, R2.FS), A.env600(y2, R2.FS))[0, 1])
    dr = max(m1["audible_ms"], m2["audible_ms"]) / min(m1["audible_ms"], m2["audible_ms"])
    print("[%s | %s]\n   r_spec %.3f r_env %.3f 長さ比 %.2f %s" % (e1[:70], e2[:70], rs, re_, dr, "🔴" if (rs >= 0.95 and re_ >= 0.90 and dr <= 1.25) else "ok"))
    for nm, p, m, w, b in ((n1, p1, m1, w1, b1), (n2, p2, m2, w2, b2)):
        g = [p[i:i + 8].mean() for i in range(0, 64, 8)]
        print("   %-12s mel8 %s | att %3.0f pk %4.0f flat %.2f cen %4.0f low %5.1f sub %5.1f bands %d | %s" % (
            nm, " ".join("%4.0f" % (v - max(g)) for v in g), m["attack_ms"], m["peak_ms"], m["flat"], m["centroid"], w["low_db"], w["sub_db"], w["bands20"], "・".join(b) or "ok"))
