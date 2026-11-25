# -*- coding: utf-8 -*-
"""台地の案 2（距離 × 2.8）の撮り直し: 外環（r 215・床 + 5 m）から外へ 8 方向の水平線の帯を、案 2（A）と案 1（B = MesaFarR 2.0）で並べる + 台地の濃さの数。
   濃さ = 帯（y 405〜462）の中で、行ごとの中央値からの明るさの差の 99.5 パーセンタイル（台地が無い = 空と雲だけ = 小さい）。
   🔴 台地の在る所の判定は「案 1 と案 2 の差が出る画素」= 同じランの 2 状態の差（ほかは同じ）。差の画素の中で、案 2 の背景との差の中央値 = 台地の濃さ"""
import glob
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RUN = "C:/xgear_tools/board/f2_mesa2"
OUT = r"C:\Users\佐藤　陸\prismfall\prismfall\assets\preview\CC\P10_11_mesa_plan2_8dirs.jpg"
DIRS = [("eo0", "東"), ("eo45", "北東"), ("eo90", "北（赤の側）"), ("eo135", "北西"), ("eo180", "西（渓谷・夕日）"), ("eo225", "南西"), ("eo270", "南（青の側）"), ("eo315", "南東")]
Y0, Y1 = 395, 470
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 20)


def load(fr, st):
    g = [p for p in glob.glob("%s/frame_*_%s_%s.png" % (RUN, fr, st)) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (fr, st)]
    return np.asarray(Image.open(g[0]).convert("RGB"), np.float32)


def lum(a):
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


rows = []
print("方向           | 台地の画素（案1↔案2 で動いた画素の帯の内の割合）| 案 2 の台地の濃さ（背景との明るさの差の中央値）| 案 1 の濃さ")
for fr, nm in DIRS:
    A, B = load(fr, "A"), load(fr, "B")
    la, lb = lum(A[Y0:Y1]), lum(B[Y0:Y1])
    moved = np.abs(la - lb) > 6.0
    bgA = np.median(la, axis=1, keepdims=True)
    bgB = np.median(lb, axis=1, keepdims=True)
    # 台地の画素 = 案 2 では背景から外れている画素（案 2 の台地）/ 案 1 では背景から外れている画素（案 1 の台地）
    devA, devB = np.abs(la - bgA), np.abs(lb - bgB)
    mA = moved & (devA > 3.0)
    mB = moved & (devB > 3.0)
    cA = float(np.median(devA[mA])) if mA.any() else 0.0
    cB = float(np.median(devB[mB])) if mB.any() else 0.0
    print("%-14s | 案 2 %.2f%% / 案 1 %.2f%% | %.1f | %.1f" % (nm, 100 * mA.mean(), 100 * mB.mean(), cA, cB))
    rows.append((fr, nm, cA, cB, 100 * mA.mean(), 100 * mB.mean()))
# 並べた 1 枚（方向ごとに 案 2 / 案 1 の帯）
W = 1600
band_h = Y1 - Y0 + 40
sheet = Image.new("RGB", (W, band_h * 2 * len(DIRS)), (20, 20, 24))
d = ImageDraw.Draw(sheet)
y = 0
for fr, nm, cA, cB, pA, pB in rows:
    for st, lab, c in (("A", "案 2（既定）", cA), ("B", "案 1（前の既定）", cB)):
        g = [p for p in glob.glob("%s/frame_*_%s_%s.png" % (RUN, fr, st)) if os.path.basename(p).split("_", 2)[2] == "%s_%s.png" % (fr, st)][0]
        im = Image.open(g).convert("RGB").crop((0, Y0 - 40, W, Y1))
        sheet.paste(im, (0, y))
        t = "%s へ・%s" % (nm, lab)      # 🔴 数（濃さ）は札に出さない = 東・西は外環の門の塔が手前を塞ぎ、門の石を拾う（判断は画で）
        tw = d.textlength(t, font=F)
        d.rectangle([0, y, tw + 12, y + 28], fill=(10, 10, 16))
        d.text((6, y + 2), t, fill=(255, 255, 255), font=F)
        y += band_h
sheet = sheet.resize((1200, int(sheet.height * 1200 / W)), Image.LANCZOS)
sheet.save(OUT, quality=88)
print(OUT, sheet.size)
