# -*- coding: utf-8 -*-
"""HUD4e:「倒されました」の前と後（明るい時・暗い時・残り 1.15 秒の見本の場面）を並べる + 周りの画面の色づき（光のにじみ）を数える。
  色づき = 字の周りの環（字の箱の外 12〜120 px・字の画素は除く）で、光なしの枚（GlowK 0）との差 = 赤み（R − (G + B) / 2）の平均の増え・ΔE（CIELAB）の平均"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = "C:/xgear_tools/hud4e/shot_P17r/"
MAP = {"b_bright": "rs_b_hi", "a_bright": "rs_a_hi", "b_dark": "rs_b_lo", "a_dark": "rs_a_lo", "n_bright": "rs_n_hi", "n_dark": "rs_n_lo", "b_bright2": "rs_b_hi2"}
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
im = {k: Image.open(D + MAP[k] + "_s_1_start.png").convert("RGB") for k in MAP}

# 並べ: 2 × 2（左 = 前・右 = 後 / 上 = 明るい時・下 = 暗い時）
box = (330, 110, 1590, 560)
s = 0.75
w, h = int((box[2] - box[0]) * s), int((box[3] - box[1]) * s)
c = Image.new("RGB", (w * 2 + 20, (h + 40) * 2 + 40), (14, 18, 26))
d = ImageDraw.Draw(c)
d.text((10, 6), "前（光のにじみ 1 倍・字の最も暗い 0.35）", fill=(240, 240, 240), font=F)
d.text((w + 30, 6), "後（光のにじみ 0.35 倍・振れ幅 = 字の半分・字の最も暗い 0.20）", fill=(240, 240, 240), font=F)
for r, ph in enumerate(("bright", "dark")):
    y = 40 + r * (h + 40)
    d.text((10, y), "明るい時（点滅の頂）" if ph == "bright" else "暗い時（点滅の底）", fill=(255, 220, 120), font=F)
    for j, pre in enumerate(("b_", "a_")):
        c.paste(im[pre + ph].crop(box).resize((w, h), Image.LANCZOS), (j * (w + 20), y + 34))
c.save("C:/xgear_tools/hud4e/cmp/resp_title_2x2.png")

# 色づきの数え
def lab(a):
    a = a / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = a @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


tb = (519, 259, 519 + 872, 259 + 138)   # 字の箱（1920 × 1080 の座標）
A = {k: np.asarray(v).astype(float) for k, v in im.items()}
yy, xx = np.mgrid[0:1080, 0:1920]
dx = np.maximum(np.maximum(tb[0] - xx, xx - tb[2]), 0)
dy = np.maximum(np.maximum(tb[1] - yy, yy - tb[3]), 0)
dist = np.sqrt(dx ** 2 + dy ** 2)
ring = (dist >= 12) & (dist <= 120)
print("環の画素 %d（字の箱の外 12〜120 px）" % ring.sum())
for ph in ("bright", "dark"):
    ref = A["n_" + ph]
    Lr = lab(ref)
    for pre, nm in (("b_", "前"), ("a_", "後")):
        x = A[pre + ph]
        red = ((x[..., 0] - (x[..., 1] + x[..., 2]) / 2) - (ref[..., 0] - (ref[..., 1] + ref[..., 2]) / 2))[ring].mean()
        de = np.sqrt(((lab(x) - Lr) ** 2).sum(-1))[ring]
        print("%s・%s: 赤みの増え %.2f（0〜255）・ΔE 平均 %.2f・ΔE > 2 の画素 %.1f %%" % ("明るい時" if ph == "bright" else "暗い時", nm, red, de.mean(), 100.0 * (de > 2).mean()))
# 陰性対照（同じ設定の 2 枚 = 世界の揺れ）
x, ref = A["b_bright2"], A["b_bright"]
de = np.sqrt(((lab(x) - lab(ref)) ** 2).sum(-1))[ring]
print("陰性対照（前の明るい時 2 枚）: ΔE 平均 %.2f・ΔE > 2 の画素 %.1f %%" % (de.mean(), 100.0 * (de > 2).mean()))
# 字の明るさ（字の箱の中の明るい画素の平均）= 点滅の振れ
for k in ("b_bright", "b_dark", "a_bright", "a_dark", "n_bright", "n_dark"):
    t = A[k][tb[1]:tb[3], tb[0]:tb[2]].mean(-1)
    print("字の箱の中: %s 明るい画素（上位 5 %%）の平均 %.1f" % (k, np.percentile(t, 95)))
