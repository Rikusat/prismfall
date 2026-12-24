# -*- coding: utf-8 -*-
"""RI1 段 2c: 透明の枚（netC.sh の E_0000〜4・A_0000〜4）の画素の差を数える（監査 3 巡目の限界 2 = 数えた道具と出力を残す）。
使い方: py -3 -X utf8 cloak_px.py <枚のフォルダ> <口の並び 例 1,1,0,0,1> [しきい値 既定 24]
数える物 = 帯（高さの 12〜57 %・全幅）と全画面で、2 枚の間の「RGB のどれかの差 > しきい値」の画素の数。組 = 5 枚の全部の 2 つ組（10 組）。"""
import sys, itertools
from PIL import Image, ImageChops
d, seq = sys.argv[1], [int(x) for x in sys.argv[2].split(",")]
th = int(sys.argv[3]) if len(sys.argv) > 3 else 24
def cnt(a, b, box=None):
    df = ImageChops.difference(a, b)
    if box: df = df.crop(box)
    r, g, bb = df.split()
    m = ImageChops.lighter(ImageChops.lighter(r, g), bb).point(lambda v: 255 if v > th else 0)
    return m.histogram()[255]
print("フォルダ %s ｜ 口の並び %s ｜ しきい値 %d" % (d, seq, th))
for k in "EA":
    ims = [Image.open("%s/%s_%04d.jpg" % (d, k, i)).convert("RGB") for i in range(5)]
    w, h = ims[0].size; box = (0, int(h * 0.12), w, int(h * 0.57))
    same, diff, sf, dfull = [], [], [], []
    for i, j in itertools.combinations(range(5), 2):
        c, f = cnt(ims[i], ims[j], box), cnt(ims[i], ims[j])
        (same if seq[i] == seq[j] else diff).append(c); (sf if seq[i] == seq[j] else dfull).append(f)
        print("  %s %d-%d 口 %d %d ｜ 帯 %6d ｜ 全画面 %6d" % (k, i, j, seq[i], seq[j], c, f))
    print("%s（%d x %d）帯: 同じ口どうし %d〜%d ｜ 口が違う 2 枚 %d〜%d ｜ 全画面: 同じ口 %d〜%d・違う口 %d〜%d" % (k, w, h, min(same), max(same), min(diff), max(diff), min(sf), max(sf), min(dfull), max(dfull)))
