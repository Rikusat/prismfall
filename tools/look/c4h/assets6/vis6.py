# -*- coding: utf-8 -*-
"""C-4H 段 6: C++ の ShowKitActor（XGearCCGameMode.cpp）の見えの規則を Python で写し、xgear.CCKitAsset のマスクごとに「見える類（類の名前 + glb の sha256）」と
   「見える資産のインスタンス」を数える（UE を使わない）。前（try0b）と後（try1）で、戻すマスク（29323511 = 段 4 の前・129986807 = 段 5 の既定）の見える集合が同じかを機械で照らす。
   規則（C++ を読んだ）: CCK_COLLIDE_ONLY（render False）= 隠す / L-B 段 2 の x_classes・x_kinds（xgear.LB 既定 = 全部入）= 隠す / PXD = 隠す /
     ビット: PX = 切のときだけ・PXA と資産 = 入のときだけ / px_swap の類 = 切のときだけ / 🔴 段 6: CCK_PXOFF_<ビット> = そのビットが入なら隠す（PXOFF を読む C++ = pxoff=1）
   py -3 -X utf8 vis6.py <前 build.json> <前 gen dir> <後 build.json> <後 gen dir> <マスク> [<マスク> ...]"""
import hashlib, io, json, os, sys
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


def visible(J, fs, mask, pxoff):
    sk = J["slot_kinds"]
    lb2 = J.get("lb2") or {}
    xc, xk = lb2.get("x_classes") or {}, lb2.get("x_kinds") or {}
    bit = lambda k: int(sk[k]["bit"]) if k in sk else 0  # noqa: E731
    cls = set()
    for c, v in J["classes"].items():
        if v.get("render") is False or c in xc:
            continue
        if v.get("px"):
            if v["px"] == "PXD":
                continue
            on = (mask & bit(v["slot_kind"])) != 0
            show = (not on) if v["px"] == "PX" else on
        elif v.get("px_swap"):
            show = (mask & bit(v["px_swap"])) == 0
        else:
            show = True
        if show and pxoff and any((mask & bit(k)) != 0 for k in (v.get("pxoff") or [])):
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
print("[VIS6] 前 = %s（類 %d・資産 %d・既定 %d）｜ 後 = %s（類 %d・資産 %d・既定 %d）" % (JA, len(A["classes"]), len(A["instances"]), A["default_mask"], JB, len(Bj["classes"]), len(Bj["instances"]), Bj["default_mask"]))
for mask in MASKS + [Bj["default_mask"]]:
    for pxoff in (1, 0):
        ca, ia = visible(A, FA, mask, 1)
        cb, ib = visible(Bj, FB, mask, pxoff)
        same_c = ca == cb
        same_i = sorted(ia) == sorted(ib)
        print("[VIS6] マスク %-11d C++ が PXOFF を%s ｜ 見える類 前 %d・後 %d（類の名前 + glb の sha が同じ = %s）・見える資産 前 %d・後 %d（同じ = %s）%s" % (
            mask, "読む  " if pxoff else "読まない", len(ca), len(cb), "✅" if same_c else "✗", len(ia), len(ib), "✅" if same_i else "✗",
            "" if (same_c and same_i) else ""))
        if not same_c:
            only_b = sorted(c for c, _ in cb - ca)
            only_a = sorted(c for c, _ in ca - cb)
            print("        後だけに見える類: %s ｜ 前だけに見える類: %s" % (", ".join(only_b) or "無し", ", ".join(only_a) or "無し"))
        if not same_i:
            from collections import Counter
            ka = Counter(json.loads(s)["kind"] for s in ia)
            kb = Counter(json.loads(s)["kind"] for s in ib)
            print("        見える資産の種類ごと（前 → 後）: %s" % " ・ ".join("%s %d → %d" % (k, ka.get(k, 0), kb.get(k, 0)) for k in sorted(set(ka) | set(kb)) if ka.get(k, 0) != kb.get(k, 0)))
