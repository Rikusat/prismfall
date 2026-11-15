#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_layout.py — CORE CONQUEST の盤面の配置ファイル（data/cc_<名前>.txt）を読み、検査し、UE 用の生成物を出す。

  一方向工程: data/cc_basin_a.txt（真実源）→ このツール → data/cc_basin_a.build.json（生成物）→ tools/ue/17_build_cc_basin.py
  C++（XGearCCGameMode）は配置ファイルそのもの（出撃点・拠点・定数・経路）を読む。壁の形だけが生成物を通る。

  py -3 tools/cc_layout.py data/cc_basin_a.txt --emit            # 検査 → 生成物を書く（ready が --field cc のとき毎回呼ぶ）
  py -3 tools/cc_layout.py data/cc_basin_a.txt --emit --if-needed # 入力が同じなら書かない（理由を印字）
  py -3 tools/cc_layout.py data/cc_basin_a.txt --numbers         # 設計の数（面積・経路の長さ・ロールごとの到達時間）
  py -3 tools/cc_layout.py data/cc_basin_a.txt --compare-grid <UE のログ>   # [CC-GRID]（UE の中で読んだ格子）と突き合わせる
  py -3 tools/cc_layout.py data/cc_basin_a.txt --png out.png     # 図（PIL が在るときだけ）

  壁の作り方: 走れる面を 0.5m 格子に起こす → 境界を「走れる面を左に見る向き」でたどる → 直線化（許容 0.6m）→
    線分ごとに、走れない側へ厚さぶん寄せた箱を置く。階段状の壁を作らない（船体の箱が引っかからない）。
  標準ライブラリだけで動く（UE の同梱 Python でも読める形にはしていない。UE は生成物の JSON だけを読む）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DP_TOL_M = 0.6          # 境界の直線化の許容（m）
SHIP_HALF_W = 1.5       # 経路の検査に使う船体の半幅 + 余白（m）
MOBILITY = [("ASSAULT", 1.50), ("OPERATOR", 1.20), ("SUPPORT", 1.00), ("DEFENDER", 0.80)]   # docs/78:56-59


def fnum(s):
    return float(s.strip())


