# -*- coding: utf-8 -*-
"""🔴 C-4H 段 6（Ric 2026-11-18 = E 系 13 体を置いた・docs/81 §0a の E2・E8・E10・E11・E13・E14・E16・E18・E19・#40〜#43）: 可動橋の仮の形 → 資産。export_ue.build が呼ぶ。
   測った数と決めた理由 = tools/look/c4h/assets_report6.md（元 = tools/look/c4h/assets6/）。前の類・前の割り当て（段 5 まで）は 1 つも変えない（網・材・インスタンスは前のまま）。
   新しい種類のビット（xgear.CCKitAsset）が入のとき、前の類を隠して「資産 + 残りの写し（PXA_S6_*）」を出す = 段 5 と同じ形。
     s6_support（33554432 = 2^25・🔴 β ビットの整理 2026-11-25 で段 5 と同じビットへ畳んだ・前 134217728 = 2^27）: 受けの塔 = #40〜#43（CC_PIER_BASE_01・CC_PIER_SHAFT_02 × 2・CC_PIER_CAPITAL_01 を上下に回して柱頭・動かない）。
                                    受けの塔の仮の形（類 PH_STONE の箱 2 = 段 5 の残りの写し PXA_S5_STONE_PH_STONE）は 🔴 C++ の CCK_PXOFF_<ビット> で隠す（下の 3 類の表）
     s6_leaf   （33554432 = 2^25・前 268435456 = 2^28）: 葉と一緒に動く物 = E8 肋（CC_TB_RIB_01・肋 34 本の場所・受けの上は置かない）+ E11 車止め（CC_TB_BUFFER_01 ◎ = 物差しの内・葉 1 枚 11 個）。
                                    類 BR_*_LEAFV（肋）・BR_*_LEAF（車止め）を px_swap で隠し（当たりは残る）、残りの写し PXA_S6_LEAF_BR_*_LEAF(V) を出す。
                                    資産は倒れた姿の世界の座標に置き、タグ CCK_MOVE_<名>_LEAF（C++ が葉の角で回す）。残りの写しは原点に置く（葉の類と同じ）
     s6_fit    （33554432 = 2^25・前 536870912 = 2^29）: 金具 = E18 塔の頂の軸受け（CC_TB_PIVOT_01・軸の頭 = 腕の回る軸）+ E19 索の留め金具（CC_TB_CABLE_EYE_01・葉 4・腕 4 = C++ の索の端と同じ規則）
     s6_corbel （1073741824 = 2^30）: E16 葉の先の受け（CC_TB_HEAD_CORBEL_01・光の輪 B の外 3m・床板の下・動かない）= 結晶とコアの見えに近い・葉が立った姿で宙に浮く = 単独で切れるように別のビット
                                    🔴 これで空きのビットは無い（2^31 は int32 で使えない）= 出し直しの E2・E13・E14 は、Ric の合格の後に段 5・段 6 のビットを畳む版で入れる
   棚（置かない）= TB6_SHELF。E10 受け台は段 5 の規則のまま（s5_stone・横に 3 個 = 新しい形でも同じ数）= ここでは触らない。
   🔴 3 類の表（受けの塔 = 段 5 のビット S = s5_stone と段 6 のビット P = s6_support の両方に係る）:
        類 PH_STONE（前）           = CCK_PX  + SLOTBIT S + PXOFF P → !S かつ !P のときだけ
        類 PXA_S5_STONE_PH_STONE（前）= CCK_PXA + SLOTBIT S + PXOFF P → S かつ !P
        類 PXA_S6_SUPPORT_PH_STONE（新）= CCK_PXA + SLOTBIT P + PXOFF S → P かつ !S（= PH_STONE − 受けの塔の箱）
        S かつ P = 仮の形は出ない（段 5 の資産 + 受けの塔の資産）。PXOFF を読まない C++ = 前と同じ（段 6 のビットを切った見えは変わらない）"""
import math
import os
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, os.path.join(REPO, "tools"))
import numpy as np  # noqa: E402
import cc_face_fit as FF  # noqa: E402
import cc_stage2 as S2  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import cc_slots as CS  # noqa: E402

KEY_BASE, KEY_SHAFT, KEY_CAP = "CC_PIER_BASE_01", "CC_PIER_SHAFT_02", "CC_PIER_CAPITAL_01"
KEY_CORBEL, KEY_RIB, KEY_BUFFER = "CC_TB_HEAD_CORBEL_01", "CC_TB_RIB_01", "CC_TB_BUFFER_01"
KEY_PIVOT, KEY_EYE, KEY_BEAM = "CC_TB_PIVOT_01", "CC_TB_CABLE_EYE_01", "CC_TB_LIFTBEAM_01"
K_SUP, K_LEAF, K_FIT, K_COR = "s6_support", "s6_leaf", "s6_fit", "s6_corbel"
PIER_STACK = "docs"         # "docs" = #40 基部 + #42 軸 × PIER_SHAFTS + #43 を上下に回して柱頭（docs/81 の役）/ "mirror" = #43 基部 + #42 + #43 を回して柱頭 / "off" = 仮の形のまま
PIER_SHAFTS = 2             # 軸の数（#41 は棚 = 浮いた塊 = 2 本とも #42）
RIB_FLIP = True             # E8 を裏返す（来た形 = 枠の目に底板がある盆 = 目を下へ向けると下から肋の枠が見え、平らな底板が床板の下面に着く）
RIB_SKIP_AT_SUPPORT = True  # 受け（受けの塔・受け台・E16）の上の肋は置かない（受けが床板の下面に直に着く）。False = 置く（受けと食い合う = 名指し）
CORBEL_GAP_M = 3.0          # E16 の芯の側の面 = 光の輪 B の管の外の縁 + これ（docs/81 §0a 9e「光の輪 B の外 3m」）
CORBEL_H = 4.0              # E16 の高さ（docs/81 = 18 × 3 × 4・一様の倍率 = 高さで決める）
PIVOT_CLEAR_M = 0.10        # E18 の受け口の壁の内の面と腕の横の面のすき間（片側）
PIVOT_MODE = "on"           # E18: "on" = 置く / "off" = 置かない（🔴 来た形は受け口の両端寄りに受け口を横切る高まり = 腕が塔の頂の上で最大 0.62m 貫く = [F]・assets_report6.md §7）
EYE_H = 1.0                 # E19 の高さ（docs/81 = 1 × 0.6 × 1）
EYE_CENTER_H = 0.65         # E19 の目環の中心の高さ ÷ 資産の高さ（🔴 描いた枚で読んだ = 推し量った値・assets6/views）
BUFFER_SLOT = ("胸壁", 18.0, 0.6, 1.6, 1)      # E11 = 採取台の先の車止めの箱（長 18 × 厚 0.6 × 高 1.6・触れる面 = 台の側の 1 面）
TB6_SHELF = {
    "CC_RELIC_PLINTH_01": "◎ E2 物差しの外（🔴 C-4H 段 9 = 出し直しの 2 体目・tools/look/c4h/c4h9/e2_accept.txt）= 8 角 ✅ だが比 0.96（頼んだ 2.5 = ほぼ立方体）。"
                          "docs の置き方（全高 2.4）は幅 2.32m。面を当たりへ合わせた置き方（×5.89・4.49m 沈める）でも 面 p95 +17.7cm（上の縁の面取り 0.25m・頂の 1m 下の横の溝）・"
                          "上面 p1 −7.0cm・縁の面取りが r 2.82m・頂 +9cm が 1 格子（前の 1 体目 = 6 角の段・p95 +41.7cm）",
    "CC_TB_BAR_01": "◎ E13 物差しの外 = 来た形は低い梁（厚 0.29 × 高 0.17）+ 片側の地面の板。梁の向きで p5 −44.3 / p95 +44.8cm・平均 25.9cm・板の側 −346cm",
    "CC_TB_HATCH_COLLAR_01": "E14 L 字でない（出し直しでも）= 来た形は無垢の箱（上から見た占有 97%・4 象限とも 0.97）",
    "CC_PIER_SHAFT_01": "#41 浮いた塊 = 網の無い高さの帯 2 つ（高さの 28.8〜32.1%・67.9〜76.7%）= 3 つに分かれて宙に浮く",
}


