# -*- coding: utf-8 -*-
"""被弾の波紋（C-369）の測り方（締める回で作り直した物）。

  同じランの中で、波紋の口（xgear.CCFxRipple）を 入 → 切 → 入 → 切 と替えて同じ所を撃った 4 つの連写を比べる。
  当たった点からの距離の輪ごとに、明るさ（L = 0.2126 R + 0.7152 G + 0.0722 B・0〜255）の平均を取り、
    入 − 切（2 本ずつの平均の差）と、雑音の床（入 − 入・切 − 切）を並べる。
  使い方: py -3 -X utf8 z_ring.py <撮影のフォルダ> <入1,切1,入2,切2 の状態番号> <当たった点を推す枚 = 状態:コマ> <静かな枚 = 状態:コマ>
          <窓 x0,y0,x1,y1> <輪の境 例 0,30,70,120,180,260> <コマの範囲 例 0-11>
  🔴 壁は 1 枚を残したまま撃つ（リグの wall: は前の壁の上に乗る）。盾は 2 発目で比べる（1 発目は張られる瞬間の白い出に重なる）。
"""
import sys
import numpy as np
from PIL import Image


def fr(d, b, k):
    return "%s/frame_54_ra_B%d%s.png" % (d, b, "" if k == 0 else "_k%02d" % k)


def L(d, b, k):
    a = np.asarray(Image.open(fr(d, b, k)).convert("RGB")).astype(float)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def main():
    d = sys.argv[1]
    bs = [int(x) for x in sys.argv[2].split(",")]
    hb, hk = [int(x) for x in sys.argv[3].split(":")]
    qb, qk = [int(x) for x in sys.argv[4].split(":")]
    x0, y0, x1, y1 = [int(x) for x in sys.argv[5].split(",")]
    edges = [int(x) for x in sys.argv[6].split(",")]
    k0, k1 = [int(x) for x in sys.argv[7].split("-")]
    df = np.abs(L(d, hb, hk) - L(d, qb, qk))
    m = np.zeros_like(df, dtype=bool); m[y0:y1, x0:x1] = True
    ys, xs = np.nonzero((df > 60) & m)
    cx, cy = xs.mean(), ys.mean()
    print("当たった点（閃光の重心）= (%d, %d)・閃光の画素 %d" % (cx, cy, len(xs)))
    yy, xx = np.mgrid[0:df.shape[0], 0:df.shape[1]]
    rr = np.hypot(xx - cx, yy - cy)
    rings = list(zip(edges[:-1], edges[1:]))
    print("コマ  " + "   ".join("輪 %d-%d px: 入−切 / 入−入 / 切−切" % r for r in rings))
    for k in range(k0, k1 + 1):
        a, b, c, e = (L(d, x, k) for x in bs)
        row = []
        for r0, r1 in rings:
            mm = (rr >= r0) & (rr < r1) & m
            row.append("%+5.1f / %+5.1f / %+5.1f" % ((a[mm].mean() + c[mm].mean()) / 2 - (b[mm].mean() + e[mm].mean()) / 2, a[mm].mean() - c[mm].mean(), b[mm].mean() - e[mm].mean()))
        print("k%02d   " % k + "   ".join(row))


if __name__ == "__main__":
    main()
