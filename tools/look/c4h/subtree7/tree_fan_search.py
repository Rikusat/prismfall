# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 扇の本数と外の傾きを、参照の「見える長い棘の別の向き 7・包絡 48.4°」に合わせて選ぶ（tree_sig.py と同じ物差し）。
   各候補で 向き ψ を 5° ずつ回した 見える別の向きの数（中央）・包絡（中央）と、参照の角の並び（7 本）との近さ（入口の向きで・最も近い角との差の平均）を出す。
   py -3 -X utf8 tree_fan_search.py <ref_numbers.json> <出力 txt>"""
import itertools
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
for p in (os.path.join(HERE, "kit_new"), os.path.join(REPO, "tools", "c2n", "kit"), os.path.join(REPO, "tools"), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np  # noqa: E402
import crystal_tree as CT  # noqa: E402

sys.argv = [sys.argv[0], sys.argv[1], os.devnull, "88.6"] + sys.argv[2:]
import tree_sig as TS  # noqa: E402

ref = json.load(open(sys.argv[1], encoding="utf-8"))
ref_angs = sorted(q["ang"] for q in ref["fan_long"])
out_p = sys.argv[4] if len(sys.argv) > 4 else None
base = {g[0]: g for g in CT.FAN}
rows = []
H = 19.0
for no, nm, ni, otl in itertools.product((4, 5, 6, 7), (3, 4, 5), (2, 3, 4), ((46.0, 51.0), (47.0, 52.0), (48.0, 54.0))):
    o, m, i, md = base["outer"], base["middle"], base["inner"], base["medium"]
    CT.FAN = ((o[0], no, otl) + o[3:], (m[0], nm) + m[2:], (i[0], ni) + i[2:], md)
    cs, _c, _r = CT.tree_local(H, TS.oct_l, TS.clear_l, TS.bottom_l)
    ns, envs, fits = [], [], []
    for psi in range(0, 360, 5):
        _rows, dd, ee = TS.signature(cs, H, float(psi))
        ns.append(len(dd))
        envs.append(ee)
        a = sorted(q["ang"] for q in dd)
        # 参照の 7 本それぞれに最も近い角との差の平均（見えた向きの並びの近さ）+ 数の差 × 5°
        fits.append(float(np.mean([min(abs(x - y) for y in a) for x in ref_angs])) + 5.0 * abs(len(a) - len(ref_angs)) if a else 99.0)
    rows.append({"outer": no, "middle": nm, "inner": ni, "otilt": otl, "n_med": float(np.median(ns)), "n_min": min(ns), "n_max": max(ns),
                 "env_med": float(np.median(envs)), "fit_med": float(np.median(fits)), "fit_best": min(fits), "psi_best": 5 * int(np.argmin(fits))})
rows.sort(key=lambda q: (abs(q["n_med"] - 7) + abs(q["env_med"] - ref["envelope_deg"]) / 2.0 + q["fit_med"] / 4.0))
lines = ["[FAN-SEARCH] 扇の本数（外・中・内）と外の傾きの候補 %d 通り（H %.0f m・中くらいの 5 本は同じ）。参照 = 見える長い棘 7・包絡 %.1f°・角 %s" % (len(rows), H, ref["envelope_deg"], " ".join("%+.0f" % a for a in ref_angs)),
         "  外 ｜ 中 ｜ 内 ｜ 外の傾き° ｜ 見える別の向き 中央（最小〜最大）｜ 包絡 中央° ｜ 並びの差 中央 / 最良（その向き ψ）"]
for q in rows[:24]:
    lines.append("  %d ｜ %d ｜ %d ｜ %.0f〜%.0f ｜ %.0f（%d〜%d）｜ %.1f ｜ %.1f / %.1f（ψ %d）" % (
        q["outer"], q["middle"], q["inner"], q["otilt"][0], q["otilt"][1], q["n_med"], q["n_min"], q["n_max"], q["env_med"], q["fit_med"], q["fit_best"], q["psi_best"]))
print("\n".join(lines))
if out_p:
    open(out_p, "w", encoding="utf-8").write("\n".join(lines) + "\n")
