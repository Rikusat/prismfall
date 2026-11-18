# -*- coding: utf-8 -*-
"""C-4H 段 6: conform 済みの E18（影の写し）を局所の軸ごとに描く（読むだけ・画は scratch）。glTF: X = 長手 u・Y = 上・Z = 短手 v"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402
SH, OUT, KEY = sys.argv[1], sys.argv[2], sys.argv[3]
G = V.load(os.path.join(SH, "assets", "ai_processed", "cc_kit", KEY + "_ai.glb"))
S = 420
views = [("from +X(u) looking -X", (-1, 0, 0), (0, 1, 0)), ("from -X(u)", (1, 0, 0), (0, 1, 0)), ("from +Z(v) looking -Z", (0, 0, -1), (0, 1, 0)),
         ("from -Z(v)", (0, 0, 1), (0, 1, 0)), ("top (right=+X, up=-Z)", (0, -1, 0), (0, 0, -1)), ("3/4 +X+Z", (-1, -0.8, -1), (0, 1, 0))]
tiles = []
for nm, d, up in views:
    img, zb, tid, (c, hw, r, u, dd) = V.render(G, d, up, size=S)
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((4, 4), "%s %s | right=%s" % (KEY.replace("CC_TB_", ""), nm, np.round(r, 2)), fill=(255, 255, 0))
    tiles.append(im)
sh = Image.new("RGB", (S * 3, S * 2))
for i, t in enumerate(tiles):
    sh.paste(t, ((i % 3) * S, (i // 3) * S))
sh.save(OUT)
print(OUT)
