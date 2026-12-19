# -*- coding: utf-8 -*-
"""DIST1: 枚の一覧（縮めて並べる・名前と札を添える）。使い方: py -3 -X utf8 sheet.py <出す png> <列> <幅> <枚:札> ..."""
import sys
from PIL import Image, ImageDraw, ImageFont

out, cols, tw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
items = []
for a in sys.argv[4:]:
    p, _, lab = a.partition("::")
    items.append((p, lab))
th = int(tw * 9 / 16)
rows = (len(items) + cols - 1) // cols
img = Image.new("RGB", (cols * tw, rows * (th + 26)), (20, 20, 20))
dr = ImageDraw.Draw(img)
try:
    f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 16)
except Exception:
    f = ImageFont.load_default()
for i, (p, lab) in enumerate(items):
    im = Image.open(p).convert("RGB").resize((tw, th))
    x, y = (i % cols) * tw, (i // cols) * (th + 26)
    img.paste(im, (x, y + 26))
    dr.text((x + 6, y + 3), lab, fill=(240, 240, 240), font=f)
img.save(out)
print("✅", out, img.size)
