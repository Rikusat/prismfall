# -*- coding: utf-8 -*-
"""L-B 段 0a の検算 2: 「6 方向から見える空き」で見えない当たりを測る（偶奇の判定と独立・面の向きや穴に依らない）。
   各軸の ± 方向から平行に見た最初の面までの奥行き（z バッファ）を取り、箱の中の点が「どれかの方向で最初の面より手前」なら見えの外。
   = 外から見て空いている体積（凹みの奥は数えない = 下限）。陽性対照 = 解析の箱（0%）・陰性対照 = 箱の上半分を 45° にそいだ形（解析値 12.5%... を出すこと）。"""
import io
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import intake0 as I0  # noqa: E402
import intake0_sil as SIL  # noqa: E402

OUT = os.path.dirname(os.path.abspath(__file__))
N = 160   # 各軸の格子


def depth_maps(tris, lo, hi):
    """各軸 k について（ほかの 2 軸の格子 N × N）の 最小・最大 の奥行き（その軸の座標）"""
    T = np.asarray(tris, dtype=np.float64)                    # (n, 3, 3)
    T = (T - lo) / (hi - lo)                                  # 0〜1
    maps = []
    for k in range(3):
        a, b = [q for q in range(3) if q != k]
        dmin = np.full((N, N), np.inf)
        dmax = np.full((N, N), -np.inf)
        U, V, D = T[:, :, a] * N - 0.5, T[:, :, b] * N - 0.5, T[:, :, k]
        for i in range(T.shape[0]):
            u, v, d = U[i], V[i], D[i]
            u0, u1 = int(max(0, np.floor(u.min()))), int(min(N - 1, np.ceil(u.max())))
            v0, v1 = int(max(0, np.floor(v.min()))), int(min(N - 1, np.ceil(v.max())))
            if u1 < u0 or v1 < v0:
                continue
            den = (v[1] - v[2]) * (u[0] - u[2]) + (u[2] - u[1]) * (v[0] - v[2])
            if abs(den) < 1e-12:
                continue
            gu, gv = np.meshgrid(np.arange(u0, u1 + 1), np.arange(v0, v1 + 1), indexing="ij")
            l1 = ((v[1] - v[2]) * (gu - u[2]) + (u[2] - u[1]) * (gv - v[2])) / den
            l2 = ((v[2] - v[0]) * (gu - u[2]) + (u[0] - u[2]) * (gv - v[2])) / den
            l3 = 1.0 - l1 - l2
            m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
            if not m.any():
                continue
            dd = l1 * d[0] + l2 * d[1] + l3 * d[2]
            sub_min = dmin[u0:u1 + 1, v0:v1 + 1]
            sub_max = dmax[u0:u1 + 1, v0:v1 + 1]
            sub_min[m] = np.minimum(sub_min[m], dd[m])
            sub_max[m] = np.maximum(sub_max[m], dd[m])
        maps.append((dmin, dmax))
    return maps


def carved_fraction(tris, lo, hi, band=None):
    """箱 lo〜hi の中の格子点のうち、6 方向のどれかで最初の面より手前（= 見えの外）の割合。band = (z0, z1) の割合の帯だけ"""
    maps = depth_maps(tris, np.asarray(lo, float), np.asarray(hi, float))
    g = (np.arange(N) + 0.5) / N
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    ix, iy, iz = np.meshgrid(np.arange(N), np.arange(N), np.arange(N), indexing="ij")
    out = np.zeros((N, N, N), dtype=bool)
    # 軸 0（x）: 格子 (y, z)
    dmin, dmax = maps[0]
    out |= (X < dmin[iy, iz]) | (X > dmax[iy, iz])
    dmin, dmax = maps[1]
    out |= (Y < dmin[ix, iz]) | (Y > dmax[ix, iz])
    dmin, dmax = maps[2]
    out |= (Z < dmin[ix, iy]) | (Z > dmax[ix, iy])
    if band:
        sel = (Z >= band[0]) & (Z <= band[1])
        return float(out[sel].mean())
    return float(out.mean())


def chamfer_tris(L, T, H):
    """陰性対照: 箱の上の長い 1 辺を 45° にそいだ形（そぎ = 高さの上半分 × 厚みの半分 → 欠ける体積 = 1/2 × (T/2) × (H/2) × L ÷ (L T H) = 12.5%）"""
    y0, y1, ym = -T / 2, T / 2, 0.0
    sec = [(y0, 0), (y1, 0), (y1, H / 2), (ym, H), (y0, H)]     # 断面（y, z）= 5 角形
    out = []
    for i in range(len(sec)):
        a, b = sec[i], sec[(i + 1) % len(sec)]
        p0, p1, p2, p3 = (-L / 2, a[0], a[1]), (L / 2, a[0], a[1]), (L / 2, b[0], b[1]), (-L / 2, b[0], b[1])
        out += [(p0, p1, p2), (p0, p2, p3)]
    for x in (-L / 2, L / 2):
        for i in range(1, len(sec) - 1):
            out.append(((x, sec[0][0], sec[0][1]), (x, sec[i][0], sec[i][1]), (x, sec[i + 1][0], sec[i + 1][1])))
    return out


def main():
    meas = json.load(io.open(os.path.join(OUT, "intake_measure.json"), encoding="utf-8"))
    base = json.load(io.open(os.path.join(OUT, "intake0.json"), encoding="utf-8"))
    print("対照: 解析の箱 = %.2f%%（0%% になること）｜ そいだ箱 = %.2f%%（解析値 12.50%%）" % (
        100 * carved_fraction(SIL.box_tris(10, 2, 1.8), (-5, -1, 0), (5, 1, 1.8)), 100 * carved_fraction(chamfer_tris(10, 2, 1.8), (-5, -1, 0), (5, 1, 1.8))))
    print("| 鍵 | 見えない当たり 6 方向（全体）| 機体の帯（箱の高さの 8%〜56% = 1.8m の箱で床 +0.15〜1.0m）| 偶奇の判定（intake0）全体 / 帯 |")
    res = {}
    for key in I0.NEW:
        if key not in I0.BOXY:
            continue
        tris, ext = I0.load_local(key, meas[key])
        L, T, H = ext
        lo, hi = (-L / 2, -T / 2, 0.0), (L / 2, T / 2, H)
        Hd = base[key]["order"][2]
        b0, b1 = 0.15 / Hd, min(1.0, 1.0 / Hd)
        a = carved_fraction(tris, lo, hi)
        b = carved_fraction(tris, lo, hi, band=(b0, b1))
        res[key] = {"hull": a, "hull_band": b}
        print("| %s | %.2f%% | %.2f%% | %.2f%% / %.2f%% |" % (key, 100 * a, 100 * b, 100 * base[key]["inv"], 100 * base[key]["inv_band"]))
    json.dump(res, io.open(os.path.join(OUT, "intake0_hull.json"), "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
