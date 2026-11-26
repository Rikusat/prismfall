# -*- coding: utf-8 -*-
"""β 橋と撮影 C（Ric 2026-11-27「可動橋で、仮の形のまま残っている物を全部並べる」「縞の材を使っている部品 = 0 を数で示す」）:
   部品の洗い出し（xgear.CCPartCensus → Saved/XGearAuto/ccparts_<値>.txt）を読む。
   縞の材 = 18_build_cc_kit.py が縞の式で建てる材の名前:
     M_CCK_<盤面>_<仮の形の類>（make_placeholder_mat）・その写し _LOC（部品の座標の縞）・_FLR（葉の床の材 = 上を向いた面は床・側面と下面は縞）。
     _FLS（β 橋と撮影 = 側面と下面が石）は縞を持たない。仮の形の類 = data/cc_halo_b.build.json の classes の placeholder。
   数える物 = 見えている網の部品（アクタが隠れていない・部品の見えの旗が立つ）のうち、材のどれかが縞の材の物（盤面の全部）。
   橋の表 = 設計の仮の形の札（p_design_census.json）ごとに「今どの資産・材で出ているか」を、橋の帯の中の見えている部品から拾う。
   py -3 -X utf8 tools/look/beta/board/p_census.py <ccparts の置き場> [--states 1:立った姿,2:倒れた姿,...] [--expect-stripe 5:4]（陰性対照 = その状態は縞の部品が N 個のはず）"""