def _isnum(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def load(path):
    L = {"params": {}, "walk": [], "cover": [], "sites": [], "marks": [], "spawns": [], "routes": [], "lamps": [],
         "frames": [], "scenery": [], "path": path}
    with open(path, encoding="utf-8") as fh:
        for ln_no, raw in enumerate(fh, 1):
            ln = raw.strip()
            if not ln or ln.startswith("#"):
                continue
            f = [x.strip() for x in ln.split("|")]
            k = f[0]
            try:
                if k == "param":
                    L["params"][f[1]] = f[2]
                elif k == "walk_rect":
                    x0, y0, x1, y1 = map(fnum, f[2:6])
                    for sx, suf in _mir(f[6], x0, x1):
                        a, b = sorted((sx * x0, sx * x1))
                        L["walk"].append({"kind": "rect", "name": f[1] + suf, "x0": a, "y0": y0, "x1": b, "y1": y1})
                elif k == "walk_disc":
                    cx, cy, r = map(fnum, f[2:5])
                    for sx, suf in _mir(f[5], cx, cx):
                        L["walk"].append({"kind": "disc", "name": f[1] + suf, "cx": sx * cx, "cy": cy, "r": r})
                elif k == "walk_line":
                    x0, y0, x1, y1, w = map(fnum, f[2:7])
                    for sx, suf in _mir(f[7], x0, x1):
                        L["walk"].append({"kind": "line", "name": f[1] + suf, "x0": sx * x0, "y0": y0,
                                          "x1": sx * x1, "y1": y1, "w": w})
                elif k == "cover_rect":
                    x0, y0, x1, y1, h = map(fnum, f[2:7])
                    for sx, suf in _mir(f[7], x0, x1):
                        a, b = sorted((sx * x0, sx * x1))
                        L["cover"].append({"kind": "box", "name": f[1] + suf, "cx": (a + b) / 2, "cy": (y0 + y1) / 2,
                                           "len": b - a, "thick": y1 - y0, "h": h, "yaw": 0.0, "asset": f[8]})
                elif k == "cover_disc":
                    cx, cy, r, h = map(fnum, f[2:6])
                    for sx, suf in _mir(f[6], cx, cx):
                        L["cover"].append({"kind": "disc", "name": f[1] + suf, "cx": sx * cx, "cy": cy, "r": r,
                                           "h": h, "asset": f[7]})
                elif k == "cover_ring":
                    rr, n, ph, ln_, th, h = fnum(f[2]), int(f[3]), fnum(f[4]), fnum(f[5]), fnum(f[6]), fnum(f[7])
                    for i in range(n):
                        a = math.radians(ph + 360.0 * i / n)
                        L["cover"].append({"kind": "box", "name": "%s_%02d" % (f[1], i),
                                           "cx": rr * math.cos(a), "cy": rr * math.sin(a), "len": ln_, "thick": th,
                                           "h": h, "yaw": math.degrees(a) + 90.0, "asset": f[8]})
                elif k == "site":
                    L["sites"].append({"name": f[1], "kind": f[2], "x": fnum(f[3]), "y": fnum(f[4]), "team": f[5]})
                elif k == "mark":
                    L["marks"].append({"name": f[1], "x": fnum(f[2]), "y": fnum(f[3]), "h": fnum(f[4]),
                                       "w": fnum(f[5]), "asset": f[6]})
                elif k == "spawn":
                    L["spawns"].append({"team": f[1], "x": fnum(f[2]), "y": fnum(f[3]), "yaw": fnum(f[4])})
                elif k == "route":
                    pts = [tuple(fnum(v) for v in p.split(",")) for p in f[2].split(";")]
                    L["routes"].append({"name": f[1], "team": "A", "pts": pts})
                    L["routes"].append({"name": f[1], "team": "B", "pts": [(-x, y) for x, y in pts]})
                elif k == "lamp":
                    x, y, h = map(fnum, f[2:5])
                    for sx, suf in _mir(f[5], x, x):
                        L["lamps"].append({"name": f[1] + suf, "x": sx * x, "y": y, "h": h})
                elif k == "frame":
                    # C-2R: 批評役に渡す框（UE の段 8 が撮る）。盤面の形には効かない
                    if f[2] not in ("aerial", "chase"):
                        raise ValueError("frame の種別 %r（aerial / chase）" % f[2])
                    L["frames"].append({"name": f[1], "kind": f[2], "x": fnum(f[3]), "y": fnum(f[4]), "z": fnum(f[5]),
                                        "yaw": fnum(f[6]), "pitch": fnum(f[7]), "fov": fnum(f[8])})
                elif k == "scenery":
                    # C-2R: 盤面の外の仮の形（山並み・縁の岩・結晶・雲海・材）。見えだけ = 格子・経路・数には効かない（17 が建てる）
                    #   scenery | 種別 | 名前 | 鍵=値 鍵=値 …（値は数・文字・「a,b,c」の並び）
                    kv = {}
                    for tok in " ".join(f[3:]).split():
                        kk, vv = tok.split("=", 1)
                        if "," in vv:
                            kv[kk] = [fnum(x) if _isnum(x) else x for x in vv.split(",")]
                        else:
                            kv[kk] = fnum(vv) if _isnum(vv) else vv
                    L["scenery"].append({"type": f[1], "name": f[2], "p": kv})
                else:
                    raise ValueError("知らない種別 %r" % k)
            except Exception as e:  # noqa: BLE001
                sys.exit("🔴 %s:%d を読めない（%r）: %s" % (path, ln_no, e, ln))
    for need in ("name", "level", "zone_r", "spire_r", "plaza_r", "wall_h", "wall_thick", "raster_m"):
        if need not in L["params"]:
            sys.exit("🔴 param %s が無い" % need)
    return L


def _mir(flag, xa, xb):
    """mirror 列 → [(符号, 名前の末尾)]。軸をまたぐ図形は写しを作らない。"""
    if flag.strip() != "1":
        return [(1, "")]
    if min(xa, xb) < 0 < max(xa, xb):
        sys.exit("🔴 mirror = 1 の図形が x = 0 をまたいでいる（写しと重なる）")
    return [(1, "_W" if xa <= 0 else "_E"), (-1, "_E" if xa <= 0 else "_W")]


# ════════════════ 格子 ════════════════
class Grid:
    def __init__(self, L):
        self.r = float(L["params"]["raster_m"])
        xs, ys = [], []
        for s in L["walk"]:
            if s["kind"] == "rect":
                xs += [s["x0"], s["x1"]]
                ys += [s["y0"], s["y1"]]
            elif s["kind"] == "disc":
                xs += [s["cx"] - s["r"], s["cx"] + s["r"]]
                ys += [s["cy"] - s["r"], s["cy"] + s["r"]]
            else:
                xs += [s["x0"] - s["w"], s["x1"] + s["w"], s["x0"] + s["w"], s["x1"] - s["w"]]
                ys += [s["y0"] - s["w"], s["y1"] + s["w"], s["y0"] + s["w"], s["y1"] - s["w"]]
        m = 8.0
        self.x0 = math.floor(min(xs) - m)
        self.y0 = math.floor(min(ys) - m)
        self.x1 = math.ceil(max(xs) + m)
        self.y1 = math.ceil(max(ys) + m)
        self.nx = int(round((self.x1 - self.x0) / self.r))
        self.ny = int(round((self.y1 - self.y0) / self.r))
        self.walk = [bytearray(self.nx) for _ in range(self.ny)]     # 走れる面（遮蔽を引く前）
        self.cov = [bytearray(self.nx) for _ in range(self.ny)]      # 遮蔽
        for s in L["walk"]:
            self._fill(self.walk, s)
        for c in L["cover"]:
            self._fill_cover(c)
        for mk in L["marks"]:   # 標（柱）も当たりを持つ = 遮蔽として数える（UE の中の格子と同じ物を指すため）
            self._fill_cover({"kind": "box", "cx": mk["x"], "cy": mk["y"], "len": mk["w"] * 1.42, "thick": mk["w"] * 1.42,
                              "yaw": 0.0})

    def cx(self, i):
        return self.x0 + (i + 0.5) * self.r

    def cy(self, j):
        return self.y0 + (j + 0.5) * self.r

    def ij(self, x, y):
        return int(math.floor((x - self.x0) / self.r)), int(math.floor((y - self.y0) / self.r))

    def _range(self, xa, ya, xb, yb):
        i0 = max(0, int(math.floor((xa - self.x0) / self.r)) - 1)
        i1 = min(self.nx, int(math.ceil((xb - self.x0) / self.r)) + 1)
        j0 = max(0, int(math.floor((ya - self.y0) / self.r)) - 1)
        j1 = min(self.ny, int(math.ceil((yb - self.y0) / self.r)) + 1)
        return i0, i1, j0, j1

    def _fill(self, G, s):
        if s["kind"] == "rect":
            i0, i1, j0, j1 = self._range(s["x0"], s["y0"], s["x1"], s["y1"])
            for j in range(j0, j1):
                y = self.cy(j)
                if not (s["y0"] <= y <= s["y1"]):
                    continue
                row = G[j]
                for i in range(i0, i1):
                    if s["x0"] <= self.cx(i) <= s["x1"]:
                        row[i] = 1
        elif s["kind"] == "disc":
            i0, i1, j0, j1 = self._range(s["cx"] - s["r"], s["cy"] - s["r"], s["cx"] + s["r"], s["cy"] + s["r"])
            r2 = s["r"] ** 2
            for j in range(j0, j1):
                dy2 = (self.cy(j) - s["cy"]) ** 2
                row = G[j]
                for i in range(i0, i1):
                    if (self.cx(i) - s["cx"]) ** 2 + dy2 <= r2:
                        row[i] = 1
        else:
            hw = s["w"] / 2
            i0, i1, j0, j1 = self._range(min(s["x0"], s["x1"]) - hw, min(s["y0"], s["y1"]) - hw,
                                         max(s["x0"], s["x1"]) + hw, max(s["y0"], s["y1"]) + hw)
            ax, ay, bx, by = s["x0"], s["y0"], s["x1"], s["y1"]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            for j in range(j0, j1):
                y = self.cy(j)
                row = G[j]
                for i in range(i0, i1):
                    x = self.cx(i)
                    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
                    if (x - (ax + t * dx)) ** 2 + (y - (ay + t * dy)) ** 2 <= hw * hw:
                        row[i] = 1

    def _fill_cover(self, c):
        if c["kind"] == "disc":
            self._fill(self.cov, {"kind": "disc", "cx": c["cx"], "cy": c["cy"], "r": c["r"]})
            return
        # 向きのある箱: 中心 + 長さ（yaw の向き）× 厚さ
        ca, sa = math.cos(math.radians(c["yaw"])), math.sin(math.radians(c["yaw"]))
        hl, ht = c["len"] / 2, c["thick"] / 2
        ext = math.hypot(hl, ht)
        i0, i1, j0, j1 = self._range(c["cx"] - ext, c["cy"] - ext, c["cx"] + ext, c["cy"] + ext)
        for j in range(j0, j1):
            y = self.cy(j) - c["cy"]
            row = self.cov[j]
            for i in range(i0, i1):
                x = self.cx(i) - c["cx"]
                if abs(x * ca + y * sa) <= hl and abs(-x * sa + y * ca) <= ht:
                    row[i] = 1

    def free(self, x, y):
        i, j = self.ij(x, y)
        return 0 <= i < self.nx and 0 <= j < self.ny and self.walk[j][i] == 1 and self.cov[j][i] == 0

    def free_clear(self, x, y, rad):
        """(x, y) から半径 rad の円の中が全部走れるか（8 方位 + 中心）。"""
        if not self.free(x, y):
            return False
        for k in range(8):
            a = k * math.pi / 4
            if not self.free(x + rad * math.cos(a), y + rad * math.sin(a)):
                return False
        return True

    def disc_state(self, x, y, rad):
        """(x, y) から半径 rad の円の中の格子を全部見る。戻り = (全部走れる, 1 つも走れない)。
        free_clear（9 点）は 1m 級の柱や厚さ 0.5m の壁の先端を取りこぼす = 突き合わせではこちらを使う。"""
        i0, i1, j0, j1 = self._range(x - rad, y - rad, x + rad, y + rad)
        all_free, none_free = True, True
        r2 = rad * rad
        for j in range(j0, j1):
            dy2 = (self.cy(j) - y) ** 2
            w, c = self.walk[j], self.cov[j]
            for i in range(i0, i1):
                if (self.cx(i) - x) ** 2 + dy2 > r2:
                    continue
                if w[i] and not c[i]:
                    none_free = False
                else:
                    all_free = False
        return all_free, none_free

    def area(self):
        n = 0
        for j in range(self.ny):
            w, c = self.walk[j], self.cov[j]
            n += sum(1 for i in range(self.nx) if w[i] and not c[i])
        return n * self.r * self.r

    def mirror_mismatch(self):
        n = 0
        for j in range(self.ny):
            w, c = self.walk[j], self.cov[j]
            for i in range(self.nx // 2):
                k = self.nx - 1 - i
                if (w[i] and not c[i]) != (w[k] and not c[k]):
                    n += 1
        return n


# ════════════════ 境界 → 壁 ════════════════
def trace_loops(G):
    """走れる面（遮蔽を引く前）の境界を、走れる面を左に見る向きの閉じた折れ線で返す（格子点の座標）。"""
    W, nx, ny = G.walk, G.nx, G.ny

    def wk(i, j):
        return 0 <= i < nx and 0 <= j < ny and W[j][i] == 1

    out = {}   # 始点 → [終点…]
    for j in range(ny):
        row = W[j]
        for i in range(nx):
            if not row[i]:
                continue
            if not wk(i, j - 1):
                out.setdefault((i, j), []).append((i + 1, j))          # 下の辺: 東へ
            if not wk(i + 1, j):
                out.setdefault((i + 1, j), []).append((i + 1, j + 1))  # 右の辺: 北へ
            if not wk(i, j + 1):
                out.setdefault((i + 1, j + 1), []).append((i, j + 1))  # 上の辺: 西へ
            if not wk(i - 1, j):
                out.setdefault((i, j + 1), []).append((i, j))          # 左の辺: 南へ
    loops = []
    while out:
        start = next(iter(out))
        cur = start
        prev_dir = None
        loop = [start]
        while True:
            nxts = out.get(cur)
            if not nxts:
                sys.exit("🔴 境界が閉じない（%r）" % (cur,))
            if len(nxts) == 1 or prev_dir is None:
                nxt = nxts[0]
            else:
                # 角で 2 本あるとき = 斜めに接する 2 格子。左へ曲がる方（同じ格子の側）を選ぶ
                def turn(q):
                    d = (q[0] - cur[0], q[1] - cur[1])
                    return prev_dir[0] * d[1] - prev_dir[1] * d[0]      # 正 = 左
                nxt = max(nxts, key=turn)
            nxts.remove(nxt)
            if not nxts:
                del out[cur]
            prev_dir = (nxt[0] - cur[0], nxt[1] - cur[1])
            cur = nxt
            if cur == start:
                break
            loop.append(cur)
        loops.append(loop)
    return loops


def _dp(pts, tol):
    """開いた折れ線の Douglas–Peucker（再帰を使わない）。"""
    if len(pts) < 3:
        return list(pts)
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    st = [(0, len(pts) - 1)]
    while st:
        a, b = st.pop()
        (ax, ay), (bx, by) = pts[a], pts[b]
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        far, fi = -1.0, -1
        for k in range(a + 1, b):
            px, py = pts[k]
            d = abs((px - ax) * dy - (py - ay) * dx) / L if L > 0 else math.hypot(px - ax, py - ay)
            if d > far:
                far, fi = d, k
        if far > tol:
            keep[fi] = True
            st.append((a, fi))
            st.append((fi, b))
    return [p for p, k in zip(pts, keep) if k]


def simplify_loop(loop, tol):
    # ① 一直線の途中の点を落とす ② いちばん離れた 2 点で 2 本に割って直線化
    n = len(loop)
    cor = []
    for k in range(n):
        a, b, c = loop[k - 1], loop[k], loop[(k + 1) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) != 0:
            cor.append(b)
    if len(cor) < 3:
        return cor
    p0 = cor[0]
    far = max(range(len(cor)), key=lambda k: (cor[k][0] - p0[0]) ** 2 + (cor[k][1] - p0[1]) ** 2)
    a = _dp(cor[:far + 1], tol)
    b = _dp(cor[far:] + [cor[0]], tol)
    return a[:-1] + b[:-1]


def walls_from_grid(G, thick, height, mirror="x"):
    tol = DP_TOL_M / G.r
    walls = []
    n_loop = 0
    for loop in trace_loops(G):
        poly = simplify_loop(loop, tol)
        if len(poly) < 3:
            continue
        n_loop += 1
        m = len(poly)
        for k in range(m):
            p, q = poly[k], poly[(k + 1) % m]
            s = poly[(k + 2) % m]
            o = poly[k - 1]
            px, py = G.x0 + p[0] * G.r, G.y0 + p[1] * G.r
            qx, qy = G.x0 + q[0] * G.r, G.y0 + q[1] * G.r
            dx, dy = qx - px, qy - py
            ln = math.hypot(dx, dy)
            if ln < 1e-6:
                continue
            ux, uy = dx / ln, dy / ln
            nxr, nyr = uy, -ux                       # 右 = 走れない側
            # 角で左へ曲がる所（走れる面が凸）だけ、壁を少し伸ばして継ぎ目を塞ぐ。右へ曲がる所は伸ばすと走れる面へ出る
            turn_q = (q[0] - p[0]) * (s[1] - q[1]) - (q[1] - p[1]) * (s[0] - q[0])
            turn_p = (p[0] - o[0]) * (q[1] - p[1]) - (p[1] - o[1]) * (q[0] - p[0])
            e1 = 0.25 if turn_q > 0 else 0.0
            e0 = 0.25 if turn_p > 0 else 0.0
            # 🔴 厚さをその場の塊の厚みに合わせる: 鋭角の塊（斜路とレーンのあいだ）では、厚さ 3m の箱の裏側が
            #   塊を突き抜けて反対側の走れる面へ出る（UE の中の格子との突き合わせで 2 度見つけた = 余計な塞ぎ）。
            #   線分を 2m 以下の区間に割り、区間ごとに「裏の辺（両端と中ほど）が全部 走れない面に入る」厚さを選ぶ（下限 0.5m）。
            #   同じ厚さが続く区間は 1 枚の箱にまとめる。
            def solid(x, y):
                bi, bj = G.ij(x, y)
                return not (0 <= bi < G.nx and 0 <= bj < G.ny and G.walk[bj][bi])

            n_piece = max(1, int(math.ceil(ln / 2.0)))
            ths = []
            for k5 in range(n_piece):
                a0, a1 = ln * k5 / n_piece, ln * (k5 + 1) / n_piece
                th = 0.5
                for cand in (thick, 2.0, 1.4, 1.0, 0.7, 0.5):
                    if all(solid(px + ux * aa + nxr * (cand - 0.15), py + uy * aa + nyr * (cand - 0.15))
                           for aa in (a0, (a0 + a1) / 2, a1)):
                        th = cand
                        break
                ths.append(th)
            k5 = 0
            while k5 < n_piece:
                j5 = k5
                while j5 + 1 < n_piece and ths[j5 + 1] == ths[k5]:
                    j5 += 1
                s0 = ln * k5 / n_piece - (e0 if k5 == 0 else 0.0)
                s1 = ln * (j5 + 1) / n_piece + (e1 if j5 == n_piece - 1 else 0.0)
                cx = px + ux * (s0 + s1) / 2 + nxr * ths[k5] / 2
                cy = py + uy * (s0 + s1) / 2 + nyr * ths[k5] / 2
                walls.append({"cx": round(cx, 3), "cy": round(cy, 3), "len": round(s1 - s0, 3),
                              "thick": ths[k5], "h": height, "yaw": round(math.degrees(math.atan2(dy, dx)), 3)})
                k5 = j5 + 1
    # 🔴 壁を鏡映（x → −x）でそろえる: 境界の直線化は始点で頂点の位置が 0.6m まで変わるので、西と東で壁の面が食い違う。
    #   西半分の壁を東へ写して置き直す（軸の上の壁はそのまま）= UE の中でも左右が同じ形になる。
    # 🔴 C-2P: 写す軸 = 盤面の陣営の鏡映の軸（mirror）。"x" = 西 → 東（盤面 A・前の作り）/ "y" = 南 → 北（盤面 B = 陣営の鏡映が y・増築で x の対称は無い）/ None = 写さない
    if mirror == "y":
        south = [w for w in walls if w["cy"] < -0.5]
        mid_y = [w for w in walls if abs(w["cy"]) <= 0.5]
        north_n = sum(1 for w in walls if w["cy"] > 0.5)
        if len(south) != north_n:
            print("  ⚠ 直線化した壁の数が南 %d / 北 %d で違う（直線化の始点の差）→ 南を写して北を置き直す" % (len(south), north_n))
        out = list(mid_y)
        for w in south:
            out.append(w)
            m = dict(w)
            m["cy"] = -w["cy"]
            m["yaw"] = round(-w["yaw"], 3)
            out.append(m)
        return out, n_loop
    if mirror is None:
        return walls, n_loop
    west = [w for w in walls if w["cx"] < -0.5]
    mid = [w for w in walls if abs(w["cx"]) <= 0.5]
    east_n = sum(1 for w in walls if w["cx"] > 0.5)
    if len(west) != east_n:
        print("  ⚠ 直線化した壁の数が西 %d / 東 %d で違う（直線化の始点の差）→ 西を写して東を置き直す" % (len(west), east_n))
    out = list(mid)
    for w in west:
        out.append(w)
        m = dict(w)
        m["cx"] = -w["cx"]
        m["yaw"] = round(180.0 - w["yaw"], 3)
        out.append(m)
    return out, n_loop


# ════════════════ 検査 ════════════════
def route_len(L, G, rt):
    """経路の折れ線の長さ（制圧エリアの縁 = 半径 zone_r を越えた所まで）。"""
    zr = float(L["params"]["zone_r"])
    tot = 0.0
    pts = rt["pts"]
    for k in range(len(pts) - 1):
        (ax, ay), (bx, by) = pts[k], pts[k + 1]
        seg = math.hypot(bx - ax, by - ay)
        if math.hypot(bx, by) <= zr < math.hypot(ax, ay):
            # 縁との交点まで
            lo, hi = 0.0, 1.0
            for _ in range(40):
                mid = (lo + hi) / 2
                if math.hypot(ax + (bx - ax) * mid, ay + (by - ay) * mid) > zr:
                    lo = mid
                else:
                    hi = mid
            return tot + seg * hi
        tot += seg
    return tot


def checks(L, G):
    bad = []
    mm = G.mirror_mismatch()
    print("  鏡映（x → −x）の食い違い: %d 格子 %s" % (mm, "✅" if mm == 0 else "🔴"))
    if mm:
        bad.append("鏡映の食い違い %d" % mm)
    for sp in L["spawns"]:
        if not G.free_clear(sp["x"], sp["y"], SHIP_HALF_W + 1.0):
            bad.append("出撃点 %s (%.0f, %.0f) の周り %.1fm が空いていない" % (sp["team"], sp["x"], sp["y"], SHIP_HALF_W + 1.0))
    for st in L["sites"]:
        if st["kind"] != "core" and not G.free(st["x"], st["y"]):
            bad.append("拠点 %s が走れる面の外" % st["name"])
    for rt in L["routes"]:
        worst = None
        for k in range(len(rt["pts"]) - 1):
            (ax, ay), (bx, by) = rt["pts"][k], rt["pts"][k + 1]
            n = max(1, int(math.hypot(bx - ax, by - ay) / 0.5))
            for t in range(n + 1):
                x, y = ax + (bx - ax) * t / n, ay + (by - ay) * t / n
                if not G.free_clear(x, y, SHIP_HALF_W):
                    worst = (round(x, 1), round(y, 1))
                    break
            if worst:
                break
        if worst:
            bad.append("経路 %s/%s が (%.1f, %.1f) で壁・遮蔽から %.1fm 以内" % (rt["name"], rt["team"], worst[0], worst[1], SHIP_HALF_W))
    ra = {rt["name"]: route_len(L, G, rt) for rt in L["routes"] if rt["team"] == "A"}
    rb = {rt["name"]: route_len(L, G, rt) for rt in L["routes"] if rt["team"] == "B"}
    for k in ra:
        if abs(ra[k] - rb[k]) > 1e-6:
            bad.append("経路 %s の長さが A %.2f / B %.2f で違う" % (k, ra[k], rb[k]))
    for fr in L["frames"]:
        # 製品のカメラの框は機体を置く = 走れる面の上で、船幅ぶん空いていること
        if fr["kind"] == "chase" and not G.free_clear(fr["x"], fr["y"], SHIP_HALF_W + 1.0):
            bad.append("框 %s (%.0f, %.0f) の周り %.1fm が空いていない" % (fr["name"], fr["x"], fr["y"], SHIP_HALF_W + 1.0))
    nA = sum(1 for s in L["spawns"] if s["team"] == "A")
    nB = sum(1 for s in L["spawns"] if s["team"] == "B")
    if nA != nB:
        bad.append("出撃点の数が A %d / B %d" % (nA, nB))
    print("  出撃点 A %d / B %d ｜ 拠点・標 %d / %d ｜ 経路 %d 本（A・B とも）｜ 遮蔽 %d 基 ｜ 道標の灯 %d"
          % (nA, nB, len(L["sites"]), len(L["marks"]), len(ra), len(L["cover"]), len(L["lamps"])))
    return bad, ra


def numbers(L, G, ra):
    area = G.area()
    n_pl = 2 * int(L["params"].get("players_per_team", 5))
    print("  外形（走れる面の箱）: x %.0f〜%.0f・y %.0f〜%.0f ｜ 走れる面 %.0f m² ｜ 1 機 %.0f m²（%d 機）"
          % (*_bbox(G), area, area / n_pl, n_pl))
    print("  経路の長さ（拠点の 1 番機の出撃点 → 制圧エリアの縁・配置ファイルの折れ線）と到達の見込み（L / v + v / (2a)）:")
    for comp, lab in ((1.0, "機動 % そのまま"), (0.5, "機動 % を半分に圧縮（C-2 の既定）")):
        vs = [(nm, 10.0 * (1 + comp * (m - 1)), 4.0 * (1 + comp * (m - 1))) for nm, m in MOBILITY]
        print("    [%s] 最高速 m/s: %s" % (lab, " / ".join("%s %.1f" % (nm, v) for nm, v, _ in vs)))
        for k, v in ra.items():
            print("      %-9s %6.1f m ｜ 走行 s: %s" % (k, v, " / ".join("%.1f" % (v / vv + vv / (2 * aa)) for _, vv, aa in vs)))


def _bbox(G):
    xs, ys = [], []
    for j in range(G.ny):
        row = G.walk[j]
        if any(row):
            ys.append(j)
            idx = [i for i in range(G.nx) if row[i]]
            xs += [idx[0], idx[-1]]
    return (G.x0 + min(xs) * G.r, G.x0 + (max(xs) + 1) * G.r, G.y0 + min(ys) * G.r, G.y0 + (max(ys) + 1) * G.r)


def input_digest(path):
    h = hashlib.sha256()
    for p in (path, os.path.abspath(__file__)):
        with open(p, "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def emit(L, G, out, digest):
    thick, height = float(L["params"]["wall_thick"]), float(L["params"]["wall_h"])
    walls, n_loop = walls_from_grid(G, thick, height)
    bb = _bbox(G)
    js = {
        "_note": "生成物。手で直さない。真実源 = %s（tools/cc_layout.py --emit）" % os.path.relpath(L["path"], REPO).replace(os.sep, "/"),
        "input_digest": digest,
        "name": L["params"]["name"], "level": L["params"]["level"],
        "params": {k: L["params"][k] for k in sorted(L["params"])},
        "bounds": [round(v, 2) for v in bb],
        "walls": walls,
        "covers": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in c.items()} for c in L["cover"]],
        "sites": L["sites"], "marks": L["marks"], "spawns": L["spawns"], "lamps": L["lamps"],
        "scenery": L["scenery"],
    }
    txt = json.dumps(js, ensure_ascii=False, indent=1) + "\n"
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(txt)
    print("  壁 %d 枚（境界 %d 本を直線化・許容 %.1fm・厚さ %.0fm・高さ %.0fm）→ %s"
          % (len(walls), n_loop, DP_TOL_M, thick, height, os.path.relpath(out, REPO).replace(os.sep, "/")))
    return js


def compare_grid(L, G, log):
    """UE の [CC-GRID]（'#' = 静的な地物に重なる / '.' = 空いていて床が在る / '_' = 床が無い）と設計の格子を突き合わせる。

    比べるのは「機体の出撃点から届く範囲」。壁は境界の線分に沿った厚さ 3m の箱なので、レーンのあいだの塊の内側は
    UE では空洞（床は在る）。そこは届かないので数えない = 走れる場所として同じかどうかを測る。
    """
    rows, ys, head = [], [], None
    with open(log, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if "[CC-GRID] 頭" in ln:
                head = dict(p.split("=") for p in ln.split("頭", 1)[1].split() if "=" in p)
                rows, ys = [], []            # 同じログに 2 回在れば後の方を使う
            elif "[CC-GRID] y=" in ln:
                body = ln.split("[CC-GRID] y=", 1)[1]
                yv, cells = body.split(" ", 1)
                ys.append(float(yv))
                rows.append(cells.strip())
    if not rows or head is None:
        print("🔴 [CC-GRID] の行が無い: %s" % log)
        return 2
    step, x0g = float(head["step"]), float(head["x0"])
    nx, ny = len(rows[0]), len(rows)
    sp = [s for s in L["spawns"] if s["team"] == "A"][0]
    si = int(round((sp["x"] - x0g) / step))
    sj = min(range(ny), key=lambda j: abs(ys[j] - sp["y"]))
    if rows[sj][si] != ".":
        print("🔴 出撃点 (%.0f, %.0f) の格子が UE で空いていない（'%s'）" % (sp["x"], sp["y"], rows[sj][si]))
        return 1
    reach = [bytearray(nx) for _ in range(ny)]
    reach[sj][si] = 1
    st = [(si, sj)]
    while st:
        i, j = st.pop()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a2, b2 = i + di, j + dj
            if 0 <= a2 < nx and 0 <= b2 < ny and not reach[b2][a2] and rows[b2][a2] == ".":
                reach[b2][a2] = 1
                st.append((a2, b2))
    tot = agree = leak = block = edge = n_reach = 0
    xs_r, ys_r = [], []
    leaks, blocks = [], []
    for j in range(ny):
        y = ys[j]
        for i in range(nx):
            x = x0g + i * step
            r = bool(reach[j][i])
            if r:
                n_reach += 1
                xs_r.append(x)
                ys_r.append(y)
            d_free, d_solid = G.disc_state(x, y, 1.5)           # 設計: 周り 1.5m の格子が全部走れる / 1 つも走れない
            if not (d_free or d_solid):
                edge += 1                                       # 境界（壁・遮蔽・標）から 1.5m 以内 = 判定しない
                continue
            tot += 1
            if r == d_free:
                agree += 1
            elif r:
                leak += 1
                leaks.append((x, y))
            else:
                block += 1
                blocks.append((x, y))
    # UE の中の鏡映（x → −x）: 届く範囲が左右で同じか
    mm = 0
    for j in range(ny):
        for i in range(nx):
            k = int(round((-(x0g + i * step) - x0g) / step))
            if 0 <= k < nx and reach[j][i] != reach[j][k]:
                mm += 1
    ok = (leak == 0 and block == 0 and tot > 0 and mm == 0)
    print("[CC-GRID] UE の格子 %d × %d（%.0fm おき）｜ 出撃点から届く格子 %d = %.0f m²（設計の走れる面 %.0f m²）"
          % (nx, ny, step, n_reach, n_reach * step * step, G.area()))
    print("[CC-GRID] 実寸（届く範囲の箱）: x %.0f〜%.0f（%.0fm）・y %.0f〜%.0f（%.0fm）｜ 設計: x %.0f〜%.0f・y %.0f〜%.0f"
          % (min(xs_r), max(xs_r), max(xs_r) - min(xs_r), min(ys_r), max(ys_r), max(ys_r) - min(ys_r), *_bbox(G)))
    print("[CC-GRID] 突き合わせ: 標本 %d（境界から 1.5m 以内の %d は除外）｜ 一致 %d（%.2f%%）｜ 壁の抜け %d ｜ 余計な塞ぎ %d ｜ UE の中の鏡映の食い違い %d → %s"
          % (tot, edge, agree, 100.0 * agree / max(tot, 1), leak, block, mm, "✅" if ok else "🔴"))
    for nm, lst in (("壁の抜け", leaks), ("余計な塞ぎ", blocks)):
        if lst:
            print("  🔴 %s の例: %s" % (nm, ", ".join("(%.0f, %.0f)" % q for q in lst[:8])))
    return 0 if ok else 1


def png(L, G, walls, out):
    try:
        from PIL import Image, ImageDraw
    except Exception as e:  # noqa: BLE001
        print("⚠ PIL が無いので図は出さない（%r）" % e)
        return
    S = 4
    im = Image.new("RGB", (G.nx * S // 2, G.ny * S // 2), (13, 16, 22))
    px = im.load()
    k = S // 2
    for j in range(G.ny):
        w, c = G.walk[j], G.cov[j]
        for i in range(G.nx):
            if w[i]:
                col = (201, 210, 220) if c[i] else (57, 66, 79)
                for a in range(k):
                    for b in range(k):
                        px[i * k + a, (G.ny - 1 - j) * k + b] = col
    d = ImageDraw.Draw(im)

    def P(x, y):
        return ((x - G.x0) / G.r * k, (G.y1 - y) / G.r * k)

    for w in walls:
        ca, sa = math.cos(math.radians(w["yaw"])), math.sin(math.radians(w["yaw"]))
        hl, ht = w["len"] / 2, w["thick"] / 2
        cs = [P(w["cx"] + sx * hl * ca - sy * ht * sa, w["cy"] + sx * hl * sa + sy * ht * ca)
              for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        d.polygon(cs, outline=(120, 90, 160))
    for rt in L["routes"]:
        d.line([P(*p) for p in rt["pts"]], fill=(58, 160, 255) if rt["team"] == "A" else (255, 77, 122), width=2)
    for sp in L["spawns"]:
        x, y = P(sp["x"], sp["y"])
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(58, 160, 255) if sp["team"] == "A" else (255, 77, 122))
    zr = float(L["params"]["zone_r"]) / G.r * k
    cx, cy = P(0, 0)
    d.ellipse((cx - zr, cy - zr, cx + zr, cy + zr), outline=(233, 237, 242))
    im.save(out)
    print("  図 → %s" % out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("layout")
    ap.add_argument("--emit", action="store_true")
    ap.add_argument("--if-needed", action="store_true")
    ap.add_argument("--numbers", action="store_true")
    ap.add_argument("--compare-grid", default="")
    ap.add_argument("--png", default="")
    a = ap.parse_args()
    path = a.layout if os.path.isabs(a.layout) else os.path.join(REPO, a.layout)
    # 🔴 C-2N-B: 設計の道具で建てる盤面（param builder = kit）は、形を設計（param design）から書き出す = tools/c2n/kit/export_ue.py に任せる。
    #   ここ（walk_* の格子と壁の箱）は通さない。--emit = 建材（glb・柵・材の表）を作り直す（--if-needed = 内容ハッシュが同じなら書かない）
    with open(path, encoding="utf-8") as fh:
        if any(ln.split("|")[0].strip() == "param" and len(ln.split("|")) > 2 and ln.split("|")[1].strip() == "builder"
               and ln.split("|")[2].strip() == "kit" for ln in fh):
            if not a.emit:
                print("[CC-LAYOUT] %s = builder kit（設計の道具の盤面）→ 数は tools/c2n/kit/run.py の numbers で見る" % os.path.basename(path))
                return 0
            cmd = [sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "c2n", "kit", "export_ue.py"), "--layout", path, "--build"]
            if a.if_needed:
                cmd.append("--if-needed")
            import subprocess
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            for ln in (r.stdout or "").splitlines():
                if ln.startswith("[CC-KIT]") or "🔴" in ln:
                    print("  " + ln)
            if r.returncode != 0:
                print((r.stdout or "")[-2000:] + (r.stderr or "")[-2000:])
                print("[CC-LAYOUT] 🔴 設計の道具の書き出しが失敗（%s）" % os.path.basename(path))
                return 1
            print("[CC-LAYOUT] %s = builder kit → 建材 ✅（export_ue.py）" % os.path.basename(path))
            return 0
    out = os.path.splitext(path)[0] + ".build.json"
    digest = input_digest(path)
    if a.emit and a.if_needed and os.path.exists(out):
        try:
            if json.load(open(out, encoding="utf-8")).get("input_digest") == digest:
                print("[CC-LAYOUT] SKIP — 配置ファイルとツールの内容ハッシュが生成物の記録と一致（%s…）" % digest[:12])
                return 0
        except Exception:  # noqa: BLE001
            pass
    L = load(path)
    G = Grid(L)
    print("[CC-LAYOUT] %s（格子 %.1fm・%d × %d）" % (os.path.relpath(path, REPO).replace(os.sep, "/"), G.r, G.nx, G.ny))
    bad, ra = checks(L, G)
    if a.numbers:
        numbers(L, G, ra)
    walls = None
    if a.emit or a.png:
        if a.emit and not bad:
            walls = emit(L, G, out, digest)["walls"]
        else:
            walls, _ = walls_from_grid(G, float(L["params"]["wall_thick"]), float(L["params"]["wall_h"]))
    if a.png:
        png(L, G, walls, a.png)
    rc = 0
    if a.compare_grid:
        rc = compare_grid(L, G, a.compare_grid)
    if bad:
        for b in bad:
            print("  🔴 " + b)
        print("[CC-LAYOUT] 🔴 検査 %d 件 — 生成物は書いていない" % len(bad))
        return 1
    print("[CC-LAYOUT] 検査 ✅")
    return rc


if __name__ == "__main__":
    sys.exit(main())
