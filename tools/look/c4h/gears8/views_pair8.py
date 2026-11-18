# -*- coding: utf-8 -*-
"""C-4H 段 8: 長手の両端（+軸 と −軸）を同じ大きさで並べ、真上の大写しを添える下見の枚（scratch へだけ）。
   py -3 -B -X utf8 views_pair8.py <scratch の dir> <原本の名前> <長手の軸 X|Z> [大きさ px]"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT, name, ax = sys.argv[1], sys.argv[2], sys.argv[3]
S = int(sys.argv[4]) if len(sys.argv) > 4 else 460
os.makedirs(OUT, exist_ok=True)
FONT = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 18)
G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", name + ".glb"))
P = G["P"]
c = (P.min(0) + P.max(0)) / 2
half = float(np.max(P.max(0) - P.min(0))) * 0.55
a = np.array([1.0, 0, 0]) if ax == "X" else np.array([0, 0, 1.0])
tiles = []
for sgn, lb in ((+1, "カメラ +%s（+%s の端を正面から・少し上）" % (ax, ax)), (-1, "カメラ −%s（−%s の端を正面から・少し上）" % (ax, ax))):
    d = -sgn * a + np.array([0, -0.30, 0])
    img, *_ = V.render(G, d, (0, 1, 0), size=S, center=c, half=half, light=(sgn * a[0] + 0.15, 0.9, sgn * a[2] + 0.15))
    tiles.append((img, lb))
up = (1, 0, 0) if ax == "X" else (0, 0, 1)
img, *_ = V.render(G, (0, -1, 0), up, size=S, center=c, half=half, light=(0.2, 1.0, 0.3))
tiles.append((img, "真上（画の上 = +%s）" % ax))
W = Image.new("RGB", (3 * S, S + 26), (20, 20, 28))
dr = ImageDraw.Draw(W)
for i, (im, lb) in enumerate(tiles):
    W.paste(Image.fromarray(im), (i * S, 26))
    dr.text((i * S + 6, 2), lb, fill=(230, 230, 240), font=FONT)
p = os.path.join(OUT, "%s_pair_%s.png" % (name, ax))
W.save(p)
print("書いた", p)
