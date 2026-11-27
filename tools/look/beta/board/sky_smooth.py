# -*- coding: utf-8 -*-
"""β 空の流れ（docs/80 §13.23）: 滑らかさを数で測る = 「跳び」が無いこと。
   枚 = 撮影の口の早回し（tools/film/shots/sky_lapse*.txt = 1 コマで流れの 1 秒・固定の刻み）か、実速の窓（sky_real.txt = 24 コマで 1 秒）。
   量（どれも 1 秒あたり）:
     dE   画面全体の平均の色（L*a*b*）の差 ΔE76      = 空と光がどれだけ動いたか（雲の流れは平均をほとんど動かさない）
     dL   画面全体の平均の明るさ L* の差
     p99  画素ごとの明るさの差 |ΔL*| の 99 パーセンタイル（480 × 270 に縮めた枚）= 一部だけが跳ぶ物（灯・円盤・雲の出し入れ）
     比   その 1 秒の dE ÷ 前後 10 秒の dE の中央値   = まわりより急に大きい 1 秒（跳び）
   🔴 線（回す前に書いた・2026-11-27）: L1 dE の最大 ≤ 1.0 / L2 比の最大 ≤ 4.0（dE ≥ 0.05 の所だけ数える = 止まっている夜の雑音を跳びと数えない）/ L3 p99 の最大 ≤ 3.0。
      陰性対照（xgear.CCSkyJump = 露出を跳ばした版）は --expect-bad で渡す = L1 か L2 で落ちなければ、この道具は効いていない = rc 1。
   py -3 -X utf8 sky_smooth.py <枚の dir か 撮影の名前> [--step 1（何コマで 1 秒か）] [--t0 0（1 枚目の流れの時刻）] [--expect-bad] [--csv 出力]"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FILM = "C:/UE/XGear5/Saved/FilmShots"
L1, L2, L3 = 1.0, 4.0, 3.0


def lab(rgb):
    c = rgb / 255.0
    l_ = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    X = l_ @ np.array([0.4124, 0.3576, 0.1805]) / 0.95047
    Y = l_ @ np.array([0.2126, 0.7152, 0.0722])
    Z = l_ @ np.array([0.0193, 0.1192, 0.9505]) / 1.08883
    f = lambda t: np.where(t > 0.008856, np.cbrt(t), 7.787 * t + 16.0 / 116.0)
    fx, fy, fz = f(X), f(Y), f(Z)
    return np.stack([116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)], axis=-1)


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    opt = lambda k, d=None: (sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d)
    step, t0 = int(opt("--step", "1")), float(opt("--t0", "0"))
    bad = "--expect-bad" in sys.argv
    d = a[0] if os.path.isdir(a[0]) else "%s/%s/frames" % (FILM, a[0])
    fs = sorted(glob.glob(os.path.join(d, "*.png")))
    assert len(fs) > step + 2, "枚が足りない: %s（%d）" % (d, len(fs))
    # 流しながら読む（全部の枚を一度に持たない = 実速の 8,000 枚で 24 GiB になった）: 平均は枚ごとに 3 つの数・画素の差は step 枚前の L* だけ覚える
    from collections import deque
    mean = np.zeros((len(fs), 3))
    p99 = np.zeros(len(fs) - step)
    ring = deque(maxlen=step + 1)
    for i, p in enumerate(fs):
        lb = lab(np.asarray(Image.open(p).convert("RGB").resize((480, 270), Image.BILINEAR), np.float64))
        mean[i] = lb.reshape(-1, 3).mean(axis=0)
        ring.append(lb[:, :, 0].astype(np.float32))
        if i >= step:
            p99[i - step] = np.percentile(np.abs(ring[-1] - ring[0]), 99)
    dE = np.sqrt(((mean[step:] - mean[:-step]) ** 2).sum(axis=1))
    dL = np.abs(mean[step:, 0] - mean[:-step, 0])
    half = 10 * step
    ratio = np.zeros_like(dE)
    for i in range(len(dE)):
        nb = np.concatenate([dE[max(0, i - half):i:step], dE[i + step:i + half + 1:step]])
        med = np.median(nb) if len(nb) else 0.0
        ratio[i] = dE[i] / max(med, 0.05) if dE[i] >= 0.05 else 0.0
    sec = lambda i: t0 + (i / float(step) if step > 1 else float(i))
    i1, i2, i3 = int(dE.argmax()), int(ratio.argmax()), int(p99.argmax())
    ok1, ok2, ok3 = dE.max() <= L1, ratio.max() <= L2, p99.max() <= L3
    ok = ok1 and ok2 and ok3
    name = os.path.basename(os.path.dirname(d)) if d.endswith("frames") else os.path.basename(d)
    print("[SKY-SMOOTH] %s: 枚 %d・1 秒 = %d コマ・流れの時刻 %.0f〜%.0f 秒" % (name, len(fs), step, t0, sec(len(fs) - 1)))
    print("   L1 画面全体の平均の色の 1 秒差 dE: 最大 %.3f（%.0f 秒）・平均 %.3f・中央値 %.3f ｜ 線 ≤ %.1f → %s" % (dE.max(), sec(i1), dE.mean(), np.median(dE), L1, "✅" if ok1 else "🔴"))
    print("   L2 まわりの 10 秒との比: 最大 %.2f（%.0f 秒・その 1 秒の dE %.3f）｜ 線 ≤ %.1f → %s" % (ratio.max(), sec(i2), dE[i2], L2, "✅" if ok2 else "🔴"))
    print("   L3 画素ごとの明るさの 1 秒差の 99 パーセンタイル: 最大 %.3f（%.0f 秒）・平均 %.3f ｜ 線 ≤ %.1f → %s" % (p99.max(), sec(i3), p99.mean(), L3, "✅" if ok3 else "🔴"))
    print("   明るさ L* の 1 秒差: 最大 %.3f（%.0f 秒）｜ 画面全体の平均の色: 始め L* %.1f a* %.1f b* %.1f → 終わり L* %.1f a* %.1f b* %.1f" % (
        dL.max(), sec(int(dL.argmax())), mean[0, 0], mean[0, 1], mean[0, 2], mean[-1, 0], mean[-1, 1], mean[-1, 2]))
    # 30 秒ごとの帯の最大（どの区間が速いか）
    w = 30 * step
    print("   30 秒ごとの dE の最大: " + " ".join("%.0f〜=%.2f" % (sec(k), dE[k:k + w].max()) for k in range(0, len(dE), w)))
    csv = opt("--csv")
    if csv:
        with open(csv, "w", encoding="utf-8") as fh:
            fh.write("t_sec,dE,dL,p99,ratio,meanL,meanA,meanB\n")
            for i in range(len(dE)):
                fh.write("%.2f,%.4f,%.4f,%.4f,%.3f,%.3f,%.3f,%.3f\n" % (sec(i), dE[i], dL[i], p99[i], ratio[i], mean[i, 0], mean[i, 1], mean[i, 2]))
    if bad:
        hit = (not ok1) or (not ok2)
        print("   陰性対照（わざと跳ばした版）: %s" % ("✅ L1 か L2 で落ちた = 道具は跳びを拾う" if hit else "🔴 落ちなかった = この道具は効いていない"))
        return 0 if hit else 1
    print("   → %s" % ("✅ 跳び無し" if ok else "🔴 線の外が在る"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
