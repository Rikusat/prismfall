# -*- coding: utf-8 -*-
"""C-4H 段 4: OPERATOR_01 の原本を 6 方向 + 斜めから描く（読むだけ）。画は scratch へ。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SCR = sys.argv[1]
key = sys.argv[2] if len(sys.argv) > 2 else "OPERATOR_01"
os.makedirs(SCR, exist_ok=True)
G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", key + ".glb"))
P = G["P"]
print("verts %d tris %d lo %s hi %s" % (len(P), len(G["T"]), np.round(P.min(0), 4), np.round(P.max(0), 4)))
# glTF: X, Y up, Z.  views: name, d (camera -> object), up
VIEWS = [("top_from+Y", (0, -1, 0), (1, 0, 0)), ("bottom_from-Y", (0, 1, 0), (1, 0, 0)),
         ("side_from+Z", (0, 0, -1), (0, 1, 0)), ("side_from-Z", (0, 0, 1), (0, 1, 0)),
         ("end_from+X", (-1, 0, 0), (0, 1, 0)), ("end_from-X", (1, 0, 0), (0, 1, 0)),
         ("q_from+X+Z+Y", (-1, -0.6, -1), (0, 1, 0)), ("q_from-X+Z+Y", (1, -0.6, -1), (0, 1, 0)),
         ("q_from+X-Z+Y", (-1, -0.6, 1), (0, 1, 0)), ("q_from-X-Z+Y", (1, -0.6, 1), (0, 1, 0))]
tiles = []
for nm, d, up in VIEWS:
    img, zb, tid, (c, hw, r, u, dd) = V.render(G, d, up, size=520)
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    dr.text((6, 4), "%s  right=%s up=%s" % (nm, np.round(r, 2), np.round(u, 2)), fill=(255, 255, 0))
    im.save(os.path.join(SCR, "%s_%s.png" % (key, nm)))
    tiles.append(im)
W = 5
sheet = Image.new("RGB", (520 * W, 520 * ((len(tiles) + W - 1) // W)), (0, 0, 0))
for k, t in enumerate(tiles):
    sheet.paste(t, ((k % W) * 520, (k // W) * 520))
sheet.save(os.path.join(SCR, "%s_sheet.png" % key))
print("sheet ->", os.path.join(SCR, "%s_sheet.png" % key))