import argparse
import collections
import json
import math
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("--states", default="1:立った姿（既定）,2:倒れた姿（既定）,3:倒れる途中 40°（既定）,4:陰性対照 = 可動橋の資産を組み込む前（立った姿）,5:陰性対照 = 葉の一式の前（倒れた姿）,6:陰性対照 = 側面と下面を石にする前（xgear.CCBridgeLook 15・倒れた姿）")
ap.add_argument("--expect-stripe", default="")
ap.add_argument("--json", default="")
a = ap.parse_args()
J = json.load(open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
BOARD = J["name"]
PH = sorted(k for k, c in J["classes"].items() if c.get("placeholder"))
STRIPE = re.compile(r"^M_CCK_%s_(%s)(_LOC|_FLR)?$" % (re.escape(BOARD), "|".join(re.escape(k) for k in PH)))
BR = J["ext"]["bridges"]


def load(p):
    rows = []
    for ln in open(p, encoding="utf-8", errors="replace"):
        if not ln.startswith("P|"):
            continue
        f = ln.rstrip("\n").split("|")
        mats = [m.split("<")[0] for m in f[10].split(";")]
        base = [m.split("<")[-1] for m in f[10].split(";")]
        rows.append(dict(vis=f[1] == "1", col=f[2] == "1", actor=f[3], cc=f[4], mesh=f[5], tris=int(f[6]), inst=int(f[7]),
                         o=tuple(float(x) for x in f[8].split(",")), e=tuple(float(x) for x in f[9].split(",")), mats=mats, base=base, tags=(f[11] if len(f) > 11 else "").split()))
    return rows


def stripe(r):
    return [m for m, b in zip(r["mats"], r["base"]) if STRIPE.match(m) or STRIPE.match(b)]


def in_zone(r):
    for b in BR:
        an = math.radians(b["ang"])
        rx, ry = math.cos(an), math.sin(an)
        al = r["o"][0] * rx + r["o"][1] * ry
        lat = abs(-r["o"][0] * ry + r["o"][1] * rx)
        if 5 <= al <= 228 and lat <= 24:
            return True
    return False


exp = dict((int(k), int(v)) for k, v in (q.split(":") for q in a.expect_stripe.split(",") if q))
ok = True
out = {"placeholder_classes": PH, "states": {}}
print("[CENSUS] 縞の材の名前 = M_CCK_%s_<仮の形の類>（+ _LOC・_FLR）｜ 仮の形の類 %d = %s" % (BOARD, len(PH), "・".join(PH)))
for q in a.states.split(","):
    sid, lab = q.split(":", 1)
    p = os.path.join(a.dir, "ccparts_%s.txt" % sid)
    if not os.path.exists(p):
        continue
    R = load(p)
    V = [r for r in R if r["vis"]]
    S = [r for r in V if stripe(r)]
    Z = [r for r in V if in_zone(r)]
    ism = [r for r in V if r["cc"] == "InstancedStaticMeshComponent"]
    n_exp = exp.get(int(sid))
    if n_exp is None:
        verdict = "✅" if not S else "🔴"
        ok = ok and (not S or int(sid) >= 4)
        if int(sid) >= 4:
            verdict = "（陰性対照: 縞の部品が在るはず）%s" % ("✅" if S else "🔴 0 = 道具が効いていない")
            ok = ok and bool(S)
    else:
        verdict = "（陰性対照: %d 個のはず）%s" % (n_exp, "✅" if len(S) == n_exp else "🔴")
        ok = ok and len(S) == n_exp
    print("[CENSUS] 状態 %s = %s ｜ 網の部品 %d・見えている %d（橋の帯の中 %d・インスタンスの部品 %d = %d 個）｜ 縞の材を使っている見えている部品 = %d %s"
          % (sid, lab, len(R), len(V), len(Z), len(ism), sum(r["inst"] for r in ism), len(S), verdict))
    for r in S:
        cls = " ".join(t for t in r["tags"] if t.startswith(("CCK_CLS_", "CCK_SLOT_", "CCK_PXOF_")))
        print("      縞: 網 %-28s 材 %-34s 三角形 %5d・位置 (%.0f, %.0f, %.0f)・当たり %s ｜ %s" % (r["mesh"][:28], "・".join(stripe(r))[:34], r["tris"], r["o"][0], r["o"][1], r["o"][2], "在る" if r["col"] else "無い", cls[:80]))
    out["states"][sid] = {"label": lab, "parts": len(R), "visible": len(V), "zone_visible": len(Z), "stripe": [{"mesh": r["mesh"], "mats": stripe(r), "o": r["o"]} for r in S]}
    if sid == "1":
        # 橋の帯の中の見えている部品を、資産の鍵（CCK_AKEY_）・類ごとに
        g = collections.OrderedDict()
        for r in Z:
            key = next((t[9:] for t in r["tags"] if t.startswith("CCK_AKEY_")), None)
            cls = next((t[8:] for t in r["tags"] if t.startswith("CCK_CLS_")), "-")
            mv = next((t[9:] for t in r["tags"] if t.startswith("CCK_MOVE_")), "")
            k = (key or (("資産（まとめ）: " if "CCK_LEAFMERGE" in r["tags"] else "手続き: ") + r["mesh"]), cls, r["mats"][0], "動く" if mv else ("まとめ" if "CCK_LEAFMERGE" in r["tags"] else "動かない"))
            g.setdefault(k, [0, 0])
            g[k][0] += 1
            g[k][1] += r["inst"]
        out["zone"] = [{"what": k[0], "cls": k[1], "mat": k[2], "moves": k[3], "parts": v[0], "inst": v[1]} for k, v in g.items()]
        print("[CENSUS] 橋の帯の中（2 本・軸から ±24 m・r 5〜228 m）の見えている部品（資産の鍵 / 手続きの網 ｜ 類 ｜ 材 ｜ 動き ｜ 部品の数・インスタンスの数）")
        for k, v in sorted(g.items(), key=lambda x: (not x[0][0].startswith("手続き"), -x[1][1])):
            print("      %-34s %-12s %-40s %-5s %4d・%4d" % (k[0][:34], k[1][:12], k[2][:40], k[3], v[0], v[1]))
if a.json:
    json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("[CENSUS] %s" % ("✅ 既定の状態で縞の材を使っている見えている部品 = 0・陰性対照は縞の部品を数えた" if ok else "🔴 落ちた行が在る"))
sys.exit(0 if ok else 1)