def _near(h, want, tol=0.02):
    return all(abs(a - b) <= tol for a, b in zip(h, want))


def _unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return tuple(x / n for x in v)


def _t_board(Lhat, Hhat):
    """S5.inst_axes と同じ式で、資産の局所 +T（短手 = glTF z）が盤面のどの向きへ来るか"""
    to_ue = lambda v: (v[0], -v[1], v[2])  # noqa: E731
    Lu, Hu = _unit(to_ue(Lhat)), _unit(to_ue(Hhat))
    Tu = S5._cross(Hu, Lu)
    return (Tu[0], -Tu[1], Tu[2])


def _width(key, f0, f1):
    """資産の高さの帯 [f0, f1]（÷ 高さ）の水平の差し渡し（長手・短手の大きい方・原寸）= 三角形の頂点と辺の標本"""
    tris, e, _c = S2.local(key)
    T = np.asarray(tris, np.float64)
    A, B_, C = T[:, 0], T[:, 1], T[:, 2]
    s = np.concatenate([A, B_, C] + [(A * (1 - t) + B_ * t) for t in (0.25, 0.5, 0.75)] + [(B_ * (1 - t) + C * t) for t in (0.25, 0.5, 0.75)]
                       + [(C * (1 - t) + A * t) for t in (0.25, 0.5, 0.75)])
    m = (s[:, 2] >= f0 * e[2] - 1e-9) & (s[:, 2] <= f1 * e[2] + 1e-9)
    return float(max(s[m, 0].max() - s[m, 0].min(), s[m, 1].max() - s[m, 1].min()))


def _bbox_center_top(i):
    """インスタンス（yaw だけ）の外接の箱の中心（盤面 xy）と頂の z = C++ の GetActorBounds と同じ読み（局所の外接の箱を回して置く）"""
    _t, e, c = S2.local(i["key"])
    cs, sn = math.cos(math.radians(i["yaw"])), math.sin(math.radians(i["yaw"]))
    lu, lv = (c[0]) * i["sx"], (c[1]) * i["sy"]
    x = i["x"] + lu * cs + lv * sn
    y = i["y"] + lu * sn - lv * cs
    return (x, y), i["z"] + (c[2] + e[2]) * i["sz"]


def _inst_frame(i):
    """インスタンスの局所の軸（盤面の向き）と外接の箱の局所の中心（倍率を掛けた・glb の原点から）"""
    _t, e, c = S2.local(i["key"])
    X, Y, Z = S5.ue_rot(float(i.get("pitch", 0.0)), -float(i["yaw"]), float(i.get("roll", 0.0)))
    fb = lambda v: (v[0], -v[1], v[2])  # noqa: E731   # UE → 盤面
    return fb(X), fb(Y), fb(Z), e, c


def _local_to_board(i, p):
    """インスタンス i の glb の局所（u, v, h）→ 盤面（S5.world_tris と同じ写像）"""
    X, Y, Z, _e, _c = _inst_frame(i)
    q = (p[0] * i["sx"], p[1] * i["sy"], p[2] * i["sz"])
    return (i["x"] + X[0] * q[0] + Y[0] * q[1] + Z[0] * q[2],
        i["y"] + X[1] * q[0] + Y[1] * q[1] + Z[1] * q[2],
        i["z"] + X[2] * q[0] + Y[2] * q[1] + Z[2] * q[2])


# ---------------------------------------------------------------- 線と三角形（C++ の LineTraceComponent の代わり = 葉の当たりの網へ）
def ray_first_hit(P, I, o, d, tmax):
    """o から d（単位）へ 0〜tmax で、三角形の網（P・I）に最初に当たる t（無ければ None）= Möller–Trumbore（両面）"""
    P = np.asarray(P, np.float64)
    I = np.asarray(I, np.int64).reshape(-1, 3)
    A, B_, C = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    e1, e2 = B_ - A, C - A
    d = np.asarray(d, np.float64)
    pv = np.cross(d, e2)
    det = (e1 * pv).sum(1)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tv = np.asarray(o, np.float64) - A
    u = (tv * pv).sum(1) * inv
    qv = np.cross(tv, e1)
    v = (qv * d).sum(1) * inv
    t = (qv * e2).sum(1) * inv
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t >= 0) & (t <= tmax)
    return float(t[hit].min()) if hit.any() else None


