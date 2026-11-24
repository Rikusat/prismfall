# -*- coding: utf-8 -*-
"""glass_crops.py — 見え 6（ガラスの板）の枚から、部品の所だけを切り出して 2 倍で並べる（CC が画を読む用・Ric に出す並べの元）。

  py -3 -X utf8 tools/look/beta/ui/glass_crops.py <出力.jpg> <枚.png> [<枚.png> ...] [--k 2] [--only top,left,self,skill,map,mid]
  枚ごとに 1 列（上に枚の名前）。切る所 = 1600 × 900 の画面の比（ほかの大きさは比で合わせる）
"""
import os
import sys

from PIL import Image, ImageDraw

REG = {"top": (0.30, 0.0, 0.70, 0.19), "left": (0.0, 0.055, 0.14, 0.25), "self": (0.0, 0.80, 0.30, 1.0), "skill": (0.29, 0.83, 0.63, 0.98),
       "map": (0.81, 0.66, 1.0, 1.0), "mid": (0.25, 0.14, 0.75, 0.40)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    k, only = 2, ["top", "left", "self", "skill", "map"]
    if "--k" in a:
        i = a.index("--k"); k = int(a[i + 1]); del a[i:i + 2]
    if "--only" in a:
        i = a.index("--only"); only = a[i + 1].split(","); del a[i:i + 2]
    out, files = a[0], a[1:]
    cols = []
    for f in files:
        im = Image.open(f).convert("RGB")
        W, H = im.size
        tiles = []
        for r in only:
            x0, y0, x1, y1 = REG[r]
            c = im.crop((int(W * x0), int(H * y0), int(W * x1), int(H * y1)))
            tiles.append(c.resize((c.width * k, c.height * k), Image.LANCZOS))
        cw = max(t.width for t in tiles)
        col = Image.new("RGB", (cw, sum(t.height + 6 for t in tiles) + 22), (16, 16, 24))
        ImageDraw.Draw(col).text((4, 4), os.path.basename(f), fill=(255, 255, 0))
        y = 22
        for t in tiles:
            col.paste(t, (0, y)); y += t.height + 6
        cols.append(col)
    sheet = Image.new("RGB", (sum(c.width + 8 for c in cols), max(c.height for c in cols)), (0, 0, 0))
    x = 0
    for c in cols:
        sheet.paste(c, (x, 0)); x += c.width + 8
    sheet.save(out, quality=90)
    print(out, sheet.size)


if __name__ == "__main__":
    main()
