# -*- coding: utf-8 -*-
"""tune9 段 1-3: 盤面の最長の直線の下見（配置ファイルの格子 = 計画の当たり・UE を使わない）。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_straight.py data/cc_halo_b.txt [--rad 2.0] [--top 8] [--png out.png]

  格子 = tools/cc_layout.py の Grid（走れる面 − 遮蔽・柱）。機体の半幅 rad m だけ細らせた（膨らませた遮蔽で引いた）面の上で、
  向き 0〜179°（1° ごと）に盤面を回し、行ごとに続けて走れる長さを数える = その向きの直線の長さ（前後どちら向きでも同じ線）。
  🔴 配置ファイルに無い物（結晶の樹・橋・葉・可動の閂・増築の資産）は数えない = 長めに出る。UE の中の当たりで測り直す（段 1 のビルドの xgear.CCStraightProbe）。
"""
import argparse
import math
import os
import sys

import numpy as np
from scipy import ndimage

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_layout as CL  # noqa: E402


def runs_max(row):
    """1 次元の 0/1 → 最長の 1 の続き（長さ・始め）"""
    if not row.any():
        return 0, -1
    d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
    s = np.where(d == 1)[0]
    e = np.where(d == -1)[0]
    k = int(np.argmax(e - s))
    return int(e[k] - s[k]), int(s[k])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("layout")
    ap.add_argument("--rad", type=float, default=2.0, help="機体の半幅 + 余白 m（遮蔽を膨らませる量）")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--step", type=float, default=1.0, help="向きの刻み °")
    a = ap.parse_args()
    L = CL.load(a.layout)
    G = CL.Grid(L)
    free = np.zeros((G.ny, G.nx), dtype=bool)
    for j in range(G.ny):
        w = np.frombuffer(bytes(G.walk[j]), dtype=np.uint8)
        c = np.frombuffer(bytes(G.cov[j]), dtype=np.uint8)
        free[j] = (w == 1) & (c == 0)
    r_cells = max(1, int(math.ceil(a.rad / G.r)))
    yy, xx = np.mgrid[-r_cells:r_cells + 1, -r_cells:r_cells + 1]
    disk = (xx * xx + yy * yy) <= r_cells * r_cells
    ok = ndimage.binary_erosion(free, structure=disk, border_value=0)   # 機体の半幅だけ細らせた面
    print("[T9-STRAIGHT] %s ｜ 格子 %.2f m・%d × %d・走れる面 %.0f m²・細らせた面（半幅 %.1f m）%.0f m²" % (
        L["params"].get("name", "?"), G.r, G.nx, G.ny, free.sum() * G.r * G.r, a.rad, ok.sum() * G.r * G.r))
    res = []
    H, W = ok.shape
    cy0, cx0 = (H - 1) / 2.0, (W - 1) / 2.0
    for deg in np.arange(0.0, 180.0, a.step):
        # 盤面を −deg 回す = 向き deg の線が行（x の向き）に並ぶ。最近傍（形を太らせない）
        rot = ndimage.rotate(ok.astype(np.uint8), -deg, reshape=True, order=0, mode="constant", cval=0).astype(bool)
        best, bj, bi = 0, -1, -1
        for j in range(rot.shape[0]):
            n, s = runs_max(rot[j])
            if n > best:
                best, bj, bi = n, j, s
        if best <= 0:
            continue
        # 回した盤面の行 bj・列 bi..bi+best → 元の格子へ戻す（中心のまわりに +deg 回す）
        Hr, Wr = rot.shape
        cyr, cxr = (Hr - 1) / 2.0, (Wr - 1) / 2.0
        ang = math.radians(deg)
        def back(i, j):
            x, y = i - cxr, j - cyr
            xo = x * math.cos(ang) - y * math.sin(ang)
            yo = x * math.sin(ang) + y * math.cos(ang)
            return G.x0 + (xo + cx0 + 0.5) * G.r, G.y0 + (yo + cy0 + 0.5) * G.r
        p0 = back(bi, bj)
        p1 = back(bi + best - 1, bj)
        res.append((best * G.r, deg, p0, p1))
    res.sort(key=lambda t: -t[0])
    print("[T9-STRAIGHT] 向きごとの最長（上位 %d・格子の座標 = 配置ファイルの m）:" % a.top)
    seen = []
    for ln, deg, p0, p1 in res:
        if any(abs(deg - d) < 6 or abs(abs(deg - d) - 180) < 6 for d in seen):
            continue
        seen.append(deg)
        print("    %6.1f m ｜ 向き %5.1f° ｜ (%.1f, %.1f) → (%.1f, %.1f)" % (ln, deg, p0[0], p0[1], p1[0], p1[1]))
        if len(seen) >= a.top:
            break
    print("[T9-STRAIGHT] 最長 = %.1f m（🔴 配置ファイルの当たりだけ = 増築の資産を数えていない = 長めに出る）" % (res[0][0] if res else 0.0))


if __name__ == "__main__":
    main()
