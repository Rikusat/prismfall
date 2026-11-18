# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: C++ の見えの規則（ShowKitActor）を Python で写し、前（try0）と後（try1）の「見える類（名前 + glb の sha256）」と「見える資産」を
   xgear.CCKitAsset のマスク × xgear.CCSubTree（0〜3）ごとに比べる（UE を使わない）。前の版 assets6/vis6.py に段 7 の規則を足した物。
   段 7 の規則（実装役の約束 2026-11-18）: 類に subtree_tier = n（18 が CCK_SUBTREE_<n> を焼く）= xgear.CCSubTree == n のときだけ出す（CCK_CRYS2 の規則より先）/
     build.json の subtree.tier0 の類（前の光の環 ISL_<中州>_MARK・18 が CCK_SUBTREE_0 を焼く）= xgear.CCSubTree == 0 のときだけ出す。
   🔴 面の表（CRYSTAB.png）は類ではない = 別の道具（rows7.py）で「前の行が同じ」を確かめる。
   py -3 -X utf8 vis7.py <前 build.json> <前 gen dir> <後 build.json> <後 gen dir> <マスク> [<マスク> ...]"""
import hashlib
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
JA, DA, JB, DB = sys.argv[1:5]
MASKS = [int(m) for m in sys.argv[5:]]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load(jp, gd):
    J = json.load(io.open(jp, encoding="utf-8"))
    fs = {c: sha(os.path.join(gd, v["file"])) for c, v in J["classes"].items()}
    return J, fs


def visible(J, fs, mask, subtree):
    sk = J["slot_kinds"]
    lb2 = J.get("lb2") or {}
    xc, xk = lb2.get("x_classes") or {}, lb2.get("x_kinds") or {}
    tier0 = set(((J.get("subtree") or {}).get("tier0")) or [])

    def bit(k):
        return int(sk[k]["bit"]) if k in sk else 0
    cls = set()
    for c, v in J["classes"].items():
        if v.get("render") is False or c in xc:
            continue
        if v.get("subtree_tier") is not None:
            show = subtree == int(v["subtree_tier"])
        elif c in tier0:
            show = subtree == 0
        elif v.get("px"):
            if v["px"] == "PXD":
                continue
            on = (mask & bit(v["slot_kind"])) != 0
            show = (not on) if v["px"] == "PX" else on
        elif v.get("px_swap"):
            show = (mask & bit(v["px_swap"])) == 0
        else:
            show = True
        if show and any((mask & bit(k)) != 0 for k in (v.get("pxoff") or [])):
            show = False
        if show:
            cls.add((c, fs[c]))
    ins = []
    for i in J["instances"]:
        k = i["kind"]
        if (mask & bit(k)) != 0 and k not in xk:
            ins.append(json.dumps(i, sort_keys=True, ensure_ascii=False))
    return cls, ins


A, FA = load(JA, DA)
Bj, FB = load(JB, DB)
print("[VIS7] 前 = %s（類 %d・資産 %d・既定 %d）｜ 後 = %s（類 %d・資産 %d・既定 %d・樹の段 %s・前の光の環 %s）" % (
    JA, len(A["classes"]), len(A["instances"]), A["default_mask"], JB, len(Bj["classes"]), len(Bj["instances"]), Bj["default_mask"],
    sorted(((Bj.get("subtree") or {}).get("tiers") or {}).items()), (Bj.get("subtree") or {}).get("tier0")))
bad = 0
for mask in MASKS + [Bj["default_mask"]]:
    ca, ia = visible(A, FA, mask, 0)
    for st in (0, 1, 2, 3):
        cb, ib = visible(Bj, FB, mask, st)
        only_b = sorted(c for c, _ in cb - ca)
        only_a = sorted(c for c, _ in ca - cb)
        same_i = sorted(ia) == sorted(ib)
        if st == 0:
            ok = (ca == cb) and same_i
            bad += 0 if ok else 1
            print("[VIS7] マスク %-11d xgear.CCSubTree 0（前の見え）: 見える類 前 %d・後 %d（名前 + sha が同じ %s）・見える資産 前 %d・後 %d（同じ %s）%s" % (
                mask, len(ca), len(cb), "✅" if ca == cb else "🔴", len(ia), len(ib), "✅" if same_i else "🔴", "" if ok else " ｜ 後だけ %s・前だけ %s" % (only_b, only_a)))
        else:
            want_b = {"SUBTREE_%s_T%d" % (i, st) for i in ("SW", "NW")} | {"ISL_%s_MARK_T%d" % (i, st) for i in ("SW", "NW")}
            # 🔴 期待は後の build.json の tier0 から取らない（壊れた tier0 に期待が合わせてしまう = 陰性対照で見つけた穴）= 前の盤面の光の環の類の名前から
            want_a = {c for c in A["classes"] if c.startswith("ISL_") and c.endswith("_MARK")}
            ok = set(only_b) == want_b and set(only_a) == want_a and same_i
            bad += 0 if ok else 1
            print("[VIS7] マスク %-11d xgear.CCSubTree %d: 後だけに見える類 %s ｜ 前だけ（隠れた）%s ｜ 資産 同じ %s %s" % (
                mask, st, ",".join(only_b), ",".join(only_a), "✅" if same_i else "🔴", "✅" if ok else "🔴（期待 = 樹 2 + 襟 2 が足され・前の光の環 2 が隠れる）"))
print("[VIS7] まとめ: %s" % ("✅ 全部の組が期待どおり" if bad == 0 else "🔴 %d 組が期待と違う" % bad))
