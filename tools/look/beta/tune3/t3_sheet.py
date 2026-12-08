# -*- coding: utf-8 -*-
"""tune3: 同じ瞬間の枚を並べる（切り出し → 格子）。
  py -3 -X utf8 tools/look/beta/tune3/t3_sheet.py <フォルダ> <瞬間> <出力.jpg> <列の数> <x0,y0,x1,y1> <名前:札,名前:札,...> [幅]"""
import sys
from PIL import Image, ImageDraw, ImageFont
d, mom, out, cols, box, items = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), [int(v) for v in sys.argv[5].split(",")], [x.split(":") for x in sys.argv[6].split(",")]
tw = int(sys.argv[7]) if len(sys.argv) > 7 else 520
try:
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
except Exception:
    font = ImageFont.load_default()
tiles = []
for k, lab in items:
    im = Image.open("%s/%s_%s.png" % (d, k, mom)).convert("RGB").crop(box)
    th = int(im.height * tw / im.width)
    im = im.resize((tw, th), Image.LANCZOS)
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 0, tw, 28), fill=(0, 0, 0))
    dr.text((6, 2), lab, fill=(255, 255, 255), font=font)
    tiles.append(im)
rows = (len(tiles) + cols - 1) // cols
th = tiles[0].height
W = Image.new("RGB", (cols * tw + (cols - 1) * 4, rows * th + (rows - 1) * 4), (16, 16, 20))
for i, t in enumerate(tiles):
    W.paste(t, ((i % cols) * (tw + 4), (i // cols) * (th + 4)))
W.save(out, quality=88)
print(out, W.size)
