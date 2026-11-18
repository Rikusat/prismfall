# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 参照の結晶の樹の放射の棘を「画素の線」で数える。
   扇の要（棘が集まる点）O を中心に、半径 r の弧（鉛直の上 = 0°・右 = +）で明るい画素の並びを拾う → 棘 1 本 = 半径をまたいで続く明るい筋。
   🔴 参照の画素は読むだけ（出力 = 数の表と、scratch への枚）。
   py -3 -X utf8 ref_radial.py <框 png> <Ox> <Oy> <r0> <r1> <dr> [<明るさの閾値 L = 105>] [<枚の出力 png>]"""
import math
import sys

import numpy as np
from PIL import Image

src = sys.argv[1]
Ox, Oy = float(sys.argv[2]), float(sys.argv[3])
r0, r1, dr = float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
thr = float(sys.argv[7]) if len(sys.argv) > 7 else 105.0
out_png = sys.argv[8] if len(sys.argv) > 8 else None
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float64)
H, W = im.shape[:2]
L = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
M = L > thr
DA = 0.25
angs = np.arange(-89.0, 89.0 + 1e-9, DA)
rows = []
r = r0
while r <= r1 + 1e-9:
    xs = Ox + r * np.sin(np.radians(angs))
    ys = Oy - r * np.cos(np.radians(angs))
    ok = (xs >= 0) & (xs < W - 1) & (ys >= 0) & (ys < H - 1)
    v = np.zeros(len(angs), bool)
    xi, yi = np.round(xs[ok]).astype(int), np.round(ys[ok]).astype(int)
    v[ok] = M[yi, xi]
    # 明るい並び（角の連続）= 弧の上の幅 px
    runs = []
    k = 0
    while k < len(v):
        if v[k]:
            j = k
            while j + 1 < len(v) and v[j + 1]:
                j += 1
            a0, a1 = angs[k], angs[j]
            wpx = r * math.radians(a1 - a0 + DA)
            if wpx >= 2.0:
                runs.append((round(0.5 * (a0 + a1), 2), round(wpx, 1)))
            k = j + 1
        else:
            k += 1
    inframe = float(ok.mean())
    rows.append((r, runs, inframe, "".join(("#" if v[q] else ("." if ok[q] else " ")) for q in range(0, len(v), 4))))
    r += dr
print("[REF-RADIAL] %s ｜ 要 O = (%.1f, %.1f) ｜ 半径 %.0f〜%.0f px（%.0f おき）｜ 明るさ L > %.0f ｜ 角 = 鉛直の上から（右 +）" % (src, Ox, Oy, r0, r1, dr, thr))
print("  半径 ｜ 弧の上の明るい並び（中心の角° / 弧の幅 px）")
for r, runs, inf, s in rows:
    print("  %5.0f ｜ 枠の内 %3.0f%% ｜ %s" % (r, 100 * inf, " ".join("%+.1f/%.0f" % q for q in runs)))
print("  角の帯（1 字 = 1°・−89°〜+89°・# = 明るい・. = 暗い・空白 = 枠の外）")
for r, runs, inf, s in rows:
    print("  %5.0f %s" % (r, s))
if out_png:
    from PIL import ImageDraw
    img = Image.open(src).convert("RGB")
    d = ImageDraw.Draw(img)
    for r, runs, inf, s in rows:
        for (a, w) in runs:
            x = Ox + r * math.sin(math.radians(a))
            y = Oy - r * math.cos(math.radians(a))
            d.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=(255, 40, 40))
    d.ellipse([Ox - 3, Oy - 3, Ox + 3, Oy + 3], outline=(255, 255, 0))
    img.save(out_png)
