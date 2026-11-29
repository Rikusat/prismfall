# -*- coding: utf-8 -*-
# 置き場の直の突き合わせ: glTF の節（名前 = UE のアクタの札）の世界の位置 ↔ UE の部品の世界の位置（placements の comps[0].xf）
import json, os, sys, glob
import numpy as np
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import gltf_post as P
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
res = {}
for lay in sorted(os.path.basename(d) for d in glob.glob(EXP + "/scene/L*")):
    pp = EXP + "/data/placements_%s.json" % lay
    if not os.path.exists(pp):
        continue
    d = json.load(open(pp, encoding="utf-8"))
    acts = d.get("actors") or d.get("lights")
    ue = {}
    for a in acts:
        lab = a.get("label") or a.get("gltf_node") or a["name"]
        if "comps" in a:
            c = next((c for c in a["comps"] if c.get("mesh")), None)
            if c is not None:
                ue[lab] = np.array(c["xf"]["loc"])
        else:
            ue[lab] = np.array(a["loc_ue_cm"])
    G = P.Gltf(EXP + "/scene/%s/%s.gltf" % (lay, lay))
    W = P.node_mats(G.g)
    errs, n, miss = [], 0, 0
    for ni, nd in enumerate(G.g["nodes"]):
        nm = nd.get("name")
        if nm not in ue or ("mesh" not in nd and lay != "L10_lights" and not nd.get("extensions")):
            continue
        t = W[ni][:3, 3]
        ue_cm = np.array([t[0], t[2], t[1]]) * 100.0
        errs.append(float(np.linalg.norm(ue_cm - ue[nm])))
        n += 1
    res[lay] = {"matched": n, "ue_items": len(ue), "max_err_cm": round(max(errs), 3) if errs else None, "mean_err_cm": round(float(np.mean(errs)), 4) if errs else None}
    print(lay, res[lay])
json.dump(res, open(EXP + "/check/check_positions.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
