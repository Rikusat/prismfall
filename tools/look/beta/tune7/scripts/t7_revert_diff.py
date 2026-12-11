# -*- coding: utf-8 -*-
"""tune7 段 A: 口ごとの「前へ戻る」の枚（hud_revert.txt の hm_rv_*.png）を、基準の枚と画素で比べる（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/t7_revert_diff.py <枚のフォルダ>

  場面は止めていない（結晶の光・雲・粒は動く）= 画面全体の差は使わない。HUD の所の箱ごとに「基準と違う画素の数」を数える。
  箱（1600 × 900 の比）: 左上 = 味方の列とキルログ / 上の中央 / 左下 = 自分のパネル / 真ん中 = 照準 / 名札は場面の中 = 箱に入れない。
  陰性対照 = 基準の枚どうし（00 と 08 と 10）= 口を戻した後に同じへ戻るか（世界の動きで出る差の大きさも、これで分かる）。
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

BOX = {"左上（味方の列）": (0.005, 0.035, 0.170, 0.250), "上の中央（板と棒）": (0.30, 0.0, 0.70, 0.19), "左下（パネル）": (0.0, 0.775, 0.305, 0.975), "真ん中（照準）": (0.455, 0.42, 0.545, 0.58)}


def main():
    d = sys.argv[1]
    fs = sorted(glob.glob(os.path.join(d, "hm_rv_*.png")))
    assert fs, "枚が無い"
    base = np.asarray(Image.open(fs[0]).convert("RGB")).astype(int)
    h, w = base.shape[:2]
    print("基準 = %s（%d × %d）・数 = 箱の中で、色の差（3 色の最大）が 24 を越える画素の数" % (os.path.basename(fs[0]), w, h))
    print("| 枚 | " + " | ".join(BOX) + " |")
    for p in fs[1:]:
        a = np.asarray(Image.open(p).convert("RGB")).astype(int)
        row = []
        for nm, (x0, y0, x1, y1) in BOX.items():
            sl = (slice(int(y0 * h), int(y1 * h)), slice(int(x0 * w), int(x1 * w)))
            row.append(int((np.abs(a[sl] - base[sl]).max(axis=2) > 24).sum()))
        print("| %s | %s |" % (os.path.basename(p)[6:-4], " | ".join("%d" % v for v in row)))


if __name__ == "__main__":
    main()
