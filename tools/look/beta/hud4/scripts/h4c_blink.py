# -*- coding: utf-8 -*-
"""HUD4c 1: リスポーンの見出し「倒されました」の点滅を枚から測る（字の画素と、字の外の光のにじみの画素を別に）。
  UE の枚 = xgear.CCHudMock 3・xgear.CCResp4MockRun 1・xgear.CCHudStamp 1（等速）。倒れの始まり = ログ「倒れから 0.0 秒 … 倒れの始まり X 秒」
  明るさ = 線形の値（sRGB → 線形）の平均 − 背景（字の箱の中で全部の枚を通して暗い所）→ いちばん明るい枚で割る = 掛かっている明るさの比
  式 = 最も暗い m + (1 − m)(0.5 + 0.5 cos(2π (T − 0.55) / P))（入りの後 = T ≥ 0.55・出撃の後は止める）に P と m を当てはめる
  py -3 -X utf8 h4c_blink.py <UE の置き場> <出力の jpg>
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h4_cmpG as g  # noqa: E402


def lin(a):
    a = a / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def main():
    d, out = sys.argv[1], sys.argv[2]
    t0 = None
    for ln in open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace"):
        m = re.search(r"倒れの始まり ([\d.]+) 秒", ln)
        if m:
            t0 = float(m.group(1))
            break
    st = g.stamps(d)
    names = sorted(st, key=lambda n: st[n])
    T = {n: st[n] - t0 for n in names}
    # 字の箱（layout 1920 × 1080 = 519, 259, 872.5 × 138）と光の箱（404.5, 140, 1091 × 377）
    tb = (519, 259, 1392, 397)
    gb = (405, 140, 1496, 517)
    TM = {n: (T[n] % 12.5) for n in names}
    use = [n for n in names if T[n] >= 0.6 and 0.6 <= TM[n] <= 9.9]                 # 見出しが出て点滅している枚（全部の巡り）
    bgn = [n for n in names if T[n] >= 0.6 and 10.85 <= TM[n] <= 11.10]              # 見出しが溶けた後・板だけ = 背景
    L = lambda n: lin(np.asarray(Image.open(os.path.join(d, n + ".png")).convert("RGB")).astype(float)).max(axis=2)
    from scipy import ndimage
    ST = np.stack([L(n)[gb[1]:gb[3], gb[0]:gb[2]] for n in use])
    BG = np.stack([L(n)[gb[1]:gb[3], gb[0]:gb[2]] for n in bgn]).mean(axis=0)
    hi = ST.max(axis=0)
    inbox = np.zeros(hi.shape, bool)
    inbox[tb[1] - gb[1]:tb[3] - gb[1], tb[0] - gb[0]:tb[2] - gb[0]] = True
    ink = inbox & ((hi - BG) > 0.30)                                                 # 字の画素 = 明るい時に背景より大きく明るい
    near = ndimage.binary_dilation(ink, iterations=6)
    glow = (~near) & ((hi - BG) > 0.02) & ((hi - BG) < 0.30)                         # 字の外の光のにじみ = 淡く明るくなる所
    vt = np.array([(ST[i][ink] - BG[ink]).mean() for i in range(len(use))])
    vg = np.array([(ST[i][glow] - BG[glow]).mean() for i in range(len(use))])
    tt = np.array([T[n] for n in use])
    print("背景の枚 %d（見出しが溶けた後 = 巡りの 10.85〜11.10 秒）・点滅の枚 %d・字の画素 %d・光のにじみの画素 %d" % (len(bgn), len(use), int(ink.sum()), int(glow.sum())))
    for nm, v in (("字", vt), ("光のにじみ", vg)):
        best = None
        for P in np.arange(1.5, 2.51, 0.005):
            c = 0.5 + 0.5 * np.cos(2 * np.pi * (tt - 0.55) / P)
            X = np.stack([c, np.ones_like(c)], axis=1)
            coef, *_ = np.linalg.lstsq(X, v, rcond=None)
            r = float(np.sum((X @ coef - v) ** 2))
            if best is None or r < best[0]:
                best = (r, P, coef)
        r, P, (pa, qa) = best
        print("%s: 周期 %.3f 秒（口 2.0）・最も暗い所 %.3f（口 0.35 = 明るい所に対する比）・当てはめの残差 %.2e" % (nm, P, qa / (pa + qa), r))
    cc = float(np.corrcoef(vt, vg)[0, 1])
    print("字と光のにじみの相関 %.3f（同じ位相 = 1 に近い）" % cc)
    vmax, gmax = float(vt.max()), float(vg.max())
    # 図: T と明るさ（字・にじみを各々の最大で割る）+ 式
    W, H = 1800, 420
    S = Image.new("RGB", (W, H), (22, 24, 30))
    dr = ImageDraw.Draw(S)
    f = g.font(20)
    x0, x1, y0, y1 = 60, W - 20, 40, H - 50
    tmin, tmax = float(np.floor(tt.min())), float(np.ceil(tt.max()))
    X = lambda t: x0 + (t - tmin) / (tmax - tmin) * (x1 - x0)
    Y = lambda v: y1 - v * (y1 - y0)
    for v in (0.0, 0.35, 1.0):
        dr.line([(x0, Y(v)), (x1, Y(v))], fill=(60, 64, 72))
        dr.text((8, Y(v) - 10), "%.2f" % v, fill=(160, 160, 160), font=f)
    for k in range(int(tmin), int(tmax) + 1):
        dr.line([(X(k), y1), (X(k), y1 + 6)], fill=(120, 120, 120))
        dr.text((X(k) - 6, y1 + 8), "%d" % k, fill=(160, 160, 160), font=f)
    # 式（m = 0.35・P = 2.0）を明るい所 = 1 として = 見出しが点滅している区間（巡りの 0.6〜9.9 秒）だけ
    seg = []
    for t in np.arange(tmin, tmax, 0.02):
        if 0.6 <= (t % 12.5) <= 9.9:
            seg.append((X(t), Y(0.35 + 0.65 * (0.5 + 0.5 * np.cos(2 * np.pi * (t - 0.55) / 2.0)))))
        elif len(seg) > 1:
            dr.line(seg, fill=(120, 200, 255), width=2)
            seg = []
    if len(seg) > 1:
        dr.line(seg, fill=(120, 200, 255), width=2)
    for t, v in zip(tt, vt / max(vmax, 1e-6)):
        dr.ellipse([X(t) - 3, Y(v) - 3, X(t) + 3, Y(v) + 3], fill=(255, 210, 120))
    for t, v in zip(tt, vg / max(gmax, 1e-6)):
        dr.rectangle([X(t) - 2, Y(v) - 2, X(t) + 2, Y(v) + 2], outline=(255, 120, 160))
    dr.text((x0, 8), "「倒されました」の明るさ（線形・明るい所 = 1）: 橙 = 字 / 桃 = 後ろの光のにじみ / 青 = 式（2.0 秒・最も暗い 0.35・入りの後 0.55 秒から明るい所で始まる）・横 = 倒れから秒", fill=(230, 230, 230), font=f)
    S.save(out, quality=90)
    print("→", out)


if __name__ == "__main__":
    main()
