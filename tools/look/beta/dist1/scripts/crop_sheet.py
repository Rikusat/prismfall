# -*- coding: utf-8 -*-
"""DIST1: 枚の同じ所を切り出して拡大して並べる。使い方: py -3 -X utf8 crop_sheet.py <出す> <列> <x0> <y0> <x1> <y1> <倍> <枚::札> ..."""
import sys
from PIL import Image, ImageDraw, ImageFont

out, cols = sys.argv[1], int(sys.argv[2])
x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
k = float(sys.argv[7])
items = [a.partition("::")[::2] for a in sys.argv[8:]]
tw, th = int((x1 - x0) * k), int((y1 - y0) * k)
rows = (len(items) + cols - 1) // cols
img = Image.new("RGB", (cols * tw, rows * (th + 28)), (20, 20, 20))
dr = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
except Exception:
    f = ImageFont.load_default()
for i, (p, lab) in enumerate(items):
    im = Image.open(p).convert("RGB").crop((x0, y0, x1, y1)).resize((tw, th), Image.LANCZOS)
    x, y = (i % cols) * tw, (i // cols) * (th + 28)
    img.paste(im, (x, y + 28))
    dr.text((x + 6, y + 4), lab, fill=(240, 240, 240), font=f)
img.save(out, quality=92)
print("✅", out, img.size)
