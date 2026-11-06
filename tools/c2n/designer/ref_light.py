# -*- coding: utf-8 -*-
# v3 の光の読み取り（太陽の位置・空の色・雲海・遠景の明るさ）。読むだけ。画素は複製しない（数だけ出す）。
import sys, colorsys
import numpy as np
from PIL import Image

V3 = r"C:\Users\佐藤　陸\prismfall\prismfall\concept\ref\CORE_CONQUEST\map_concept_v3.png"
TOP = r"C:\Users\佐藤　陸\prismfall\prismfall\concept\ref\CORE_CONQUEST\map_concept_top_v1.png"

def srgb_to_lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def lstar(lin):
    Y = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
    return np.where(Y > 216 / 24389, 116 * np.cbrt(Y) - 16, Y * 24389 / 27)

def region(img, x0, y0, x1, y1, name):
    a = np.asarray(img, dtype=np.float64)[y0:y1, x0:x1, :3]
    lin = srgb_to_lin(a)
    L = lstar(lin)
    mean = a.reshape(-1, 3).mean(0)
    h, s, v = colorsys.rgb_to_hsv(*(mean / 255.0))
    print(f"{name:34s} 框({x0},{y0})-({x1},{y1})  sRGB平均 {mean.round(0)}  色相 {h*360:5.0f}°  彩度 {s:.2f}  L* p10/p50/p90 = "
          f"{np.percentile(L,10):5.1f}/{np.percentile(L,50):5.1f}/{np.percentile(L,90):5.1f}")
    return mean

im = Image.open(V3).convert("RGB")
W, H = im.size
print("v3 size", W, H)
a = np.asarray(im, dtype=np.float64)
lin = srgb_to_lin(a)
L = lstar(lin)
# 太陽 = 上半分で最も明るい塊（L* > 97）の重心
upper = L[: H // 2, :]
ys, xs = np.where(upper > 97)
if len(xs):
    print(f"太陽候補 L*>97 の画素 {len(xs)}  重心 x={xs.mean():.0f} y={ys.mean():.0f}  x範囲 {xs.min()}-{xs.max()} y範囲 {ys.min()}-{ys.max()}")
# 上半分の L* > 90 の分布（左右）
for thr in (85, 90, 95):
    ys, xs = np.where(upper > thr)
    if len(xs):
        print(f"  上半分 L*>{thr}: {len(xs)} px  x中央値 {np.median(xs):.0f}  左1/3 {np.sum(xs < W/3)}  中 {np.sum((xs>=W/3)&(xs<2*W/3))}  右1/3 {np.sum(xs >= 2*W/3)}")

print("--- 領域の色（v3）")
region(im, 0, 0, 300, 200, "左上（太陽側の空）")
region(im, 600, 0, 1100, 90, "上中央（天頂寄りの空）")
region(im, 1350, 0, 1672, 120, "右上（反太陽側の空・惑星を含む）")
region(im, 200, 120, 600, 200, "左の山並み（太陽側）")
region(im, 1100, 110, 1500, 200, "右の山並み（反太陽側）")
region(im, 0, 230, 160, 330, "左の雲海・靄")
region(im, 1500, 250, 1672, 400, "右の雲海")
region(im, 0, 420, 120, 560, "左下の雲海")
region(im, 700, 380, 980, 470, "盤面中央の道（コア前）")
region(im, 500, 560, 800, 640, "盤面手前の道")
region(im, 330, 640, 520, 720, "庭（緑の島）")
region(im, 900, 760, 1300, 941, "手前の岩場")
region(im, 780, 180, 900, 380, "コアの結晶")

print("--- 上空図（top_v1）")
it = Image.open(TOP).convert("RGB")
print("top size", it.size)
region(it, 0, 300, 90, 600, "左外の雲海・崖")
region(it, 1360, 300, 1448, 600, "右外の雲海・崖")
region(it, 560, 600, 700, 700, "環の道（南西）")
region(it, 640, 380, 820, 560, "コア")
