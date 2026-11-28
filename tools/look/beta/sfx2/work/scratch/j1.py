# -*- coding: utf-8 -*-
"""xgear_sfx_judge1on2.py の音ごとの所だけを群の断片で回す（道具は読むだけ・C7 ① の所は群だけでは計算できないので飛ばす）。"""
import sys, os, json
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_judge1on2 as J1
A = J1.A


def run(specs, d, verbose=True):
    D = json.load(open(specs, encoding="utf-8"))
    RL, RLmap = A.load_reflook()
    RLmap = dict(RLmap)
    rows, Y, exc = [], {}, []
    for s in D["sounds"]:
        n = s["name"]
        files = [n] + [n + sfx for sfx in ("_b", "_c")[: int(s.get("variants", 1)) - 1]]
        for fn in files:
            y, fs = A.load(os.path.join(d, fn + ".wav"))
            if fn == n:
                Y[n] = (y, fs)
            m = A.metrics(y, fs)
            look = RL["looks"].get(RLmap.get(n)) if n not in J1.NEW_NOLEN else None
            s1 = dict(s)
            s1.setdefault("cat", 0)
            if n.startswith("shot_spin_"):
                s1["windup_ms"] = int(s1.get("len_ms", 300))   # merge2 と同じ（E5）
            F = A.judge(n, s1, m, look)
            if n in J1.E1_MAX:
                lo = A.CLASS_RANGE[A.c1_class(s1)][0] * 0.9
                F["C1"] = [r for r in F["C1"] if not (r.startswith("長さ") and lo <= m["audible_ms"] <= J1.E1_MAX[n])]
            if n in J1.NEW_NOLEN:
                F["C1"] = [r for r in F["C1"] if not r.startswith("長さ")]
            if n in J1.E4_SLOW and look:
                F["C10"] = [r for r in F["C10"] if not (r.startswith("長さ") and 0.6 * look["total_ms"] <= m["audible_ms"] <= 3.0 * look["total_ms"])]
            bad = [(k, r) for k, v in F.items() for r in v]
            rows.append((fn, m, bad))
            if verbose:
                print("%-20s 不合格 %d | 長さ %.0f ms 頭の無音 %.1f 立ち上がり %.0f ms LUFS %.1f 真の最大 %.1f | 低 %.0f%% 中 %.0f%% 2-5k %.1f%% >5k %.1f%% | %s" % (
                    fn, len(bad), m["audible_ms"], m["lead_ms"], m["attack_ms"], m["lufs"], m["tpeak"], 100 * m["lo"], 100 * m["mid"], 100 * m["harsh"], 100 * m["hi"], " ／ ".join("%s: %s" % b for b in bad) or "—"))
    return rows


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
