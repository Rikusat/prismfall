# -*- coding: utf-8 -*-
"""scratch: C8 of one candidate (with what-if edits) against external wavs (read-only). usage: ext.py name cand wav1,wav2 "exec" ..."""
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
name, ck, wavs = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
CC = os.path.join(ROOT, "assets", "audio", "cc")
D = json.load(open(os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json"), encoding="utf-8"))
SPc = {x["name"]: x for x in D["sounds"]}
S1 = {s["name"]: s for s in json.load(open(A.SPECS, encoding="utf-8"))["sounds"]}
look_d, look_m = A.load_reflook()
E = []
for w in wavs:
    y, fs = A.load(os.path.join(CC, w))
    E.append((w, A.mel_profile(y, fs), A.env600(y, fs), A.metrics(y, fs)["audible_ms"]))
for ex in ["pass"] + sys.argv[4:]:
    sp = copy.deepcopy(SPc[name]); c = sp["cands"][ck]; Ls = c["layers"]
    exec(ex)
    y, info = R2.finish(sp, c, 0)
    y = np.round(np.clip(y, -1, 1) * 32767) / 32767
    m = A.metrics(y, R2.FS)
    roles, rec = R2.n_layers(c)
    w_, res = J.judge_one(name, y, R2.FS, roles, len(rec), sp.get("jitter"))
    s1 = dict(S1[name]); s1["target_lufs"] = sp["target_lufs"]
    F = A.judge(name, s1, m, look_d["looks"].get(look_m.get(name)) if look_m.get(name) else None)
    bad = [r[0] for r in res if not r[1]] + ["%s:%s" % (k, ";".join(v)) for k, v in F.items() if v]
    mp, ev = A.mel_profile(y, R2.FS), A.env600(y, R2.FS)
    print("[%s]\n   att %3.0f pk %4.0f flat %.2f cen %4.0f lo %2.0f%% low %5.1f sub %5.1f bands %d 2-5k %.0f >5k %.0f tp %.1f | %s" % (
        ex[:110], m["attack_ms"], m["peak_ms"], m["flat"], m["centroid"], 100 * m["lo"], w_["low_db"], w_["sub_db"], w_["bands20"], w_["harsh_pct"], w_["high_pct"], info.get("tpeak_db"), "・".join(bad) or "ok"))
    for wn, mp2, ev2, a2 in E:
        rs = float(np.corrcoef(mp, mp2)[0, 1]); re_ = float(np.corrcoef(ev, ev2)[0, 1]); dr = max(m["audible_ms"], a2) / min(m["audible_ms"], a2)
        print("      ↔ %-32s r_spec %.3f r_env %.3f 長さ比 %.2f %s" % (wn, rs, re_, dr, "🔴" if (rs >= 0.95 and re_ >= 0.90 and dr <= 1.25) else ""))
