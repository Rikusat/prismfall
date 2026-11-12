# -*- coding: utf-8 -*-
"""結晶 v2 の形の下見（オフライン・UE を回す前）: 群れを横から描く（面ごとの明暗・奥から手前へ塗る）。使い方: py -3 prev_shape.py <out.png> [群れの番号…]"""
import io
import math
import os
import pickle
import sys

import numpy as np
from PIL import Image, ImageDraw

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.join(REPO, *'tools'.split('/')))
HERE = os.path.dirname(os.path.abspath(__file__))
PK = os.path.join(HERE, "recc.pkl")
if not os.path.exists(PK):
    import export_ue as E
    B = E.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
    pickle.dump({"recc": B.M["CRYSTAL"].RECC}, open(PK, "wb"))
import importlib
import crystal_gen2 as C2
importlib.reload(C2)
recc = pickle.load(open(PK, "rb"))["recc"]
out = sys.argv[1]
ids = [int(a) for a in sys.argv[2:]] or [0, 7, 21, 40, 55, 70]
W, Hh = 520, 520
img = Image.new("RGB", (W * len(ids), Hh * 2), (40, 36, 60))
dr = ImageDraw.Draw(img)
sun = np.array([-0.75, -0.35, 0.56])
sun /= np.linalg.norm(sun)
for col, ci in enumerate(ids):
    rc = recc[ci]
    cs, st = C2.cluster2(rc)
    size = rc["size"]
    for row, yaw in enumerate((20.0, 110.0)):
        a = math.radians(yaw)
        right = np.array([-math.sin(a), math.cos(a), 0.0])
        fwd = np.array([math.cos(a), math.sin(a), 0.0])
        up = np.array([0.0, 0.0, 1.0])
        polys = []
        for c in cs:
            for fi, pts in C2.polyhedron(c["P"]):
                n = c["P"][fi, :3]
                if n @ fwd > 0:
                    continue
                Pw = pts + c["O"][None, :] - np.array([rc["x"], rc["y"], rc["z"]])[None, :]
                Pw = Pw[Pw[:, 2] > -0.02 * size] if False else Pw
                sh = 0.25 + 0.75 * max(0.0, float(n @ sun))
                rich = c["rich"]
                base = np.array([150, 120, 230]) * (1.0 - 0.45 * rich) + np.array([60, 30, 120]) * 0.45 * rich
                polys.append((float((Pw @ fwd).mean()), [(float(p @ right), float(p @ up)) for p in Pw], tuple(int(v) for v in np.clip(base * sh, 0, 255))))
        polys.sort(key=lambda t: -t[0])
        k = (Hh * 0.82) / size
        ox, oy = col * W + W / 2, row * Hh + Hh * 0.9
        for _d, pp, colr in polys:
            dr.polygon([(ox + x * k, oy - max(z, 0.0) * k) for x, z in pp], fill=colr, outline=(20, 16, 40))
        dr.line([(col * W + 8, oy), (col * W + W - 8, oy)], fill=(200, 200, 220))
        dr.text((col * W + 8, row * Hh + 6), "cl %d %s size %.1f n %d (L%d M%d S%d)" % (ci, rc.get("kind"), size, st["n"], st["nL"], st["nM"], st["nS"]), fill=(255, 255, 255))
img.save(out)
print("saved", out)
