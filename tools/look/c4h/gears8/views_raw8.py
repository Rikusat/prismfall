# -*- coding: utf-8 -*-
"""C-4H 段 8: 原本（glTF の座標のまま）を水平 8 方向 + 真上 + 斜め上から描いて、目で形を読むための下見の枚（scratch へだけ書く・追跡に画素を入れない）。
   描き方 = glbview.render（正射影・基本色のテクスチャ + Lambert・Blender も UE も使わない）。
   py -3 -B -X utf8 views_raw8.py <scratch の dir> <原本の名前> [<原本の名前> …]   （名前 = DEFENDER_NEW など・拡張子なし）"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
try:
    FONT = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 16)
except Exception:  # noqa: BLE001
    FONT = ImageFont.load_default()
S = 300
for name in sys.argv[2:]:
    G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", name + ".glb"))
    P = G["P"]
    c = (P.min(0) + P.max(0)) / 2
    half = float(np.max(P.max(0) - P.min(0))) * 0.56
    tiles = []
    labels = ["カメラ +X", "カメラ +X+Z", "カメラ +Z", "カメラ −X+Z", "カメラ −X", "カメラ −X−Z", "カメラ −Z", "カメラ +X−Z"]
    for k in range(8):
        az = np.radians(45.0 * k)
        d = (-np.cos(az), -0.28, -np.sin(az))            # カメラは (cos az, ·, sin az) の側の少し上から物を見る
        img, _zb, _tid, _ = V.render(G, d, (0, 1, 0), size=S, center=c, half=half, light=(-d[0] + 0.2, 0.8, -d[2] + 0.2))
        tiles.append((img, labels[k]))
    img, _zb, _tid, _ = V.render(G, (0, -1, 0), (1, 0, 0), size=S, center=c, half=half, light=(0.2, 1.0, 0.3))
    tiles.append((img, "真上（画の上 = +X・右 = −Z）"))
    W = Image.new("RGB", (3 * S, 3 * (S + 22)), (20, 20, 28))
    dr = ImageDraw.Draw(W)
    for i, (im, lb) in enumerate(tiles):
        x, y = (i % 3) * S, (i // 3) * (S + 22)
        W.paste(Image.fromarray(im), (x, y + 22))
        dr.text((x + 6, y + 2), lb, fill=(230, 230, 240), font=FONT)
    p = os.path.join(OUT, "%s_raw9.png" % name)
    W.save(p)
    print("書いた", p)
