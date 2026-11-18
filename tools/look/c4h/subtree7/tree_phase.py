# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 樹の向き（PHASE_DEG）を、南西の中州の入口から見た投影の並びが参照（ref_001）に最も近くなる角に選ぶ（1° おき・tree_sig.py と同じ物差し）。
   py -3 -X utf8 tree_phase.py <ref_numbers.json> [<見る向き ψ = 88.6>]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
for p in (os.path.join(HERE, "kit_new"), os.path.join(REPO, "tools", "c2n", "kit"), os.path.join(REPO, "tools"), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np  # noqa: E402
psi = float(sys.argv[2]) if len(sys.argv) > 2 else 88.6
refp = sys.argv[1]
sys.argv = [sys.argv[0], refp, os.devnull, str(psi)]
import crystal_tree as CT  # noqa: E402
import tree_sig as TS  # noqa: E402

ref = json.load(open(refp, encoding="utf-8"))
ref_angs = sorted(q["ang"] for q in ref["fan_long"])
best = []
for ph in range(0, 360):
    cs, _c, _r = CT.tree_local(19.0, TS.oct_l, TS.clear_l, TS.bottom_l, phase=float(ph))
    _rows, dd, env = TS.signature(cs, 19.0, psi)
    a = sorted(q["ang"] for q in dd)
    fit = float(np.mean([min(abs(x - y) for y in a) for x in ref_angs])) + 5.0 * abs(len(a) - len(ref_angs)) if a else 99.0
    best.append((fit, ph, a, env))
best.sort()
print("[TREE-PHASE] 見る向き ψ %.1f°（南西の中州の入口 → 樹）・参照の角 %s" % (psi, " ".join("%+.0f" % x for x in ref_angs)))
for fit, ph, a, env in best[:8]:
    print("  向き %3d° ｜ 差 %.2f° ｜ 見える別の向き %d（%s）・包絡 %.1f°" % (ph, fit, len(a), " ".join("%+.0f" % x for x in a), env))
