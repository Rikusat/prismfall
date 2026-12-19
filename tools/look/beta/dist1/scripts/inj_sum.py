# -*- coding: utf-8 -*-
"""DIST1 3e: 「値を入れた − 素」の差を、箱ごと・時刻ごとに出し、空と遠景（4 箱）と床（2 箱）の中央値でまとめる（1 枚の試合の状態の違いに引きずられない）。
  箱 = HUD4l の sheet_cv.py と同じ（1920×1080・HUD を避けた所）。数 = 彩度（HSV の S × 100）の平均・青 B の平均・緑 G の平均。
  使い方: py -3 -X utf8 inj_sum.py <札> <素の置き場> <入れた置き場> <秒,秒,秒>"""
import sys, colorsys, statistics as st
from PIL import Image

BOX = {"空 左": (420, 230, 640, 330), "空 右": (1280, 230, 1500, 330), "遠景 左": (300, 330, 640, 420), "遠景 右": (1280, 330, 1620, 420),
       "床 左": (200, 640, 700, 760), "床 右": (1220, 640, 1720, 760)}


def stats(p, b):
    im = Image.open(p).convert("RGB").crop(b)
    px = list(im.getdata())
    n = len(px)
    r = sum(q[0] for q in px) / n
    g = sum(q[1] for q in px) / n
    bl = sum(q[2] for q in px) / n
    s = sum(colorsys.rgb_to_hsv(q[0] / 255, q[1] / 255, q[2] / 255)[1] for q in px) / n * 100
    return s, r, g, bl


lab, d0, d1, ts = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(",")
sky_s, sky_b, flo_g, flo_s = [], [], [], []
rows = []
for t in ts:
    f = "os_t%05.1f.png" % float(t)
    for k, b in BOX.items():
        s0, r0, g0, b0 = stats("%s/%s" % (d0, f), b)
        s1, r1, g1, b1 = stats("%s/%s" % (d1, f), b)
        rows.append((t, k, s1 - s0, b1 - b0, g1 - g0))
        if k.startswith("床"):
            flo_g.append(g1 - g0); flo_s.append(s1 - s0)
        else:
            sky_s.append(s1 - s0); sky_b.append(b1 - b0)
print("== %s（入れた − 素）" % lab)
for t, k, ds, db, dg in rows:
    print("  %s 秒 %-6s 彩度 %+6.1f ｜ 青 %+6.1f ｜ 緑 %+6.1f" % (t, k, ds, db, dg))
print("  ▶ 空と遠景（%d 箱）: 彩度の差の中央値 %+.1f（幅 %+.1f〜%+.1f）・青の差の中央値 %+.1f" % (len(sky_s), st.median(sky_s), min(sky_s), max(sky_s), st.median(sky_b)))
print("  ▶ 床（%d 箱）: 緑の差の中央値 %+.1f（幅 %+.1f〜%+.1f）・彩度の差の中央値 %+.1f" % (len(flo_g), st.median(flo_g), min(flo_g), max(flo_g), st.median(flo_s)))
