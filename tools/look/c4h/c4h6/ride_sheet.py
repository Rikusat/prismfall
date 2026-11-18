# -*- coding: utf-8 -*-
"""C-4H 段 6: 乗っているカメラの見せる枚（run_ride_size.sh look6）を 1 枚に並べる。
  py -3 -X utf8 ride_sheet.py <枚の dir> <出力 jpg>
並び = 行: 框 ra / rb / rc・列: B1 = 既定 ×0.84 / B2 = ×0.68（段 5）/ B3 = ×1.00（縮める前）/ B4 = OPERATOR（A = 置いた直後・A2 = 取り直し = 使わない）"""
import glob
import os
import sys

from PIL import Image, ImageDraw, ImageFont

src, out = sys.argv[1], sys.argv[2]
FR = ["ra", "rb", "rc"]
COLS = [("B1", "ASSAULT ×0.84（既定）"), ("B2", "ASSAULT ×0.68（段 5）"), ("B3", "ASSAULT ×1.00（縮める前）"), ("B4", "OPERATOR")]
W, H, TOP, LEFT = 480, 270, 34, 46
try:
    font = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 18)
except Exception:
    font = ImageFont.load_default()
sheet = Image.new("RGB", (LEFT + W * len(COLS), TOP + H * len(FR)), (20, 20, 24))
d = ImageDraw.Draw(sheet)
for j, (_, lab) in enumerate(COLS):
    d.text((LEFT + j * W + 8, 6), lab, fill=(235, 235, 235), font=font)
for i, fr in enumerate(FR):
    d.text((8, TOP + i * H + H // 2 - 10), fr, fill=(235, 235, 235), font=font)
    for j, (st, _) in enumerate(COLS):
        f = glob.glob(os.path.join(src, "frame_*_%s_%s.png" % (fr, st)))
        if not f:
            d.text((LEFT + j * W + 10, TOP + i * H + 10), "（枚が無い）", fill=(255, 80, 80), font=font)
            continue
        im = Image.open(f[0]).convert("RGB").resize((W, H), Image.LANCZOS)
        sheet.paste(im, (LEFT + j * W, TOP + i * H))
sheet.save(out, quality=88)
print("ok", out, sheet.size)
