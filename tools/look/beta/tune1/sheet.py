# -*- coding: utf-8 -*-
# 段 2: 撮った枚を 1 枚に並べる。使い方: sheet.py <cap の名前> [切り出し x0,y0,x1,y1] [列の数]
import sys, glob, os
from PIL import Image
d = "C:/xgear_tools/tune1/cap/" + sys.argv[1]
crop = tuple(int(x) for x in sys.argv[2].split(",")) if len(sys.argv) > 2 and sys.argv[2] else (0, 0, 1600, 900)
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 2
fs = sorted(glob.glob(d + "/shot_*.png"))
w = 1200 // cols
h = int(w * (crop[3] - crop[1]) / (crop[2] - crop[0]))
ims = [Image.open(f).convert("RGB").crop(crop).resize((w, h)) for f in fs]
rows = (len(ims) + cols - 1) // cols
out = Image.new("RGB", (w * cols, h * rows))
for i, im in enumerate(ims):
    out.paste(im, ((i % cols) * w, (i // cols) * h))
out.save(d + "/_sheet.jpg", quality=88)
print(len(ims), out.size)
