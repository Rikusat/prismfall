# -*- coding: utf-8 -*-
"""C-4H 段 9: E2 CC_RELIC_PLINTH_01（出し直し・Ric 2026-11-19 に置いた）の受け入れ = docs/81 v13 の 5 条件。読むだけ（原本は 1 バイトも書かない）。

  🔴 条件は数を見る前に決めた（2026-11-19・相談役の指摘「決まりを先に」）:
   ① 8 角か   = 上から見た輪郭（側の帯 = 床 +0.15〜+1.2 m に来る頂点の凸包）に正 n 角形（n = 3〜12）を当て、
                二乗平均のずれ（÷ 面までの距離）が最も小さい n が 8
   ② 縦の 8 面 = 当たりの八角柱（頂点の半径 3.0 m・頂点の角 0° + 45°k = c2n_kit.pillar・床から 1.2 m）へ、帯 床 +0.15〜+1.2 m で
                「面の外から見た最初の見えの面 − 当たりの面」の p5 ≥ −10・p95 ≤ +10 cm・平均 |ずれ| ≤ 5 cm（ruler6.poly_fit = cc_face_fit の作法）
                置き方 = 🔴 docs/81 の「全高 2.4 m・下 1.2 m を沈める」（u = 2.4 / 高）が先。外れたら「面の間を当たりの面の間 5.54 m へ・頂の面を床 +1.2 m へ」を名指しで試す
                z まわりの角 = ① の当てはめの角から出し、±3° を 0.25° 刻みで細かく探す（8 角の周期 45°）
   ③ 上面の平ら = 上から見た高さの地図（格子 160 × 160 = 4 cm）の「八角を 0.15 m 内へ縮めた形の内 かつ r > 2.2 m」で、
                頂の面（その域の中央値）からのずれの p1 ≥ −5 cm・p99 ≤ +5 cm（最小・最大も出す）
   ④ 窪み     = 頂の面より 5 cm 以上低い格子（縮めた八角の内）の最も外の半径 ≤ 2.2 m（窪みの半径・深さ・面積も出す）
   ⑤ 上に何も生えていない = 高さの地図（八角の内）の最大 ≤ 頂の面 + 5 cm（はみ出しの格子の数も出す）
   参考（合否の外）: 頂の面の高さ − 当たりの頂 1.2 m・tris・寸法・面の比
  対照（毎回・外れたら止まる）: 陽性 = 解析の八角柱（R 3.0・高 2.4・下 1.2 を沈める・真ん中に r 1.5・深さ 0.15 の窪み）= 5 つとも ✅
                              陰性 = ① 前の 6 角の conform（段 6 の原本の写し）/ ② 八角柱を R 3.15 / ③ 縁の立ち上がり 0.10 m / ④ r 2.5 の窪み / ⑤ 上に 0.5 m の錐
  py -3 -X utf8 tools/look/c4h/c4h9/e2_accept.py <新しい原本> <前の 6 角の glb> <出力 dir>"""
import io
import json
import math
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_face_fit as FF  # noqa: E402

NEW, OLD6, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
# 🔴 β F3（2026-11-26・E2 の 3 体目）: 前の 6 角の写し（段 6 の conform = assets/ai_processed/cc_kit/CC_RELIC_PLINTH_01_ai.glb）は 3 体目の conform で同じ名前へ上書きされた
#    = 渡せないときは "-"（実物の陰性対照なし・解析の陰性対照 5 つは毎回走る）。名前 = 4 つ目の引数（既定 = 前の名前）
NEW_NAME = sys.argv[4] if len(sys.argv) > 4 else "新しい E2（Ric 2026-11-19）"
os.makedirs(OUT, exist_ok=True)
R_COL, SIDES, H_COL = 3.0, 8, 1.2          # 当たり（design_c2p の B.pillar(ped_r 3.0, ped_h 1.2, sides=8)）
APO = R_COL * math.cos(math.pi / SIDES)     # 面までの距離 2.772 m
BAND_HI = 1.2                              # docs/81 v13 = 床 +0.15〜1.2 m
SOCKET_R = 2.2
FLAT_CM, ABOVE_CM, EDGE_M = 5.0, 5.0, 0.15
N = FF.N


