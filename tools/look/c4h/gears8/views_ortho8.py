# -*- coding: utf-8 -*-
"""C-4H 段 8: 原本を軸に沿った 6 方向（傾けない正射影）から描く下見の枚（scratch へだけ）。
   py -3 -B -X utf8 views_ortho8.py <scratch の dir> <原本の名前> [大きさ px]"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT, name = sys.argv[1], sys.argv[2]
S = int(sys.argv[3]) if len(sys.argv) > 3 else 400
os.makedirs(OUT, exist_ok=True)
FONT = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 16)
G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", name + ".glb"))
P = G["P"]
c = (P.min(0) + P.max(0)) / 2
half = float(np.max(P.max(0) - P.min(0))) * 0.55
views = [((-1, 0, 0), (0, 1, 0), "カメラ +X（画の右 = −Z）"), ((1, 0, 0), (0, 1, 0), "カメラ −X（画の右 = +Z）"),
         ((0, 0, -1), (0, 1, 0), "カメラ +Z（画の右 = +X）"), ((0, 0, 1), (0, 1, 0), "カメラ −Z（画の右 = −X）"),
         ((0, -1, 0), (1, 0, 0), "真上（画の上 = +X・右 = −Z）"), ((0, 1, 0), (1, 0, 0), "真下（画の上 = +X・右 = +Z）")]
W = Image.new("RGB", (3 * S, 2 * (S + 22)), (20, 20, 28))
dr = ImageDraw.Draw(W)
for i, (d, up, lb) in enumerate(views):
    L = (-d[0] * 0.8 + 0.2, 0.9 if d[1] <= 0 else -0.9, -d[2] * 0.8 + 0.2)
    img, *_ = V.render(G, d, up, size=S, center=c, half=half, light=L)
    x, y = (i % 3) * S, (i // 3) * (S + 22)
    W.paste(Image.fromarray(img), (x, y + 22))
    dr.text((x + 6, y + 2), lb, fill=(230, 230, 240), font=FONT)
p = os.path.join(OUT, "%s_ortho6.png" % name)
W.save(p)
print("書いた", p)
