# -*- coding: utf-8 -*-
"""HUD4l 手順 4: ロールの 4 組（12 場面）の前の基準（HUD4l の控え C:\\xgear_tools\\hud4l\\baseline_prev）と、帯をそろえる撮り方（TSR 3・陰 1）の枚を比べる。
  基準の道具（xgear_pkg_shot.py set）と同じ数え方（覆いの外・色の差 > 24・塊 16 画素以上）。大きく変わる場面（塊の和 > 0）は前と後と差を並べた画を書く。
  使い方: py -3 -X utf8 role_prevnew.py <撮った置き場の型（{n} = ロールの番号）> <出す置き場>
  例: role_prevnew.py C:/xgear_tools/hud4l/rr_role{n}_a C:/xgear_tools/hud4l/img"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import xgear_cc_hudfreeze as hf  # noqa: E402

PREV = r"C:\xgear_tools\hud4l\baseline_prev"
pat, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
big = []
for n in (1, 2, 3, 4):
    d = pat.format(n=n)
    for s in ("role%d" % n, "role%d_b" % n, "role%d_red" % n):
        p = hf.shot(d, s)
        f = "role%d_%s.png" % (n, s)
        if not p or not os.path.exists(os.path.join(PREV, f)):
            print("🔴 枚が無い: %s ｜ %s" % (p, f))
            continue
        a = hf.load(os.path.join(PREV, f))
        b = hf.load(p)
        M = np.asarray(Image.open(os.path.join(PREV, "mask_" + f)).convert("L")) > 127
        r = hf.compare(a, b, M)
        ch = hf.changed(a, b) & ~M
        line = "role%d/%s ｜ 前の基準との差（覆いの外）= 塊の和 %d・最大 %d・数 %d ｜ 変わった画素 %d" % (n, s, r["sum"], r["max"], r["n"], int(ch.sum()))
        if ch.any():
            ma, mb = a[ch].mean(0), b[ch].mean(0)
            ys, xs = np.where(ch)
            line += " ｜ 箱 x %d〜%d・y %d〜%d ｜ 色の平均 前 (%d,%d,%d) → 後 (%d,%d,%d)" % (xs.min(), xs.max(), ys.min(), ys.max(), ma[0], ma[1], ma[2], mb[0], mb[1], mb[2])
        print(line)
        if r["sum"] > 0:
            big.append((n, s, a, b, M, ch))
for n, s, a, b, M, ch in big:
    W2, H2 = 960, 540
    sheet = Image.new("RGB", (W2 * 3 + 24, H2 + 40), (16, 16, 20))
    dr = ImageDraw.Draw(sheet)
    d = np.abs(a - b).max(axis=2)
    hm = np.zeros(a.shape, np.uint8)
    hm[..., 0] = np.clip(d * 4, 0, 255).astype(np.uint8)
    hm[ch] = (255, 255, 0)
    hm[M] = (hm[M] * 0.25 + np.array([40, 40, 90]) * 0.75).astype(np.uint8)
    for i, (im, t) in enumerate([(a, "前の基準（PKG1 で登録・色を替えて 3 コマ後）"), (b, "後 = 帯をそろえる撮り方（TSR 3・陰 1）"), (hm, "差（黄 = 変わった画素 > 24 階調・青 = 覆い）")]):
        pim = Image.fromarray(im.astype(np.uint8)).resize((W2, H2), Image.LANCZOS if i < 2 else Image.NEAREST)
        sheet.paste(pim, (i * (W2 + 12), 40))
        dr.text((i * (W2 + 12) + 6, 8), t, fill=(235, 235, 235), font=F)
    fn = os.path.join(out, "role_prevnew_%s.jpg" % s)
    sheet.save(fn, quality=88)
    print("画 =", fn)
print("大きく変わる場面（塊の和 > 0）= %d / 12" % len(big))
