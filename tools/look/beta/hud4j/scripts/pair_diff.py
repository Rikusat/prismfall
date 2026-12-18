# -*- coding: utf-8 -*-
"""HUD4i: 同じ瞬間の 2 枚（前 / 後）の違う画素を塊ごとに出し、塊ごとに 前・後 を等倍と 3 倍で並べた画を書く。
  使い方: py -3 -X utf8 pair_diff.py <前の枚> <後の枚> <出す画の頭> [--th 0] [--pad 14] [--max 12]"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage


def main():
    pa, pb, out = sys.argv[1], sys.argv[2], sys.argv[3]
    th = int(sys.argv[sys.argv.index("--th") + 1]) if "--th" in sys.argv else 0
    pad = int(sys.argv[sys.argv.index("--pad") + 1]) if "--pad" in sys.argv else 14
    mx = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 12
    A = np.asarray(Image.open(pa).convert("RGB")).astype(np.int16)
    B = np.asarray(Image.open(pb).convert("RGB")).astype(np.int16)
    d = np.abs(A - B).max(axis=2)
    ch = d > th
    # 近い画素をまとめる（6 px の内）
    lab, n = ndimage.label(ndimage.binary_dilation(ch, iterations=6))
    print("違う画素（差 > %d）= %d 個・差 > 24 = %d 個・まとまり %d 個" % (th, int(ch.sum()), int((d > 24).sum()), n))
    rows = []
    for i, sl in enumerate(ndimage.find_objects(lab), start=1):
        m = ch[sl] & (lab[sl] == i)
        ys, xs = np.nonzero(m)
        x0, y0, x1, y1 = sl[1].start + xs.min(), sl[0].start + ys.min(), sl[1].start + xs.max() + 1, sl[0].start + ys.max() + 1
        rows.append((int(m.sum()), int(d[sl][m].max()), x0, y0, x1, y1))
    rows.sort(reverse=True)
    for k, (cnt, dm, x0, y0, x1, y1) in enumerate(rows[:mx]):
        print("  %2d: %4d 画素・差の最大 %3d・箱 (%d, %d)-(%d, %d)" % (k + 1, cnt, dm, x0, y0, x1, y1))
        cx0, cy0, cx1, cy1 = max(0, x0 - pad), max(0, y0 - pad), min(A.shape[1], x1 + pad), min(A.shape[0], y1 + pad)
        w, h = cx1 - cx0, cy1 - cy0
        a = Image.fromarray(A[cy0:cy1, cx0:cx1].astype("uint8")); b = Image.fromarray(B[cy0:cy1, cx0:cx1].astype("uint8"))
        g = 8
        sh = Image.new("RGB", (w * 2 + g * 3 + w * 3 * 2 + g, max(h * 3, h) + 18), (24, 24, 28))
        dr = ImageDraw.Draw(sh)
        sh.paste(a, (g, 16)); sh.paste(b, (g * 2 + w, 16))
        sh.paste(a.resize((w * 3, h * 3), Image.NEAREST), (g * 3 + w * 2, 16)); sh.paste(b.resize((w * 3, h * 3), Image.NEAREST), (g * 4 + w * 2 + w * 3, 16))
        dr.text((g, 2), "before x1", fill=(220, 220, 220)); dr.text((g * 2 + w, 2), "after x1", fill=(220, 220, 220))
        dr.text((g * 3 + w * 2, 2), "before x3", fill=(220, 220, 220)); dr.text((g * 4 + w * 5, 2), "after x3", fill=(220, 220, 220))
        sh.save("%s_%02d.png" % (out, k + 1))


if __name__ == "__main__":
    main()
