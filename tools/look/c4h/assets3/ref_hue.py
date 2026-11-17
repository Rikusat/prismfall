# -*- coding: utf-8 -*-
"""C-4H 段 4: 参照画 concept/ref/CORE_CONQUEST/operator_ref.png の明るく彩度のある画素の色相（数だけ・画素は保存しない）。
   背景（紺）を除く: 明度 ≥ 0.70・彩度 ≥ 0.35。比べる = 機体の発光の色相（emis_color.txt）。"""
import os, sys
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = r"C:\Users\佐藤　陸\prismfall\prismfall\concept\ref\CORE_CONQUEST\operator_ref.png"
a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float64) / 255.0
f = a.reshape(-1, 3)
mx, mn = f.max(1), f.min(1)
d = mx - mn
h = np.zeros(len(f))
nz = d > 1e-9
r, g, b = f[:, 0], f[:, 1], f[:, 2]
rr = nz & (mx == r); h[rr] = (60 * ((g[rr] - b[rr]) / d[rr])) % 360
gg = nz & (mx == g) & ~rr; h[gg] = 60 * ((b[gg] - r[gg]) / d[gg]) + 120
bb = nz & ~rr & ~gg; h[bb] = 60 * ((r[bb] - g[bb]) / d[bb]) + 240
s = np.where(mx > 1e-9, d / np.maximum(mx, 1e-9), 0)
m = (mx >= 0.70) & (s >= 0.35)
print("参照画 %dx%d ｜ 明度 ≥ 0.70・彩度 ≥ 0.35 の画素 %d（%.2f%%）" % (a.shape[1], a.shape[0], m.sum(), 100 * m.mean()))
hh = h[m]
bins = np.arange(0, 361, 30)
hist, _ = np.histogram(hh, bins=bins)
print("  色相の帯（30° ごと・画素の割合）: " + " ".join("%d–%d:%.1f%%" % (bins[i], bins[i + 1], 100 * hist[i] / max(1, hist.sum())) for i in range(len(hist)) if hist[i]))
warm = (hh <= 75) | (hh >= 330)
print("  暖色（330〜75°）の画素 %.1f%% の色相 p5 / p50 / p95 = %.1f / %.1f / %.1f°" % (100 * warm.mean(), *np.percentile(hh[warm & (hh <= 75)], (5, 50, 95))))
red = (hh >= 340) | (hh <= 20)
print("  赤（340〜20°）の画素 %.2f%%（目のレンズの所を含む）" % (100 * red.mean()))
