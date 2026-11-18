# -*- coding: utf-8 -*-
"""C-4H 段 6: 置かれた 13 体 + 前の原本 5 体を 5 方向から描く（読むだけ・glbview = 前の版の道具の写し）。画は scratch へ（追跡ファイルに画素を入れない）。
   py -3 -X utf8 views13.py <scratch の出力 dir> <前の原本の dir>"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
RAW = os.path.join(REPO, "assets", "ai_models", "core_conquest")
SCR, OLD = sys.argv[1], sys.argv[2]
os.makedirs(SCR, exist_ok=True)
NEW = [("isle", "CC_RELIC_PLINTH_01"), ("bridge", "CC_TB_BAR_01"), ("bridge", "CC_TB_RIB_01"), ("bridge", "CC_TB_BUFFER_01"),
       ("bridge", "CC_TB_HATCH_COLLAR_01"), ("bridge", "CC_TB_PIVOT_01"), ("bridge", "CC_TB_CABLE_EYE_01"), ("bridge", "CC_TB_SADDLE_01"),
       ("bridge", "CC_TB_HEAD_CORBEL_01"), ("halo", "CC_PIER_BASE_01"), ("halo", "CC_PIER_SHAFT_01"), ("halo", "CC_PIER_SHAFT_02"), ("halo", "CC_PIER_CAPITAL_01")]
OLDK = ["CC_TB_BAR_01", "CC_TB_RIB_01", "CC_TB_BUFFER_01", "CC_TB_HATCH_COLLAR_01", "CC_TB_SADDLE_01"]
S = 300


def row_of(path, label):
    G = V.load(path)
    P = G["P"]
    e = P.max(0) - P.min(0)
    longx = e[0] >= e[2]
    a_long = np.array([1.0, 0, 0]) if longx else np.array([0, 0, 1.0])
    a_short = np.array([0, 0, 1.0]) if longx else np.array([1.0, 0, 0])
    views = [("front(long x H)", -a_short, (0, 1, 0)), ("side(short x H)", -a_long, (0, 1, 0)),
             ("top", (0, -1, 0), tuple(a_short)), ("3/4", -a_short - a_long * 0.8 + np.array([0, -0.7, 0]), (0, 1, 0)),
             ("under", (0, 1, 0), tuple(a_short))]
    tiles = []
    for nm, d, up in views:
        img, zb, tid, _ = V.render(G, d, up, size=S)
        im = Image.fromarray(img)
        ImageDraw.Draw(im).text((4, 4), "%s %s" % (label, nm), fill=(255, 255, 0))
        tiles.append(im)
    row = Image.new("RGB", (S * len(tiles), S))
    for i, t in enumerate(tiles):
        row.paste(t, (i * S, 0))
    print(label, "ext", np.round(e, 4), "long", "X" if longx else "Z")
    return row


def sheet(rows, name):
    sh = Image.new("RGB", (S * 5, S * len(rows)))
    for i, r in enumerate(rows):
        sh.paste(r, (0, i * S))
    sh.save(os.path.join(SCR, name))


rows = [row_of(os.path.join(RAW, g, k + ".glb"), k.replace("CC_", "")) for g, k in NEW]
sheet(rows[0:4], "new13_a.png")
sheet(rows[4:9], "new13_b.png")
sheet(rows[9:13], "new13_c.png")
old = [row_of(os.path.join(OLD, k + ".glb"), "OLD " + k.replace("CC_TB_", "")) for k in OLDK]
sheet(old, "old5.png")
print("->", SCR)
