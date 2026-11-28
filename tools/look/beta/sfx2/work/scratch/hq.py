# -*- coding: utf-8 -*-
"""quick eval: py -3 -X utf8 hq.py <gen module> name[:cands] ... [--vars]"""
import sys, os, json, importlib
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import xgear_sfx_render2 as R2
import xgear_sfx_judge2 as J
import xgear_sfx_weight as W

def ev(spec, k, var=0, show=True):
    cand = spec["cands"][k]
    y, info = R2.finish(spec, cand, var)
    roles, rec = R2.n_layers(cand)
    m, res = J.judge_one(spec["name"], y, R2.FS, roles, len(rec), spec.get("jitter"))
    bad = [r for r in res if not r[1]]
    if show:
        print("%-12s %s v%d | %3.0fms lufs %.1f tp %.1f lim %.1f short %.1f | low %.1f sub %.1f pun %.1f rise %.1f | t20 %.0f lt20 %.0f | b20 %d o63 %.0f o125 %.0f | harm %.1f sd %.1f sub%% %.0f h%% %.0f hi%% %.0f | sw %.2f pure %.2f | F low %.1f pun %.1f%s" % (
            spec["name"], k, var, 1000*len(y)/R2.FS, info["lufs_after"], info["tpeak_db"], info["limit_db"], info["peak_short_db"],
            m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["low_t20_ms"], m["bands20"], m["oct63_db"], m["oct125_db"],
            m["harm_db"], m["small_drop"], m["sub_pct"], m["harsh_pct"], m["high_pct"], m["sweep_oct"], m["pure"], m["file_low_db"], m["file_punch_db"],
            (" | train %.1f %+.1f" % (m["train_depth_db"], m["train_gain_lu"])) if "train_depth_db" in m else ""))
        print("      oct", m["oct_db"], "bright %.0f" % m["bright_pct"], " FAIL(%d): %s" % (len(bad), " / ".join(b[2] for b in bad)))
    return y, m, bad

if __name__ == "__main__":
    mod = importlib.import_module(sys.argv[1])
    D = mod.build()
    allv = "--vars" in sys.argv
    for a in sys.argv[2:]:
        if a.startswith("--"): continue
        n, _, ks = a.partition(":")
        s = next(x for x in D["sounds"] if x["name"] == n)
        for k in (ks or "".join(sorted(s["cands"]))):
            ys = []
            for v in range(int(s.get("variants", 1)) if allv else 1):
                y, m, bad = ev(s, k, v)
                ys.append(y)
            if len(ys) > 1:
                for i in range(len(ys)):
                    for j in range(i+1, len(ys)):
                        print("      var %d-%d spec %.2f wave %.2f" % (i, j, J.spec_corr(ys[i], ys[j], R2.FS), J.wave_corr(ys[i], ys[j])))
