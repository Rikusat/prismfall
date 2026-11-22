# -*- coding: utf-8 -*-
"""docs/93 P1: run_vfx.py の枚を、見え × 場面で 1 枚に並べる（CC が自分で見る用・批評役には渡さない）。
   py -3 -X utf8 tools/look/beta/vfx/sheet.py <dir> <框 例 ra> <見え 例 before> [--crop x0,y0,x1,y1] [--out 名前]"""
import glob
import os
import sys

from PIL import Image, ImageDraw

d, fr, look = sys.argv[1], sys.argv[2], sys.argv[3]
crop = (300, 150, 1300, 712)
if "--crop" in sys.argv:
    crop = tuple(int(x) for x in sys.argv[sys.argv.index("--crop") + 1].split(","))
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "sheet_%s_%s.jpg" % (fr, look)
st = open(os.path.join(d, "states.txt"), encoding="utf-8").read().split(",")
pick = [(k, s.split(":")[1]) for k, s in enumerate(st) if s.startswith(look + ":") and not s.split(":")[1].startswith("wait")]
tiles = []
for k, name in pick:
    f = glob.glob(os.path.join(d, "frame_*_%s_B%d.png" % (fr, k)))
    if not f:
        continue
    im = Image.open(f[0]).convert("RGB").crop(crop)
    im = im.resize((500, int(500 * im.height / im.width)), Image.LANCZOS)
    ImageDraw.Draw(im).text((6, 4), name, fill=(255, 255, 0))
    tiles.append(im)
cols = 4
rows = (len(tiles) + cols - 1) // cols
w, h = tiles[0].size
sh = Image.new("RGB", (cols * w, rows * h), (16, 16, 20))
for i, t in enumerate(tiles):
    sh.paste(t, ((i % cols) * w, (i // cols) * h))
sh.save(os.path.join(d, out), quality=88)
print(os.path.join(d, out), sh.size, len(tiles))
