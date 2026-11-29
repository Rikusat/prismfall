# -*- coding: utf-8 -*-
"""compare_recipe.py — v01b: Blender で手順どおりに描いた画（bl_recipe_test.py）を、ゲームの見本の画と、当てはめの予測（fit_blender.py）と比べる。"""
import json
import sys
import numpy as np
sys.path.append("C:/xgear_tools/map3d/pylib")
from PIL import Image
src = open("C:/xgear_tools/map3d/work/fit_blender.py", encoding="utf-8").read().split('if __name__ == "__main__":')[0]
g = {"__name__": "fb"}
exec(src, g)
W0, EXP, KEYS, VIEWS, CAMS, CLS = g["W0"], g["EXP"], g["KEYS"], g["VIEWS"], g["CAMS"], g["CLS"]
fin = json.load(open(W0 + "/out/color_fit_final.json", encoding="utf-8"))
name, sat, a = g["BEST"]
res = {}
for key in KEYS:
    t = fin["times"][key]
    w = np.array([t["weights"][q] for q in g["PASSES"]])
    cr = (np.array(t["crystal_field_rgb"]), np.array(t["crystal_core_rgb"]))
    data = g["load_time"](key, 1)
    for d in data:
        v = d["view"]
        pred = g["forward"](d["P"], d["r2"], w, sat, a, g["LUTS"][name], cr)
        game = d["game"]
        for bl in ("none", "bloom_soft", "bloom_ue"):
            img = np.asarray(Image.open("%s/out/bl_recipe/%s_%s_%s.png" % (W0, key, v, bl)).convert("RGB"), dtype=np.float64).reshape(-1, 3) / 255.0
            e = np.abs(img - game).mean(axis=1) * 255
            r = res.setdefault(bl, {}).setdefault(key, {"n": 0, "sum": 0.0, "vs_pred": 0.0, "cls": {}})
            r["n"] += len(e)
            r["sum"] += e.sum()
            r["vs_pred"] += (np.abs(img - pred).mean(axis=1) * 255).sum()
            for c in CLS:
                m = d["cls"] == c
                cc = r["cls"].setdefault(c, [0.0, 0])
                cc[0] += e[m].sum()
                cc[1] += int(m.sum())
out = {}
for bl, per in res.items():
    out[bl] = {}
    for key, r in per.items():
        out[bl][key] = {"vs_game": round(r["sum"] / r["n"], 2), "vs_fit_prediction": round(r["vs_pred"] / r["n"], 2),
                        "by_class": {c: round(s / n, 2) for c, (s, n) in r["cls"].items() if n}}
    print(bl, {k: (v["vs_game"], v["vs_fit_prediction"]) for k, v in out[bl].items()}, "平均 %.2f" % np.mean([v["vs_game"] for v in out[bl].values()]))
json.dump(out, open(W0 + "/out/recipe_compare.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