# ---------------------------------------------------------------- 点と三角形の距離（E16 の確かめ）
def _pt_tri_dist(Pp, A, B_, C):
    """点の組 Pp（n, 3）と三角形の組（m, 3）の最小の距離（n, m）。Eberly の場合分けを使わず、面への射影が内なら面の距離・外なら辺 3 本の最短"""
    def seg(p, a, b):
        ab = b - a
        t = np.clip(((p[:, None, :] - a[None]) * ab[None]).sum(2) / np.maximum((ab * ab).sum(1)[None], 1e-18), 0.0, 1.0)
        q = a[None] + t[:, :, None] * ab[None]
        return np.linalg.norm(p[:, None, :] - q, axis=2)
    n = np.cross(B_ - A, C - A)
    nn = np.linalg.norm(n, axis=1)
    n = n / np.maximum(nn[:, None], 1e-18)
    w = Pp[:, None, :] - A[None]
    dist_p = (w * n[None]).sum(2)
    proj = Pp[:, None, :] - dist_p[:, :, None] * n[None]
    def inside(pj):
        c1 = (np.cross(B_ - A, pj - A[None]) * n[None]).sum(2) >= 0
        c2 = (np.cross(C - B_, pj - B_[None]) * n[None]).sum(2) >= 0
        c3 = (np.cross(A - C, pj - C[None]) * n[None]).sum(2) >= 0
        return c1 & c2 & c3
    ins = inside(proj)
    de = np.minimum(np.minimum(seg(Pp, A, B_), seg(Pp, B_, C)), seg(Pp, C, A))
    return np.where(ins, np.abs(dist_p), de)


def min_dist_mesh(Ptris, mP, mI, margin=8.0, chunk=400):
    """三角形の組 Ptris（n, 3, 3 = 盤面 m）の頂点と、網（mP・mI）の三角形の最短の距離。外接の箱 + margin の外の三角形は数えない（無ければ > margin）
       戻り = (距離, 網の三角形の数〔margin の内〕)。🔴 頂点 → 三角形の距離（辺どうしの最短は数えない = 三角形の大きさの分だけ長めに出る）"""
    T = np.asarray(Ptris, np.float64)
    pts = np.unique(T.reshape(-1, 3).round(5), axis=0)
    lo, hi = pts.min(0) - margin, pts.max(0) + margin
    mP = np.asarray(mP, np.float64)
    mI = np.asarray(mI, np.int64).reshape(-1, 3)
    if not len(mI):
        return None, 0
    A, B_, C = mP[mI[:, 0]], mP[mI[:, 1]], mP[mI[:, 2]]
    tl = np.minimum(np.minimum(A, B_), C)
    th = np.maximum(np.maximum(A, B_), C)
    sel = np.all(th >= lo, 1) & np.all(tl <= hi, 1)
    if not sel.any():
        return None, 0
    A, B_, C = A[sel], B_[sel], C[sel]
    best = 1e18
    for k in range(0, len(pts), chunk):
        best = min(best, float(_pt_tri_dist(pts[k:k + chunk], A, B_, C).min()))
    # 網の頂点 → こちらの三角形（逆向き）
    qa = np.unique(np.concatenate([A, B_, C]).round(5), axis=0)
    qa = qa[np.all(qa >= T.reshape(-1, 3).min(0) - margin, 1) & np.all(qa <= T.reshape(-1, 3).max(0) + margin, 1)]
    if len(qa):
        TA, TB, TC = T[:, 0], T[:, 1], T[:, 2]
        ch2 = max(1, 2000000 // max(1, len(TA)))          # 点 × 三角形の配列を小さく保つ（こちらの網は 1 万枚）
        for k in range(0, len(qa), ch2):
            best = min(best, float(_pt_tri_dist(qa[k:k + ch2], TA, TB, TC).min()))
    return best, int(sel.sum())


def _in_poly(x, y, poly):
    n = len(poly)
    inside = np.zeros(len(x), bool)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        cond = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / np.where(abs(yj - yi) < 1e-12, 1e-12, (yj - yi)) + xi)
        inside ^= cond
        j = i
    return inside


def prism_dist(Ptris, poly, z0, z1):
    """頂点と柱（多角形 poly × 高さ [z0, z1]）の最短の距離（柱の中の頂点の数も）"""
    P = np.unique(np.asarray(Ptris, np.float64).reshape(-1, 3).round(5), axis=0)
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    ins2 = _in_poly(x, y, poly)
    d2 = np.full(len(P), np.inf)
    for i in range(len(poly)):
        a = np.asarray(poly[i - 1], np.float64)
        b = np.asarray(poly[i], np.float64)
        ab = b - a
        t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / max(1e-18, ab @ ab), 0.0, 1.0)
        d2 = np.minimum(d2, np.hypot(x - (a[0] + t * ab[0]), y - (a[1] + t * ab[1])))
    dz = np.where(z < z0, z0 - z, np.where(z > z1, z - z1, 0.0))
    dh = np.where(ins2, 0.0, d2)
    d = np.hypot(dh, dz)
    inside = ins2 & (z >= z0) & (z <= z1)
    return float(d.min()), int(inside.sum())


