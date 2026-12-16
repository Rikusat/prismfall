# -*- coding: utf-8 -*-
"""HUD4e: 枠の内側（線の内の縁）を行ごとに測る = 制圧の棒・ブーストの計器・基金の帯の中身を切る形の元。
使い方: py -3 -X utf8 inner_geom.py <parts の置き場>"""
import sys, json
import numpy as np
from PIL import Image

ROOT = sys.argv[1] if len(sys.argv) > 1 else "C:/Users/佐藤　陸/prismfall/prismfall/assets/ui/core_conquest/hud4"


def rows(name, thr=40):
    a = np.asarray(Image.open("%s/parts/XGEAR_HUD4_%s.png" % (ROOT, name)).convert("RGBA")).astype(int)
    al = a[..., 3]
    H, W = al.shape
    cx = W // 2
    out = []
    for y in range(H):
        r = al[y]
        if r[cx] > thr:      # 真ん中の列が線 = 上下の線の行
            out.append((y, None, None))
            continue
        # 真ん中から左右へ、最初に線（不透明）に当たる所
        l = cx
        while l > 0 and r[l] <= thr:
            l -= 1
        rr = cx
        while rr < W - 1 and r[rr] <= thr:
            rr += 1
        out.append((y, l, rr))
    return a, out


for n in ("capture_bar", "boost_gauge", "gather_strip"):
    a, o = rows(n)
    H, W = a.shape[:2]
    print("==", n, W, "x", H)
    # 上の線と下の線（真ん中の列）
    al = a[..., 3][:, W // 2]
    lin = [y for y in range(H) if al[y] > 40]
    print("  真ん中の列の線の行:", lin, " 不透明度:", [int(al[y]) for y in lin])
    ins = [(y, l, r) for (y, l, r) in o if l is not None and min(abs(y - lin[0]), 99) < 99 and lin[0] < y < lin[-1]]
    for (y, l, r) in ins:
        print("  y %2d: 内の左の縁 = 線の最後の画素 x %d（不透明度 %d）・右 x %d（%d）= 内 %d〜%d" % (y, l, a[y, l, 3], r, a[y, r, 3], l + 1, r))
