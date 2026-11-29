# -*- coding: utf-8 -*-
# 見本の画ごと（場所 × 時刻）に、空の画素で露出の差 k（log2）を当てる = 露出が場所で変わるか（PPV の範囲・自動露出）の切り分け
import json, math, sys
import numpy as np
sys.path.append("C:/xgear_tools/map3d/pylib")
from PIL import Image
W = "C:/xgear_tools/map3d"
EXP = "C:/Users/佐藤　陸/prismfall/prismfall/export/map3d/v01"
src = open(W + "/work/fit_tone3.py", encoding="utf-8").read().split("rows = {}")[0]
g = {}
exec(src, g)
KEYS, l2s, satmix, apply = g["KEYS"], g["l2s"], g["satmix"], g["apply"]
exr, ray, samp = g["exr"], g["ray_dirs_blender"], g["sample_equirect"]
cams = json.load(open(EXP + "/sky/ref_cameras.json", encoding="utf-8"))["views"]
cap = json.load(open(W + "/out/tone_fit3.json", encoding="utf-8"))
s = cap["saturation"]
cv = [np.array([[math.log2(a), b] for a, b in cap["curves_linear_input"][c]]) for c in "RGB"]
E = {k: exr(k) for k in KEYS}
out = {}
for view in cams:
    wbp = W + "/out/bl_cam/wb_%s.png" % view
    wb = np.asarray(Image.open(wbp).convert("RGB").resize((400, 225), Image.NEAREST), dtype=float)
    skym = np.all(np.abs(wb - wb[2, 2]) < 2, axis=2)
    skym[:, :3] = skym[:, -3:] = False; skym[:3, :] = skym[-3:, :] = False
    d = ray(cams[view], 400, 225)
    row = {}
    for k in KEYS:
        game = np.asarray(Image.open(EXP + "/" + cams[view]["images"][k]).convert("RGB").resize((400, 225), Image.BILINEAR), dtype=float) / 255
        h = samp(E[k], d)
        m = skym & (game.max(axis=2) < 0.985)
        best = None
        for e in np.arange(-5, 5.01, 0.125):
            err = float(np.abs(l2s(apply(cv, satmix(h[m] * 2 ** e, s))) - game[m]).mean() * 255)
            if best is None or err < best[0]:
                best = (err, e)
        row[k] = (round(best[1], 3), round(best[0], 1), int(m.sum()))
    out[view] = row
    print("%-17s z=%6.1f" % (view, cams[view]["board_m"]["location"][2] if "board_m" in cams[view] else -1), "  ".join("%s k=%+.2f 差%.1f n=%d" % (k[:5], *row[k]) for k in KEYS))
json.dump(out, open(W + "/out/tone_fit5.json", "w"), indent=1)
