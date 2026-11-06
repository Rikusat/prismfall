# -*- coding: utf-8 -*-
"""C-2N-B: 盤面（c2n_kit.Board）の走れる面のラスタから経路を引く（C-1 / C-2N と同じ作り = n1_layout.py の写し）。
   走れる面 − 遮るもの（B.solids の足元）を 2m 縮めた面の上で、16 近傍のダイクストラ → 見通しで引き締めた折れ線。
   終点 = 制圧エリアの縁（r ≤ zone_r の最初の格子）→ 最後の区間を縁の円で切って、縁の上で終わらせる。
   z = 走れる面の式（B.decks の z の関数・重なりは高い方）を 1m おきに読む = 坂の 3D の長さを数える。
   結果はラスタと経路の指定の内容のハッシュで覚える（c2nb_routes_cache.json）= 同じ盤面なら引き直さない。"""
import hashlib
import heapq
import io
import json
import math
import os

import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(H, "c2nb_routes_cache.json")
NB = [(dx, dy, math.hypot(dx, dy)) for dy in (-2, -1, 0, 1, 2) for dx in (-2, -1, 0, 1, 2)
      if (dx, dy) != (0, 0) and not (abs(dx) == 2 and abs(dy) == 2) and not ((abs(dx) == 2 and dy == 0) or (abs(dy) == 2 and dx == 0))]


def _poly_mask(X, Y, pts):
    inside = np.zeros(X.shape, bool)
    n = len(pts)
    for i in range(n):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
        cond = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / ((y2 - y1) if y2 != y1 else 1e-12) + x1)
        inside ^= cond
    return inside


def _erode(M, rad):
    out = M.copy()
    R = int(math.ceil(rad))
    Hh, Ww = M.shape
    P = np.zeros((Hh + 2 * R, Ww + 2 * R), dtype=bool)
    P[R:R + Hh, R:R + Ww] = M
    for dy in range(-R, R + 1):
        for dx in range(-R, R + 1):
            if dx * dx + dy * dy <= rad * rad:
                out &= P[R + dy:R + dy + Hh, R + dx:R + dx + Ww]
    return out


def free_grid(B, clearance=2.0):
    """走れる面（ラスタ）− 遮るものの足元 → clearance だけ縮めた「通れる格子」"""
    R = B._R
    res = R["res"]
    X, Y = np.meshgrid(R["x0"] + (np.arange(R["nx"]) + 0.5) * res, R["y0"] + (np.arange(R["ny"]) + 0.5) * res)
    walk = R["top"] > -1e8
    block = np.zeros(walk.shape, bool)
    for s in B.solids:
        pts = s["pts"]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        i0, i1 = max(0, int((min(xs) - R["x0"]) / res) - 1), min(R["nx"], int((max(xs) - R["x0"]) / res) + 2)
        j0, j1 = max(0, int((min(ys) - R["y0"]) / res) - 1), min(R["ny"], int((max(ys) - R["y0"]) / res) + 2)
        if i0 >= i1 or j0 >= j1:
            continue
        block[j0:j1, i0:i1] |= _poly_mask(X[j0:j1, i0:i1], Y[j0:j1, i0:i1], pts)
    P = _erode(walk & ~block, clearance / res)
    return P, X, Y


