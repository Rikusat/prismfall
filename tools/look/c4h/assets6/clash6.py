# -*- coding: utf-8 -*-
"""C-4H 段 6: 新しい資産（段 6 の置き方）× 盤面の全部（前の資産のインスタンス・類の網・新しい物どうし）の食い合いの総当たり（読むだけ・書き出さない）。
   ① 外接の箱が重なる組だけを候補にする ② 中に入った頂点 = 縦の線（上向き・下向き）が相手の網を奇数回横切る（両方が奇数）③ 深さ = その頂点から相手の面までの最短の距離。
   両向き（新 → 相手・相手 → 新）。意図した接触（葉・腕・塔・積みの継ぎ目・替えた仮の形）は「意図」の印を付けて分ける。既定の見え（default_mask・ShowKitActor の規則）も印字。
   py -3 -X utf8 clash6.py <影の根> <scratch の作業 dir> <前の build.json（try0b）> [出力 json]"""
import contextlib, io, json, math, os, sys, time
SH, WORK, BJ = sys.argv[1], sys.argv[2], sys.argv[3]
OUTJ = sys.argv[4] if len(sys.argv) > 4 else None
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import numpy as np  # noqa: E402
import export_ue as EU  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import cc_stage6 as S6  # noqa: E402
import cc_stage2 as S2  # noqa: E402
import cc_slots as CS  # noqa: E402
import crystal_gen2 as C2  # noqa: E402
assert os.path.normcase(S2.KI.OUT_SUB).startswith(os.path.normcase(SH)), "🔴 影の写しの conform を読んでいない"
t0 = time.time()
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
    gen = os.path.join(WORK, "clash_gen")
    os.makedirs(gen, exist_ok=True)
    C2.build_all(B, gen)
r5 = S5.build(B)
res = S6.build(B, r5)
NEW = res["instances"]
J = json.load(io.open(BJ, encoding="utf-8"))
OLD = J["instances"]
sk = dict(J["slot_kinds"])
for k in ("s6_support", "s6_leaf", "s6_fit", "s6_corbel"):
    sk[k] = {"bit": CS.KINDS[k][0]}
xk = (J.get("lb2") or {}).get("x_kinds") or {}
xc = (J.get("lb2") or {}).get("x_classes") or {}
lbk = (J.get("lb2") or {}).get("kinds") or {}
DEF = CS.default_mask()
print("design + 結晶 v2 + 段 5 + 段 6 %.0fs ・ 新しい資産 %d ・ 前の資産 %d ・ 既定のマスク %d" % (time.time() - t0, len(NEW), len(OLD), DEF))


def inst_vis(i):
    k = i["kind"]
    on = (DEF & int(sk[k]["bit"])) != 0
    return on and k not in xk


def cls_vis(c, v):
    if v.get("render") is False or c in xc:
        return False
    if v.get("px"):
        on = (DEF & int(sk[v["slot_kind"]]["bit"])) != 0
        return (not on) if v["px"] == "PX" else (on if v["px"] == "PXA" else False)
    if v.get("px_swap"):
        return (DEF & int(sk[v["px_swap"]]["bit"])) == 0
    return True


def local_box_corners(key):
    _t, e, c = S2.local(key)
    us = (c[0] - e[0] / 2, c[0] + e[0] / 2)
    vs = (c[1] - e[1] / 2, c[1] + e[1] / 2)
    hs = (c[2], c[2] + e[2])
    return [(u, v, h) for u in us for v in vs for h in hs]


def world_aabb(i):
    X, Y, Z, _e, _c = S6._inst_frame(i)
    pts = []
    for (u, v, h) in local_box_corners(i["key"]):
        q = (u * i["sx"], v * i["sy"], h * i["sz"])
        pts.append((i["x"] + X[0] * q[0] + Y[0] * q[1] + Z[0] * q[2], i["y"] + X[1] * q[0] + Y[1] * q[1] + Z[1] * q[2], i["z"] + X[2] * q[0] + Y[2] * q[1] + Z[2] * q[2]))
    P = np.asarray(pts)
    return P.min(0), P.max(0)