# ---------------------------------------------------------------- 置き方
def build(B, s5res):
    """設計 B（obox の記録つき）+ 段 5 の置き方 → {"instances", "lines", "drop": {類: 除く三角形の集合}, "px_swap": {類: 種類}, "pxoff": {類: [種類]}, "rest": [...], "report"}"""
    dm = getattr(B, "_design_mod", None)
    assert dm is not None and hasattr(dm, "bridge_geom") and hasattr(dm, "P"), "🔴 C-4H 段 6: 設計の台本の道具（bridge_geom・P）を読めない"
    P = dm.P
    inst, lines = [], []
    drop = {}
    rep = {"pier": [], "corbel": [], "rib": [], "buffer": [], "pivot": [], "eye": [], "shelf": dict(TB6_SHELF)}
    obs = getattr(B, "obox_rec", None) or []
    boxes = [b for b in (getattr(B, "boxes", None) or []) if b["base"].startswith("tb_")]
    bridges = getattr(B, "bridges", None) or []
    s5i = s5res["instances"]
    thick = float(P["tb_thick"])
    supports = {}      # 橋の名前 → [(半径の下, 上, 何)]
    # ---- s6_support: 受けの塔（#40〜#43）
    rests = [b for b in boxes if b["cls"] == "PH_STONE" and b["base"].startswith("tb_rest_")]
    if PIER_STACK != "off":
        parts = ([(KEY_BASE, False)] if PIER_STACK == "docs" else [(KEY_CAP, False)]) + [(KEY_SHAFT, False)] * PIER_SHAFTS + [(KEY_CAP, True)]
        for b in rests:
            us, prev_top, wid = [], None, []
            for k, (key, flip) in enumerate(parts):
                _t, e, _c = S2.local(key)
                wb, wt = _width(key, 0.0, 0.05), _width(key, 0.95, 1.0)
                if flip:
                    wb, wt = wt, wb
                s = (min(b["L"], b["T"]) / max(e[0], e[1])) if k == 0 else (prev_top / wb)
                us.append(s)
                prev_top = wt * s
            Htot = sum(S2.local(key)[1][2] * s for (key, _f), s in zip(parts, us))
            kk = b["H"] / Htot
            us = [s * kk for s in us]
            z = b["z"]
            i_first = len(inst)
            nm = b["base"][len("tb_rest_"):]
            for k, ((key, flip), s) in enumerate(zip(parts, us)):
                _t, e, _c = S2.local(key)
                h = e[2] * s
                if not flip:
                    inst.append(S2._inst(K_SUP, key, "pier_%s_%d" % (nm, k), b["x"], b["y"], z, b["yaw"], s, s, s))
                else:
                    cs, sn = math.cos(math.radians(b["yaw"])), math.sin(math.radians(b["yaw"]))
                    inst.append(S5.inst_axes(K_SUP, key, "pier_%s_%d" % (nm, k), (b["x"], b["y"], z + h / 2.0), (cs, sn, 0.0), (0.0, 0.0, -1.0), s, s, s))
                wid.append({"key": key, "flip": flip, "scale": s, "H": h, "L": e[0] * s, "T": e[1] * s, "z0": z, "z1": z + h})
                z += h
            assert abs(z - (b["z"] + b["H"])) < 1e-6, "🔴 C-4H 段 6: 受けの塔の積みの頂が箱の頂と違う"
            rep["pier"].append({"name": b["name"], "parts": wid, "foot_max": max(max(w["L"], w["T"]) for w in wid), "box": (b["L"], b["T"], b["H"]),
                                "top_z": z, "top_w": max(wid[-1]["L"], wid[-1]["T"]), "i0": i_first})
            S5._box_tri_check(B.M["PH_STONE"], b, b["i0"], b["i1"], S5._in_box(b))
            drop.setdefault("PH_STONE", set()).update(range(b["i0"], b["i1"]))
            rr = b["x"] * math.cos(math.radians(b["yaw"])) + b["y"] * math.sin(math.radians(b["yaw"]))
            supports.setdefault(nm, []).append((rr - b["L"] / 2, rr + b["L"] / 2, "受けの塔"))
    for b in [b for b in boxes if b["base"].startswith("tb_saddle_")]:
        rr = b["x"] * math.cos(math.radians(b["yaw"])) + b["y"] * math.sin(math.radians(b["yaw"]))
        supports.setdefault(b["base"][len("tb_saddle_"):], []).append((rr - b["L"] / 2, rr + b["L"] / 2, "受け台"))
    # ---- s6_support: E16 葉の先の受け（光の輪 B の外 CORBEL_GAP_M・床板の下・葉の先の部の傾きに合わせる）
    _t16, e16, _c16 = S2.local(KEY_CORBEL)
    s16 = CORBEL_H / e16[2]
    RB, tubeB = float(P["ringB"][0]), float(P["ringB"][1])
    r_in = RB + tubeB + CORBEL_GAP_M
    for br in bridges:
        g = dm.bridge_geom(br["ang"])
        u2, n2, v, kink = g["u2"], g["n2"], g["v"], g["kink"]
        c2 = math.cos(math.radians(P["tb_slope2"]))
        s_in = (float(P["tb_kink_r"]) - r_in) / c2
        s_c = s_in - e16[1] * s16 / 2.0
        under = tuple(kink[q] + u2[q] * s_c - n2[q] * thick for q in range(3))
        ctr = tuple(under[q] - n2[q] * (e16[2] * s16 / 2.0) for q in range(3))
        inst.append(S5.inst_axes(K_COR, KEY_CORBEL, "corbel_%s" % br["name"], ctr, v, n2, s16, s16, s16))
        r0, r1 = r_in, r_in + e16[1] * s16 * c2
        supports.setdefault(br["name"], []).append((r0, r1, "E16"))
        rep["corbel"].append({"bridge": br["name"], "scale": s16, "L": e16[0] * s16, "T": e16[1] * s16, "H": e16[2] * s16, "r_in": r_in, "r_out": r1,
                              "top_center": list(under), "center": list(ctr)})
    # ---- s6_leaf: E8 肋（肋 34 本の場所・受けの上は置かない）
    _t8, e8, _c8 = S2.local(KEY_RIB)
    for br in bridges:
        nm = br["name"]
        rh = (math.cos(math.radians(br["ang"])), math.sin(math.radians(br["ang"])))
        ribs = [o for o in obs if o.get("cls") == "BR_%s_LEAFV" % nm and _near(o["h"], (0.3, 5.0, 0.45))]
        if len(ribs) != 34:
            raise SystemExit("🔴 C-4H 段 6: 葉 %s の肋の数 %d ≠ 34 = 建てない" % (nm, len(ribs)))
        s8 = 2.0 * ribs[0]["h"][1] / e8[0]
        n_put = n_skip = 0
        for k, o in enumerate(ribs):
            top = tuple(o["c"][q] + o["w"][q] * o["h"][2] for q in range(3))          # 肋の頂 = 床板の下面
            ctr = tuple(top[q] - o["w"][q] * (e8[2] * s8 / 2.0) for q in range(3))
            half = e8[1] * s8 / 2.0
            ra = [(ctr[0] + o["u"][0] * sg * half) * rh[0] + (ctr[1] + o["u"][1] * sg * half) * rh[1] for sg in (-1, 1)]
            r0, r1 = min(ra), max(ra)
            hit = [w for (a, b_, w) in supports.get(nm, []) if r0 < b_ and r1 > a]
            S5._box_tri_check(B.M["BR_%s_LEAFV" % nm], {"cls": "BR_%s_LEAFV" % nm, "name": "肋 %d" % k}, o["i0"], o["i1"], S5._in_obox(o))
            drop.setdefault("BR_%s_LEAFV" % nm, set()).update(range(o["i0"], o["i1"]))
            if hit and RIB_SKIP_AT_SUPPORT:
                n_skip += 1
                rep["rib"].append({"bridge": nm, "k": k, "r": [r0, r1], "skip": hit})
                continue
            i = S5.inst_axes(K_LEAF, KEY_RIB, "rib_%s_%02d" % (nm, k), ctr, o["v"], tuple(-x for x in o["w"]) if RIB_FLIP else o["w"], s8, s8, s8)
            i["move"] = "%s_LEAF" % nm
            inst.append(i)
            n_put += 1
            rep["rib"].append({"bridge": nm, "k": k, "r": [r0, r1], "hit": hit})
        rep.setdefault("rib_sum", {})[nm] = {"put": n_put, "skip": n_skip, "scale": s8, "L": e8[0] * s8, "T": e8[1] * s8, "H": e8[2] * s8}
    # ---- s6_leaf: E11 車止め ◎（物差し = cc_face_fit.fit・触れる面 = 採取台の側）
    tris11, e11, _c11 = S2.local(KEY_BUFFER)
    f11 = FF.fit(tris11, e11, BUFFER_SLOT, S2._MAPS, KEY_BUFFER)
    if not f11["pass"]:
        raise SystemExit("🔴 C-4H 段 6: E11 車止めが物差しの外（p5 %+.1f・p95 %+.1f・長さの倍率 %.3f）= 建てない" % (f11["p5"], f11["p95"], f11["kL"]))
    face = "+T" if "+T" in f11["face"] else "-T"
    u11 = BUFFER_SLOT[3] / e11[2]
    Lp = BUFFER_SLOT[1] / f11["n"]
    med = S2.face_meds(KEY_BUFFER, BUFFER_SLOT[3], Lp)[face]
    y_face = (e11[1] / 2.0 - med * e11[1]) * u11            # 触れる面の中央値の平面 = 外接の箱の中心から（触れる面の外向き）
    for br in bridges:
        nm = br["name"]
        bufs = [o for o in obs if o.get("cls") == "BR_%s_LEAF" % nm and _near(o["h"], (0.3, 9.0, 0.8))]
        if len(bufs) != 1:
            raise SystemExit("🔴 C-4H 段 6: 葉 %s の車止めの箱 %d ≠ 1 = 建てない" % (nm, len(bufs)))
        o = bufs[0]
        tdir = tuple(-x for x in o["u"])                     # 触れる面の外向き = 採取台の側（−u = 葉の先から台の内へ）
        Lhat = o["v"]
        tb = _t_board(Lhat, o["w"])
        sgn = 1.0 if face == "+T" else -1.0
        if sum(a * b_ for a, b_ in zip(tb, tdir)) * sgn < 0:
            Lhat = tuple(-x for x in o["v"])
        tb = _t_board(Lhat, o["w"])
        assert sum(a * b_ for a, b_ in zip(tb, tdir)) * sgn > 0.999, "🔴 C-4H 段 6: 車止めの触れる面が台の側へ向かない"
        i0 = len(inst)
        for j in range(f11["n"]):
            t = (j + 0.5) * BUFFER_SLOT[1] / f11["n"] - BUFFER_SLOT[1] / 2.0
            ctr = tuple(o["c"][q] + o["v"][q] * t + tdir[q] * (o["h"][0] - y_face) for q in range(3))
            i = S5.inst_axes(K_LEAF, KEY_BUFFER, "buffer_%s_%02d" % (nm, j), ctr, Lhat, o["w"], f11["kL"] * u11, u11, u11)
            i["move"] = "%s_LEAF" % nm
            inst.append(i)
        S5._box_tri_check(B.M["BR_%s_LEAF" % nm], {"cls": "BR_%s_LEAF" % nm, "name": "車止め"}, o["i0"], o["i1"], S5._in_obox(o))
        drop.setdefault("BR_%s_LEAF" % nm, set()).update(range(o["i0"], o["i1"]))
        rep["buffer"].append({"bridge": nm, "n": f11["n"], "kL": f11["kL"], "scale": u11, "face": face, "med": med, "i0": i0, "obox": {k_: o[k_] for k_ in ("c", "u", "v", "w", "h")},
                              "fit": {k_: f11[k_] for k_ in ("p5", "p50", "p95", "mean", "far_out_m", "pass")}})
    # ---- s6_fit: E18 塔の頂の軸受け（軸の頭 = 腕の回る軸 = C++ の支点 Pv・受け口 = 腕の向き）
    tris18, e18, _c18 = S2.local(KEY_PIVOT)
    T18 = np.asarray(tris18, np.float64).reshape(-1, 3)
    L18, W18, H18 = e18
    # 受け口 = 上から見た頂の高さの地図（u × v）の、受け口の中ほど（|v| < 0.12 W）の u の断面: 底 = 中央（|u| < 0.1 L）の中央値・壁の内の面 = 底と壁の頂の中ほどの高さを越える所
    mp18 = FF.depth_maps(tris18, np.array([-L18 / 2, -W18 / 2, 0.0]), np.array([L18 / 2, W18 / 2, H18]))
    top18 = np.where(np.isfinite(mp18[2][1]), mp18[2][1] * H18, np.nan)        # 格子 = (u, v)
    uu18 = ((np.arange(FF.N) + 0.5) / FF.N - 0.5) * L18
    vv18 = ((np.arange(FF.N) + 0.5) / FF.N - 0.5) * W18
    prof = np.nanmedian(top18[:, np.abs(vv18) < 0.12 * W18], axis=1)           # u の断面
    floor_h = float(np.nanmedian(prof[np.abs(uu18) < 0.10 * L18]))
    wall_top = float(np.nanmax(prof))
    thr = 0.5 * (floor_h + wall_top)
    left = uu18[(uu18 < 0) & (prof >= thr)]
    right = uu18[(uu18 > 0) & (prof >= thr)]
    assert len(left) and len(right), "🔴 C-4H 段 6: E18 の受け口の壁を読めない"
    chan_half = float(min(-left.max(), right.min()))            # 受け口の壁の内の面（芯から・原寸・狭い方）
    pin = T18[(np.abs(T18[:, 0]) >= 0.985 * L18 / 2.0) & (T18[:, 2] > 0.6 * H18)]
    pin_h, pin_v = float(pin[:, 2].mean()), float(pin[:, 1].mean())
    _tb, eb, _cb = S2.local(KEY_BEAM)
    beams5 = [i for i in s5i if i["key"] == KEY_BEAM]
    s_beam = float(beams5[0]["sx"])
    beam_T = eb[1] * s_beam
    s18 = (beam_T + 2.0 * PIVOT_CLEAR_M) / (2.0 * chan_half)
    towers = {}
    for i in s5i:
        if i["key"] == "CC_TB_TOWER_01":
            towers.setdefault(i["name"].rsplit("_", 1)[0], []).append(i)
    pv_by = {}
    for tn, segs in sorted(towers.items()):
        top = max(segs, key=lambda q: q["z"])
        (px, py), pz = _bbox_center_top(top)
        nm = tn.split("_")[1]                                    # tower_<名>_<±1>
        br = next(b for b in bridges if b["name"] == nm)
        ax = _unit((br["axis"][0], br["axis"][1], 0.0))
        side = 1 if ((top["x"] - br["pivot"][0]) * ax[0] + (top["y"] - br["pivot"][1]) * ax[1]) >= 0 else 0      # C++ = アクタの位置で側を決める
        pv_by[(nm, side)] = (px, py, pz)
        base_z = pz - pin_h * s18
        ctr = (px, py, base_z + H18 * s18 / 2.0)
        # 軸の頭の短手のずれ（pin_v）を戻す: 局所 v = 盤面の T の向き
        tb = _t_board(ax, (0.0, 0.0, 1.0))
        ctr = (ctr[0] - tb[0] * pin_v * s18, ctr[1] - tb[1] * pin_v * s18, ctr[2])
        if PIVOT_MODE != "off":
            inst.append(S5.inst_axes(K_FIT, KEY_PIVOT, "pivot_%s_%d" % (nm, side), ctr, ax, (0.0, 0.0, 1.0), s18, s18, s18))
        rep["pivot"].append({"tower": tn, "bridge": nm, "side": side, "pv": [px, py, pz], "scale": s18, "L": L18 * s18, "T": W18 * s18, "H": H18 * s18,
                             "chan_in": 2 * chan_half * s18, "beam_T": beam_T, "pin_z": pz, "floor_z": base_z + floor_h * s18, "base_z": base_z,
                             "top_z": base_z + H18 * s18, "raw": {"floor_h": floor_h / H18, "wall_top": wall_top / H18, "chan_half": chan_half / L18, "pin_h": pin_h / H18, "pin_v": pin_v}})
    # ---- s6_fit: E19 索の留め金具（C++ GatherArms と同じ規則で 腕の内の端 InEnd0・葉の留め点 Att0 を出す）
    _t19, e19, _c19 = S2.local(KEY_EYE)
    s19 = EYE_H / e19[2]
    look_down, look_out = 0.80, 0.05          # XGearCCTuning.h BridgeLook::AttachDownM・AttachOutM
    for br in bridges:
        nm = br["name"]
        pv0 = br["pivot"]
        ax = _unit((br["axis"][0], br["axis"][1], 0.0))
        td = br["tip_down"]
        out = (pv0[0] - td[0], pv0[1] - td[1], 0.0)
        dd = out[0] * ax[0] + out[1] * ax[1]
        out = _unit((out[0] - ax[0] * dd, out[1] - ax[1] * dd, 0.0))
        leafm = B.M["BR_%s_LEAF" % nm]
        LP, LI = np.asarray(leafm.P, np.float64), np.asarray(leafm.I, np.int64)
        g = dm.bridge_geom(br["ang"])
        for side in (0, 1):
            Pv = pv_by.get((nm, side))
            arm = [i for i in beams5 if math.hypot(i["x"] - pv0[0], i["y"] - pv0[1]) <= 60.0
                   and (((i["x"] - pv0[0]) * ax[0] + (i["y"] - pv0[1]) * ax[1]) >= 0) == (side == 1)]
            if Pv is None or not arm:
                raise SystemExit("🔴 C-4H 段 6: 橋 %s の側 %d の塔か腕が無い = 索の端を出せない" % (nm, side))
            X0, _Y0, _Z0, eB, cB = _inst_frame(arm[0])
            indir = X0 if (X0[0] * -out[0] + X0[1] * -out[1]) >= 0 else tuple(-x for x in X0)
            best, inend = -1e18, None
            for i in arm:
                _X, _Y, _Z, e_, c_ = _inst_frame(i)
                for sg in (-1.0, 1.0):
                    pl = (c_[0] + sg * e_[0] / 2.0, c_[1], c_[2] + e_[2] / 2.0)
                    pw = _local_to_board(i, pl)
                    dd_ = sum((pw[q] - Pv[q]) * indir[q] for q in range(3))
                    if dd_ > best:
                        best, inend = dd_, pw
            # 葉の留め点: 内の端の真下の葉の芯で床板の上面 → − 0.8m で横から葉の横の面 → + 0.05m
            dn = (inend[0] - pv0[0]) * -out[0] + (inend[1] - pv0[1]) * -out[1]
            cc = (pv0[0] + -out[0] * dn, pv0[1] + -out[1] * dn)
            t1 = ray_first_hit(LP, LI, (cc[0], cc[1], pv0[2] + 60.0), (0.0, 0.0, -1.0), 80.0)
            sg = 1.0 if side == 1 else -1.0
            att = None
            if t1 is not None:
                ztop = pv0[2] + 60.0 - t1
                zs = ztop - look_down
                t2 = ray_first_hit(LP, LI, (cc[0] + ax[0] * sg * 20.0, cc[1] + ax[1] * sg * 20.0, zs), (-ax[0] * sg, -ax[1] * sg, 0.0), 20.0)
                if t2 is not None:
                    hp = (cc[0] + ax[0] * sg * (20.0 - t2), cc[1] + ax[1] * sg * (20.0 - t2), zs)
                    att = (hp[0] + ax[0] * sg * look_out, hp[1] + ax[1] * sg * look_out, zs)
            if att is None:
                raise SystemExit("🔴 C-4H 段 6: 橋 %s の側 %d の葉の留め点を読めない（線が葉の当たりに当たらない）" % (nm, side))
            # 葉の側: 背の面 = 葉の横の面（att − 0.05）・目環の中心 = att の高さ・幅 = 葉の向き・上 = 葉の法線（主部）
            nL, uL = g["n"], g["u"]
            face_pt = (att[0] - ax[0] * sg * look_out, att[1] - ax[1] * sg * look_out, att[2])
            dz = (EYE_CENTER_H - 0.5) * e19[2] * s19
            ctrL = tuple(face_pt[q] + (ax[q] if q < 2 else 0.0) * sg * (e19[1] * s19 / 2.0) - nL[q] * dz for q in range(3))
            iL = S5.inst_axes(K_FIT, KEY_EYE, "eye_%s_%d_leaf" % (nm, side), ctrL, uL, nL, s19, s19, s19)
            iL["move"] = "%s_LEAF" % nm
            inst.append(iL)
            # 腕の側: 背の面 = 腕の内の端の面・目環の中心 = InEnd0 の高さ・幅 = 腕の横・上 = 腕の局所の上
            _X, Yb, Zb, _e, _c = _inst_frame(arm[0])
            ctrA = tuple(inend[q] + indir[q] * (e19[1] * s19 / 2.0) - Zb[q] * dz for q in range(3))
            iA = S5.inst_axes(K_FIT, KEY_EYE, "eye_%s_%d_arm" % (nm, side), ctrA, Yb, Zb, s19, s19, s19)
            iA["move"] = "%s_ARM" % nm
            inst.append(iA)
            rep["eye"].append({"bridge": nm, "side": side, "pv": list(Pv), "inend": list(inend), "from_pv": best, "att": list(att), "ztop": ztop,
                               "indir": list(indir), "scale": s19})
    # ---- 数の照らし（設計の形が変わったら止まる）
    want = {"rest": 2, "bridges": 2, "towers": 4, "beam_seg": 12}
    got = {"rest": len(rests), "bridges": len(bridges), "towers": len(towers), "beam_seg": len(beams5)}
    if got != want:
        raise SystemExit("🔴 C-4H 段 6: 可動橋の仮の形 / 段 5 の数が設計と違う（%s ≠ %s）= 建てない" % (got, want))
    # ---- 類の表（残りの写し・隠す類・PXOFF）
    px_swap, pxoff, rest = {}, {}, []
    for br in bridges:
        nm = br["name"]
        if drop.get("BR_%s_LEAFV" % nm):
            px_swap["BR_%s_LEAFV" % nm] = K_LEAF
            rest.append({"name": "PXA_S6_LEAF_BR_%s_LEAFV" % nm, "src": "BR_%s_LEAFV" % nm, "kind": K_LEAF, "move": "%s_LEAF" % nm})
        if drop.get("BR_%s_LEAF" % nm):
            px_swap["BR_%s_LEAF" % nm] = K_LEAF
            rest.append({"name": "PXA_S6_LEAF_BR_%s_LEAF" % nm, "src": "BR_%s_LEAF" % nm, "kind": K_LEAF, "move": "%s_LEAF" % nm})
    if drop.get("PH_STONE"):
        rest.append({"name": "PXA_S6_SUPPORT_PH_STONE", "src": "PH_STONE", "kind": K_SUP, "pxoff": ["s5_stone"]})
        pxoff["PH_STONE"] = [K_SUP]
        pxoff["PXA_S5_STONE_PH_STONE"] = [K_SUP]
    n_by = {}
    for i in inst:
        n_by[i["key"]] = n_by.get(i["key"], 0) + 1
    rp, rc, rb = rep["pier"], rep["corbel"], rep["buffer"]
    lines.append("[S6-TB] 可動橋・受けの部品（xgear.CCKitAsset %s %d・%s %d・%s %d・%s %d・当たりは前のまま）: 資産 %d 個 = %s" % (
        K_SUP, CS.KINDS[K_SUP][0], K_LEAF, CS.KINDS[K_LEAF][0], K_FIT, CS.KINDS[K_FIT][0], K_COR, CS.KINDS[K_COR][0], len(inst),
        "・".join("%s %d" % (k.replace("CC_TB_", "").replace("CC_", ""), v) for k, v in sorted(n_by.items()))))
    if rp:
        lines.append("[S6-TB] 受けの塔（%s・%d 組）: %s ｜ 頂 z %.2f（箱の頂 %.2f）・頂の幅 %.2fm・最大の差し渡し %.2fm（箱 %.0f × %.0f）" % (
            PIER_STACK, len(rp), " + ".join("%s%s ×%.2f（%.2fm）" % (w["key"].replace("CC_PIER_", ""), "（上下を回す）" if w["flip"] else "", w["scale"], w["H"]) for w in rp[0]["parts"]),
            rp[0]["top_z"], rests[0]["z"] + rests[0]["H"], rp[0]["top_w"], max(r["foot_max"] for r in rp), rests[0]["L"], rests[0]["T"]))
    for r in rc:
        lines.append("[S6-TB] E16 葉の先の受け %s: ×%.2f（%.2f × %.2f × %.2fm）・芯の側の面 r %.2f（光の輪 B の管の外 %.2f + %.1f）〜 r %.2f・頂 = 床板の下面（葉の先の部の傾き %.1f°）" % (
            r["bridge"], r["scale"], r["L"], r["T"], r["H"], r["r_in"], RB + tubeB, CORBEL_GAP_M, r["r_out"], float(P["tb_slope2"])))
    for nm, v_ in sorted((rep.get("rib_sum") or {}).items()):
        sk = [x for x in rep["rib"] if x["bridge"] == nm and x.get("skip")]
        lines.append("[S6-TB] E8 肋 %s: 置いた %d / 34（受けの上で置かない %d = %s）・×%.2f（%.2f × %.2f × 深さ %.2fm）・%s" % (
            nm, v_["put"], v_["skip"], "・".join("%s r %.1f〜%.1f" % ("/".join(x["skip"]), x["r"][0], x["r"][1]) for x in sk) or "無し", v_["scale"], v_["L"], v_["T"], v_["H"],
            "裏返す（目を下へ）" if RIB_FLIP else "そのまま"))
    for r in rb:
        lines.append("[S6-TB] E11 車止め ◎ %s: %d 個 × 長さの倍率 %.3f（×%.2f）・触れる面 %s（中央値のくぼみ %.3f）→ 採取台の側 ｜ 物差し（原本）p5 %+.1f / p95 %+.1f cm・平均 %.1f・反対側の出 %.2fm" % (
            r["bridge"], r["n"], r["kL"], r["scale"], r["face"], r["med"], r["fit"]["p5"], r["fit"]["p95"], r["fit"]["mean"], r["fit"]["far_out_m"]))
    for r in rep["pivot"]:
        lines.append("[S6-TB] E18 軸受け %s 側 %d: ×%.2f（%.2f × %.2f × %.2fm）・受け口の内法 %.2fm（腕の太さ %.2f + %.2f × 2）・軸の頭 z %.2f = 支点・受け口の底 z %.2f・頂 z %.2f" % (
            r["bridge"], r["side"], r["scale"], r["L"], r["T"], r["H"], r["chan_in"], r["beam_T"], PIVOT_CLEAR_M, r["pin_z"], r["floor_z"], r["top_z"]))
    for r in rep["eye"]:
        lines.append("[S6-TB] E19 索の端 %s 側 %d: 支点 (%.2f, %.2f, %.2f)m・腕の内の端 (%.2f, %.2f, %.2f)m（支点から %.2fm）・葉の留め点 (%.2f, %.2f, %.2f)m（C++ GatherArms と同じ規則）" % (
            r["bridge"], r["side"], r["pv"][0], r["pv"][1], r["pv"][2], r["inend"][0], r["inend"][1], r["inend"][2], r["from_pv"], r["att"][0], r["att"][1], r["att"][2]))
    lines.append("[S6-TB] 棚（置かない = 仮の形 / 手続きの形のまま）: " + " ｜ ".join("%s = %s" % (k.replace("CC_TB_", "").replace("CC_", ""), v_) for k, v_ in TB6_SHELF.items()))
    return {"instances": inst, "lines": lines, "drop": drop, "px_swap": px_swap, "pxoff": pxoff, "rest_specs": rest, "report": rep}


