# -*- coding: utf-8 -*-
"""試し台: R2.finish と J2.judge_one を直に呼ぶ（道具は読むだけ）。"""
import json, os, sys
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_render2 as R2
import xgear_sfx_judge2 as J2
import xgear_sfx_weight as W
import xgear_sfx_render as R1
os.environ["PATH"] = os.path.dirname(R1.DEF_NODE) + os.pathsep + os.environ.get("PATH", "")
FS = 44100

def q16(y):
    return np.round(np.clip(y, -1, 1) * 32767) / 32768.0

def run(spec, cand, var=0, verbose=True, tag=""):
    y, info = R2.finish(spec, cand, var)
    y = q16(y)
    roles, rec = R2.n_layers(cand)
    m, res = J2.judge_one(spec["name"], y, FS, roles, len(rec), spec.get("jitter"))
    bad = [r for r in res if not r[1]]
    if verbose:
        print("%s %s v%d: %d/%d 不合格 | %.0f ms lufs %.1f tp %.1f 削り %.1f 足りない %.1f | low %.1f sub %.1f punch %.1f rise %.1f t20 %.0f lowt %.0f pure %.2f sw %.2f harm %.1f small %.1f sub%% %.0f 2-5k %.0f >5k %.0f bright %.1f b20 %d o63 %.0f o125 %.0f%s flow %.1f" % (
            spec["name"], tag, var, len(bad), len(res), 1000 * len(y) / FS, info["lufs_after"], info["tpeak_db"], info["limit_db"], info["peak_short_db"],
            m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["low_t20_ms"], m["pure"], m["sweep_oct"], m["harm_db"], m["small_drop"], m["sub_pct"],
            m["harsh_pct"], m["high_pct"], m["bright_pct"], m["bands20"], m["oct63_db"], m["oct125_db"],
            (" depth %.1f +LU %.1f" % (m["train_depth_db"], m["train_gain_lu"])) if "train_depth_db" in m else "", m["file_low_db"]))
        for b in bad:
            print("    ❌ %s: %s" % (b[0], b[2]))
    return y, m, res

def variants(spec, cand):
    ys = [run(spec, cand, v, tag="var")[0] for v in range(3)]
    for i in range(3):
        for j in range(i + 1, 3):
            print("    版 %d↔%d: スペクトル %.2f 波形 %.2f" % (i, j, J2.spec_corr(ys[i], ys[j], FS), J2.wave_corr(ys[i], ys[j])))
    return ys

if __name__ == "__main__":
    D = json.load(open(sys.argv[1], encoding="utf-8"))
    only = set(sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] != "-" else None
    ks = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] != "-" else None
    dov = len(sys.argv) > 4
    for s in D["sounds"]:
        if only and s["name"] not in only:
            continue
        for k in sorted(s["cands"]):
            if ks and k not in ks:
                continue
            if dov:
                variants(s, s["cands"][k])
            else:
                run(s, s["cands"][k], 0, tag=k)