def inside_count(pts, tris, chunk=1500):
    """点の組が、三角形の網の中にあるか（縦の線の上向きと下向きの横切る回数が両方とも奇数）"""
    if not len(pts) or not len(tris):
        return np.zeros(len(pts), bool)
    A, B_, C = tris[:, 0], tris[:, 1], tris[:, 2]
    out = np.zeros(len(pts), bool)
    xlo = np.minimum(np.minimum(A[:, 0], B_[:, 0]), C[:, 0])
    xhi = np.maximum(np.maximum(A[:, 0], B_[:, 0]), C[:, 0])
    ylo = np.minimum(np.minimum(A[:, 1], B_[:, 1]), C[:, 1])
    yhi = np.maximum(np.maximum(A[:, 1], B_[:, 1]), C[:, 1])
    den = (B_[:, 1] - C[:, 1]) * (A[:, 0] - C[:, 0]) + (C[:, 0] - B_[:, 0]) * (A[:, 1] - C[:, 1])
    ok = np.abs(den) > 1e-12
    for k in range(0, len(pts), chunk):
        p = pts[k:k + chunk] + np.array([1.3e-5, 0.7e-5, 0.0])        # 辺・頂点をちょうど通らない小さなずれ
        m = (p[:, None, 0] >= xlo[None]) & (p[:, None, 0] <= xhi[None]) & (p[:, None, 1] >= ylo[None]) & (p[:, None, 1] <= yhi[None]) & ok[None]
        ii, jj = np.nonzero(m)
        if not len(ii):
            continue
        px, py, pz = p[ii, 0], p[ii, 1], p[ii, 2]
        a, b, c, d = A[jj], B_[jj], C[jj], den[jj]
        w0 = ((b[:, 1] - c[:, 1]) * (px - c[:, 0]) + (c[:, 0] - b[:, 0]) * (py - c[:, 1])) / d
        w1 = ((c[:, 1] - a[:, 1]) * (px - c[:, 0]) + (a[:, 0] - c[:, 0]) * (py - c[:, 1])) / d
        w2 = 1 - w0 - w1
        hit = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        zz = w0 * a[:, 2] + w1 * b[:, 2] + w2 * c[:, 2]
        up = np.bincount(ii[hit & (zz > pz)], minlength=len(p))
        dn = np.bincount(ii[hit & (zz < pz)], minlength=len(p))
        out[k:k + chunk] = (up % 2 == 1) & (dn % 2 == 1)
    return out


def pair(PA, TA, PB, TB):
    """A の頂点のうち B の中にある物（数・最大の深さ）と、B の頂点のうち A の中にある物"""
    res_ = []
    for (P1, T2) in ((PA, TB), (PB, TA)):
        lo, hi = T2.reshape(-1, 3).min(0) - 0.01, T2.reshape(-1, 3).max(0) + 0.01
        q = P1[np.all(P1 >= lo, 1) & np.all(P1 <= hi, 1)]
        ins = inside_count(q, T2)
        n = int(ins.sum())
        dep = 0.0
        if n:
            qi = q[ins]
            if len(qi) > 400:
                qi = qi[np.argsort(-np.abs(qi[:, 2] - qi[:, 2].mean()))[:400]]
            dep = float(S6._pt_tri_dist(qi, T2[:, 0], T2[:, 1], T2[:, 2]).min(1).max())
        res_.append((n, dep, len(q)))
    return res_


def intended(a, other):
    """意図した接触（葉の上・腕・塔・積み・替えた仮の形）= 印を付けて分ける"""
    ka, nm = a["key"], a["name"]
    o = other
    br = nm.split("_")[1] if nm.split("_")[0] in ("rib", "buffer", "corbel", "eye") else None
    if o.startswith("CLS:"):
        c = o[4:]
        if br and c in ("BR_%s_LEAF" % br, "BR_%s_LEAFV" % br):
            return "葉（替えた仮の形 / 葉の上）"
        if ka.startswith("CC_PIER") and c == "PH_STONE":
            return "替えた仮の形（受けの塔の箱）"
        if ka == "CC_TB_PIVOT_01" and c == "PH_SOLID":
            return "塔の仮の形（段 5 で隠れる）"
        if ka == "CC_TB_PIVOT_01" and c == "PIER":
            return "塔の足（段 5 の手続きの形）"
        return None
    ko = o.split(":")[1]
    if ka == "CC_TB_PIVOT_01" and ko in ("CC_TB_TOWER_01", "CC_TB_LIFTBEAM_01"):
        return "塔・腕（E18 の振れは別に測った）"
    if ka == "CC_TB_CABLE_EYE_01" and nm.endswith("_arm") and ko == "CC_TB_LIFTBEAM_01":
        return "腕の内の端"
    if ka.startswith("CC_PIER") and ko.startswith("CC_PIER"):
        return "積みの継ぎ目"
    return None