# ---------------------------------------------------------------- 写し: tools/look/c4h/assets6/ruler6.py の poly_fit（式は同じ・対照で確かめる）
def poly_fit(tris, R, sides, Hc, u, sink, band_hi, rot_deg, a0_deg=0.0):
    T = np.asarray(tris, np.float64) * u
    T = T[(T[:, :, 2].max(1) - sink >= -0.05) & (T[:, :, 2].min(1) - sink <= band_hi + 0.05)]
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    X = T[:, :, 0] * c - T[:, :, 1] * s
    Y = T[:, :, 0] * s + T[:, :, 1] * c
    Z = T[:, :, 2] - sink
    apo = R * math.cos(math.pi / sides)
    w = 2 * R * math.sin(math.pi / sides)
    devs, rows = [], []
    for k in range(sides):
        am = math.radians(a0_deg + (k + 0.5) * 360.0 / sides)
        nx, ny = math.cos(am), math.sin(am)
        tx, ty = -ny, nx
        tt = X * tx + Y * ty
        nn = X * nx + Y * ny
        sel = (tt.max(1) >= -w / 2 - 0.05) & (tt.min(1) <= w / 2 + 0.05) & (nn.max(1) >= apo - 3.0)
        loc = np.stack([tt[sel], apo + 3.0 - nn[sel], Z[sel]], 2)
        lo, hi = np.array([-w / 2, 0.0, 0.0]), np.array([w / 2, 6.0, Hc])
        maps = FF.depth_maps(loc, lo, hi)
        dmin, _dmax = maps[1]
        zz = (np.arange(N) + 0.5) / N * Hc
        band = (zz >= FF.BAND_LO) & (zz <= band_hi)
        xs = (np.arange(N) + 0.5) / N
        edge = max(0.10 / w, 0.03)
        keep = (xs >= edge) & (xs <= 1.0 - edge)
        d = dmin[keep][:, band] * 6.0 - 3.0
        dv = np.where(np.isfinite(d), d * 100.0, 999.0).ravel()
        devs.append(dv)
        rows.append({"face": k, "p5": float(np.percentile(dv, 5)), "p95": float(np.percentile(dv, 95)), "miss": float((dv >= 999.0).mean())})
    dev = np.concatenate(devs)
    p5, p50, p95 = (float(np.percentile(dev, q)) for q in (5, 50, 95))
    mean = float(np.abs(dev[dev < 999.0]).mean()) if (dev < 999.0).any() else float("nan")
    ok = p5 >= -FF.TOL_CM and p95 <= FF.TOL_CM and mean <= FF.MEAN_CM
    return {"p5": p5, "p50": p50, "p95": p95, "mean": mean, "pass": bool(ok), "faces": rows, "miss": float((dev >= 999.0).mean())}


# ---------------------------------------------------------------- 解析の形（対照）
def prism(R, sides, H, a0=0.0, z0=0.0):
    out = []
    pts = [(R * math.cos(math.radians(a0 + 360.0 * k / sides)), R * math.sin(math.radians(a0 + 360.0 * k / sides))) for k in range(sides)]
    for k in range(sides):
        (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % sides]
        out += [((x0, y0, z0), (x1, y1, z0), (x1, y1, z0 + H)), ((x0, y0, z0), (x1, y1, z0 + H), (x0, y0, z0 + H))]
        out += [((0.0, 0.0, z0 + H), (x0, y0, z0 + H), (x1, y1, z0 + H)), ((0.0, 0.0, z0), (x1, y1, z0), (x0, y0, z0))]
    return out


