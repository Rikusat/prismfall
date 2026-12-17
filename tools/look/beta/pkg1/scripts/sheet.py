# -*- coding: utf-8 -*-
"""PKG1: 枚を 1 枚に並べる（読む用）。使い方: sheet.py <出す png> <列> <幅> <枚...>"""
import sys
from PIL import Image
out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
ims = [Image.open(p).convert("RGB") for p in sys.argv[4:]]
h = int(w * ims[0].height / ims[0].width)
rows = (len(ims) + cols - 1) // cols
sh = Image.new("RGB", (cols * w, rows * h), (0, 0, 0))
for i, im in enumerate(ims):
    sh.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
sh.save(out)
print(out, sh.size)
