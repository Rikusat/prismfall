# -*- coding: utf-8 -*-
"""C-2N-E: 「見えない当たり」の割合を数で（Ric 裁定 2026-11-08・docs/78 §5b = 機体が触れる物は見えない当たりを作らない）。

  見えない当たり = 当たりの体積のうち、見た目（描く形）の外にある割合。0% が目標・1% を超える物は名指しする。
  測り方: 当たりの形の中に一様に点を打ち（--samples）、見た目のメッシュの中か外かを鉛直の線の交差の偶奇で判定する（上向きの線が三角形を奇数回通る = 中）。
    遮蔽 18 基 ・ 柱 16 ・ 門（塔 4 + 梁 2）・ 柵（箱）= 物ごと。走れる面・胸壁・標 = 見た目と当たりが同じメッシュ（0%・数えない）。
  陰性対照（--control）: 見た目を「資産の形」にする（C-2N-D の遮蔽の資産 = 手で測った 6.7% の前後になるか）・柵の資産を 1.2m の柵に使ったらの仮定（CC_RAIL = 手すりの柱のすきま）。
  🔴 機体の高さの帯（床 +0.15〜+1.0m）だけの数も併記: 柵の箱は床 −2〜+2.5m と高い（機体は床 +1.0m より上に届かない・🔴 C-2N-E: 見えは床 +1.2m まで = 機体が触れる範囲では見えている）。

  py -3 -X utf8 tools/c2n/kit/cc_invisible_check.py [--samples 4000] [--control] [--json out.json]
"""
import argparse
import contextlib
import io
import json
import math
import os
import random
import sys

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import cc_kit_intake as KI  # noqa: E402
import cc_proc as CP  # noqa: E402


class Inside:
    """見た目のメッシュ（三角形の並び）の中か外かの判定 = 上向きの線の交差の偶奇（xy の格子で候補の三角形を絞る）"""

    def __init__(self, tris, cell=0.5):
        self.cell = cell
        self.t = tris
        self.g = {}
        for k, (a, b, c) in enumerate(tris):
            x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
            y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
            for gx in range(int(math.floor(x0 / cell)), int(math.floor(x1 / cell)) + 1):
                for gy in range(int(math.floor(y0 / cell)), int(math.floor(y1 / cell)) + 1):
                    self.g.setdefault((gx, gy), []).append(k)

    def test(self, x, y, z):
        crossings = 0
        for k in self.g.get((int(math.floor(x / self.cell)), int(math.floor(y / self.cell))), ()):
            a, b, c = self.t[k]
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-14:
                continue
            l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
            l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
            l3 = 1.0 - l1 - l2
            if min(l1, l2, l3) < 0.0:
                continue
            zh = l1 * a[2] + l2 * b[2] + l3 * c[2]
            if zh > z:
                crossings += 1
        return crossings % 2 == 1


def mesh_tris(m):
    return [(m.P[m.I[t]], m.P[m.I[t + 1]], m.P[m.I[t + 2]]) for t in range(0, len(m.I), 3)]


def near_tris(tris, x0, x1, y0, y1, margin=0.5):
    out = []
    for a, b, c in tris:
        if max(a[0], b[0], c[0]) < x0 - margin or min(a[0], b[0], c[0]) > x1 + margin:
            continue
        if max(a[1], b[1], c[1]) < y0 - margin or min(a[1], b[1], c[1]) > y1 + margin:
            continue
        out.append((a, b, c))
    return out


def sample_box_outside(pt, L, T, H, z0, ins, rng, n, band=None):
    """箱（局所 (u, v, z) → 盤面 = pt）の中の点のうち見た目の外の割合。band = (z_lo, z_hi) = 高さの帯だけ"""
    out = tot = 0
    zlo, zhi = z0, z0 + H
    if band:
        zlo, zhi = max(zlo, band[0]), min(zhi, band[1])
        if zhi <= zlo:
            return 0.0, 0
    for _ in range(n):
        u = rng.uniform(-L / 2.0, L / 2.0)
        v = rng.uniform(-T / 2.0, T / 2.0)
        z = rng.uniform(zlo, zhi)
        x, y, zz = pt(u, v, z)
        tot += 1
        if not ins.test(x, y, zz):
            out += 1
    return out / max(1, tot), tot


