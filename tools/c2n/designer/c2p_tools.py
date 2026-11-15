# -*- coding: utf-8 -*-
"""C-2P（盤面 B の増築）: 設計の台本 design_c2p.py が使う道具。
   段 0 の台本（tools/c2n/ext0/design_ext0.py・ext0_calc.py = 記録）から要る関数を写した物（形の箱・点から点の経路・影・走れる面の型抜き）。
   🔴 経路の覚え書きは呼ぶ側が渡す dict（c2p 用の別のファイル）= tools/c2n/designer/c2nb_routes_cache.json には触れない。"""
import hashlib
import json
import math

import numpy as np

import c2n_kit as K
import c2nb_route as RT

G = K.G
SUN_EL, SUN_AZ = 32.0, 180.0                       # 【事実】design_default.LOOK
TAN_EL = math.tan(math.radians(SUN_EL))


def th(r, a):
    return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    L = math.sqrt(sum(v * v for v in a))
    return tuple(v / L for v in a)


def obox(m, c, u, v, w, hu, hv, hw):
    """中心 c・右手系の直交軸 (u, v, w = u × v)・半分の寸法。6 面を外向き（反時計回り）で書く"""
    def pt(su, sv, sw):
        return tuple(c[k] + su * hu * u[k] + sv * hv * v[k] + sw * hw * w[k] for k in range(3))
    m.quad_flat(pt(-1, -1, 1), pt(1, -1, 1), pt(1, 1, 1), pt(-1, 1, 1))        # +w
    m.quad_flat(pt(-1, -1, -1), pt(-1, 1, -1), pt(1, 1, -1), pt(1, -1, -1))    # −w
    m.quad_flat(pt(1, -1, -1), pt(1, 1, -1), pt(1, 1, 1), pt(1, -1, 1))        # +u
    m.quad_flat(pt(-1, -1, -1), pt(-1, -1, 1), pt(-1, 1, 1), pt(-1, 1, -1))    # −u
    m.quad_flat(pt(-1, 1, -1), pt(-1, 1, 1), pt(1, 1, 1), pt(1, 1, -1))        # +v
    m.quad_flat(pt(-1, -1, -1), pt(1, -1, -1), pt(1, -1, 1), pt(-1, -1, 1))    # −v


def seg_box(m, a, b, half):
    """2 点を結ぶ細い箱（鎖・梁）"""
    d = tuple(b[k] - a[k] for k in range(3))
    L = math.sqrt(sum(x * x for x in d))
    u = tuple(x / L for x in d)
    ref = (0.0, 0.0, 1.0) if abs(u[2]) < 0.95 else (1.0, 0.0, 0.0)
    v = _norm(_cross(ref, u))
    w = _cross(u, v)
    obox(m, tuple((a[k] + b[k]) / 2 for k in range(3)), u, v, w, L / 2, half, half)


def tt(L, v, a):
    return L / v + v / (2 * a)


def deck_mask(d, Xg, Yg):
    g = d["geom"]
    if d["kind"] == "disc":
        return (Xg - g[0]) ** 2 + (Yg - g[1]) ** 2 <= g[2] ** 2
    if d["kind"] == "ring":
        R = np.hypot(Xg - g[0], Yg - g[1])
        A = (np.degrees(np.arctan2(Yg - g[1], Xg - g[0])) - g[4]) % 360.0
        return (R >= g[2]) & (R <= g[3]) & (A <= (g[5] - g[4]) + 1e-6)
    if d["kind"] == "line":
        ax, ay, bx, by, w = g
        dx, dy = bx - ax, by - ay
        t = ((Xg - ax) * dx + (Yg - ay) * dy) / (dx * dx + dy * dy)
        return (t >= 0) & (t <= 1) & (np.hypot(Xg - (ax + t * dx), Yg - (ay + t * dy)) <= w / 2)
    return K._poly_mask(Xg, Yg, g)


def grid_xy(B):
    R = B._R
    return np.meshgrid(R["x0"] + (np.arange(R["nx"]) + 0.5) * R["res"], R["y0"] + (np.arange(R["ny"]) + 0.5) * R["res"])


def grid_ctx(B, clearance=2.0):
    Pm, Xg, Yg = RT.free_grid(B, clearance=clearance)
    R = B._R
    return {"P": Pm, "X": Xg, "Y": Yg, "flat": bytearray(Pm.astype(np.uint8).tobytes()), "W": R["nx"], "R": R,
            "h": hashlib.sha1(Pm.astype(np.uint8).tobytes()).hexdigest()}


