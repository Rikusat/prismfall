# -*- coding: utf-8 -*-
"""C-4H 段 4: build.json から、xgear.CCKitAsset のマスクごとに「見えている資産のインスタンス・三角形」と「見えている手続きの類の三角形」を数える（UE を使わない）。
   前の版の tools/look/c4h/assets/budget.py と同じ数え方（xgear.LB は既定 = 全部入）+ 可動橋の類（PH_SOLID・PH_STONE・PXA_S5_*）を名指しで出す。
   py -3 -X utf8 budget3.py <build.json> <mask> [<mask> ...]"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
J = json.load(io.open(sys.argv[1], encoding="utf-8"))
sk, lb2 = J["slot_kinds"], J.get("lb2") or {}
xk = lb2.get("x_kinds") or {}
xc = lb2.get("x_classes") or {}
NEWK = ("s5_tower", "s5_stone")
SHOWC = ("PH_SOLID", "PH_STONE", "PXA_S5_TOWER_PH_SOLID", "PXA_S5_STONE_PH_STONE", "PXA_S5_STONE_PIER")
print("[BUDGET3] %s ｜ default_mask %d ｜ 資産のインスタンス（隠れている物を含む）%d ｜ PH_SOLID.px_swap = %s・PH_STONE.px_swap = %s" % (
    sys.argv[1], J["default_mask"], len(J["instances"]), J["classes"].get("PH_SOLID", {}).get("px_swap"), J["classes"].get("PH_STONE", {}).get("px_swap")))
for mk in sys.argv[2:]:
    mask = int(mk)
    n = t = 0
    by = {}
    for i in J["instances"]:
        k = i["kind"]
        if not (mask & sk[k]["bit"]) or k in xk:
            continue
        tr = int(J["assets"][i["key"]]["tris"])
        n += 1
        t += tr
        b = by.setdefault(k, [0, 0])
        b[0] += 1
        b[1] += tr
    ct = cn = 0
    cby = {}
    for c, v in J["classes"].items():
        show = True
        if v.get("render") is False or c in xc:
            show = False
        elif v.get("px"):
            on = (mask & sk[v["slot_kind"]]["bit"]) != 0
            show = (not on) if v["px"] == "PX" else (on if v["px"] == "PXA" else False)
        elif v.get("px_swap"):
            show = (mask & sk[v["px_swap"]]["bit"]) == 0
        if show:
            cn += 1
            ct += int(v["tris"])
            cby[c] = int(v["tris"])
    print("  mask %-10d: 資産（見えている）%d 個・三角形 %s ｜ 手続きの類（見えている）%d 類・三角形 %s ｜ 可動橋の類: %s ｜ 新しい種類: %s" % (
        mask, n, format(t, ","), cn, format(ct, ","), "・".join("%s %s" % (c, cby.get(c, "隠れる" if c in J["classes"] else "無い")) for c in SHOWC),
        " ・ ".join("%s %d 個 %s 枚" % (k, by[k][0], format(by[k][1], ",")) for k in NEWK if k in by) or "なし"))
