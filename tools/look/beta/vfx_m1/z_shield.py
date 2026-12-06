# -*- coding: utf-8 -*-
"""盾に当たった時の光（docs/78 §5z-13 判定 5・controls.md §5）の測り方。撮る組 = run_s1.py の shh（2 周 × 5 版・同じラン）。

  py -3 -X utf8 tools/look/beta/vfx_m1/z_shield.py <撮影のフォルダ> [--box x0,y0,x1,y1] [--hit x,y] [--ref 5] [--hitk 8] [--end 15]

  版と状態の番号（shh の並び）: 切・破裂 重 = B4 / B14・今 = B6 / B16・口 1 = B8 / B18・口 2 = B10 / B20・切・口 2 の破裂 = B12 / B22
  ① 見え続ける = 相手の箱の中で、当たる前（ref）に赤かった画素のうち、そのコマでも赤い割合（%）。線 = 当たったコマから全部 50% 以上
  ② 当たった事が読める = 当たった点の円（半径 35 px）の明るさ − 当たる前（当たったコマから 3 コマの最大）。線 +30
  ③ 盾が受けた事が読める = 当たった点からの輪（35〜80・80〜160 px）の明るさの「入 − 同じ破裂の切」の山。線 +8・雑音の床 = 1 周目 − 2 周目
  🔴 箱は画で決める（赤い画素から自動で決めると盾の線と柱が入る = controls.md §5-4）。当たった点の既定 = 「今 − 切」の白熱の重心（--hit で上書き）
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")
V = {"切・重": (4, 14), "今": (6, 16), "口 1": (8, 18), "口 2": (10, 20), "切・口 2": (12, 22)}
PAIR = {"今": "切・重", "口 1": "切・重" , "口 2": "切・口 2"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("d")
    ap.add_argument("--box", default="500,368,632,432")
    ap.add_argument("--hit", default="")
    ap.add_argument("--ref", type=int, default=5)
    ap.add_argument("--hitk", type=int, default=8)
    ap.add_argument("--end", type=int, default=15)
    ap.add_argument("--pair1", default="")   # 口 1 の比べる切（作り直した版 = 口 1 は軽い破裂 → "切・口 2"）
    a = ap.parse_args()
    if a.pair1:
        PAIR["口 1"] = a.pair1

    def fr(b, k):
        return os.path.join(a.d, "frame_54_ra_B%d%s.png" % (b, "" if k == 0 else "_k%02d" % k))

    cache = {}

    def rgb(b, k):
        if (b, k) not in cache:
            cache[(b, k)] = np.asarray(Image.open(fr(b, k)).convert("RGB")).astype(float)
        return cache[(b, k)]

    def lum(x):
        return 0.2126 * x[..., 0] + 0.7152 * x[..., 1] + 0.0722 * x[..., 2]

    def red(x):
        r, g, b = x[..., 0], x[..., 1], x[..., 2]
        return (r > 150) & (g < 95) & (b < 115) & (r - g > 90)

    # 当たったコマの確かめ（盾のあたりの前のコマとの差 = 当たったコマで跳ぶ）
    for nm, (b0, _b1) in V.items():
        dd = [float(np.abs(lum(rgb(b0, k)) - lum(rgb(b0, k - 1)))[300:520, 420:780].mean()) for k in range(a.hitk - 2, a.hitk + 2)]
        print("  差（k%02d〜k%02d）%-6s %s" % (a.hitk - 2, a.hitk + 1, nm, " ".join("%.1f" % x for x in dd)))
    if a.hit:
        cx, cy = [float(v) for v in a.hit.split(",")]
    else:
        pts = []
        for j in (0, 1):
            d = lum(rgb(V["今"][j], a.hitk + 1)) - lum(rgb(V["切・重"][j], a.hitk + 1))
            d[:300] = 0; d[520:] = 0; d[:, :420] = 0; d[:, 800:] = 0
            ys, xs = np.nonzero(d > 25)
            pts.append((xs.mean(), ys.mean()))
        cx, cy = float(np.mean([p[0] for p in pts])), float(np.mean([p[1] for p in pts]))
        print("  当たった点 = 「今 − 切」の白熱の重心 (%.0f, %.0f)（2 周の差 %.1f px）" % (cx, cy, float(np.hypot(pts[0][0] - pts[1][0], pts[0][1] - pts[1][1]))))
    x0, y0, x1, y1 = [int(v) for v in a.box.split(",")]
    yy, xx = np.mgrid[0:900, 0:1600]
    rr = np.hypot(xx - cx, yy - cy)
    disc, a1, a2 = rr < 35, (rr >= 35) & (rr < 80), (rr >= 80) & (rr < 160)
    K = list(range(a.hitk, a.end + 1))
    out = {"box": [x0, y0, x1, y1], "hit": [cx, cy], "ret": {}, "disc": {}, "ring": {}}
    print("① 見え続ける = 相手の赤の残り %%（k%02d = 当たったコマ … k%02d = +%d ms）・線 全部 50%% 以上" % (a.hitk, a.end, round((a.end - a.hitk) * 33.3)))
    for nm, bs in V.items():
        for j, b in enumerate(bs):
            ref = rgb(b, a.ref)
            m0 = red(ref[y0:y1, x0:x1])
            r = [100.0 * (red(rgb(b, k)[y0:y1, x0:x1]) & m0).sum() / max(int(m0.sum()), 1) for k in K]
            out["ret"]["%s %d" % (nm, j + 1)] = r
            print("   %-6s %d 周目: %s ｜ 50%% 未満 %d コマ・最小 %.0f%%" % (nm, j + 1, " ".join("%3.0f" % v for v in r), sum(1 for v in r if v < 50), min(r)))
    print("② 当たった点の円（半径 35 px）の明るさ − 当たる前（当たったコマから 3 コマの最大）・線 +30")
    for nm, bs in V.items():
        v = [max(float(lum(rgb(b, k))[disc].mean() - lum(rgb(b, a.ref))[disc].mean()) for k in K[:3]) for b in bs]
        out["disc"][nm] = v
        print("   %-6s %+.1f / %+.1f" % (nm, v[0], v[1]))
    print("③ 盾が受けた = 輪の明るさの「入 − 同じ破裂の切」の山・線 +8（雑音の床 = 同じ版の 1 周目 − 2 周目の最大）")
    for nm, o in PAIR.items():
        for rn, msk in (("35〜80", a1), ("80〜160", a2)):
            pk = [max(float(lum(rgb(V[nm][j], k))[msk].mean() - lum(rgb(V[o][j], k))[msk].mean()) for k in K) for j in (0, 1)]
            nf = max(abs(float(lum(rgb(V[nm][0], k))[msk].mean() - lum(rgb(V[nm][1], k))[msk].mean())) for k in K)
            out["ring"]["%s %s" % (nm, rn)] = pk + [nf]
            print("   %-4s − %-6s 輪 %-7s px: 山 %+.1f / %+.1f ｜ 雑音の床 %.1f" % (nm, o, rn, pk[0], pk[1], nf))
    # 参考（撮る前には無かった数え方・決めには使わない = controls.md §5-6）: 赤み = 当たる前に赤かった画素のうち「赤 − 緑青の大きい方 ≥ 40」（桃色も赤）/ 形の残り = 箱の明るさの、当たる前との相関
    def hue(x):
        return (x[..., 0] - np.maximum(x[..., 1], x[..., 2])) >= 40
    def ncc(p, q):
        p = p - p.mean(); q = q - q.mean()
        return float((p * q).sum() / np.sqrt((p * p).sum() * (q * q).sum() + 1e-9))
    print("参考（決めには使わない）= 赤み %%（桃色も赤）・形の残り（相関）k%02d〜k%02d" % (a.hitk, a.hitk + 4))
    out["hue"], out["ncc"] = {}, {}
    for nm, bs in V.items():
        for j, b in enumerate(bs):
            ref = rgb(b, a.ref)[y0:y1, x0:x1]; m0 = red(ref)
            hv = [100.0 * (hue(rgb(b, k)[y0:y1, x0:x1]) & m0).sum() / max(int(m0.sum()), 1) for k in K[:5]]
            nv = [ncc(lum(rgb(b, k)[y0:y1, x0:x1]), lum(ref)) for k in K[:5]]
            out["hue"]["%s %d" % (nm, j + 1)] = hv; out["ncc"]["%s %d" % (nm, j + 1)] = nv
            print("   %-6s %d 周目: 赤み %s ｜ 形 %s" % (nm, j + 1, " ".join("%3.0f" % v for v in hv), " ".join("%.2f" % v for v in nv)))
    json.dump(out, open(os.path.join(a.d, "z_shield.json"), "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