def route_pp(B, ctx, start, goal, goal_r, cache, name=""):
    """start → goal の goal_r 以内（goal = "CORE" なら制圧エリアの縁 r 50）。戻り = (3D の長さ, 2D の長さ, 折れ線)"""
    R, W, flat, Pm = ctx["R"], ctx["W"], ctx["flat"], ctx["P"]
    res = R["res"]
    key = hashlib.sha1((ctx["h"] + json.dumps([start, goal, goal_r])).encode()).hexdigest()
    if key in cache:
        pts = [tuple(p) for p in cache[key]["corners"]]
    else:
        xs = R["x0"] + (np.arange(R["nx"]) + 0.5) * res
        ys = R["y0"] + (np.arange(R["ny"]) + 0.5) * res

        def idx(x, y):
            i, j = int((x - R["x0"]) / res), int((y - R["y0"]) / res)
            if 0 <= i < R["nx"] and 0 <= j < R["ny"] and flat[j * W + i]:
                return j * W + i
            jj, ii = np.nonzero(Pm)
            m = int(np.argmin((ii - i) ** 2 + (jj - j) ** 2))
            return int(jj[m]) * W + int(ii[m])
        gx, gy = (0.0, 0.0) if goal == "CORE" else goal
        m = ((ctx["X"] - gx) ** 2 + (ctx["Y"] - gy) ** 2 <= goal_r ** 2) & Pm
        jj, ii = np.nonzero(m)
        T = set((jj * W + ii).tolist())
        if not T:
            raise SystemExit("🔴 経路の終点に通れる格子が無い: %s" % name)
        d, path = RT._dijkstra(flat, W, idx(*start), T)
        if path is None:
            raise SystemExit("🔴 経路なし: %s" % name)
        pp = RT._pull(flat, W, path)
        pts = [(float(xs[k % W]), float(ys[k // W])) for k in pp]
        pts[0] = (float(start[0]), float(start[1]))
        # 終点 = 最後の区間を終点の円で切る
        (px, py), (qx, qy) = pts[-2], pts[-1]
        a_ = (qx - px) ** 2 + (qy - py) ** 2
        b_ = 2 * ((px - gx) * (qx - px) + (py - gy) * (qy - py))
        c_ = (px - gx) ** 2 + (py - gy) ** 2 - goal_r ** 2
        disc = b_ * b_ - 4 * a_ * c_
        if a_ > 0 and disc >= 0:
            t = (-b_ - math.sqrt(disc)) / (2 * a_)
            if 0.0 <= t <= 1.0:
                pts[-1] = (px + t * (qx - px), py + t * (qy - py))
        cache[key] = {"name": name, "corners": pts}
    p3 = RT._densify_z(B, pts)
    L3 = sum(math.sqrt(sum((p3[k + 1][i] - p3[k][i]) ** 2 for i in range(3))) for k in range(len(p3) - 1))
    L2 = sum(math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) for k in range(len(pts) - 1))
    smax = 0.0
    for a, b in zip(p3, p3[1:]):
        h = math.hypot(b[0] - a[0], b[1] - a[1])
        if h > 0:
            smax = max(smax, math.degrees(math.atan2(abs(b[2] - a[2]), h)))
    return L3, L2, pts, smax


def rect_poly(cx, cy, L, T, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(cx + u * c - v * s, cy + u * s + v * c) for u, v in ((-L / 2, -T / 2), (L / 2, -T / 2), (L / 2, T / 2), (-L / 2, T / 2))]


def ngon(cx, cy, r, n=8):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def scan_x(poly, y):
    xs = []
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xs.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
    return (min(xs), max(xs)) if len(xs) >= 2 else None


def shade(B, occ):
    """走れる面の格子ごとに、太陽（西・仰角 32°）への線が occ = [(多角形, z0, z1)] のどれかに当たるか"""
    R = B._R
    res = R["res"]
    top = R["top"]
    walk = top > -1e8
    S = np.zeros(top.shape, bool)
    xs = R["x0"] + (np.arange(R["nx"]) + 0.5) * res
    for poly, z0, z1 in occ:
        ys_ = [p[1] for p in poly]
        j0 = max(0, int((min(ys_) - R["y0"]) / res) - 1)
        j1 = min(R["ny"], int((max(ys_) - R["y0"]) / res) + 2)
        for j in range(j0, j1):
            y = R["y0"] + (j + 0.5) * res
            iv = scan_x(poly, y)
            if iv is None:
                continue
            w = walk[j]
            if not w.any():
                continue
            zr = np.where(w, top[j], 0.0)
            smin = np.maximum(0.0, (z0 - zr) / TAN_EL)
            smax = (z1 - zr) / TAN_EL
            # 太陽は西 = 影は東へ: 格子 (x, y) から西へ s 進んだ点 (x − s, y) が多角形の中
            hit = w & (smax > smin) & (xs - smax <= iv[1]) & (xs - smin >= iv[0])
            S[j] |= hit
    return S
