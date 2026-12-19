# -*- coding: utf-8 -*-
"""HUD4l 手順 4（併せて）: HUD4k の登録し直しで大きく変わった 2 場面（昼の hud_red・夜の kill_red）の、前の基準（HUD4k の控え）と今の基準の差を数えて、
  どこが変わったかを出す（覆いの外の変わった画素 = 基準の道具と同じ数え方・色の差 > 24）。並べた画（前 / 今 / 変わった画素）も書く。
  使い方: py -3 -X utf8 red_prevnew.py <出す置き場>"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import xgear_cc_hudfreeze as hf  # noqa: E402

PREV = r"C:\xgear_tools\hud4k\baseline_prev"
NOW = hf.BASE_DIR
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 20)
for sc in ("day_hud_red", "night_kill_red", "day_hud_blue", "night_kill"):
    a = hf.load(os.path.join(PREV, sc + ".png"))
    b = hf.load(os.path.join(NOW, sc + ".png"))
    M = np.asarray(Image.open(os.path.join(NOW, "mask_" + sc + ".png")).convert("L")) > 127
    ch = hf.changed(a, b) & ~M
    r = hf.compare(a, b, M)
    d = np.abs(a - b).max(axis=2)
    lab, n = ndimage.label(ch, structure=np.ones((3, 3)))
    boxes = []
    if n:
        sizes = ndimage.sum(ch, lab, range(1, n + 1))
        objs = ndimage.find_objects(lab)
        for i in np.argsort(sizes)[::-1][:6]:
            sl = objs[i]
            boxes.append((int(sizes[i]), sl[1].start, sl[0].start, sl[1].stop, sl[0].stop))
    # 変わった画素の色（前 → 今の平均）
    if ch.any():
        ma, mb = a[ch].mean(0), b[ch].mean(0)
    else:
        ma = mb = np.zeros(3)
    print("%s ｜ 覆いの外の変わった画素 %d（塊の和 %d・最大 %d・数 %d）｜ 差の最大 %d 階調 ｜ 変わった画素の色の平均 前 (%d,%d,%d) → 今 (%d,%d,%d) ｜ 大きい塊（画素・x0,y0,x1,y1）%s"
          % (sc, int(ch.sum()), r["sum"], r["max"], r["n"], int(d[~M].max()), ma[0], ma[1], ma[2], mb[0], mb[1], mb[2], boxes[:4]))
    if sc.endswith("_red"):
        W2, H2 = 960, 540
        sheet = Image.new("RGB", (W2 * 3 + 24, H2 + 40), (16, 16, 20))
        dr = ImageDraw.Draw(sheet)
        A = Image.fromarray(a.astype(np.uint8)).resize((W2, H2), Image.LANCZOS)
        B = Image.fromarray(b.astype(np.uint8)).resize((W2, H2), Image.LANCZOS)
        hm = np.zeros(a.shape, np.uint8)
        hm[..., 0] = np.clip(d * 4, 0, 255).astype(np.uint8)
        hm[ch] = (255, 255, 0)
        hm[M] = (hm[M] * 0.25 + np.array([40, 40, 90]) * 0.75).astype(np.uint8)
        C = Image.fromarray(hm).resize((W2, H2), Image.NEAREST)
        for i, (im, t) in enumerate([(A, "前の基準（HUD4j まで = 色を替えて 3 コマ後に撮った枚）"), (B, "今の基準（HUD4k = 替えて 67 コマ後に撮った枚）"),
                                      (C, "差（赤 = 差の大きさ ×4・黄 = 変わった画素 > 24 階調・青 = 覆い）")]):
            sheet.paste(im, (i * (W2 + 12), 40))
            dr.text((i * (W2 + 12) + 6, 8), t, fill=(235, 235, 235), font=F)
        sheet.save(os.path.join(out, "prevnew_%s.jpg" % sc), quality=88)
print("画 =", out)
