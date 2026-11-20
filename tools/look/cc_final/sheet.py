# -*- coding: utf-8 -*-
"""sheet.py — 枚を並べた 1 枚にまとめる（画像を読む枚数を絞る = Ric の決まり 2026-11-21）。
   py -3 -X utf8 tools/look/cc_final/sheet.py <out.jpg> <cols> <tile_w> <img> [<img> …]
   左上に枚の名前を焼く。出力は JPEG（軽い）。"""
import os
import sys

from PIL import Image, ImageDraw


def main():
    out, cols, tw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    files = sys.argv[4:]
    ims = []
    for f in files:
        im = Image.open(f).convert("RGB")
        th = int(round(im.height * tw / float(im.width)))
        ims.append((os.path.splitext(os.path.basename(f))[0], im.resize((tw, th), Image.LANCZOS)))
    th = ims[0][1].height
    rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(ims):
        x, y = (i % cols) * tw, (i // cols) * th
        sheet.paste(im, (x, y))
        d.rectangle([x, y + th - 14, x + 8 * len(name) + 6, y + th], fill=(0, 0, 0))
        d.text((x + 3, y + th - 13), name, fill=(255, 255, 0))
    sheet.save(out, quality=88)
    print("ok", out, sheet.size, len(ims))


if __name__ == "__main__":
    main()