def _dijkstra(P, W, src, target):
    """P = 通れる（平らな bytearray・行優先 W 列）・target = 終点の集合（平らな番号）"""
    n = len(P)
    dist = [1e18] * n
    prev = [-1] * n
    dist[src] = 0.0
    pq = [(0.0, src)]
    while pq:
        d, k = heapq.heappop(pq)
        if d > dist[k]:
            continue
        if k in target:
            path = [k]
            while k != src:
                k = prev[k]
                path.append(k)
            return d, path[::-1]
        j, i = divmod(k, W)
        for dx, dy, c in NB:
            ni, nj = i + dx, j + dy
            if ni < 0 or nj < 0 or ni >= W or nj * W + ni >= n:
                continue
            kk = nj * W + ni
            if not P[kk]:
                continue
            if abs(dx) == 2 or abs(dy) == 2:
                a1 = (j + (dy // 2 if abs(dy) == 2 else 0)) * W + (i + (dx // 2 if abs(dx) == 2 else 0))
                a2 = (j + (dy if abs(dy) == 1 else 0)) * W + (i + (dx if abs(dx) == 1 else 0))
                if not (P[a1] and P[a2]):
                    continue
            nd = d + c
            if nd < dist[kk]:
                dist[kk] = nd
                prev[kk] = k
                heapq.heappush(pq, (nd, kk))
    return None, None


def _los(P, W, a, b, step=0.25):
    (j0, i0), (j1, i1) = divmod(a, W), divmod(b, W)
    m = int(max(abs(i1 - i0), abs(j1 - j0)) / step) + 1
    for k in range(m + 1):
        t = k / m
        if not P[int(round(j0 + (j1 - j0) * t)) * W + int(round(i0 + (i1 - i0) * t))]:
            return False
    return True


def _pull(P, W, path):
    out = [path[0]]
    k = 0
    while k < len(path) - 1:
        far = k + 1
        for m in range(len(path) - 1, k, -1):
            if _los(P, W, path[k], path[m]):
                far = m
                break
        out.append(path[far])
        k = far
    return out


def z_at(B, x, y, skip=()):
    """走れる面の高さ（重なりは高い方）= ラスタと同じ規則を連続の座標で（坂の z を格子で丸めない）。skip = 除く面の名前の頭（例 ("flank",)）"""
    best = None
    for d in B.decks:
        if not d["walk"] or (skip and d["name"].startswith(tuple(skip))):
            continue
        g = d["geom"]
        if d["kind"] == "disc":
            ok = (x - g[0]) ** 2 + (y - g[1]) ** 2 <= g[2] ** 2
        elif d["kind"] == "ring":
            rr = math.hypot(x - g[0], y - g[1])
            a = (math.degrees(math.atan2(y - g[1], x - g[0])) - g[4]) % 360.0
            ok = g[2] <= rr <= g[3] and a <= (g[5] - g[4]) + 1e-6
        elif d["kind"] == "line":
            ax, ay, bx, by, w = g
            dx, dy = bx - ax, by - ay
            t = ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)
            ok = 0 <= t <= 1 and math.hypot(x - (ax + t * dx), y - (ay + t * dy)) <= w / 2
        else:
            ok = bool(_poly_mask(np.array([[x]]), np.array([[y]]), g)[0, 0])
        if ok:
            z = d["z"](x, y)
            best = z if best is None else max(best, z)
    return best


def route(B, P, start, vias, zone_r, cache=None, name=""):
    """start = (x, y)・vias = [(x, y)]（3m 以内を通る）→ 制圧エリアの縁（r ≤ zone_r）。戻り = [(x, y, z)]（1m おき）・格子の長さ"""
    R = B._R
    res, Wd = R["res"], R["nx"]
    flat = bytearray(P.astype(np.uint8).tobytes())
    xs = R["x0"] + (np.arange(R["nx"]) + 0.5) * res
    ys = R["y0"] + (np.arange(R["ny"]) + 0.5) * res
    # 🔴 覚えるのは 2D の折れ線だけ（通れる格子と指定で決まる）。z は毎回いまの面から読む（面の高さを変えても古い z を返さない）
    key = hashlib.sha1(bytes(flat) + json.dumps([R["x0"], R["y0"], res, Wd, start, vias, zone_r]).encode()).hexdigest()
    if cache is not None and key in cache and "corners" in cache[key]:
        return _densify_z(B, [tuple(p) for p in cache[key]["corners"]]), cache[key]["L2d"], True

    def idx(x, y):
        i, j = int((x - R["x0"]) / res), int((y - R["y0"]) / res)
        if flat[j * Wd + i]:
            return j * Wd + i
        jj, ii = np.nonzero(P)
        m = int(np.argmin((ii - i) ** 2 + (jj - j) ** 2))
        return int(jj[m]) * Wd + int(ii[m])

    cur = idx(*start)
    cells = []
    XX, YY = np.meshgrid(xs, ys)
    for tgt in list(vias) + ["ZONE"]:
        if tgt == "ZONE":
            m = (XX ** 2 + YY ** 2 <= zone_r ** 2) & P
        else:
            m = ((XX - tgt[0]) ** 2 + (YY - tgt[1]) ** 2 <= 9.0) & P
        jj, ii = np.nonzero(m)
        T = set((jj * Wd + ii).tolist())
        d, path = _dijkstra(flat, Wd, cur, T)
        if path is None:
            raise SystemExit("🔴 経路なし: %s → %s" % (name, tgt))
        pp = _pull(flat, Wd, path)
        cells += pp if not cells else pp[1:]
        cur = path[-1]
    pts = [(float(xs[k % Wd]), float(ys[k // Wd])) for k in cells]
    pts[0] = (float(start[0]), float(start[1]))                  # 始点 = 出撃点そのもの
    # 終点 = 最後の区間を制圧エリアの縁の円で切る（縁の上で終わる）
    (px, py), (qx, qy) = pts[-2], pts[-1]
    a_, b_, c_ = (qx - px) ** 2 + (qy - py) ** 2, 2 * (px * (qx - px) + py * (qy - py)), px * px + py * py - zone_r * zone_r
    disc = b_ * b_ - 4 * a_ * c_
    if a_ > 0 and disc >= 0:
        t = (-b_ - math.sqrt(disc)) / (2 * a_)
        if 0.0 <= t <= 1.0:
            pts[-1] = (px + t * (qx - px), py + t * (qy - py))
    L2d = sum(math.hypot(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]) for k in range(len(pts) - 1))
    if cache is not None:
        cache[key] = {"L2d": L2d, "name": name, "corners": [(x, y) for x, y in pts]}
    return _densify_z(B, pts), L2d, False


def _densify_z(B, pts):
    """折れ線を 1m おきに分け、各点の z を走れる面から読む（坂の 3D の長さ・最大勾配）"""
    out = []
    for k in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / 1.0)))
        for s in range(n):
            out.append((ax + (bx - ax) * s / n, ay + (by - ay) * s / n))
    out.append(pts[-1])
    res3 = []
    for (x, y) in out:
        z = z_at(B, x, y)
        if z is None:                    # 縁を 0.5m で掠めた格子の丸め = 近い面の高さ
            z = B.floor_z(x, y)
        res3.append((round(x, 3), round(y, 3), round(z, 4)))
    return res3


def solids_on_walk(B, allow=("plaza_cov", "lane_cov", "sub_cov", "flank_cov", "spireA", "spireB")):
    """🔴 走れる面の上に当たりのある物が無いか（CC の依頼 2026-11-07）: B.solids の各多角形の中に中心が入る「走れる面の格子のセル」の数。
       allow = 意図して走れる面に置く物（遮蔽 = COVER・拠点の尖塔）= 名前の頭で除外。戻り = (除外しない物の合計, [(名前, セル数, 除外か)])"""
    R = B._R
    res = R["res"]
    walk = R["top"] > -1e8
    X, Y = np.meshgrid(R["x0"] + (np.arange(R["nx"]) + 0.5) * res, R["y0"] + (np.arange(R["ny"]) + 0.5) * res)
    rows = []
    for s in B.solids:
        pts = s["pts"]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        i0, i1 = max(0, int((min(xs) - R["x0"]) / res) - 1), min(R["nx"], int((max(xs) - R["x0"]) / res) + 2)
        j0, j1 = max(0, int((min(ys) - R["y0"]) / res) - 1), min(R["ny"], int((max(ys) - R["y0"]) / res) + 2)
        n = 0
        if i0 < i1 and j0 < j1:
            n = int((_poly_mask(X[j0:j1, i0:i1], Y[j0:j1, i0:i1], pts) & walk[j0:j1, i0:i1]).sum())
        rows.append((s["name"], n, s["name"].startswith(tuple(allow))))
    bad = sum(n for _, n, al in rows if not al)
    return bad, rows


def load_cache():
    if os.path.exists(CACHE):
        try:
            return json.load(io.open(CACHE, encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_cache(c):
    io.open(CACHE, "w", encoding="utf-8").write(json.dumps(c, ensure_ascii=False))
