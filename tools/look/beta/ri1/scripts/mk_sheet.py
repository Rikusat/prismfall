# -*- coding: utf-8 -*-
"""RI1: 前の回の枚（C:\\xgear_tools の下・リポジトリの外）を、1 枚の並べた画にして tools/look/beta/ri1/img へ出す（UE は起こさない）。
  使い方: py -3 -X utf8 mk_sheet.py <出す名前.jpg> <列の数> <1 コマの幅 px> <ラベル=道> [<ラベル=道> …]
  ラベルは画の左上に小さく焼く（どの枚かを画の中に残す）。道の後ろに @x0,y0,x1,y1（0〜1 の比）を付けると切り出す。"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

out, cols, w = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
items = sys.argv[4:]
try:
    font = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 18)
except Exception:  # noqa: BLE001
    font = ImageFont.load_default()
tiles = []
for it in items:
    lab, p = it.split("=", 1)
    crop = None
    if "@" in p:
        p, c = p.rsplit("@", 1)
        crop = [float(x) for x in c.split(",")]
    im = Image.open(p).convert("RGB")
    if crop:
        W, H = im.size
        im = im.crop((int(W * crop[0]), int(H * crop[1]), int(W * crop[2]), int(H * crop[3])))
    h = int(im.size[1] * w / im.size[0])
    im = im.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    tw = d.textlength(lab, font=font)
    d.rectangle((0, 0, tw + 12, 26), fill=(8, 10, 16))
    d.text((6, 2), lab, fill=(240, 240, 240), font=font)
    tiles.append(im)
rows = (len(tiles) + cols - 1) // cols
th = max(t.size[1] for t in tiles)
sheet = Image.new("RGB", (cols * w + (cols - 1) * 4, rows * th + (rows - 1) * 4), (8, 10, 16))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * (w + 4), (i // cols) * (th + 4)))
os.makedirs(os.path.dirname(out), exist_ok=True)
sheet.save(out, quality=86)
print("✅ %s ｜ %d×%d ｜ %d KB ｜ %d コマ" % (out, sheet.size[0], sheet.size[1], os.path.getsize(out) // 1024, len(tiles)))
