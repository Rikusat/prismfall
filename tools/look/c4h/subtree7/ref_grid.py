# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 参照の框に座標の格子を重ねて拡大する（画素の座標を目で読むため）。
   🔴 出力は scratch だけ（参照の画素を追跡ファイルに入れない）。
   py -3 -X utf8 ref_grid.py <框 png> <出力 png> <x0> <y0> <x1> <y1> <倍率> [<格子の間隔 px = 10>]"""
import sys

from PIL import Image, ImageDraw

src, out = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
k = float(sys.argv[7])
step = int(sys.argv[8]) if len(sys.argv) > 8 else 10
im = Image.open(src).convert("RGB").crop((x0, y0, x1, y1))
W, H = int((x1 - x0) * k), int((y1 - y0) * k)
im = im.resize((W, H), Image.LANCZOS)
d = ImageDraw.Draw(im)
for gx in range((x0 // step) * step, x1 + 1, step):
    if gx < x0:
        continue
    X = (gx - x0) * k
    major = gx % (step * 5) == 0
    d.line([(X, 0), (X, H)], fill=(255, 60, 60) if major else (255, 200, 0), width=1)
    if major:
        d.text((X + 2, 2), str(gx), fill=(255, 255, 0))
        d.text((X + 2, H - 12), str(gx), fill=(255, 255, 0))
for gy in range((y0 // step) * step, y1 + 1, step):
    if gy < y0:
        continue
    Y = (gy - y0) * k
    major = gy % (step * 5) == 0
    d.line([(0, Y), (W, Y)], fill=(255, 60, 60) if major else (255, 200, 0), width=1)
    if major:
        d.text((2, Y + 2), str(gy), fill=(255, 255, 0))
        d.text((W - 28, Y + 2), str(gy), fill=(255, 255, 0))
im.save(out)
print("[REF-GRID] %s → %s（%d × %d・× %.1f・格子 %d px）" % (src, out, W, H, k, step))
