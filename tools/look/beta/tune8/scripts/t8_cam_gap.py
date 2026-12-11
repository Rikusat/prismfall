# -*- coding: utf-8 -*-
"""tune8 段 A-3: カメラの上げ幅ごとに、自機の船体の上端が照準（画面の真ん中）から何画素 下かを枚から測る（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_cam_gap.py <枚のフォルダ> [<枚のフォルダ> …]

  枚 = cam_meas.txt のラン: cm_<上げ幅>_a.png（自機あり）と cm_<上げ幅>_b.png（自機を消した = 透かしの材で全部抜いた）。同じ場面・0.9 秒違い。
  船体の画素 = 2 枚で色の差（3 色の最大）が 40 を越える画素（HUD は 2 枚とも同じ = 差に出ない）。
  数:
    真ん中の帯 = 画面の中心の左右 ±(照準の半分 = 22 画素 × 高さ/900) の帯の中で、船体のいちばん上の行 − 画面の中心の行（正 = 船体は中心より下）
    照準の下の端からの空き = 上の数 − 照準の半分（正 = 照準の絵〔一辺 44〕が船体に掛からない）
    全体 = 船体のいちばん上の行 − 画面の中心の行（帯に限らない = 尾や砲塔が横に在る時）
  陰性対照 = a の枚どうし（上げ幅 0 と 0.1）の差で「船体の上端」を出すと、b との差の値と違う事（= 消した枚を使っている証人）は表の「船体の画素」の数で見る（0 なら消えていない）。
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int32)


def one(d):
    rows = []
    for pa in sorted(glob.glob(os.path.join(d, "cm_*_a.png"))):
        pb = pa[:-6] + "_b.png"
        if not os.path.exists(pb):
            continue
        v = re.search(r"cm_(\d+)_a", os.path.basename(pa)).group(1)
        up = float(v) / 10.0 if v != "0" else 0.0
        a, b = load(pa), load(pb)
        h, w = a.shape[:2]
        cx, cy = w // 2, h // 2
        half = int(round(22.0 * h / 900.0))
        m = np.abs(a - b).max(axis=2) > 40
        m[: int(h * 0.20), :] = False                       # 上の HUD の帯（時計の字が 1 秒で変わる）
        m[int(h * 0.74):, : int(w * 0.32)] = False          # 左下のパネル
        m[int(h * 0.60):, int(w * 0.80):] = False           # 右下の地図
        n = int(m.sum())
        band = m[:, cx - half:cx + half + 1]
        ys = np.nonzero(band.any(axis=1))[0]
        ya = np.nonzero(m.any(axis=1))[0]
        top_band = int(ys.min()) - cy if len(ys) else None
        top_all = int(ya.min()) - cy if len(ya) else None
        rows.append((up, n, top_band, top_all, half, h))
    return rows


def main():
    for d in sys.argv[1:]:
        rows = one(d)
        print("== %s" % d)
        if not rows:
            print("  🔴 枚が無い（cm_*_a.png / _b.png）")
            continue
        print("  | 上げ幅 m | 船体の画素 | 真ん中の帯: 上端 − 中心（画素）| 照準の下の端からの空き | 全体: 上端 − 中心 |")
        for (up, n, tb, ta, half, h) in rows:
            print("  | %.2f | %d | %s | %s | %s |" % (up, n, "—" if tb is None else "%+d" % tb, "—" if tb is None else "%+d" % (tb - half), "—" if ta is None else "%+d" % ta))
        xs = [(r[0], r[2]) for r in rows if r[2] is not None]
        if len(xs) >= 2:
            k = np.polyfit([x[0] for x in xs], [x[1] for x in xs], 1)
            print("  傾き %.0f 画素 / m・上げ幅 0 での値 %+.0f（画面の高さ %d・照準の半分 %d 画素）" % (k[0], k[1], rows[0][5], rows[0][4]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
