# -*- coding: utf-8 -*-
"""DIST1 手順 4: 枚ごとに別の所を切り出して並べる。使い方: py -3 -X utf8 panels.py <出す> <列> <倍> <枚|x0,y0,x1,y1|札> ..."""
import sys
from PIL import Image, ImageDraw, ImageFont

out, cols, k = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
items = []
for a in sys.argv[4:]:
    p, box, lab = a.split("|", 2)
    items.append((p, tuple(int(v) for v in box.split(",")), lab))
w = max(int((b[2] - b[0]) * k) for _p, b, _l in items)
h = max(int((b[3] - b[1]) * k) for _p, b, _l in items)
rows = (len(items) + cols - 1) // cols
img = Image.new("RGB", (cols * w, rows * (h + 34)), (20, 20, 20))
dr = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
except Exception:
    f = ImageFont.load_default()
for i, (p, b, lab) in enumerate(items):
    im = Image.open(p).convert("RGB").crop(b)
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    x, y = (i % cols) * w, (i // cols) * (h + 34)
    img.paste(im, (x, y + 34))
    dr.text((x + 8, y + 4), lab, fill=(245, 245, 245), font=f)
img.save(out, quality=92)
print("✅", out, img.size)
