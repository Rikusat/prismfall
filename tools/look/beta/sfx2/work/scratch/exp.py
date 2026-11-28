# -*- coding: utf-8 -*-
"""scratch: quick what-if on one candidate. usage: exp.py name cand "python expr list that edits c (the cand dict)" ...
each arg is exec'd on a fresh deep copy; prints the stage-1 metrics + W numbers."""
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
name, ck = sys.argv[1], sys.argv[2]
D = json.load(open(os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json"), encoding="utf-8"))
s = [x for x in D["sounds"] if x["name"] == name][0]
for ex in ["pass"] + sys.argv[3:]:
    sp = copy.deepcopy(s)
    c = sp["cands"][ck]
    Ls = c["layers"]
    exec(ex)
    y, info = R2.finish(sp, c, 0)
    y = np.round(np.clip(y, -1, 1) * 32767) / 32767
    m = A.metrics(y, R2.FS)
    roles, rec = R2.n_layers(c)
    w, res = J.judge_one(name, y, R2.FS, roles, len(rec), s.get("jitter"))
    bad = [r[0] for r in res if not r[1]]
    print("%-60s att %3.0f pk %4.0f sus %2.0f%% flat %.2f cen %4.0f lo %2.0f%% | low %5.1f sub %5.1f bands %d harm %4.1f small %4.1f | %s" % (
        ex[:60], m["attack_ms"], m["peak_ms"], 100 * m["sustain"], m["flat"], m["centroid"], 100 * m["lo"], w["low_db"], w["sub_db"], w["bands20"], w["harm_db"], w["small_drop"], "・".join(bad) or "ok"))
    print("      lufs %.2f tp %.2f limit %.1f short %.1f | file low %.1f punch %.1f | 2-5k %.0f >5k %.0f sub%% %.0f" % (w["file_lufs"], info.get("tpeak_db"), info.get("limit_db"), info.get("peak_short_db"), w["file_low_db"], w["file_punch_db"], w["harsh_pct"], w["high_pct"], w["sub_pct"]))
