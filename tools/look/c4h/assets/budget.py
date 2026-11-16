# -*- coding: utf-8 -*-
"""C-4H: counts by state from a build.json (no UE): which asset instances / classes are shown for a given xgear.CCKitAsset mask (xgear.LB all bits on = default).
   py -3 -X utf8 budget.py <build.json> <mask> [<mask> ...]"""
import io, json, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
J = json.load(io.open(sys.argv[1], encoding="utf-8"))
sk, lb2 = J["slot_kinds"], J.get("lb2") or {}
xk = lb2.get("x_kinds") or {}
xc = lb2.get("x_classes") or {}
print("[BUDGET] %s ｜ default_mask %d ｜ PIER.collide = %s・PIER.px_swap = %s" % (sys.argv[1], J["default_mask"], J["classes"]["PIER"]["collide"], J["classes"]["PIER"].get("px_swap")))
for mk in sys.argv[2:]:
    mask = int(mk)
    n = t = 0
    by = {}
    for i in J["instances"]:
        k = i["kind"]
        if not (mask & sk[k]["bit"]) or k in xk:          # LB のビットは全部入 = x_kinds の種類は隠れる
            continue
        tr = int(J["assets"][i["key"]]["tris"])
        n += 1
        t += tr
        b = by.setdefault(k, [0, 0])
        b[0] += 1
        b[1] += tr
    # classes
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
    print("  mask %-9d: 資産のインスタンス（見えている）%d 個・三角形 %s ｜ 手続きの類（見えている）%d 類・三角形 %s（PIER %s・PXA_S4_CPIER_PIER %s）｜ 新しい種類: %s" % (
        mask, n, format(t, ","), cn, format(ct, ","), cby.get("PIER", "隠れる"), cby.get("PXA_S4_CPIER_PIER", "隠れる / 無い"),
        " ・ ".join("%s %d 個 %s 枚" % (k, by[k][0], format(by[k][1], ",")) for k in ("s3_mesa", "s4_mesa", "s4_cpier") if k in by) or "なし"))
