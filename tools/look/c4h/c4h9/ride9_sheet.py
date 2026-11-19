# -*- coding: utf-8 -*-
"""C-4H 段 9: table のランの枚から、5 ロールの「乗っているときの形」を並べた枚を作る（框 1 つ・胴体を真っ黒に描いた枚 = 形がそのまま大きさ）。
   各ロールの「出す − 隠す」の差の画素を、その色（黒）で白地に描き、外接の箱と数（幅・高さ・面積の ÷ アサルト）を添える。
   py -3 -X utf8 ride9_sheet.py <table のランの dir> <框の名前> <出力 jpg> <ride_size の出力（--ref AS）>"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
d, fr, out_jpg, rtxt = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
states = open(os.path.join(d, "states.txt"), encoding="utf-8").read().strip().split(",")
idx = {s: i for i, s in enumerate(states)}
fl = sorted(f for f in os.listdir(d) if f.startswith("frame_") and f.endswith(".png") and ("_%s_" % fr) in f)


def shot(i):
    suf = "_A.png" if i == 0 else "_B%d.png" % i
    c = [f for f in fl if f.endswith(suf)]
    return os.path.join(d, c[0]) if c else None


num = {}
cur = None
row = re.compile(r"^\s+(\w+)\s+幅\s+(\d+) px（\s*([+-][\d.]+)%）・高さ\s+(\d+) px（\s*([+-][\d.]+)%）・面積\s+(\d+) px（\s*([+-][\d.]+)%）")
for ln in open(rtxt, encoding="utf-8"):
    m = re.match(r"^== 框 (\w+)・", ln)
    if m:
        cur = m.group(1)
        continue
    m = row.match(ln)
    if m and cur == fr:
        num[m.group(1)] = (m.group(3), m.group(5), m.group(7))
try:
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
    font_s = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
except Exception:  # noqa: BLE001
    font = font_s = ImageFont.load_default()
LBL = {"AS": "ASSAULT ×0.84（基準）", "OP": "OPERATOR ×1.00・アーム ×%s" % os.environ.get("RIDE9_CO", "1.00"), "DF": "DEFENDER ×0.687", "SP": "SUPPORT ×0.768", "JM": "JAMMER ×1.054・アーム ×0.748"}
tiles = []
ims = []
LB_ = {}
for r in ("AS", "OP", "DF", "SP", "JM"):
    v, h = shot(idx[r + ":v"]), shot(idx[r + ":h"])
    A = np.asarray(Image.open(v).convert("RGB"), np.int16)
    B = np.asarray(Image.open(h).convert("RGB"), np.int16)
    m = np.abs(A - B).max(2) > 24
    img = np.full(A.shape, 245, np.uint8)
    img[m] = (20, 20, 30)
    im = Image.fromarray(img)
    dr = ImageDraw.Draw(im)
    ys, xs = np.nonzero(m)
    if len(xs):
        x0, x1 = np.percentile(xs, 1), np.percentile(xs, 99)
        y0, y1 = np.percentile(ys, 1), np.percentile(ys, 99)
        dr.rectangle([x0, y0, x1, y1], outline=(220, 40, 160), width=3)
    dr.line([(800, 0), (800, 900)], fill=(180, 180, 180), width=1)
    LB_[r] = (LBL[r], ("÷ アサルト: 幅 %s%%・高さ %s%%・面積 %s%%" % num[r]) if r in num else "")
    ims.append((im, (x0, y0, x1, y1) if len(xs) else None))
bb = [b for _i, b in ims if b]
cx0 = max(0, int(min(b[0] for b in bb)) - 80); cx1 = min(1600, int(max(b[2] for b in bb)) + 80)
cy0 = max(0, int(min(b[1] for b in bb)) - 80); cy1 = min(900, int(max(b[3] for b in bb)) + 60)
cy0 = min(cy0, 0) if cy0 < 90 else cy0 - 0
for im, _b in ims:
    c = im.crop((cx0, max(0, cy0 - 70), cx1, cy1))
    t_ = c.resize((650, int(650 * c.size[1] / c.size[0])))
    tiles.append(t_)
for t_, r in zip(tiles, ("AS", "OP", "DF", "SP", "JM")):
    dd = ImageDraw.Draw(t_)
    dd.text((10, 6), LB_[r][0], fill=(0, 0, 0), font=font)
    dd.text((10, 36), LB_[r][1], fill=(60, 60, 60), font=font_s)
TH = tiles[0].size[1]
W = Image.new("RGB", (650 * 3, TH * 2 + 40), (255, 255, 255))
for k, t in enumerate(tiles):
    W.paste(t, ((k % 3) * 650, 40 + (k // 3) * TH))
ImageDraw.Draw(W).text((10, 8), "C-4H 段 9: 乗っているときの形（框 %s・胴体を黒で描いた枚と隠した枚の差・紫の箱 = 幅と高さの 1〜99%%）" % fr, fill=(0, 0, 0), font=font_s)
W.save(out_jpg, quality=88)
print("→", out_jpg, W.size)