def verify(B, res):
    """◎ E11: 置いた後の頂点で物差しを測り直す（傾いた葉の上 = 車止めの箱の枠 u・v・w で）。帯 = 床板の上面 +0.15〜+1.01m（今の決まり）で外れたら建てない。
       E16: 結晶の当たり（設計の柱 core_ring_*）・コアと結晶と光の輪の網（CORE・CRYSTAL・CORE2・CRYSTAL2・MARK・MARK2・GLOW_*）との最短の距離 > 0。葉の下面へ入らない（≤ 2cm）"""
    lines, bad = [], 0
    N = FF.N
    insts = res["instances"]
    for r in res["report"]["buffer"]:
        o = r["obox"]
        tr = []
        for i in insts[r["i0"]: r["i0"] + r["n"]]:
            W = S5.world_tris(i)
            d = W - np.asarray(o["c"])
            tr.append(np.stack([(d * np.asarray(o["v"])).sum(2), (d * np.asarray(o["u"])).sum(2), (d * np.asarray(o["w"])).sum(2) + o["h"][2]], 2))
        T_ = np.concatenate(tr)
        Lb, hu = 2 * o["h"][1], o["h"][0]
        pad = 3.0
        lo, hi = np.array([-Lb / 2, -hu - pad, 0.0]), np.array([Lb / 2, hu + pad, 2 * o["h"][2]])
        maps = FF.depth_maps(T_, lo, hi)
        z = (np.arange(N) + 0.5) / N * (2 * o["h"][2])
        band = (z >= FF.BAND_LO) & (z <= FF.BAND_HI)
        xs = (np.arange(N) + 0.5) / N
        keep = (xs >= max(0.10 / Lb, 0.01)) & (xs <= 1.0 - max(0.10 / Lb, 0.01))
        dmin, _dmax = maps[1]
        y = lo[1] + dmin[keep][:, band] * (hi[1] - lo[1])            # −u の側（採取台の側）のいちばん外の面
        dv = np.where(np.isfinite(y), (y + hu) * 100.0, 999.0).ravel()   # + = 見えが当たりより内
        p5, p95 = float(np.percentile(dv, 5)), float(np.percentile(dv, 95))
        mean = float(np.abs(dv[dv < 999.0]).mean())
        ok = p5 >= -FF.TOL_CM and p95 <= FF.TOL_CM and mean <= FF.MEAN_CM
        bad += 0 if ok else 1
        lines.append("[S6-RULER] E11 車止め %s（置いた後の頂点・葉の傾いた枠・帯 床板 +%.2f〜+%.2fm・台の側の面）: ずれ p5 %+.1f / p95 %+.1f cm・平均 %.1f・欠け %.1f%% %s" % (
            r["bridge"], FF.BAND_LO, FF.BAND_HI, p5, p95, mean, 100.0 * float((dv >= 999.0).mean()), "✅" if ok else "🔴"))
    # E16 の距離
    cor = [i for i in insts if i["key"] == KEY_CORBEL]
    sol = [s for s in (getattr(B, "solids", None) or []) if s["name"].startswith("core_ring")]
    for i in cor:
        W = S5.world_tris(i)
        dmin_s, nin = 1e9, 0
        for s in sol:
            d_, n_ = prism_dist(W, [tuple(p) for p in s["pts"]], s["z0"], s["z1"])
            dmin_s, nin = min(dmin_s, d_), nin + n_
        parts = []
        worst = 1e9
        for cls in ("CORE", "CRYSTAL", "CORE2", "CRYSTAL2", "MARK", "MARK2", "GLOW_W", "GLOW_A", "GLOW_B"):
            m = B.M.get(cls)
            if m is None or not len(m.I):
                continue
            d_, n_ = min_dist_mesh(W, m.P, m.I, margin=8.0)
            parts.append("%s %s" % (cls, ("%.2fm" % d_) if d_ is not None else "> 8m"))
            if d_ is not None:
                worst = min(worst, d_)
        br = next(b for b in res["report"]["corbel"] if "corbel_%s" % b["bridge"] == i["name"])
        # 葉の下面へ入る深さ（頂 = 下面の平面・n2 の向き）
        dmod = B._design_mod
        g = dmod.bridge_geom(next(b for b in B.bridges if b["name"] == br["bridge"])["ang"])
        n2 = np.asarray(g["n2"])
        up = float(((W.reshape(-1, 3) - np.asarray(br["top_center"])) @ n2).max())
        ok = dmin_s > 0.0 and nin == 0 and worst > 0.0 and up <= 0.02
        bad += 0 if ok else 1
        lines.append("[S6-E16] %s: 結晶の当たり（設計の柱 core_ring_* = r 31〜39・z −5.9〜33.9）まで %.2fm（柱の中の頂点 %d）｜ 網まで %s ｜ 葉の床板の下面へ入る %+.3fm %s" % (
            i["name"], dmin_s, nin, "・".join(parts), up, "✅" if ok else "🔴"))
    return lines, bad


