# -*- coding: utf-8 -*-
"""f1_cc_layout.py — 🔴 v199 §3: 尖塔 RELIC を CORE CONQUEST のマップ設計図に見合う数へ（docs/78 §1.5・§4.5b・§4.7・§4.17・§4.18・§5.1）。

  設計図（concept/ref/CORE_CONQUEST/ネオン未来都市コアコンクエスト設計図.png）: 拠点 A（左）/ 拠点 B（右）/ コア（中央）/
  サブ拠点 2（左右）/ 中継 3 / レーン 3（上・中・下）/ 約 1,200m × 1,200m / 主要ルート 約 600m（中央）・約 700m（上下）。
  F-1 は平坦のまま（docs/78 §4.17）。尖塔 57 基（data/f1_landmarks.txt）のうち **サブ 2 + 中継 3** を数で選ぶ（§4.18）。

  🔴 走れる場所は「機体の高さ帯で切った断面」で読む（docs/56 §5.90）。
     初版は上から見た面（各セルの最高の面）で読み、内環を「開口 0・A→B の道なし」と誤読した。
     実物の内環は**橋**: θ=160° r=90 の面 = −20.2（下殻）/ 0.0（床）/ 14.9（梁の下面）/ 18.6（梁の上面）。床は梁の下を通っている。
     上から見た読みは梁の上面しか見えないので「閉じている」と出る。
     → 障害 = 帯 [--z0, --z1]（既定 0.3–2.2m）に掛かる面 / 床 = |z| ≤ --floor-tol の面 / 走れる = 床 かつ 障害でない（機体半径ぶん太らせる）。

  出すもの:
    ① 対称軸（障害マスクの鏡映 XOR 最小 × 尖塔ペアの中点 = 独立な 2 本）。🔴 盤面の中心は世界原点ではない。
    ② 連結成分 / 環の開口（アーチ）/ スポーク / 内側の円盤を塞いでも環状路が一周できるか。
    ③ 拠点 A/B（対称軸の両端）→ 最短路（Dijkstra 8 近傍・角を擦り抜けない）= 中央レーン。上下 = 中継を経由。
    ④ 案ごとの配置座標（鏡映ペアは軸に対して座標差 0・中継は軸上）・頂上からのずれ・到達時間の公平性（±5%）。
    ⑤ data/f1_cc_layout.txt（id|役割|配置X|配置Y）→ tools/f1_landmarks.py --layout が登録簿の採用列へ。
       data/f1_cc_routes.txt（名前|期待|点列）→ 実機リグ xgear.F1RouteWalk が走る（走れる / 止まるの両側）。
    ⑥ --rays = 環へ水平レイを両面で撃ち、UE の片面トレース（[F1-ROUTE]）の本数を glb から予言する（2 計器の突合）。

  使い方:
    py -3 tools/f1_cc_layout.py [--plan default|A|B|C|D] [--png assets/preview/F1/v199_cc_layout_default.png] [--rays]
                                [--out data/f1_cc_layout.txt] [--routes data/f1_cc_routes.txt] [--vmax 10.3] [--no-write]
  🔴 原本（glb・登録簿）には書かない。
"""
from __future__ import annotations

import argparse
import heapq
import io
import math
import os
import sys
import time

import numpy as np

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from f1_terrain_census import read_glb, collect, DEF_SCALE  # noqa: E402

DEF_GLB = os.path.join(ROOT, "assets", "ai_processed", "field", "field_f1_flat.glb")
DEF_REG = os.path.join(ROOT, "data", "f1_landmarks.txt")
DEF_OUT = os.path.join(ROOT, "data", "f1_cc_layout.txt")
DEF_ROUTES = os.path.join(ROOT, "data", "f1_cc_routes.txt")

# 役割: sub_L/sub_R = サブ拠点（左右）/ relay_T/relay_B/relay_M = 中継（上/下/中央）
PLANS = {
    # 🔴 既定（5 基 = docs/78 §4.18）: サブ = 内側の小塔ペア #6/#8（中央レーンの上・鏡映差 0.5m・見える 39%・21px）
    #     中継 = 北 #24（上レーン）/ 南 #27（下レーン）/ 軸上の小塔 #3（中央レーン。中央の塔 #1 は結晶の中で見えない 0/216）
    "default": [(6, "sub_L"), (8, "sub_R"), (24, "relay_T"), (27, "relay_B"), (3, "relay_M")],
    # 案 A: サブ = 大きい塔 #19/#21（内環の上・コアの制圧域と重ならない。ただし拠点から 5s・見える 14%・12px）
    "A": [(19, "sub_L"), (21, "sub_R"), (24, "relay_T"), (27, "relay_B"), (3, "relay_M")],
    # 案 B: サブを対角の大塔 2 組（各チーム 2）+ 中継 北・南 = 6 基
    "B": [(19, "sub_L1"), (21, "sub_R1"), (23, "sub_L2"), (25, "sub_R2"), (24, "relay_T"), (27, "relay_B")],
    # 案 C: 既定から中央の中継を除く 4 基（中央レーンの中継 = コアそのものと読む。主要拠点 1+2+2+2 = 7 が設計図の「7」と合う）
    "C": [(6, "sub_L"), (8, "sub_R"), (24, "relay_T"), (27, "relay_B")],
    # 案 D: サブ = 軸の真上の左右 #5/#7（設計図の「左右」に最も近い。鏡映差 1.2m = 頂上から 0.6m ずれる）
    "D": [(5, "sub_L"), (7, "sub_R"), (24, "relay_T"), (27, "relay_B"), (3, "relay_M")],
}
PAIR_ROLES = [("sub_L", "sub_R"), ("sub_L1", "sub_R1"), ("sub_L2", "sub_R2")]


def read_registry(path):
    rows = {}
    with io.open(path, encoding="utf-8") as fh:
        for l in fh:
            l = l.strip()
            if not l or l.startswith("#"):
                continue
            f = l.split("|")
            if len(f) < 10:
                continue
            rows[int(f[0])] = dict(id=int(f[0]), kind=f[1], x=float(f[2]), y=float(f[3]), top=float(f[4]),
                                   base=float(f[5]), foot=float(f[6]), mx=f[7], my=f[8], note=f[9])
    return rows


def load_mesh(glb, S):
    g, blob = read_glb(glb)
    P, F = collect(g, blob)
    V = np.stack([P[:, 0], P[:, 2], P[:, 1]], 1) * S   # UE (X, Y, Z) [m]
    return V, F


