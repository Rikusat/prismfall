# -*- coding: utf-8 -*-
"""HUD4l 手順 4（併せて）: 赤の 2 場面の「前の基準 / 今の基準」と「色を替えてから N コマ後」を、変わった所を切り出して並べる（Ric に見せる画）。
  使い方: py -3 -X utf8 red_sheet.py <day|night> <出す jpg>"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import xgear_cc_hudfreeze as hf  # noqa: E402

g, out = sys.argv[1], sys.argv[2]
sc = "day_hud_red" if g == "day" else "night_kill_red"
D = r"C:\xgear_tools\hud4l"
run = os.path.join(D, "shot_redday" if g == "day" else "shot_rednight")
prev = hf.load(os.path.join(r"C:\xgear_tools\hud4k\baseline_prev", sc + ".png"))
now = hf.load(os.path.join(hf.BASE_DIR, sc + ".png"))
M = np.asarray(Image.open(os.path.join(hf.BASE_DIR, "mask_" + sc + ".png")).convert("L")) > 127
ch = hf.changed(prev, now) & ~M
lab, n = ndimage.label(ch, structure=np.ones((3, 3)))
sizes = ndimage.sum(ch, lab, range(1, n + 1))
o = ndimage.find_objects(lab)[int(np.argmax(sizes))]
cx, cy = (o[1].start + o[1].stop) // 2, (o[0].start + o[0].stop) // 2
w, h = 320, 90
x0, y0 = max(0, min(1920 - w, cx - w // 2)), max(0, min(1080 - h, cy - h // 2))
items = [("前の基準（HUD4j まで）", prev)]
for nm, fr in (("r00", 3), ("r02", 11), ("r04", 19), ("r08", 35), ("r16", 67)):
    items.append(("色を替えて %d コマ後" % fr, hf.load(hf.shot(run, nm))))
if g == "day":
    items.append(("比べ: 輪郭の処理（TSR）を切ると 3 コマ後でもう最後の色", hf.load(hf.shot(os.path.join(D, "shot_reddayaa0"), "r00"))))
items.append(("今の基準（HUD4k = 67 コマ後）", now))
K = 3
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
cw, chh = w * K, h * K
sheet = Image.new("RGB", (cw * 2 + 12, (chh + 30) * ((len(items) + 1) // 2) + 40), (16, 16, 20))
dr = ImageDraw.Draw(sheet)
dr.text((6, 8), "%s（1920×1080 の x %d〜%d・y %d〜%d を 3 倍）= 床の遠い縁の細い線（約 184 m 先）" % (sc, x0, x0 + w, y0, y0 + h), fill=(235, 235, 235), font=F)
for i, (t, a) in enumerate(items):
    im = Image.fromarray(a[y0:y0 + h, x0:x0 + w].astype(np.uint8)).resize((cw, chh), Image.NEAREST)
    x, y = (i % 2) * (cw + 12), 40 + (i // 2) * (chh + 30)
    sheet.paste(im, (x, y + 26))
    dr.text((x + 6, y + 2), t, fill=(235, 235, 235), font=F)
sheet.save(out, quality=90)
print("画 =", out, sheet.size, "切り出し", (x0, y0, x0 + w, y0 + h))
