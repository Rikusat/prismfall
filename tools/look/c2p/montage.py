# -*- coding: utf-8 -*-
"""枚を並べる: py -3 montage.py <出力.jpg> <列の数> <幅 px> <枚…>（枚 = パス か パス@x0,y0,x1,y1 の切り抜き）"""
import sys
from PIL import Image
out, ncol, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = []
for a in sys.argv[4:]:
    p, _, crop = a.partition("@")
    im = Image.open(p).convert("RGB")
    if crop:
        im = im.crop(tuple(int(v) for v in crop.split(",")))
    h = int(im.height * w / im.width)
    ims.append(im.resize((w, h), Image.LANCZOS))
rows = [ims[i:i + ncol] for i in range(0, len(ims), ncol)]
H = sum(max(i.height for i in r) for r in rows)
M = Image.new("RGB", (w * ncol, H), (0, 0, 0))
y = 0
for r in rows:
    for k, i in enumerate(r):
        M.paste(i, (k * w, y))
    y += max(i.height for i in r)
M.save(out, quality=88)
print(out, M.size)