def make_rest(B, res, K):
    """前の類から、資産へ替えた形の三角形だけを除いた写し（PXA_S6_*）を B.M へ足す。前の類は触らない（網はバイト一致のまま）。戻り = {類: {...}}"""
    out = {}
    for sp in res["rest_specs"]:
        m0 = B.M.get(sp["src"])
        if m0 is None:
            continue
        n = len(m0.I) // 3
        dr = res["drop"].get(sp["src"], set())
        m = K.G.Mesh(sp["name"])
        for t in range(n):
            if t not in dr:
                m.tri_flat(*(m0.P[m0.I[3 * t + k]] for k in range(3)))
        B.M[sp["name"]] = m
        out[sp["name"]] = dict(sp, tris=len(m.I) // 3, src_tris=n, dropped=len(dr))
    return out


def class_flags(classes, res, rest):
    """類の表へ: 隠す類（px_swap）・PXOFF・残りの写し（PXA・元の類の材・動く印）。前の類の網と材は変えない（鍵が足されるだけ）"""
    for c_, v_ in rest.items():
        src_ = v_["src"]
        if c_ in classes and src_ in classes:
            classes[c_].update({k_: classes[src_][k_] for k_ in ("base", "rough", "metal", "emis", "ek", "nanite", "shadow", "tag")})
            classes[c_].update({"collide": False, "walk": False, "mat_cls": src_, "px": "PXA", "slot_kind": v_["kind"], "s6_rest_of": src_})
            if v_.get("move"):
                classes[c_].update({"move": v_["move"], "pxof": src_, "movable": True})
            if v_.get("pxoff"):
                classes[c_]["pxoff"] = list(v_["pxoff"])
    for src_, kind_ in res["px_swap"].items():
        if src_ in classes:
            classes[src_]["px_swap"] = kind_
    for c_, offs in res["pxoff"].items():
        if c_ in classes:
            classes[c_]["pxoff"] = list(offs)