TRI = {}


def tris_of(i):
    k = id(i)
    if k not in TRI:
        TRI[k] = S5.world_tris(i)
    return TRI[k]


rows = []
old_boxes = [(i, *world_aabb(i)) for i in OLD]
new_boxes = [(i, *world_aabb(i)) for i in NEW]
cls_tris = {}
for c, m in B.M.items():
    if not len(m.I):
        continue
    P = np.asarray(m.P, np.float64)
    I = np.asarray(m.I, np.int64).reshape(-1, 3)
    cls_tris[c] = P[I]
ccls = J["classes"]
t1 = time.time()
for a, alo, ahi in new_boxes:
    TA = tris_of(a)
    PA = np.unique(TA.reshape(-1, 3).round(5), axis=0)
    cands = []
    for o, lo, hi in old_boxes:
        if np.all(hi >= alo - 0.02) and np.all(lo <= ahi + 0.02):
            cands.append(("OLD:%s:%s" % (o["key"], o.get("name", "")), o, inst_vis(o)))
    for o, lo, hi in new_boxes:
        if o is a:
            continue
        if np.all(hi >= alo - 0.02) and np.all(lo <= ahi + 0.02):
            cands.append(("NEW:%s:%s" % (o["key"], o["name"]), o, True))
    for c, T_ in cls_tris.items():
        tl, th = T_.min(1), T_.max(1)
        sel = np.all(th >= alo - 0.02, 1) & np.all(tl <= ahi + 0.02, 1)
        if sel.any():
            cands.append(("CLS:%s" % c, T_, cls_vis(c, ccls[c]) if c in ccls else None))
    for name, o, vis in cands:
        if name.startswith("CLS:"):
            T2 = o
            # 縦の線の偶奇に要る三角形 = 相手の網のうち、こちらの外接の箱と xy が重なる物（z は全部）
            tl, th = T2.min(1), T2.max(1)
            T2 = T2[(th[:, 0] >= alo[0] - 0.02) & (tl[:, 0] <= ahi[0] + 0.02) & (th[:, 1] >= alo[1] - 0.02) & (tl[:, 1] <= ahi[1] + 0.02)]
        else:
            T2 = tris_of(o)
        if not len(T2):
            continue
        PB = np.unique(T2.reshape(-1, 3).round(5), axis=0)
        (na, da, qa), (nb, db, qb) = pair(PA, TA, PB, T2)
        if na or nb:
            rows.append({"new": a["name"], "key": a["key"], "kind": a["kind"], "other": name, "other_visible_default": vis, "intended": intended(a, name),
                         "new_in_other": na, "new_in_other_depth": da, "other_in_new": nb, "other_in_new_depth": db})
print("総当たり %.0fs ・ 食い合い（中に入った頂点がある組）%d" % (time.time() - t1, len(rows)))
uni = [r for r in rows if not r["intended"]]
print("意図しない組 %d（既定で見える相手 %d）:" % (len(uni), sum(1 for r in uni if r["other_visible_default"])))
for r in sorted(uni, key=lambda r: -max(r["new_in_other_depth"], r["other_in_new_depth"])):
    print("   🔴 %-22s × %-46s 既定の見え %-5s ｜ 新の頂点が相手の中 %5d（深さ最大 %.2fm）・相手の頂点が新の中 %5d（深さ最大 %.2fm）" % (
        r["new"], r["other"][:46], r["other_visible_default"], r["new_in_other"], r["new_in_other_depth"], r["other_in_new"], r["other_in_new_depth"]))
print("意図した組 %d:" % (len(rows) - len(uni)))
from collections import defaultdict  # noqa: E402
agg = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])
for r in rows:
    if r["intended"]:
        k = (r["key"].replace("CC_TB_", "").replace("CC_", ""), r["other"].split(":")[0] + ":" + r["other"].split(":")[1], r["intended"])
        g = agg[k]
        g[0] += r["new_in_other"]
        g[1] = max(g[1], r["new_in_other_depth"])
        g[2] += r["other_in_new"]
        g[3] = max(g[3], r["other_in_new_depth"])
        g[4] += 1
for (ka, ko, why), g in sorted(agg.items()):
    print("   %-16s × %-28s（%s）%d 組 ｜ 新の頂点が相手の中 %d（最大 %.2fm）・相手の頂点が新の中 %d（最大 %.2fm）" % (ka, ko, why, g[4], g[0], g[1], g[2], g[3]))
if OUTJ:
    json.dump(rows, io.open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
