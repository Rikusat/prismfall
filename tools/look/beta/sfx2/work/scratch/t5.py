# -*- coding: utf-8 -*-
"""pick の候補を版 3 つこみで調える。 t5.py <名前> <候補> <bright lo> <bright hi> [rounds] [var の差し替え id1,id2]"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
from t3 import auto_knobs, bright_extra

HERE = os.path.dirname(os.path.abspath(__file__))


def corr_report(spec, cand):
    ys = []
    nb = 0
    for v in range(3):
        y, m, res = run(spec, cand, v, tag="var")
        nb += sum(1 for r in res if not r[1])
        ys.append(y)
    worst_s, worst_w = 1.0, 0.0
    for i in range(3):
        for j in range(i + 1, 3):
            s_, w_ = J2.spec_corr(ys[i], ys[j], FS), J2.wave_corr(ys[i], ys[j])
            worst_s, worst_w = min(worst_s, s_), max(worst_w, w_)
            print("    版 %d↔%d: スペクトル %.2f 波形 %.2f" % (i, j, s_, w_))
    return nb, worst_s, worst_w


if __name__ == "__main__":
    name, k, lo, hi = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
    rounds = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
    s = [x for x in D["sounds"] if x["name"] == name][0]
    cand = s["cands"][k]
    _tp = os.path.join(HERE, "tuned_%s.json" % name)
    if os.path.isfile(_tp):
        _T = json.load(open(_tp, encoding="utf-8"))
        if k in _T:
            cand = _T[k]
    if len(sys.argv) > 6 and sys.argv[6] != "-":
        cand["layers"][0]["var"] = sys.argv[6].split(",")
    B = cand.get("bus") or {}
    if B.get("drive", 0) > 0.8:
        B["drive"] = 0.8
    if B.get("harm_db") is not None and B["harm_db"] > -3:
        B["harm_db"] = -3.0
    lift(cand)
    print("== 前", name, k, cand["layers"][0].get("var"))
    corr_report(s, cand)
    c2, best = tune(s, cand, auto_knobs(cand), bright_extra(lo, hi), rounds=rounds, vars_=(0, 1, 2))
    print("== 後 cost %.3f" % best)
    nb, ws, ww = corr_report(s, c2)
    print("   層の割合（K 重み）:", " ".join("%s %.0f%%" % (L["role"], 100 * x) for L, x in zip(c2["layers"], shares(c2))))
    print("RESULT %s %s 不合格 %d スペクトル最小 %.2f 波形最大 %.2f" % (name, k, nb, ws, ww))
    tp = os.path.join(HERE, "tuned_%s.json" % name)
    T = json.load(open(tp, encoding="utf-8")) if os.path.isfile(tp) else {}
    if "--nosave" not in sys.argv:
        T[k] = c2
        json.dump(T, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
