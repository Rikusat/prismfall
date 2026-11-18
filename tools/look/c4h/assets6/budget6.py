# -*- coding: utf-8 -*-
"""C-4H 段 6: build.json から、xgear.CCKitAsset のマスクごとに「見えている資産のインスタンス・三角形」と「見えている手続きの類の三角形」を数える（UE を使わない）。
   前の版の assets3/budget3.py と同じ数え方（xgear.LB は既定 = 全部入）+ 🔴 段 6 の CCK_PXOFF（C++ が読む前提 = 規則は vis6.py と同じ）+ 段 6 の類と種類を名指し。
   py -3 -X utf8 budget6.py <build.json> <mask> [<mask> ...]"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
J = json.load(io.open(sys.argv[1], encoding="utf-8"))
sk, lb2 = J["slot_kinds"], J.get("lb2") or {}
xk = lb2.get("x_kinds") or {}
xc = lb2.get("x_classes") or {}
NEWK = ("s5_tower", "s5_stone", "s6_support", "s6_leaf", "s6_fit", "s6_corbel")
SHOWC = ("PH_STONE", "PXA_S5_STONE_PH_STONE", "PXA_S6_SUPPORT_PH_STONE", "BR_SE_LEAF", "PXA_S6_LEAF_BR_SE_LEAF", "BR_SE_LEAFV", "PXA_S6_LEAF_BR_SE_LEAFV")
bit = lambda k: int(sk[k]["bit"]) if k in sk else 0  # noqa: E731
print("[BUDGET6] %s ｜ default_mask %d ｜ 資産のインスタンス（隠れている物を含む）%d" % (sys.argv[1], J["default_mask"], len(J["instances"])))
for mk in sys.argv[2:]:
    mask = int(mk)
    n = t = 0
    by = {}
    for i in J["instances"]:
        k = i["kind"]
        if not (mask & bit(k)) or k in xk:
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
            on = (mask & bit(v["slot_kind"])) != 0
            show = (not on) if v["px"] == "PX" else (on if v["px"] == "PXA" else False)
        elif v.get("px_swap"):
            show = (mask & bit(v["px_swap"])) == 0
        if show and any((mask & bit(k)) != 0 for k in (v.get("pxoff") or [])):
            show = False
        if show:
            cn += 1
            ct += int(v["tris"])
            cby[c] = int(v["tris"])
    print("  mask %-11d: 資産（見えている）%d 個・三角形 %s ｜ 手続きの類（見えている）%d 類・三角形 %s ｜ 可動橋の類: %s ｜ 段 5・6 の種類: %s" % (
        mask, n, format(t, ","), cn, format(ct, ","), "・".join("%s %s" % (c, cby.get(c, "隠れる" if c in J["classes"] else "無い")) for c in SHOWC),
        " ・ ".join("%s %d 個 %s 枚" % (k, by[k][0], format(by[k][1], ",")) for k in NEWK if k in by) or "なし"))