def grid_top(R, H, sock=None, rim=None, spike=None, cell=0.10):
    """八角の頂の面を格子の三角形で作る（窪み・縁の立ち上がり・錐を高さで表す）+ 側の面（八角柱の側だけ）"""
    out = [t for t in prism(R, 8, H) if not all(abs(p[2] - H) < 1e-9 for p in t) and not all(abs(p[2]) < 1e-9 for p in t)]
    apo = R * math.cos(math.pi / 8)
    ns = [(math.cos(math.radians(22.5 + 45 * k)), math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]

    def h(x, y):
        z = H
        r = math.hypot(x, y)
        if sock and sock[0] <= r <= sock[1]:
            z = H - sock[2]
        if rim:
            if max(x * a + y * b for a, b in ns) >= apo - rim[0]:
                z = H + rim[1]
        if spike and r <= spike[0]:
            z = max(z, H + spike[1] * (1.0 - r / spike[0]))
        return z
    m = int(math.ceil(R / cell))
    for i in range(-m, m):
        for j in range(-m, m):
            x0, y0, x1, y1 = i * cell, j * cell, (i + 1) * cell, (j + 1) * cell
            xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
            if max(xc * a + yc * b for a, b in ns) > apo:
                continue
            z = h(xc, yc)
            out += [((x0, y0, z), (x1, y0, z), (x1, y1, z)), ((x0, y0, z), (x1, y1, z), (x0, y1, z))]
    return out


# ---------------------------------------------------------------- ① 輪郭の多角形
def hull(pts):
    P = sorted(set((round(p[0], 5), round(p[1], 5)) for p in pts))
    if len(P) < 3:
        return P

    def cr(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def sample_hull(H_, n=1440):
    H_ = np.asarray(H_ + [H_[0]], np.float64)
    seg = np.hypot(np.diff(H_[:, 0]), np.diff(H_[:, 1]))
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    t = np.linspace(0.0, cum[-1], n, endpoint=False)
    k = np.searchsorted(cum, t, side="right") - 1
    f = (t - cum[k]) / np.maximum(seg[k], 1e-12)
    return H_[k] + (H_[k + 1] - H_[k]) * f[:, None]


def ngon_fit(S, n):
    c = S.mean(0)          # 凸包の標本の重心（正多角形なら中心）
    X, Y = S[:, 0] - c[0], S[:, 1] - c[1]
    r, th = np.hypot(X, Y), np.arctan2(Y, X)
    best = None
    for ph in np.arange(0.0, 360.0 / n, 0.25):
        p = math.radians(ph)
        step = 2 * math.pi / n
        d = ((th - p) % step) - step / 2                 # 面の法線（頂点の角 p + 半周期）からの角（🔴 対照で見つけた直し: 前は半周期ずれて「面の法線の角」を頂点と読んだ）
        ci = 1.0 / np.cos(d)
        a = float((r * ci).sum() / (ci * ci).sum())
        e = float(np.sqrt(((r - a * ci) ** 2).mean())) / a
        if best is None or e < best[0]:
            best = (e, ph, a)
    return {"n": n, "rel_rms": best[0], "vertex_deg": best[1], "apo": best[2], "center": [float(c[0]), float(c[1])]}


def octagon_check(tris, u, sink):
    V = np.asarray(tris, np.float64).reshape(-1, 3) * u
    z = V[:, 2] - sink
    m = (z >= FF.BAND_LO) & (z <= BAND_HI)
    if m.sum() < 8:
        m = np.ones(len(V), bool)
    Hh = hull([tuple(p) for p in V[m, :2]])
    S = sample_hull(Hh)
    fits = [ngon_fit(S, n) for n in range(3, 13)]
    best = min(fits, key=lambda f: f["rel_rms"])
    f8 = next(f for f in fits if f["n"] == 8)
    return {"best_n": best["n"], "pass": best["n"] == 8, "fits": fits, "f8": f8, "hull_pts": len(Hh)}


# ---------------------------------------------------------------- ③④⑤ 上から見た高さの地図
def top_map(tris, u, sink, rot_deg):
    T = np.asarray(tris, np.float64) * u
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    X = T[:, :, 0] * c - T[:, :, 1] * s
    Y = T[:, :, 0] * s + T[:, :, 1] * c
    Z = T[:, :, 2] - sink
    L = np.stack([X, Y, Z], 2)
    lo, hi = np.array([-3.2, -3.2, -3.0]), np.array([3.2, 3.2, 4.0])
    dmin, dmax = FF.depth_maps(L, lo, hi)[2]
    zt = np.where(np.isfinite(dmax), lo[2] + dmax * (hi[2] - lo[2]), np.nan)
    g = lo[0] + (np.arange(N) + 0.5) / N * (hi[0] - lo[0])
    GX, GY = np.meshgrid(g, g, indexing="ij")
    return GX, GY, zt


def top_checks(GX, GY, zt):
    ns = [(math.cos(math.radians(22.5 + 45 * k)), math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]
    sup = np.max(np.stack([GX * a + GY * b for a, b in ns], 0), 0)     # 八角の「面までの距離」の関数
    inside = sup <= APO
    inner = sup <= APO - EDGE_M
    r = np.hypot(GX, GY)
    ring = inner & (r > SOCKET_R) & np.isfinite(zt)
    if ring.sum() < 10:
        return {"pass3": False, "pass4": False, "pass5": False, "why": "頂の環に格子が無い"}
    # 🔴 頂の面 = 縮めた八角の内の高さの p90 の ±5 cm の格子の中央値（対照で見つけた直し: 前は環の中央値 = 環を覆う窪みを頂と読んだ）
    zin = zt[inner & np.isfinite(zt)]
    z90 = float(np.percentile(zin, 90))
    ztop = float(np.median(zin[np.abs(zin - z90) <= FLAT_CM / 100.0]))
    dv = (zt[ring] - ztop) * 100.0
    p1, p99 = float(np.percentile(dv, 1)), float(np.percentile(dv, 99))
    pass3 = p1 >= -FLAT_CM and p99 <= FLAT_CM
    low = inner & np.isfinite(zt) & (zt < ztop - FLAT_CM / 100.0)
    sock_rmax = float(r[low].max()) if low.any() else 0.0
    sock_r95 = float(np.percentile(r[low], 95)) if low.any() else 0.0
    sock_depth = float(ztop - np.nanmin(zt[inner])) if inner.any() else 0.0
    sock_area = float(low.sum() * (6.4 / N) ** 2)
    pass4 = sock_rmax <= SOCKET_R
    allin = inside & np.isfinite(zt)
    above = allin & (zt > ztop + ABOVE_CM / 100.0)
    zmax = float(np.nanmax(zt[allin]))
    pass5 = not above.any()
    return {"ztop": ztop, "ztop_vs_col_cm": (ztop - H_COL) * 100.0, "flat_p1": p1, "flat_p99": p99, "flat_min": float(dv.min()), "flat_max": float(dv.max()),
            "ring_cells": int(ring.sum()), "pass3": bool(pass3), "sock_rmax": sock_rmax, "sock_r95": sock_r95, "sock_depth": sock_depth, "sock_area_m2": sock_area,
            "low_cells": int(low.sum()), "pass4": bool(pass4), "above_cells": int(above.sum()), "above_max_cm": (zmax - ztop) * 100.0, "pass5": bool(pass5)}


# ---------------------------------------------------------------- 1 つの形を全部測る
def measure(name, tris, ext, placements, fine=True):
    L0, T0, H0 = ext
    out = {"name": name, "ext": [L0, T0, H0], "tris": len(tris), "placements": []}
    for pname, mode in placements:
        if mode == "docs":
            u, sink = 2.4 / H0, 1.2
        elif mode == "axes":
            # 🔴 β F3（Ric 2026-11-26「縦を 2.4 m に合わせる（下 1.2 m は床に沈める）」）: 横 = 面を当たりの面の間 5.54 m へ・縦 = 全高 2.4 m（各軸で合わせる）
            oc0 = octagon_check(tris, 1.0, 0.0)
            u = np.array([APO / oc0["f8"]["apo"], APO / oc0["f8"]["apo"], 2.4 / H0])
            sink = 1.2
        else:
            oc0 = octagon_check(tris, 1.0, 0.0)
            u = APO / oc0["f8"]["apo"]
            sink = None
        oc = octagon_check(tris, u, sink if sink is not None else 0.0)
        # z まわりの角: 当てはめの頂点の角 → 当たりの頂点の角 0°（45° の周期）
        rot0 = (-oc["f8"]["vertex_deg"]) % 45.0
        if sink is None:
            GX, GY, zt = top_map(tris, u, 0.0, rot0)
            ztop0 = top_checks(GX, GY, zt)["ztop"]
            sink = ztop0 - H_COL                     # 頂の面を床 +1.2 m へ
            oc = octagon_check(tris, u, sink)
        best = None
        for d in (np.arange(-3.0, 3.0001, 0.25) if fine else [0.0]):
            rd = float(rot0 + d)
            r_ = poly_fit(tris, R_COL, SIDES, H_COL, u, sink, BAND_HI, rd)
            sc = max(abs(r_["p5"]), abs(r_["p95"]))
            if best is None or sc < best[0]:
                best = (sc, rd, r_)
        _sc, rd, pf = best
        GX, GY, zt = top_map(tris, u, sink, rd)
        tc = top_checks(GX, GY, zt)
        allp = oc["pass"] and pf["pass"] and tc.get("pass3") and tc.get("pass4") and tc.get("pass5")
        uv = np.broadcast_to(np.asarray(u, np.float64), (3,))
        out["placements"].append({"placement": pname, "u": [float(q) for q in uv], "sink": sink, "rot": rd, "size_m": [L0 * uv[0], T0 * uv[1], H0 * uv[2]], "octagon": oc, "faces": pf, "top": tc,
                                  "all_pass": bool(allp), "map": (GX, GY, zt)})
    return out


def line(m, p):
    oc, pf, tc = p["octagon"], p["faces"], p["top"]
    fits = " ".join("%d:%.3f" % (f["n"], f["rel_rms"]) for f in oc["fits"])
    s = []
    s.append("  [%s] %s ｜ 倍率 横 ×%.3f・縦 ×%.3f（%.2f × %.2f × %.2f m）・沈める %.2f m・角 %.2f° ｜ 全部 %s" % (
        m["name"], p["placement"], p["u"][0], p["u"][2], p["size_m"][0], p["size_m"][1], p["size_m"][2], p["sink"], p["rot"], "✅" if p["all_pass"] else "✗"))
    s.append("     ① 8 角か: いちばん合う n = %d %s ｜ ずれ ÷ 面までの距離（n:値）%s" % (oc["best_n"], "✅" if oc["pass"] else "✗", fits))
    s.append("     ② 縦の 8 面（帯 +0.15〜+1.2）: p5 %+.1f / p50 %+.1f / p95 %+.1f cm・平均 %.1f・欠け %.1f%% %s ｜ 面ごと p5/p95: %s" % (
        pf["p5"], pf["p50"], pf["p95"], pf["mean"], 100 * pf["miss"], "✅" if pf["pass"] else "✗", " ".join("%d:%+.0f/%+.0f" % (f["face"], f["p5"], f["p95"]) for f in pf["faces"])))
    if "ztop" in tc:
        s.append("     ③ 上面の平ら（r > 2.2・縁 0.15 m を除く・格子 %d）: p1 %+.1f / p99 %+.1f cm（最小 %+.1f・最大 %+.1f）%s ｜ 頂の面 = 床 %+.3f m（当たりの頂 1.2 と %+.1f cm）" % (
            tc["ring_cells"], tc["flat_p1"], tc["flat_p99"], tc["flat_min"], tc["flat_max"], "✅" if tc["pass3"] else "✗", tc["ztop"], tc["ztop_vs_col_cm"]))
        s.append("     ④ 窪み（頂より 5 cm 以上低い格子 %d・%.2f m²）: 最も外の半径 %.2f m（p95 %.2f）・深さ %.2f m %s（≤ 2.2 m）" % (
            tc["low_cells"], tc["sock_area_m2"], tc["sock_rmax"], tc["sock_r95"], tc["sock_depth"], "✅" if tc["pass4"] else "✗"))
        s.append("     ⑤ 上に生えた物: 頂 + 5 cm を越える格子 %d・最大 %+.1f cm %s" % (tc["above_cells"], tc["above_max_cm"], "✅" if tc["pass5"] else "✗"))
    else:
        s.append("     ③〜⑤: %s" % tc.get("why"))
    return "\n".join(s)


def save_map(path, GX, GY, zt, title):
    try:
        from PIL import Image, ImageDraw
    except Exception:  # noqa: BLE001
        return
    z = np.where(np.isfinite(zt), zt, np.nan)
    vmin, vmax = 0.9, 1.35
    a = np.clip((z - vmin) / (vmax - vmin), 0, 1)
    img = np.zeros(z.shape + (3,), np.uint8)
    img[..., 0] = (a * 255).astype(np.uint8)
    img[..., 1] = (a * 255).astype(np.uint8)
    img[..., 2] = (a * 255).astype(np.uint8)
    img[~np.isfinite(z)] = (40, 0, 40)
    low = np.isfinite(z) & (z < 1.15)
    img[low] = (60, 120, 255)
    hiv = np.isfinite(z) & (z > 1.25)
    img[hiv] = (255, 60, 60)
    im = Image.fromarray(np.transpose(img, (1, 0, 2))[::-1]).resize((640, 640), Image.NEAREST)
    d = ImageDraw.Draw(im)
    sc = 640 / 6.4
    cx = cy = 320
    pts = [(cx + sc * R_COL * math.cos(math.radians(45 * k)), cy - sc * R_COL * math.sin(math.radians(45 * k))) for k in range(8)]
    d.polygon(pts, outline=(255, 200, 0))
    d.ellipse([cx - sc * SOCKET_R, cy - sc * SOCKET_R, cx + sc * SOCKET_R, cy + sc * SOCKET_R], outline=(0, 255, 120))
    d.text((8, 8), title, fill=(255, 255, 255))
    d.text((8, 24), "grey = top height 0.9..1.35 m / blue < 1.15 / red > 1.25 / yellow = collision octagon / green = r 2.2", fill=(255, 255, 255))
    im.save(path)


# ================================================================ 対照
print("[E2-ACCEPT] 写しの対照（poly_fit）と 5 条件の対照:")
ctl = []
c0 = poly_fit(prism(3.0, 8, 1.2), 3.0, 8, 1.2, 1.0, 0.0, BAND_HI, 0.0)
c1 = poly_fit(prism(3.15, 8, 1.2), 3.0, 8, 1.2, 1.0, 0.0, BAND_HI, 0.0)
ctl.append(("解析の八角柱 R 3.0（② のずれ 0）", abs(c0["p5"]) < 2 and abs(c0["p95"]) < 2 and c0["pass"], "p5 %+.1f / p95 %+.1f" % (c0["p5"], c0["p95"])))
ctl.append(("八角柱 R 3.15（② の陰性 = −13.9 cm 近く）", (not c1["pass"]) and c1["p50"] < -10, "p5 %+.1f / p50 %+.1f / p95 %+.1f" % (c1["p5"], c1["p50"], c1["p95"])))
POS = grid_top(3.0, 2.4, sock=(0.0, 1.5, 0.15))
NEG_RIM = grid_top(3.0, 2.4, sock=(0.0, 1.5, 0.15), rim=(0.25, 0.10))
NEG_SOCK = grid_top(3.0, 2.4, sock=(2.3, 2.6, 0.15))
NEG_SPIKE = grid_top(3.0, 2.4, sock=(0.0, 1.5, 0.15), spike=(0.6, 0.5))
NEG_HEX = prism(3.0 * math.cos(math.pi / 8) / math.cos(math.pi / 6), 6, 2.4)
for nm, tr, want in (("陽性 八角柱 + 窪み r 1.5", POS, (True, True, True, True, True)),
                     ("陰性 6 角柱（解析）", NEG_HEX, (False, None, None, None, None)),
                     ("陰性 縁の立ち上がり 0.10 m", NEG_RIM, (True, None, None, None, False)),
                     ("陰性 窪み r 2.3〜2.6", NEG_SOCK, (True, None, False, False, None)),
                     ("陰性 上に 0.5 m の錐", NEG_SPIKE, (True, None, None, None, False))):
    ext = (6.0, 6.0, 2.4)
    m = measure(nm, tr, ext, [("docs", "docs")], fine=False)
    p = m["placements"][0]
    got = (p["octagon"]["pass"], p["faces"]["pass"], p["top"].get("pass3"), p["top"].get("pass4"), p["top"].get("pass5"))
    ok = all(w is None or w == g for w, g in zip(want, got))
    ctl.append((nm, ok, "① %s ② %s ③ %s ④ %s ⑤ %s（期待 %s）" % tuple(["✅" if g else "✗" for g in got] + ["・".join("—" if w is None else ("✅" if w else "✗") for w in want)])))
for nm, ok, msg in ctl:
    print("  %s %s ｜ %s" % ("✅" if ok else "🔴", nm, msg))
assert all(ok for _n, ok, _m in ctl), "🔴 対照が外れた = 物差しを信じない"

# ================================================================ 本番
res = {}
rows_txt = []
PLACES = [("docs/81 = 全高 2.4・下 1.2 を沈める", "docs"), ("面の間を 5.54 m へ・頂の面を床 +1.2 m へ", "face"),
          ("各軸 = 面の間 5.54 m・全高 2.4 m・下 1.2 を沈める（Ric 2026-11-26）", "axes")]
for nm, path in ((NEW_NAME, NEW), ("前の 6 角（段 6 の conform = 陰性対照）", OLD6)):
    if path == "-":
        rows_txt.append("  %s: 渡していない（写しが上書きされた = 解析の陰性対照だけ）" % nm)
        continue
    tris, ext = FF.load_local(path)
    m = measure(nm, tris, ext, PLACES)
    res[nm] = m
    rows_txt.append("  %s: 原本の寸法（局所 長 × 短 × 高）%.3f × %.3f × %.3f・比 長/高 %.2f（頼んだ 2.5）・tris %d" % (nm, ext[0], ext[1], ext[2], ext[0] / ext[2], len(tris)))
    for p in m["placements"]:
        rows_txt.append(line(m, p))
        GX, GY, zt = p.pop("map")
        save_map(os.path.join(OUT, "e2_top_%s_%s.png" % ("new" if nm == NEW_NAME else "old6", p["placement"].split(" ")[0].replace("/", ""))), GX, GY, zt,
                 "%s / %s" % ("new" if nm == NEW_NAME else "old6", p["placement"][:12]))
print()
print("\n".join(rows_txt))
if OLD6 != "-":
    neg = res["前の 6 角（段 6 の conform = 陰性対照）"]["placements"]
    assert not any(p["octagon"]["pass"] for p in neg), "🔴 前の 6 角が 8 角と出た = ① を信じない"
json.dump({"controls": [(a, b, c) for a, b, c in ctl], "results": res}, io.open(os.path.join(OUT, "e2_accept.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else (bool(o) if isinstance(o, np.bool_) else str(o)))
print("\n[E2-ACCEPT] → %s" % OUT)
