# -*- coding: utf-8 -*-
"""HUD4e: 部品 v3（今）と v3.3 を、明るい昼の空の前で同じ瞬間（時間を止めた見本の場面）を等倍と 3 倍で並べる。
  入力 = shot_V3day / shot_V33day の pt_all（1920 × 1080）。出力 = C:/xgear_tools/hud4e/cmp/ の所ごとの画（上 = v3・下 = v3.3）"""
import os
from PIL import Image, ImageDraw, ImageFont

D = "C:/xgear_tools/hud4e"
A = Image.open(D + "/shot_V3day/pt_all_s_1_start.png").convert("RGB")
B = Image.open(D + "/shot_V33day/pt_all_s_1_start.png").convert("RGB")
O = D + "/cmp"
os.makedirs(O, exist_ok=True)
try:
    F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
except Exception:  # noqa: BLE001
    F = ImageFont.load_default()

# 所 = (名前, 等倍の箱, 3 倍の箱)
SPOTS = [
    ("ally", (0, 0, 430, 600), (0, 20, 220, 200)),
    ("top", (600, 40, 1320, 200), (900, 40, 1110, 140)),
    ("capbar", (700, 110, 1220, 175), (700, 118, 830, 168)),
    ("panel", (0, 780, 600, 1080), (0, 800, 220, 980)),
    ("store", (1540, 0, 1920, 330), (1580, 20, 1800, 140)),
    ("map", (1560, 720, 1920, 1080), (1580, 740, 1760, 900)),
    ("skills", (560, 860, 1280, 1080), (580, 880, 800, 1060)),
]


def pair(box, k):
    a, b = A.crop(box), B.crop(box)
    if k != 1:
        a = a.resize((a.width * k, a.height * k), Image.NEAREST)
        b = b.resize((b.width * k, b.height * k), Image.NEAREST)
    W, H = a.width, a.height
    c = Image.new("RGB", (W, H * 2 + 60), (14, 18, 26))
    c.paste(a, (0, 28))
    c.paste(b, (0, H + 58))
    d = ImageDraw.Draw(c)
    d.text((6, 4), "v3（今・build_d3）", fill=(240, 240, 240), font=F)
    d.text((6, H + 32), "v3.3（build_e1）", fill=(240, 240, 240), font=F)
    return c


for nm, b1, b3 in SPOTS:
    pair(b1, 1).save("%s/%s_x1.png" % (O, nm))
    pair(b3, 3).save("%s/%s_x3.png" % (O, nm))
print("OK", len(SPOTS))