def slice_raster(V, F, cell, half, z0, z1, floor_tol):
    """帯に掛かる面 = 障害（帯へ切り詰めた多角形の bbox を塗る）/ |z| ≤ floor_tol の面 = 床（セル中心の内外判定）。"""
    nc = int(2 * half / cell)
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    Z = np.stack([A[:, 2], B[:, 2], C[:, 2]], 1)
    zmin, zmax = Z.min(1), Z.max(1)
    obs = np.zeros((nc, nc), bool)
    idx = np.nonzero((zmax > z0) & (zmin < z1))[0]
    for t in idx:
        pts = [A[t], B[t], C[t]]
        for plane, sign in ((z0, 1.0), (z1, -1.0)):
            out = []
            for i in range(len(pts)):
                p, q = pts[i], pts[(i + 1) % len(pts)]
                dp, dq = sign * (p[2] - plane), sign * (q[2] - plane)
                if dp >= 0:
                    out.append(p)
                if (dp >= 0) != (dq >= 0):
                    out.append(p + (q - p) * (dp / (dp - dq)))
            pts = out
            if not pts:
                break
        if not pts:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        i0, i1 = int((min(xs) + half) // cell), int((max(xs) + half) // cell)
        j0, j1 = int((min(ys) + half) // cell), int((max(ys) + half) // cell)
        if i1 < 0 or j1 < 0 or i0 >= nc or j0 >= nc:
            continue
        obs[max(i0, 0):min(i1, nc - 1) + 1, max(j0, 0):min(j1, nc - 1) + 1] = True
    # 床
    floor = np.zeros((nc, nc), bool)
    fl = np.nonzero((np.abs(zmax) <= floor_tol) & (np.abs(zmin) <= floor_tol))[0]
    xs = np.stack([A[fl, 0], B[fl, 0], C[fl, 0]], 1)
    ys = np.stack([A[fl, 1], B[fl, 1], C[fl, 1]], 1)
    bx0, bx1, by0, by1 = xs.min(1), xs.max(1), ys.min(1), ys.max(1)
    big = (bx1 - bx0 > cell) | (by1 - by0 > cell)
    sm = ~big
    for ax, ay in ((xs[sm].mean(1), ys[sm].mean(1)), (xs[sm][:, 0], ys[sm][:, 0]),
                   (xs[sm][:, 1], ys[sm][:, 1]), (xs[sm][:, 2], ys[sm][:, 2])):
        iu = np.floor((ax + half) / cell).astype(int)
        iv = np.floor((ay + half) / cell).astype(int)
        m = (iu >= 0) & (iu < nc) & (iv >= 0) & (iv < nc)
        floor[iu[m], iv[m]] = True
    for k in np.nonzero(big)[0]:
        x0, y0, x1, y1, x2, y2 = xs[k, 0], ys[k, 0], xs[k, 1], ys[k, 1], xs[k, 2], ys[k, 2]
        i0, i1 = max(0, int((bx0[k] + half) // cell)), min(nc - 1, int((bx1[k] + half) // cell))
        j0, j1 = max(0, int((by0[k] + half) // cell)), min(nc - 1, int((by1[k] + half) // cell))
        if i1 < i0 or j1 < j0:
            continue
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
        px = (ii + 0.5) * cell - half
        py = (jj + 0.5) * cell - half
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12:
            continue
        l0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / d
        l1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / d
        l2 = 1 - l0 - l1
        ins = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
        floor[ii[ins], jj[ins]] = True
    return obs, floor, len(idx), nc


def dilate(mask, rad_cells):
    if rad_cells <= 0:
        return mask.copy()
    out = mask.copy()
    n = int(math.ceil(rad_cells))
    H, W = mask.shape
    for dx in range(-n, n + 1):
        for dy in range(-n, n + 1):
            if dx * dx + dy * dy > rad_cells * rad_cells or (dx == 0 and dy == 0):
                continue
            src = mask[max(0, -dx):H - max(0, dx), max(0, -dy):W - max(0, dy)]
            out[max(0, dx):H - max(0, -dx), max(0, dy):W - max(0, -dy)] |= src
    return out


def components(free):
    nc = free.shape[0]
    labels = np.full(free.shape, -1, dtype=np.int32)
    sizes = []
    c = 0
    for i in range(nc):
        for j in range(nc):
            if free[i, j] and labels[i, j] < 0:
                st = [(i, j)]
                labels[i, j] = c
                n = 0
                while st:
                    x, y = st.pop()
                    n += 1
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        u, v = x + dx, y + dy
                        if 0 <= u < nc and 0 <= v < nc and free[u, v] and labels[u, v] < 0:
                            labels[u, v] = c
                            st.append((u, v))
                sizes.append(n)
                c += 1
    return labels, sizes


def dijkstra(free, src):
    nc = free.shape[0]
    dist = np.full((nc, nc), np.inf)
    prev = -np.ones((nc, nc, 2), dtype=np.int32)
    si, sj = src
    dist[si, sj] = 0.0
    pq = [(0.0, si, sj)]
    s2 = math.sqrt(2)
    nb = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, s2), (-1, 1, s2), (1, -1, s2), (1, 1, s2)]
    while pq:
        d, i, j = heapq.heappop(pq)
        if d > dist[i, j]:
            continue
        for di, dj, w in nb:
            a, b = i + di, j + dj
            if a < 0 or b < 0 or a >= nc or b >= nc or not free[a, b]:
                continue
            if w > 1.0 and not (free[i + di, j] and free[i, j + dj]):
                continue
            nd = d + w
            if nd < dist[a, b]:
                dist[a, b] = nd
                prev[a, b] = (i, j)
                heapq.heappush(pq, (nd, a, b))
    return dist, prev


def backtrack(prev, dst):
    path = []
    i, j = dst
    while i >= 0:
        path.append((int(i), int(j)))
        i, j = prev[i, j]
    return path[::-1]


def simplify(points, free, cell, half):
    """点列の間引き: 2 点を結ぶ直線が走れるセルだけを通るなら途中を落とす（実機リグの経由点を少なく）。"""
    def clear(a, b):
        n = int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) / (cell * 0.5)) + 1
        for k in range(n + 1):
            t = k / n
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            if not free[int((x + half) // cell), int((y + half) // cell)]:
                return False
        return True
    out = [points[0]]
    k = 0
    while k < len(points) - 1:
        m = len(points) - 1
        while m > k + 1 and not clear(points[k], points[m]):
            m -= 1
        out.append(points[m])
        k = m
    return out


def poly_len(pts):
    return sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))


def fit_axis(obs, cell, half, rmax):
    """障害マスクの鏡映 XOR が最小になる軸（X0 / Y0）を 0.5 セル刻みで探す（中心は世界原点と仮定しない）。"""
    nc = obs.shape[0]
    cc = (np.arange(nc) + 0.5) * cell - half
    CU, CV = np.meshgrid(cc, cc, indexing="ij")
    disc = np.hypot(CU, CV) <= rmax
    rows_x, rows_y = [], []
    for k in range(-16, 17):
        c0 = k * 0.5 * cell
        idx = np.rint((2 * c0 - cc + half) / cell - 0.5).astype(int)
        v = (idx >= 0) & (idx < nc)
        rows_x.append((c0, int(((obs[v, :] ^ obs[idx[v], :]) & disc[v, :]).sum())))
        rows_y.append((c0, int(((obs[:, v] ^ obs[:, idx[v]]) & disc[:, v]).sum())))
    bx = min(rows_x, key=lambda r: r[1])
    by = min(rows_y, key=lambda r: r[1])
    return bx, by, dict(rows_x)[0.0], dict(rows_y)[0.0]


def pair_axis(reg):
    """尖塔の鏡映ペアの中点（登録簿の鏡映列 = 独立なもう 1 本の計器）。"""
    mids_x, mids_y = [], []
    for s in reg.values():
        if s["mx"] not in ("—", "") and int(s["mx"]) > s["id"]:
            mids_x.append((s["x"] + reg[int(s["mx"])]["x"]) / 2)
        if s["my"] not in ("—", "") and int(s["my"]) > s["id"]:
            mids_y.append((s["y"] + reg[int(s["my"])]["y"]) / 2)
    return mids_x, mids_y


def ring_openings(free, cell, half, r0, r1, cx, cy, step=2.0):
    """角度ごとに r0→r1 を歩いて全部走れるなら開口。連続区間（開始角・幅）を返す（中心 = 対称軸）。"""
    nc = free.shape[0]
    ok = []
    n = int(360 / step)
    for k in range(n):
        th = math.radians(k * step)
        good = True
        r = r0
        while r <= r1:
            i = int((cx + r * math.cos(th) + half) // cell)
            j = int((cy + r * math.sin(th) + half) // cell)
            if i < 0 or j < 0 or i >= nc or j >= nc or not free[i, j]:
                good = False
                break
            r += cell * 0.5
        ok.append(good)
    if all(ok):
        return [(0.0, 360.0)], sum(ok)
    if not any(ok):
        return [], 0
    k0 = next(k for k in range(n) if not ok[k])
    runs = []
    start = None
    for t in range(n + 1):
        k = (k0 + t) % n
        if ok[k] and start is None:
            start = t
        elif not ok[k] and start is not None:
            runs.append(((k0 + start) * step % 360, (t - start) * step))
            start = None
    runs.sort()
    return runs, sum(ok)


def ray_census(V, F, r0, r1, z, cx=0.0, cy=0.0):
    """水平レイを両面で撃つ。面なしの本数 / 片面（表だけ止まる）で素通りする本数 = UE [F1-ROUTE] の予言。"""
    Fz = V[F][:, :, 2]
    m = (Fz.min(1) <= z) & (Fz.max(1) >= z)
    a, b, c = V[F[m, 0]], V[F[m, 1]], V[F[m, 2]]
    # 法線: glTF は右手系 CCW。UE 軸（x, z, y）へ写すと左手系になるので外積の符号を反転して表を出す
    n = -np.cross(b - a, c - a)
    e1, e2 = b - a, c - a
    both_open, one_open = [], []
    for deg in range(0, 360, 2):
        th = math.radians(deg)
        d = np.array([math.cos(th), math.sin(th), 0.0])
        o = np.array([cx + r0 * math.cos(th), cy + r0 * math.sin(th), z])
        h = np.cross(np.broadcast_to(d, e2.shape), e2)
        det = (e1 * h).sum(1)
        good = np.abs(det) > 1e-9
        f = np.zeros_like(det)
        f[good] = 1.0 / det[good]
        s = o - a
        u = f * (s * h).sum(1)
        q = np.cross(s, e1)
        v = f * (np.broadcast_to(d, q.shape) * q).sum(1)
        t = f * (e2 * q).sum(1)
        hit = good & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 1e-4) & (t <= r1 - r0)
        if not hit.any():
            both_open.append(deg)
        if not ((n[hit] * d).sum(1) < 0).any():
            one_open.append(deg)
    return both_open, one_open


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glb", default=DEF_GLB)
    ap.add_argument("--registry", default=DEF_REG)
    ap.add_argument("--out", default=DEF_OUT)
    ap.add_argument("--routes", default=DEF_ROUTES)
    ap.add_argument("--png", default="")
    ap.add_argument("--plan", default="default", choices=sorted(PLANS))
    ap.add_argument("--scale", type=float, default=DEF_SCALE)
    ap.add_argument("--cell", type=float, default=1.0)
    ap.add_argument("--half", type=float, default=285.0)
    ap.add_argument("--z0", type=float, default=0.3, help="機体の高さ帯の下端 [m]（床 z=0 の面を障害にしない）")
    ap.add_argument("--z1", type=float, default=2.2, help="機体の高さ帯の上端 [m]")
    ap.add_argument("--floor-tol", type=float, default=0.3)
    ap.add_argument("--radius", type=float, default=1.17, help="機体半径 [m]（実機の SweepRadiusM / 障害をこの分太らせる）")
    ap.add_argument("--route-margin", type=float, default=0.7, help="経路の余裕 [m]（追従は経由点を 1.5m で切り替えるので角を擦らない幅）")
    ap.add_argument("--actors", default=os.path.join(ROOT, "data", "f1_actor_census.txt"), help="UE が書いた配置物の当たり（無ければ 🔴 と出して glb だけで数える）")
    ap.add_argument("--base-d", type=float, default=140.0, help="対称軸の中心から拠点 A/B までの距離 [m]")
    ap.add_argument("--vmax", type=float, default=10.3, help="到達時間の分母 [m/s]（実機 [EVOFLAT] v_max）")
    ap.add_argument("--blueprint-m", type=float, default=1200.0)
    ap.add_argument("--los", default=os.path.join(ROOT, "data", "f1_tower_los.txt"), help="UE が書いた全尖塔の見通し（xgear.F1TowerLOS 1）")
    ap.add_argument("--rays", action="store_true")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    reg = read_registry(a.registry)
    V, F = load_mesh(a.glb, a.scale)
    obs, floor, n_band, nc = slice_raster(V, F, a.cell, a.half, a.z0, a.z1, a.floor_tol)
    cc = (np.arange(nc) + 0.5) * a.cell - a.half
    CU, CV = np.meshgrid(cc, cc, indexing="ij")
    # 配置物（glb に無い当たり = 管轄の杭など）を障害に足す。UE が書いた census を読む（推測で足さない）
    n_act = 0
    kinds = {}
    if os.path.exists(a.actors):
        with io.open(a.actors, encoding="utf-8-sig") as fh:
            for l in fh:
                l = l.strip()
                if not l or l.startswith("#"):
                    continue
                f = l.split("|")
                x, y, z, ex, ey, ez = [float(v) for v in f[1:7]]
                if z + ez <= a.z0 or z - ez >= a.z1:
                    continue
                i0, i1 = int((x - ex + a.half) // a.cell), int((x + ex + a.half) // a.cell)
                j0, j1 = int((y - ey + a.half) // a.cell), int((y + ey + a.half) // a.cell)
                if i1 < 0 or j1 < 0 or i0 >= nc or j0 >= nc:
                    continue
                obs[max(i0, 0):min(i1, nc - 1) + 1, max(j0, 0):min(j1, nc - 1) + 1] = True
                n_act += 1
                k = "_".join(f[0].split("_")[:2])
                kinds[k] = kinds.get(k, 0) + 1
    else:
        print("  🔴 配置物の census が無い: %s → glb だけで数える（実機と食い違う）" % a.actors)
    fat = dilate(obs, a.radius / a.cell)
    free = floor & ~fat
    free_route = floor & ~dilate(obs, (a.radius + a.route_margin) / a.cell)
    print("  配置物の当たり（帯に掛かるもの）%d 個: %s" % (n_act, " / ".join("%s %d" % kv for kv in sorted(kinds.items())) or "なし"))
    print("[F1-CC] %s ｜ tris %s ｜ 格子 %.0fm ｜ 機体の帯 z %.1f–%.1fm（掛かる面 %s）｜ 床セル %s ｜ 障害セル %s ｜ 走れるセル %s（機体半径 %.1fm ぶん太らせた）"
          % (os.path.relpath(a.glb, ROOT), format(len(F), ","), a.cell, a.z0, a.z1, format(n_band, ","), format(int(floor.sum()), ","),
             format(int(obs.sum()), ","), format(int(free.sum()), ","), a.radius))
    # ---- ① 対称軸 ----
    bx, by, at0x, at0y = fit_axis(obs, a.cell, a.half, 176.0)
    mx, my = pair_axis(reg)
    cx, cy = bx[0], by[0]
    # Y の対は軸 Y0 に対して組み直す（登録簿の鏡映 Y 列は世界原点で探した対なので 3 組しか無く、中点も偏る）
    my = []
    for s1 in reg.values():
        for s2 in reg.values():
            if s1["y"] > cy and s2["y"] < cy and abs(s1["x"] - s2["x"]) <= 3.0 and abs((s1["y"] - cy) + (s2["y"] - cy)) <= 3.0:
                my.append((s1["y"] + s2["y"]) / 2)
    print("  ① 対称軸: 断面マスクの鏡映 XOR 最小 **X0=%.1f**（%s セル / 世界原点 X=0 では %s）・**Y0=%.1f**（%s セル / Y=0 では %s）"
          " ｜ 独立の計器 = 尖塔ペアの中点 X 中央値 %.2f（%d 組）・Y 中央値 %.2f（%d 組）"
          % (cx, format(bx[1], ","), format(at0x, ","), cy, format(by[1], ","), format(at0y, ","),
             float(np.median(mx)) if mx else float("nan"), len(mx), float(np.median(my)) if my else float("nan"), len(my)))
    # ---- ② 連結性・環の開口 ----
    labels, sizes = components(free)
    ss = sorted(sizes, reverse=True)
    main_id = int(np.argmax(sizes))
    print("  ② 連結成分 %d（大きい順 %s …）= 最大の成分が走れるセルの **%.1f%%**"
          % (len(ss), " / ".join(format(x, ",") for x in ss[:6]), 100.0 * ss[0] / max(1, sum(ss))))
    CR = np.hypot(CU - cx, CV - cy)
    th_all = np.degrees(np.arctan2(CV - cy, CU - cx)) % 360
    inner, outer = (84.0, 98.0), (156.0, 176.0)
    runs_in, n_in = ring_openings(free, a.cell, a.half, inner[0], inner[1], cx, cy)
    runs_out, n_out = ring_openings(free, a.cell, a.half, outer[0], outer[1], cx, cy)
    print("  ② 内環 r %.0f–%.0f（軸中心）: 床あり・帯が空いている **%d/180 本**・アーチ %d 本: %s"
          % (inner[0], inner[1], n_in, len(runs_in), " ".join("%.0f°(幅%.0f°≈%.0fm)" % ((s + w / 2) % 360, w, math.radians(w) * 91) for s, w in runs_in)))
    print("  ② 外環 r %.0f–%.0f（軸中心）: %d/180 本・開口 %d 本: %s"
          % (outer[0], outer[1], n_out, len(runs_out), " ".join("%.0f°(幅%.0f°)" % ((s + w / 2) % 360, w) for s, w in runs_out)))
    road = free & (CR >= 102.0) & (CR <= 156.0)
    lab2, sz2 = components(road)
    ss2 = sorted(sz2, reverse=True)
    sect = []
    for a0 in range(0, 360, 45):
        m = road & (th_all >= a0) & (th_all < a0 + 45)
        ids, cnt = np.unique(lab2[m], return_counts=True)
        sect.append("%d°:c%d" % (a0, ids[np.argmax(cnt)]) if len(ids) else "%d°:—" % a0)
    print("  ② 環状路 r 102–156（内側を塞ぐ）: 連結成分 %d（大きい順 %s）｜ 扇形→成分: %s"
          % (len(ss2), " / ".join(format(x, ",") for x in ss2[:8]), " ".join(sect)))
    print("  ② スポーク（機体の帯の断面・放射線に垂直 ±25m・軸中心）:")
    for th in range(0, 360, 45):
        t = math.radians(th)
        row = []
        for r in (110.0, 125.0, 140.0):
            ivs = []
            cur = None
            for pp in np.arange(-25.0, 25.5, 1.0):
                x = cx + r * math.cos(t) - pp * math.sin(t)
                y = cy + r * math.sin(t) + pp * math.cos(t)
                if obs[int((x + a.half) // a.cell), int((y + a.half) // a.cell)]:
                    cur = [pp, pp] if cur is None else [cur[0], pp]
                elif cur:
                    ivs.append(tuple(cur))
                    cur = None
            if cur:
                ivs.append(tuple(cur))
            row.append("r%.0f %s" % (r, ",".join("[%+.0f..%+.0f]" % iv for iv in ivs) if ivs else "空き"))
        print("     %3d°: %s" % (th, " ｜ ".join(row)))
    # ---- ⑥ レイの予言 ----
    if a.rays:
        for nm, (r0, r1) in (("内環", (80.0, 108.0)), ("外環", (150.0, 180.0))):
            both, one = ray_census(V, F, r0, r1, 0.6)
            print("  ⑥ レイ %s r %.0f→%.0f z=0.6m（世界原点中心 = UE の [F1-ROUTE] と同じ撃ち方）: 面なし **%d/180** ｜ 片面で素通り（UE の予言）**%d/180**"
                  % (nm, r0, r1, len(both), len(one)))

    # ---- ③ 拠点と最短路 ----
    def cell_of(x, y):
        return int((x + a.half) // a.cell), int((y + a.half) // a.cell)
    base = None
    # 🔴 軸上は東西スポーク（土手）なので、拠点は北側に置く（設計判断。候補の順 = 北側の近い順 → 無ければ南側）
    for off in sorted(np.arange(-30.0, 30.5, 1.0), key=lambda v: (v <= 0, abs(v))):
        pa = (cx - a.base_d, cy + off)
        pb = (cx + a.base_d, cy + off)
        ia, ib = cell_of(*pa), cell_of(*pb)
        if free_route[ia] and free_route[ib] and labels[ia] == main_id and labels[ib] == main_id:
            base = (off, ia, ib, pa, pb)
            break
    if base is None:
        print("  🔴 拠点 A/B の鏡映位置に走れるセルが無い（--base-d を変える）")
        return 1
    off, A_, B_, pa, pb = base
    distA, prevA = dijkstra(free_route, A_)
    distB, prevB = dijkstra(free_route, B_)
    dAB = float(distA[B_] * a.cell)
    print("  ③ 拠点 A (%.1f, %.1f) / B (%.1f, %.1f)（軸の両端・Y0 から %+.0fm）｜ A→B 最短 %.0fm ｜ A から届く走れるセル %s / %s（%.1f%%）"
          % (pa[0], pa[1], pb[0], pb[1], off, dAB, format(int(np.isfinite(distA).sum()), ","), format(int(free.sum()), ","),
             100.0 * np.isfinite(distA).sum() / max(1, free.sum())))

    # ---- ④ 案 ----
    plan = PLANS[a.plan]
    place = {}
    for sid, role in plan:
        s = reg[sid]
        partner = None
        for pl, pr in PAIR_ROLES:
            if role == pl:
                partner = next(i for i, r in plan if r == pr)
            elif role == pr:
                partner = next(i for i, r in plan if r == pl)
        if partner is not None:
            p = reg[partner]
            dx = (abs(s["x"] - cx) + abs(p["x"] - cx)) / 2
            px = cx - dx if s["x"] < cx else cx + dx
            py = (s["y"] + p["y"]) / 2
            pz = max(s["top"], p["top"])   # ペアは同じ高さ（座標差 0）。低い方の塔の頂上とは差が出る = 表に書く
        else:
            # 🔴 単独の塔は**自分の頂上**に置く（鋭い頂上から外すと脇に浮く。1 基なので鏡映の差は生じない）
            px, py, pz = s["x"], s["y"], s["top"]
        place[sid] = dict(role=role, px=px, py=py, pz=pz, partner=partner)

    def reach_of(sid):
        s = reg[sid]
        rad = s["foot"] / 2 + 6.0
        n = int(math.ceil(rad / a.cell))
        i0, j0 = cell_of(s["x"], s["y"])
        best = {}
        for name, dist in (("A", distA), ("B", distB)):
            bd, bc = float("inf"), None
            for i in range(max(0, i0 - n), min(nc, i0 + n + 1)):
                for j in range(max(0, j0 - n), min(nc, j0 + n + 1)):
                    if free_route[i, j] and math.hypot(cc[i] - s["x"], cc[j] - s["y"]) <= rad and dist[i, j] < bd:
                        bd, bc = dist[i, j], (i, j)
            best[name] = (bd * a.cell, bc)
        return best
    reach = {sid: reach_of(sid) for sid, _ in plan}
    print("  ④ 案 %s（%d 基）: 配置（ペアは軸 X0=%.1f に対して鏡映・同じ高さ / 単独は自分の頂上）" % (a.plan, len(plan), cx))
    print("     %-8s %3s %-7s %8s %8s %6s %6s %7s %7s %7s %s"
          % ("役割", "id", "種別", "配置X", "配置Y", "頂上", "ずれ", "軸からr", "A道", "B道", "鏡映（軸に対する元の差）"))
    for sid, role in plan:
        s, p, rc = reg[sid], place[sid], reach[sid]
        off_top = math.hypot(p["px"] - s["x"], p["py"] - s["y"])
        rr = math.hypot(p["px"] - cx, p["py"] - cy)
        if p["partner"]:
            q = reg[p["partner"]]
            md = math.hypot(abs(q["x"] - cx) - abs(s["x"] - cx), q["y"] - s["y"])
            mir = "#%d Δ%.1fm・頂上差 %.1fm" % (p["partner"], md, abs(q["top"] - s["top"]))
        else:
            mir = "単独（軸からのずれ %.2fm）" % abs(s["x"] - cx)
        print("     %-8s %3d %-7s %8.2f %8.2f %6.1f %6.1f %7.1f %7.0f %7.0f %s"
              % (role, sid, s["kind"], p["px"], p["py"], s["top"], off_top, rr, rc["A"][0], rc["B"][0], mir))
    # 配置物（結晶など）に RELIC が埋まらないか = 尖塔の頂上がバウンズの中に入るものを名指しする
    if os.path.exists(a.actors):
        boxes = []
        with io.open(a.actors, encoding="utf-8-sig") as fh:
            for l in fh:
                if l.startswith("#") or "|" not in l:
                    continue
                f = l.strip().split("|")
                if f[0].startswith(("F1_BND", "F1_Wall", "F1_DECK")):
                    continue
                boxes.append((f[0], [float(v) for v in f[1:7]]))
        for sid, role in plan:
            s = reg[sid]
            for nm, (x, y, z, ex, ey, ez) in boxes:
                if abs(place[sid]["px"] - x) <= ex and abs(place[sid]["py"] - y) <= ey and z - ez <= place[sid]["pz"] + 1.6 and place[sid]["pz"] <= z + ez:
                    print("  ⚠ %s #%d の頂上（%.1fm）が %s のバウンズ内（中心 (%.1f,%.1f) 半径 %.0f×%.0f・z %.1f–%.1f）= 埋まっている可能性 → 実写で確かめる"
                          % (role, sid, place[sid]["pz"], nm, x, y, ex, ey, z - ez, z + ez))
    print("  ④ 到達時間の公平性（道のり ÷ %.1f m/s・±5%% が条件）:" % a.vmax)
    left_roles = [pl for pl, _ in PAIR_ROLES]
    for sid, role in plan:
        p, rc = place[sid], reach[sid]
        if p["partner"] and role in left_roles:
            rp = reach[p["partner"]]
            t1, t2 = rc["A"][0] / a.vmax, rp["B"][0] / a.vmax
            lab = "%s/%s: A→#%d %.1fs ｜ B→#%d %.1fs" % (role, place[p["partner"]]["role"], sid, t1, p["partner"], t2)
        elif p["partner"]:
            continue
        else:
            t1, t2 = rc["A"][0] / a.vmax, rc["B"][0] / a.vmax
            lab = "%s: A→#%d %.1fs ｜ B→#%d %.1fs" % (role, sid, t1, sid, t2)
        diff = abs(t1 - t2) / max(1e-6, (t1 + t2) / 2) * 100
        print("     %s ｜ 差 %.1f%% %s" % (lab, diff, "✅" if diff <= 5 else "🔴"))

    # ---- レーン ----
    def to_xy(path):
        return [(float(cc[i]), float(cc[j])) for i, j in path]
    lanes = [("center", simplify(to_xy(backtrack(prevA, B_)), free_route, a.cell, a.half))]
    for sid, role in plan:
        if role in ("relay_T", "relay_B"):
            # 🔴 中継に触れる点から B へ**引き直す**（A 側と B 側を直線で繋ぐと、南北の短い壁を横切る = v199 実機で止まった）
            touch = reach[sid]["A"][1]
            pa1 = to_xy(backtrack(prevA, touch))
            _, prevT = dijkstra(free_route, touch)
            pb1 = to_xy(backtrack(prevT, B_))
            lanes.append(("top" if role == "relay_T" else "bottom",
                          simplify(pa1, free_route, a.cell, a.half) + simplify(pb1, free_route, a.cell, a.half)[1:]))
    txt = []
    for nm, pts in lanes:
        L = poly_len(pts)
        rmin = 1e9
        for k in range(len(pts) - 1):
            n = int(math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1])) + 1
            for t in range(n + 1):
                x = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * t / n
                y = pts[k][1] + (pts[k + 1][1] - pts[k][1]) * t / n
                rmin = min(rmin, math.hypot(x - cx, y - cy))
        txt.append("%s %.0fm = %.0fs（経由点 %d・軸への最接近 r %.0f）" % ({"center": "中央", "top": "上", "bottom": "下"}[nm], L, L / a.vmax, len(pts), rmin))
    print("  ③ レーン（A→B）: " + " / ".join(txt) + " ｜ 設計図 中央 600m / 上下 700m")
    # ---- 鏡映ペアの比較（サブ拠点の候補 = 全部出す）----
    def lane_dist(x, y, pts):
        best = 1e9
        for k in range(len(pts) - 1):
            ax, ay = pts[k]
            bx_, by_ = pts[k + 1]
            dx_, dy_ = bx_ - ax, by_ - ay
            t = max(0.0, min(1.0, ((x - ax) * dx_ + (y - ay) * dy_) / max(1e-6, dx_ * dx_ + dy_ * dy_)))
            best = min(best, math.hypot(x - (ax + dx_ * t), y - (ay + dy_ * t)))
        return best
    pairs = []
    ids = sorted(reg)
    for i1 in ids:
        s1 = reg[i1]
        if s1["x"] >= cx:
            continue
        for i2 in ids:
            s2 = reg[i2]
            if s2["x"] <= cx:
                continue
            md = math.hypot((s1["x"] - cx) + (s2["x"] - cx), s1["y"] - s2["y"])
            if md <= 3.0:
                pairs.append((i1, i2, md))
    los = {}
    if os.path.exists(a.los):
        with io.open(a.los, encoding="utf-8-sig") as fh:
            for l in fh:
                if l.startswith("#") or "|" not in l:
                    continue
                f = l.strip().split("|")
                los[int(f[0])] = (int(f[1]), int(f[2]), int(f[3]), float(f[4]), float(f[5]))

    def los_txt(i):
        if i not in los:
            return "見通し未測定"
        n, c, v, med, mx = los[i]
        return "見える %3.0f%%（%d/%d）中央 %2.0fpx 最大 %2.0fpx" % (100.0 * v / max(1, n), v, n, med, mx)
    if los:
        print("  ④ 採用の見通し（UE 実トレース・床の標本 r 30〜130m × 36 方向・高さ 2m → RELIC・遮られない かつ 仰角 ≤+28.5°）:")
        for sid, role in plan:
            print("     %-8s #%-2d %s" % (role, sid, los_txt(sid)))
    print("  ⑧ 鏡映ペア（軸 X0=%.1f に対して差 ≤3m）%d 組: r = コアから / A→左 B→右 の到達 s / 差 / 3 レーンへの距離 / 製品カメラの見通し（左 / 右）" % (cx, len(pairs)))
    rows8 = []
    for i1, i2, md in pairs:
        r1, r2 = reach_of(i1), reach_of(i2)
        t1, t2 = r1["A"][0] / a.vmax, r2["B"][0] / a.vmax
        dif = abs(t1 - t2) / max(1e-6, (t1 + t2) / 2) * 100
        s1, s2 = reg[i1], reg[i2]
        rr = (math.hypot(s1["x"] - cx, s1["y"] - cy) + math.hypot(s2["x"] - cx, s2["y"] - cy)) / 2
        ld = " ".join("%s %.0f" % ({"center": "中", "top": "上", "bottom": "下"}[nm], lane_dist(s1["x"], s1["y"], pts)) for nm, pts in lanes)
        top = max(s1["top"], s2["top"])
        dv = (top + 1.0) / math.tan(math.radians(28.5))
        rows8.append((rr, "     #%-2d/#%-2d %-7s Δ%.1fm 頂上 %.1f/%.1f r %5.1f ｜ %5.1fs / %5.1fs 差 %5.1f%% %s ｜ %s ｜ 左 %s ／ 右 %s"
                      % (i1, i2, s1["kind"], md, s1["top"], s2["top"], rr, t1, t2, dif, "✅" if dif <= 5 else "🔴", ld, los_txt(i1), los_txt(i2))))
    for _, l8 in sorted(rows8):
        print(l8)
    main_mask = labels == main_id
    xs = np.nonzero(main_mask.any(axis=1))[0]
    ys = np.nonzero(main_mask.any(axis=0))[0]
    deck_w = (xs.max() - xs.min() + 1) * a.cell
    deck_h = (ys.max() - ys.min() + 1) * a.cell
    # コアから外環の内面まで（放射線ごとに、走れるセルが尽きる半径）/ 内環の支柱の内面まで（r 60 以遠で最初の障害）
    wall_out, wall_in = [], []
    for deg in range(0, 360, 2):
        th = math.radians(deg)
        last_free = 0.0
        first_obs = None
        r = 20.0
        while r < 230.0:
            i, j = cell_of(cx + r * math.cos(th), cy + r * math.sin(th))
            if main_mask[i, j]:
                last_free = r
            if first_obs is None and r >= 60.0 and obs[i, j]:
                first_obs = r
            r += 0.5
        wall_out.append(last_free)
        if first_obs is not None and first_obs <= 110.0:
            wall_in.append(first_obs)
    print("  ⑦ F-1 の実寸: 走れる場所の幅 **%.0fm** × 奥行き **%.0fm** ｜ コア → 外環の内面 中央値 **%.0fm**（%.0f〜%.0f）｜ コア → 内環の支柱の内面 中央値 **%.0fm**（%d/180 本）｜ 設計図 %.0fm との比 幅 **%.2f**・奥行き **%.2f** ｜ レーン比（設計図 600/700m）中央 %.2f"
          % (deck_w, deck_h, float(np.median(wall_out)), min(wall_out), max(wall_out), float(np.median(wall_in)) if wall_in else -1, len(wall_in),
             a.blueprint_m, deck_w / a.blueprint_m, deck_h / a.blueprint_m, poly_len(lanes[0][1]) / 600.0))

    # 設計図 §8「主要ルート距離（拠点→コア）約 600m（中央）/ 約 700m（上下）」と同じ定義で数える
    core_cells = reach_of(1)
    core_touch = core_cells["A"][1]
    distC, _ = dijkstra(free_route, core_touch)
    d_center = core_cells["A"][0]
    rows7 = ["中央 **%.0fm**（%.1fs）= 比 %.2f" % (d_center, d_center / a.vmax, d_center / 600.0)]
    for sid, role in plan:
        if role in ("relay_T", "relay_B"):
            rc = reach[sid]
            dd = rc["A"][0] + float(distC[rc["A"][1]]) * a.cell
            rows7.append("%s（中継 #%d 経由）**%.0fm**（%.1fs）= 比 %.2f" % ("上" if role == "relay_T" else "下", sid, dd, dd / a.vmax, dd / 700.0))
    print("  ⑦ 拠点→コア（設計図 §8 の定義 / 600m・700m）: " + " ｜ ".join(rows7))

    # ---- 書く ----
    if not a.no_write:
        with io.open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# data/f1_cc_layout.txt — 🔴 v199 §3: CORE CONQUEST の盤面対応（tools/f1_cc_layout.py --plan %s が生成・手で書かない）\n" % a.plan)
            fh.write("#   役割: sub_L/sub_R = サブ拠点（左右）/ relay_T/relay_B/relay_M = 中継（上/下/中央）\n")
            fh.write("#   配置座標 = 鏡映ペアは軸 X0=%.1f に対して座標差 0・同じ高さ / 単独の塔は自分の頂上。Z = RELIC の下端を合わせる高さ。静止（回転・浮遊なし）。\n" % cx)
            fh.write("#   対称軸 (%.1f, %.1f) ｜ 拠点 A (%.1f, %.1f) / B (%.1f, %.1f) ｜ 機体の帯 z %.1f–%.1fm の断面で連結（最大成分 %.1f%%）\n"
                     % (cx, cy, pa[0], pa[1], pb[0], pb[1], a.z0, a.z1, 100.0 * ss[0] / max(1, sum(ss))))
            fh.write("#   🔴 件数はべた書きしない。tools/f1_landmarks.py --layout がこの id を登録簿の採用列（1）に写し、読む側は採用行を数える。\n")
            fh.write("# id|役割|配置X_m|配置Y_m|配置Z_m|註\n")
            for sid, role in plan:
                p = place[sid]
                fh.write("%d|%s|%.2f|%.2f|%.2f|頂上(%.1f,%.1f,%.1f) ずれ %.1fm\n"
                         % (sid, role, p["px"], p["py"], p["pz"], reg[sid]["x"], reg[sid]["y"], reg[sid]["top"],
                            math.hypot(p["px"] - reg[sid]["x"], p["py"] - reg[sid]["y"])))
        # 実機リグの経路: レーン × 往復（pass）/ アーチ（pass）/ 支柱（stop = 陰性対照）
        with io.open(a.routes, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# data/f1_cc_routes.txt — 🔴 v199 §3: 実機リグ xgear.F1RouteWalk が走る経路（tools/f1_cc_layout.py が生成）\n")
            fh.write("#   名前|期待（pass = 最後まで走れる / stop = 途中で止まる = 陰性対照）|X,Y;X,Y;…（m）\n")
            fh.write("axis|%.1f|%.1f\n" % (cx, cy))
            for nm, pts in lanes:
                fh.write("lane_%s_AB|pass|%s\n" % (nm, ";".join("%.1f,%.1f" % q for q in pts)))
                fh.write("lane_%s_BA|pass|%s\n" % (nm, ";".join("%.1f,%.1f" % q for q in pts[::-1])))
            def seg(deg, r0, r1):
                th = math.radians(deg)
                return (cx + r0 * math.cos(th), cy + r0 * math.sin(th)), (cx + r1 * math.cos(th), cy + r1 * math.sin(th))

            def seg_free(p0, p1, mask):
                n = int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) * 2) + 1
                return all(mask[cell_of(p0[0] + (p1[0] - p0[0]) * k / n, p0[1] + (p1[1] - p0[1]) * k / n)] for k in range(n + 1))
            n_arch_line = 0
            for s0, w in runs_in:
                mid = (s0 + w / 2) % 360
                p0, p1 = seg(mid, 78, 106)
                if seg_free(p0, p1, free):
                    n_arch_line += 1
                    fh.write("arch_%03d_out|pass|%.1f,%.1f;%.1f,%.1f\n" % (mid, p0[0], p0[1], p1[0], p1[1]))
                    fh.write("arch_%03d_in|pass|%.1f,%.1f;%.1f,%.1f\n" % (mid, p1[0], p1[1], p0[0], p0[1]))
            # 陰性対照 = 出発点が走れて、途中に面があり、最初の面が「表」の線（実機は止まるはず）/ 裏だけの線（片面ですり抜けるはず）
            zt = (0.15 + a.radius)
            cand_f, cand_b = [], []
            V_f = V[F][:, :, 2]
            mk = (V_f.min(1) <= zt) & (V_f.max(1) >= zt)
            ta, tb, tc = V[F[mk, 0]], V[F[mk, 1]], V[F[mk, 2]]
            tn = -np.cross(tb - ta, tc - ta)
            te1, te2 = tb - ta, tc - ta
            for deg in range(0, 360, 2):
                p0, p1 = seg(deg, 64, 108)
                if not free[cell_of(*p0)]:
                    continue
                o = np.array([p0[0], p0[1], zt])
                d = np.array([p1[0] - p0[0], p1[1] - p0[1], 0.0])
                L = float(np.linalg.norm(d))
                d = d / L
                h = np.cross(np.broadcast_to(d, te2.shape), te2)
                det = (te1 * h).sum(1)
                good = np.abs(det) > 1e-9
                ff = np.zeros_like(det)
                ff[good] = 1.0 / det[good]
                s_ = o - ta
                u = ff * (s_ * h).sum(1)
                q = np.cross(s_, te1)
                v = ff * (np.broadcast_to(d, q.shape) * q).sum(1)
                t = ff * (te2 * q).sum(1)
                hit = good & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 2.5) & (t <= L)
                if not hit.any():
                    continue
                ts_ = t[hit]
                dn = (tn[hit] * d).sum(1)
                first = int(np.argmin(ts_))
                (cand_f if dn[first] < 0 else cand_b).append((deg, float(ts_[first])))
                if dn[first] >= 0 and (dn < 0).any():
                    cand_b.pop()   # 裏の後に表がある = 片面でも止まる = すり抜け候補ではない
            def spread(c, n):
                if len(c) <= n:
                    return c
                return [c[int(i * len(c) / n)] for i in range(n)]
            for deg, _ in spread(cand_f, 4):
                p0, p1 = seg(deg, 64, 108)
                fh.write("wall_%03d_out|stop|%.1f,%.1f;%.1f,%.1f\n" % (deg, p0[0], p0[1], p1[0], p1[1]))
            for deg, _ in spread(cand_b, 3):
                p0, p1 = seg(deg, 64, 108)
                fh.write("ghost_%03d_out|pass|%.1f,%.1f;%.1f,%.1f\n" % (deg, p0[0], p0[1], p1[0], p1[1]))
            print("  ⑤ 実機の経路: アーチ %d 本（線上が全部走れる）× 往復 / 陰性対照の候補 表が先 %d 本・裏だけ %d 本（軸中心 r 64→108・z %.2fm）" % (n_arch_line, len(cand_f), len(cand_b), zt))
            # 外環の面なし方向（z=0.6m のレイが素通りする 5 本）= 盤外へ出られる穴か、実機で見る（期待なし）
            both_rim, _ = ray_census(V, F, 150.0, 180.0, 0.6)
            for deg in both_rim:
                th = math.radians(deg)
                fh.write("rim_%03d_out|probe|%.1f,%.1f;%.1f,%.1f\n" % (deg, 148 * math.cos(th), 148 * math.sin(th), 200 * math.cos(th), 200 * math.sin(th)))
        print("  書いた: %s（%d 行）/ %s" % (os.path.relpath(a.out, ROOT), len(plan), os.path.relpath(a.routes, ROOT)))
    print("  所要 %.1fs" % (time.time() - t0))

    # ---- PNG ----
    if a.png:
        from PIL import Image, ImageDraw
        img = np.zeros((nc, nc, 3), dtype=np.uint8)
        img[floor] = (58, 46, 84)      # 床（機体半径で太らせた障害の際）
        img[free] = (28, 18, 44)       # 走れる
        img[obs] = (190, 160, 235)     # 機体の帯に掛かる面（壁・支柱）
        sc = 2
        im = Image.fromarray(np.transpose(img, (1, 0, 2)), "RGB").resize((nc * sc, nc * sc), Image.NEAREST)
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
        d = ImageDraw.Draw(im)

        def to_px(x, y):
            return (x + a.half) / a.cell * sc, nc * sc - (y + a.half) / a.cell * sc
        colors = {"center": (255, 80, 80), "top": (80, 170, 255), "bottom": (80, 220, 170)}
        for nm, pts in lanes:
            d.line([to_px(*q) for q in pts], fill=colors[nm], width=2)
        for sid, s in reg.items():
            x, y = to_px(s["x"], s["y"])
            r = 2 + (s["top"] - 20) / 12
            d.ellipse([x - r, y - r, x + r, y + r], outline=(150, 150, 150))
        for sid, role in plan:
            p = place[sid]
            x, y = to_px(p["px"], p["py"])
            d.ellipse([x - 7, y - 7, x + 7, y + 7], outline=(255, 215, 0), width=2)
            d.text((x + 9, y + 4), "%s #%d" % (role, sid), fill=(255, 215, 0))
        for nm, q in (("A", pa), ("B", pb)):
            x, y = to_px(*q)
            d.rectangle([x - 6, y - 6, x + 6, y + 6], outline=(80, 200, 255), width=2)
            d.text((x + 8, y - 6), "BASE " + nm, fill=(80, 200, 255))
        d.text((8, 8), "F-1 flat / machine band z %.1f-%.1fm slice / plan %s / axis (%.1f,%.1f) / %s"
               % (a.z0, a.z1, a.plan, cx, cy, " ".join("%s %.0fm" % (nm, poly_len(p)) for nm, p in lanes)), fill=(255, 255, 255))
        os.makedirs(os.path.dirname(a.png), exist_ok=True)
        im.save(a.png)
        print("  PNG: %s" % os.path.relpath(a.png, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