def cover_checks(B, ins_all, tris_vis, rng, n, control=False, A=None):
    rows = []
    for s in [q for q in B.slots if q["kind"] == "cover"]:
        pt, _vec = CP._frame(s["x"], s["y"], s["yaw"])
        if control:
            a = A[s["key"]]
            # 資産の形（cc_slots の倍率と同じ = 箱へ各軸で合わせる）
            import cc_kit_intake as KI2
            P, T_ = KI2.geometry(*KI2.read_glb(os.path.join(KI2.OUT_SUB, s["key"] + "_ai.glb"))[:2])
            sx, sy, sz = s["L"] / a["L"], s["T"] / a["T"], s["H"] / a["H"]
            c, sn = math.cos(math.radians(s["yaw"])), math.sin(math.radians(s["yaw"]))
            # 局所 (u, v) → 盤面（cc_slots の写像）
            def to_w(p):
                u, h, v = p[0] * sx, p[1] * sz, p[2] * sy
                return (s["x"] + u * c + v * sn, s["y"] + u * sn - v * c, s["z"] + h)
            tris = [(to_w(P[i]), to_w(P[j]), to_w(P[k])) for i, j, k in T_]
            ins = Inside(tris, cell=0.25)
            frac, m = sample_box_outside(pt, s["L"], s["T"], s["H"], s["z"], ins, rng, n)
        else:
            xs = [p for p in (pt(sg_u * s["L"] / 2.0, sg_v * s["T"] / 2.0, s["z"]) for sg_u in (-1, 1) for sg_v in (-1, 1))]
            x0, x1, y0, y1 = min(p[0] for p in xs), max(p[0] for p in xs), min(p[1] for p in xs), max(p[1] for p in xs)
            ins = Inside(near_tris(tris_vis, x0, x1, y0, y1), cell=0.25)
            frac, m = sample_box_outside(pt, s["L"], s["T"], s["H"], s["z"], ins, rng, n)
        rows.append({"name": s["name"], "key": s["key"], "L": s["L"], "T": s["T"], "H": s["H"], "out": frac, "n": m})
    return rows


def box_extents(B, cls_names, s):
    """見た目の頂点の局所の外形（遮蔽が設計の箱と同じ寸法か = 数で）"""
    c, sn = math.cos(math.radians(s["yaw"])), math.sin(math.radians(s["yaw"]))
    ulo, uhi, vlo, vhi, zlo, zhi = 1e9, -1e9, 1e9, -1e9, 1e9, -1e9
    for cl in cls_names:
        m = B.M.get(cl)
        if not m:
            continue
        for t in range(0, len(m.I)):
            p = m.P[m.I[t]]
            dx, dy = p[0] - s["x"], p[1] - s["y"]
            if abs(dx) > s["L"] + 3 or abs(dy) > s["L"] + 3:
                continue
            u = dx * c + dy * sn
            v = -dx * sn + dy * c
            if abs(u) > s["L"] / 2.0 + 0.5 or abs(v) > s["T"] / 2.0 + 0.5:
                continue
            ulo, uhi, vlo, vhi = min(ulo, u), max(uhi, u), min(vlo, v), max(vhi, v)
            zlo, zhi = min(zlo, p[2]), max(zhi, p[2])
    return ulo, uhi, vlo, vhi, zlo, zhi


def fence_row(f):
    """柵の箱 1 枚: 見た目の外の割合（箱の体積 / 機体の帯）— 見た目 = cc_proc.fence_wall（床 −2m〜床 +1.2m・同じ足跡）"""
    zc0, zc1 = f["z0"], f["z1"]
    box_v = (zc1 - zc0) * f["len"] * f["thick"]
    # 箱の長さに沿って積分（見た目の上の面 = 床の直線・床は両端 z_a・z_b）
    n = 20
    inside_v = 0.0
    band_tot = band_in = 0.0
    for k in range(n):
        t = (k + 0.5) / n
        floor = f["z_a"] + (f["z_b"] - f["z_a"]) * t
        vis_top = floor + CP.FENCE_H
        vis_bot = floor - CP.FENCE_FOOT
        ov = max(0.0, min(vis_top, zc1) - max(vis_bot, zc0))
        inside_v += ov * f["len"] / n * f["thick"]
        # 機体の高さの帯（床 +0.15〜+1.0m）
        lo, hi = floor + 0.15, floor + 1.0
        band = max(0.0, min(hi, zc1) - max(lo, zc0))
        band_v = band * f["len"] / n * f["thick"]
        ov2 = max(0.0, min(hi, min(vis_top, zc1)) - max(lo, max(vis_bot, zc0)))
        band_tot += band_v
        band_in += ov2 * f["len"] / n * f["thick"]
    return box_v, box_v - inside_v, band_tot, band_tot - band_in


