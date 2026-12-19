# -*- coding: utf-8 -*-
"""HUD4l 手順 2（見えの確かめ）: 対戦のクライアントの直す前（xgear.LAClient 0）・直した後（1）と、確認部屋と同じ 1 人の起動の枚を並べて、箱ごとの色の数を出す。
  数 = 箱の中の画素の (R, G, B) の平均・彩度の平均（HSV の S × 100）・明るい画素（L > 0.85）の割合（光のにじみの広がりの目安）。
  使い方: py -3 -X utf8 sheet_cv.py <出す jpg> <ラベル>=<枚> [<ラベル>=<枚> ...]   （最初の 2 枚の差も出す）
  箱 = 1920 × 1080 の座標（HUD の部品を避けた所・出撃点からコアを向いた画角 = 画素の基準の昼の場面と同じ框）"""
import colorsys
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
src = [a.split("=", 1) for a in sys.argv[2:]]
BOX = {"空（左上）": (420, 230, 640, 330), "空（右上）": (1280, 230, 1500, 330), "遠くの建物（左）": (300, 330, 640, 420), "遠くの建物（右）": (1280, 330, 1620, 420),
       "床（手前の左）": (200, 640, 700, 760), "床（手前の右）": (1220, 640, 1720, 760), "画面の全部（HUD を含む）": (0, 0, 1920, 1080)}


def stats(a, b):
    x0, y0, x1, y1 = b
    p = a[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32) / 255.0
    mx, mn = p.max(1), p.min(1)
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
    l = 0.2126 * p[:, 0] + 0.7152 * p[:, 1] + 0.0722 * p[:, 2]
    return p.mean(0) * 255, s.mean() * 100, (l > 0.85).mean() * 100


ims = []
for lab, p in src:
    im = Image.open(p).convert("RGB")
    if im.size != (1920, 1080):
        im = im.resize((1920, 1080), Image.LANCZOS)
    ims.append((lab, np.asarray(im)))
print("箱 ｜ " + " ｜ ".join(lab for lab, _ in ims))
for k, b in BOX.items():
    row = []
    for lab, a in ims:
        m, s, hi = stats(a, b)
        row.append("RGB %5.1f %5.1f %5.1f・彩度 %4.1f・明るい %4.1f %%" % (m[0], m[1], m[2], s, hi))
    print("%s ｜ %s" % (k, " ｜ ".join(row)))
if len(ims) >= 2:
    d = np.abs(ims[0][1].astype(np.int16) - ims[1][1].astype(np.int16)).max(2)
    print("最初の 2 枚の差: 色の差 > 24 の画素 %.2f %%・平均 %.2f 階調" % ((d > 24).mean() * 100, d.mean()))
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
W, H = 960, 540
cols = 2
rows = (len(ims) + 1) // 2
sheet = Image.new("RGB", (W * cols + 12, (H + 34) * rows + 4), (18, 18, 22))
dr = ImageDraw.Draw(sheet)
for i, (lab, a) in enumerate(ims):
    x, y = (i % cols) * (W + 12), (i // cols) * (H + 34)
    dr.text((x + 6, y + 4), lab, fill=(235, 235, 235), font=F)
    sheet.paste(Image.fromarray(a).resize((W, H), Image.LANCZOS), (x, y + 34))
sheet.save(out, quality=86)
print("画 =", out, sheet.size)
