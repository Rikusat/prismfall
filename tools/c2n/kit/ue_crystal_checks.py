# -*- coding: utf-8 -*-
"""C-2N-C: 結晶の見えの検査（建てた枚から・型抜きは ue_mark_frac.marked = 印の A/B）。

  ① 段（docs/80 §7.3「下が暗く上が明るい」= 頂点の色 R）が効いているか: 群生の型抜きを画面の上の群れ（連結成分・300 画素以上）に分け、
     群れごとに、その群れの縦の範囲の上 1/3 と下 1/3 の明るさ L* の差（上 − 下）を、段の無い版（前の枚）と段のある版（後の枚）で並べる。
     🔴 日の当たり方でも上が明るくなりうる = 差の差で見る。🔴 型抜き全体の上下で割ると「遠い群れ（上）と近い群れ（下）」を比べてしまい、段が測れなかった（1 回目）。
  ② 白い照り返しの点（v201）: 群生の型抜きの中の「ほぼ白（L* > 95・彩度 < 5）」の小さな塊（2〜40 画素）を数える。
     群生は菫 = 白い画素は照り返しか、白い芯（材 CRYS_WHITE）の飛び。🔴 コアは無色（白い光は設計）なので数えない。
  ③ 状態のリグの A（中立・ブルームと霧を建てたままへ戻した枚）と、同じビルドの素の框の差（コアの型抜きの中の ΔE）= 戻し方が建てた絵を再現するか。
  ④ 🔴 コアの白い筋（C-2N-C 再点検 N2）: コアの型抜きの中で、いちばん明るい成分 ≥ 0.93（237/255）の画素の数と、コアの画素の最大（状態のリグの A = 中立・ブルームあり）。
     ② はコアを数えない（コアは無色の光が設計）= 白い筋を見落とした。白飛びの手前の帯を数える。

  使い方: py -3 -X utf8 tools/c2n/kit/ue_crystal_checks.py --state <状態のランの dir> --before <段なしの dir> --after <段ありの dir> --names m1,d1,gw
"""
import argparse
import glob
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ue_mark_frac import _lab, marked  # noqa: E402


def fr(d, name, sfx=""):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s%s.png" % (name, sfx))))
    return c[0] if c else None


def lab_of(p):
    return _lab(np.asarray(Image.open(p).convert("RGB")))


def gradient(lab, m):
    ys, xs = np.nonzero(m)
    if len(ys) < 50:
        return None
    y0, y1 = ys.min(), ys.max()
    h = y1 - y0 + 1
    top = m.copy()
    top[y0 + h // 3:, :] = False
    bot = m.copy()
    bot[:y1 - h // 3 + 1, :] = False
    if top.sum() < 20 or bot.sum() < 20:
        return None
    return float(lab[..., 0][top].mean() - lab[..., 0][bot].mean()), int(top.sum()), int(bot.sum())


def components(mask, min_px=300):
    """4 近傍の連結成分（画素の添字の配列）= 画面の上の群れ 1 つずつ"""
    H, W = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    out = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        pts = []
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if len(pts) >= min_px:
            out.append(np.array(pts))
    return out


def gradient_blobs(lab, comps):
    """群れごとに、その群れの縦の範囲の上 1/3 − 下 1/3 の L*（群れの画素の数で重みづけた平均）= 根元 → 先端の段を同じ結晶の上で見る"""
    num = den = 0.0
    for pts in comps:
        ys = pts[:, 0]
        y0, y1 = ys.min(), ys.max()
        h = y1 - y0 + 1
        if h < 9:
            continue
        top = pts[ys < y0 + h / 3.0]
        bot = pts[ys > y1 - h / 3.0]
        if len(top) < 10 or len(bot) < 10:
            continue
        d = lab[top[:, 0], top[:, 1], 0].mean() - lab[bot[:, 0], bot[:, 1], 0].mean()
        num += d * len(pts)
        den += len(pts)
    return (num / den, int(den)) if den else None


def blobs(mask, lo=2, hi=40):
    """4 近傍の連結成分の大きさ（scipy なし）"""
    H, W = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    sizes = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        q = deque([(y, x)])
        seen[y, x] = True
        n = 0
        while q:
            cy, cx = q.popleft()
            n += 1
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = cy + dy, cx + dx
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        sizes.append(n)
    small = [s for s in sizes if lo <= s <= hi]
    return len(small), sum(small), len(sizes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--names", default="m1,d1,gw,ge,osw,ose,v3,d6")
    ap.add_argument("--m0", default="_B8")
    ap.add_argument("--core", default="_B9")
    ap.add_argument("--crys", default="_B11")
    a = ap.parse_args()
    print("框      | 群生の型抜き % | ① 群れごとの上−下の L*（段なし → 段あり）= 差 | ② 白い小さな塊（段あり / 段なし）| ③ 状態の A ↔ 素の框（コアの ΔE の平均 / 95 百分位）| ④ コアの ≥0.93 の画素 / 最大")
    for n in a.names.split(","):
        p0, pc, pk = fr(a.state, n, a.m0), fr(a.state, n, a.crys), fr(a.state, n, a.core)
        pb, pa, pA = fr(a.before, n), fr(a.after, n), fr(a.state, n, "_A")
        if not (p0 and pc and pb and pa):
            print("%-7s | 🔴 枚が無い（%s）" % (n, [x for x, y in (("M0", p0), ("crys", pc), ("before", pb), ("after", pa)) if not y]))
            continue
        mc = marked(p0, pc)
        Lb, La = lab_of(pb), lab_of(pa)
        comps = components(mc)
        gb, ga = gradient_blobs(Lb, comps), gradient_blobs(La, comps)
        Ca = np.hypot(La[..., 1], La[..., 2])
        Cb = np.hypot(Lb[..., 1], Lb[..., 2])
        wa = blobs(mc & (La[..., 0] > 95) & (Ca < 5))
        wb = blobs(mc & (Lb[..., 0] > 95) & (Cb < 5))
        s3 = s4 = "—"
        if pk and pA:
            mk = marked(p0, pk)
            if mk.any():
                dE = np.linalg.norm(lab_of(pA)[mk] - La[mk], axis=-1)
                s3 = "%.1f / %.1f（%d 画素）" % (dE.mean(), np.percentile(dE, 95), mk.sum())
                rgbA = np.asarray(Image.open(pA).convert("RGB")).max(axis=-1)
                s4 = "%d 画素 / %d" % (int((rgbA[mk] >= 237).sum()), int(rgbA[mk].max()))
        g1 = "%+.1f" % gb[0] if gb else "—"
        g2 = "%+.1f" % ga[0] if ga else "—"
        dd = "%+.1f" % (ga[0] - gb[0]) if (ga and gb) else "—"
        print("%-7s | %5.2f%% | %s → %s = %s | %d 個 %d 画素 / %d 個 %d 画素 | %s | %s" % (
            n, 100.0 * mc.mean(), g1, g2, dd, wa[0], wa[1], wb[0], wb[1], s3, s4))


if __name__ == "__main__":
    main()