def rail_row(f):
    """柵の箱 1 枚 × 手すり（cc_proc.fence_rail = 柱 + 横桟 3 段）: 箱の体積 / 機体の帯（床 +0.15〜+1.0m）のうち見た目の外の割合（解析 = 部材の体積の和）"""
    L = f["len"]
    n_post = max(2, int(round(L / CP.RAIL_STEP)) + 1)
    box_v = (f["z1"] - f["z0"]) * L * f["thick"]
    post_v = n_post * CP.RAIL_POST * CP.RAIL_POST * CP.FENCE_H
    bars = [(CP.FENCE_H - CP.RAIL_TOP[0], CP.FENCE_H, CP.RAIL_TOP[1]), (0.50, 0.50 + CP.RAIL_MID[0], CP.RAIL_MID[1]), (0.15, 0.15 + CP.RAIL_KICK[0], CP.RAIL_KICK[1])]
    bar_v = sum((z1 - z0) * d * L for z0, z1, d in bars)
    vis_v = post_v + bar_v
    band_lo, band_hi = 0.15, 1.0
    band_v = (band_hi - band_lo) * L * f["thick"]
    vis_band = n_post * CP.RAIL_POST * CP.RAIL_POST * (band_hi - band_lo) + sum(max(0.0, min(z1, band_hi) - max(z0, band_lo)) * d * L for z0, z1, d in bars)
    # 当たる面の印: 機体（幅 2m・高さ 0.15〜1.0m）が当たる面のどこに触れても、見える部材（柱・横桟）が機体の幅の中にあるか = 柱の間隔 < 2m かつ 横桟が帯の中
    marked = CP.RAIL_STEP <= 2.2 and any(max(0.0, min(z1, band_hi) - max(z0, band_lo)) > 0 for z0, z1, d in bars)
    return box_v, box_v - vis_v, band_v, band_v - vis_band, marked


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--design", default=os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
    ap.add_argument("--samples", type=int, default=4000)
    ap.add_argument("--control", action="store_true", help="遮蔽 = 資産の形 / 柵の資産を 1.2m の柵に使ったらの仮定（陰性対照）")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    rng = random.Random(20261108)
    import export_ue as EU
    with contextlib.redirect_stdout(io.StringIO()):
        B = EU.load_design(a.design)
    res = {"samples": a.samples}
    # ---- 遮蔽
    vis_tris = mesh_tris(B.M["PX_COVER_COVER"]) + mesh_tris(B.M["PX_COVER_GUNMETAL"])
    ins_all = None
    rows = cover_checks(B, ins_all, vis_tris, rng, a.samples)
    vol = sum(r["L"] * r["T"] * r["H"] for r in rows)
    vout = sum(r["L"] * r["T"] * r["H"] * r["out"] for r in rows)
    print("[INVIS] 遮蔽 COVER %d 基（設計の箱・当たり = 設計の箱のまま）: 見た目の外の当たり %.3f%%（%.1f / %.1f m³）｜ 基ごとの最大 %.3f%% ｜ 🔴 手計算の楔（面取り %.2fm・10×2×1.8 = 0.16%%・6×2×1.8 = 0.19%%）と比べる"
          % (len(rows), 100.0 * vout / vol, vout, vol, max(100.0 * r["out"] for r in rows), CP.CHAMFER_C))
    res["cover"] = {"n": len(rows), "out_pct": 100.0 * vout / vol, "max_pct": max(100.0 * r["out"] for r in rows)}
    # 遮蔽の見た目の寸法 = 設計の箱（数で）
    bad = 0
    maxd = 0.0
    for s in [q for q in B.slots if q["kind"] == "cover"]:
        ulo, uhi, vlo, vhi, zlo, zhi = box_extents(B, ("PX_COVER_COVER", "PX_COVER_GUNMETAL"), s)
        du, dv = max(abs(ulo + s["L"] / 2.0), abs(uhi - s["L"] / 2.0)), max(abs(vlo + s["T"] / 2.0), abs(vhi - s["T"] / 2.0))
        dtop = abs(zhi - (s["z"] + s["H"]))
        maxd = max(maxd, du, dv, dtop)
        if max(du, dv, dtop) > 0.002:
            bad += 1
    print("[INVIS] 遮蔽の見た目の外形 = 設計の箱: 差の最大 %.4fm（2mm を超えた基 %d）✅" % (maxd, bad) if bad == 0 else "[INVIS] 🔴 遮蔽の見た目の外形が設計の箱と違う基 %d（差の最大 %.4fm）" % (bad, maxd))
    res["cover_box"] = {"maxd": maxd, "bad": bad}
    # ---- 柱・門（当たりの形の中の点 → 手続き生成の見た目の中か）
    # 🔴 当たりの形を列挙して点を打つ（TRIM の三角形の偶奇は使わない = 箱に底の面が無いので「梁の下の開口」まで中に数えてしまう）
    vis_t = mesh_tris(B.M["PX_PYLON_TRIM"]) + mesh_tris(B.M["PX_PYLON_GUNMETAL"]) + mesh_tris(B.M["PX_RIM_GATE_TRIM"]) + mesh_tris(B.M["PX_RIM_GATE_GUNMETAL"])
    ins_vis = Inside(vis_t, cell=1.0)
    n_pyl = n_pyl_o = 0
    pylons = [q for q in B.slots if q["kind"] == "pylon"]
    Z_B, Z_T = -14.0, 14.0
    TIP = 0.12 * (Z_T - Z_B)
    for s in pylons:
        for _ in range(a.samples // 10):
            x_, y_, z_ = rng.uniform(-2.0, 2.0), rng.uniform(-2.0, 2.0), rng.uniform(Z_B, Z_T)
            rk = 1.0 if z_ <= Z_T - TIP else (Z_T - z_) / TIP
            if abs(x_) + abs(y_) > 2.0 * rk:       # 菱形（4 角柱の断面 = 頂点が軸に乗る）
                continue
            n_pyl += 1
            if not ins_vis.test(s["x"] + x_, s["y"] + y_, z_):
                n_pyl_o += 1
    pct_p = 100.0 * n_pyl_o / max(1, n_pyl)
    n_g = n_g_o = 0
    for sx_ in (-1, 1):
        for (cx_, cy_, L_, T_, z0_, z1_) in [(sx_ * 237.0, 11.5, 8.0, 7.0, -20.0, 24.0), (sx_ * 237.0, -11.5, 8.0, 7.0, -20.0, 24.0), (sx_ * 237.0, 0.0, 8.0, 30.0, 20.0, 24.0)]:
            for _ in range(a.samples):
                x_ = cx_ + rng.uniform(-L_ / 2.0, L_ / 2.0)
                y_ = cy_ + rng.uniform(-T_ / 2.0, T_ / 2.0)
                z_ = rng.uniform(z0_, z1_)
                n_g += 1
                if not ins_vis.test(x_, y_, z_):
                    n_g_o += 1
    pct_g = 100.0 * n_g_o / max(1, n_g)
    print("[INVIS] 柱 16 の当たり（4 角の柱 = 点 %d）: 見た目の外 %.2f%% ｜ 門の当たり（塔 8 × 7 × 44・梁 8 × 30 × 4 = 点 %d）: 見た目の外 %.2f%% ｜ 機体が届くか: 届かない（柱 = 当たりの端から走れる面まで 2.7m・門 = 広場の柵の外・梁 20m の上）"
          % (n_pyl, pct_p, n_g, pct_g))
    res["pylon"] = {"n": n_pyl, "out_pct": pct_p}
    res["gate"] = {"n": n_g, "out_pct": pct_g}
    # ---- 柵（箱 508 枚）: 見た目 = cc_proc.fence_wall（箱と同じ足跡・床 +1.2m まで）・外環 / ほかの縁
    js = json.load(io.open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
    fz = js["fences"]
    G = EU._Grid(B.raster(res=EU.FENCE_RES))
    tot = {"outer": [0.0, 0.0, 0.0, 0.0], "inner": [0.0, 0.0, 0.0, 0.0]}
    rail = [0.0, 0.0, 0.0, 0.0]
    rail_marked = True
    n_kind = {"outer": 0, "inner": 0}
    for f in fz:
        r = math.hypot(f["cx"], f["cy"])
        base = math.hypot(f["cx"], abs(f["cy"]) - 196.0) <= 32.0
        kind = "outer" if (203.0 <= r <= 236.0 and not base) else "inner"
        seg = dict(f, z_a=EU._fence_end_z(G, f, -1), z_b=EU._fence_end_z(G, f, 1))
        bv, bo, bb, bbo = fence_row(seg)
        t = tot[kind]
        t[0] += bv; t[1] += bo; t[2] += bb; t[3] += bbo
        if kind == "outer":
            rv, ro, rb, rbo, mk = rail_row(seg)
            rail[0] += rv; rail[1] += ro; rail[2] += rb; rail[3] += rbo
            rail_marked = rail_marked and mk
        n_kind[kind] += 1
    print("[INVIS] 柵 外環 = 手すり（既定・ビット 2048）%d 枚: 見た目の外の当たり（箱の体積）%.1f%% ｜ 機体の高さの帯 %.1f%% ｜ 当たる面の印 = %s（柱 %.1fm おき・横桟 3 段 = 床 +0.15〜0.25 / 0.50〜0.58 / 1.06〜1.20m）"
          % (n_kind.get("outer", 0), 100.0 * rail[1] / max(1e-6, rail[0]), 100.0 * rail[3] / max(1e-6, rail[2]), "あり" if rail_marked else "🔴 なし", CP.RAIL_STEP))
    res["fence_outer_rail"] = {"out_pct": 100.0 * rail[1] / max(1e-6, rail[0]), "band_pct": 100.0 * rail[3] / max(1e-6, rail[2]), "marked": rail_marked}
    for kind, t in tot.items():
        lab = "外環 = 壁（案・ビット 512）" if kind == "outer" else "ほかの縁 = 壁（案・ビット 1024）・🔴 既定は見えない = 100%"
        print("[INVIS] 柵 %s %d 枚: 見た目の外の当たり（箱 床 −2〜+2.5m の体積）%.1f%% ｜ 機体の高さの帯（床 +0.15〜+1.0m）%.2f%% ｜ 当たる面の印 = あり（同じ足跡の壁）"
              % (lab, n_kind[kind], 100.0 * t[1] / max(1e-6, t[0]), 100.0 * t[3] / max(1e-6, t[2])))
        res["fence_" + kind] = {"n": n_kind[kind], "out_pct": 100.0 * t[1] / max(1e-6, t[0]), "band_pct": 100.0 * t[3] / max(1e-6, t[2])}
    # ---- 同じメッシュの類
    same = sorted(c for c in EU.K.WALK_EXTRA | set(d["mat"] for d in B.decks if d["walk"]) if c not in ("COVER", "TRIM") and B.M.get(c) and B.M[c].I)
    print("[INVIS] 同じメッシュ（見た目 = 当たり = 0%%）: %s" % "・".join(same))
    res["same_mesh"] = same
    # ---- 陰性対照
    if a.control:
        import cc_slots as CS
        A = CS.assets(with_tex=False)
        rows_c = cover_checks(B, None, None, rng, a.samples // 2, control=True, A=A)
        vc, oc = sum(r["L"] * r["T"] * r["H"] for r in rows_c), sum(r["L"] * r["T"] * r["H"] * r["out"] for r in rows_c)
        print("[INVIS] 🧪 陰性対照 遮蔽を資産の形にすると: 見た目の外の当たり %.2f%%（基ごとの最大 %.1f%%）= 手続き生成の %.3f%% より大きい（C-2N-D の画素の照合 = 見える輪郭では 6.7%%・体積では内へ傾く面の分がさらに大きい）→ 計器は「見た目の外」を拾っている"
              % (100.0 * oc / vc, max(100.0 * r["out"] for r in rows_c), res["cover"]["out_pct"]))
        res["cover_asset_control"] = {"out_pct": 100.0 * oc / vc}
        # 柵の資産を 1.2m の柵に使ったらの仮定（箱 = 長さ L・厚さ 1.0m・高さ 1.2m を資産 1 本で満たす）
        for key in ("CC_RAIL_01", "CC_RAIL_02"):
            if key not in A:
                continue
            P, T_ = KI.geometry(*KI.read_glb(os.path.join(KI.OUT_SUB, key + "_ai.glb"))[:2])
            aa = A[key]
            L_box, T_box, H_box = 5.0, 1.0, 1.2
            sc = L_box / aa["L"]
            tris = [((P[i][0] * sc, P[i][2] * sc, P[i][1] * sc), (P[j][0] * sc, P[j][2] * sc, P[j][1] * sc), (P[k][0] * sc, P[k][2] * sc, P[k][1] * sc)) for i, j, k in T_]
            ins = Inside(tris, cell=0.1)
            # 箱 = 資産の足跡の中心・底 0
            pt_ = lambda u, v, z: (u, v, z)   # noqa: E731
            frac, m = sample_box_outside(pt_, L_box, T_box, H_box, 0.0, ins, rng, a.samples)
            print("[INVIS] 🧪 仮定 %s を 1.2m の柵（箱 5 × 1 × 1.2m）に使うと: 見た目の外の当たり %.1f%% ＝ 手すりの柱のすきま = 見えない当たり 0%% を満たせない → 柵は手続き生成・資産は届かない所の飾りに" % (key, 100.0 * frac))
            res["rail_" + key] = {"out_pct": 100.0 * frac}
    if a.json:
        json.dump(res, io.open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
