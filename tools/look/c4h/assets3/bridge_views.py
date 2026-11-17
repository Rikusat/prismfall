# -*- coding: utf-8 -*-
"""C-4H 段 4: 可動橋の部品 9 体の原本を 4 方向から描く（読むだけ）。1 枚 = 部品 1 体（正面 = 長手 × 高・側面 = 短手 × 高・上・斜め）。画は scratch へ。"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SCR = sys.argv[1]
os.makedirs(SCR, exist_ok=True)
KEYS = ["CC_TB_TOWER_01", "CC_TB_LIFTBEAM_01", "CC_TB_COUNTERWEIGHT_01", "CC_TB_RIB_01", "CC_TB_WINCH_01",
        "CC_TB_SADDLE_01", "CC_TB_BUFFER_01", "CC_TB_BAR_01", "CC_TB_HATCH_COLLAR_01"]
S = 300
rows = []
for k in KEYS:
    G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "bridge", k + ".glb"))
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
        ImageDraw.Draw(im).text((4, 4), "%s %s" % (k.replace("CC_TB_", ""), nm), fill=(255, 255, 0))
        tiles.append(im)
    row = Image.new("RGB", (S * len(tiles), S))
    for i, t in enumerate(tiles):
        row.paste(t, (i * S, 0))
    rows.append(row)
    print(k, "ext", np.round(e, 4), "long", "X" if longx else "Z")
sheet = Image.new("RGB", (S * 5, S * len(rows)))
for i, r in enumerate(rows):
    sheet.paste(r, (0, i * S))
sheet.save(os.path.join(SCR, "bridge9_sheet.png"))
# 2 枚に分けた物（見やすさ）
sheet.crop((0, 0, S * 5, S * 5)).save(os.path.join(SCR, "bridge9_a.png"))
sheet.crop((0, S * 5, S * 5, S * 9)).save(os.path.join(SCR, "bridge9_b.png"))
print("->", SCR)
