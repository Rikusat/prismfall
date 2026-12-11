# -*- coding: utf-8 -*-
"""tune7: 試合の枚（t7_match_shot.sh の出力）を「明るい / 暗闇」×「試合中 / 復帰待ち」に分けて一覧にする（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/t7_frames.py <枚のフォルダ>

  復帰待ち = 画面の真ん中（高さの 447 / 900）を中心に、半径 128 / 900 × 高さ の輪の上に、彩度の高い明るい画素が並ぶ（自チームの色の輪）か、輪の軌道の淡い線が並ぶ。
  暗闇 = 画面の上 1/4（空）の明るさの平均が低い。数は枚ごとに 1 行。
"""
import glob
import os
import sys

import numpy as np
from PIL import Image


def classify(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    a = np.asarray(im).astype(np.float64) / 255.0
    u = h / 900.0
    cx, cy, r = w * 0.5, 447.0 * u, 128.0 * u
    ang = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    xs = np.clip((cx + np.cos(ang) * r).astype(int), 0, w - 1)
    ys = np.clip((cy + np.sin(ang) * r).astype(int), 0, h - 1)
    ring = a[ys, xs]
    xi = np.clip((cx + np.cos(ang) * r * 0.80).astype(int), 0, w - 1)
    yi = np.clip((cy + np.sin(ang) * r * 0.80).astype(int), 0, h - 1)
    inner = a[yi, xi]
    # 輪の線は内側（暗い円）より明るい画素が多い
    lum = lambda p: p[..., 0] * 0.299 + p[..., 1] * 0.587 + p[..., 2] * 0.114
    edge = float((lum(ring) > lum(inner) + 0.10).mean())
    disc = float(lum(inner).mean())
    sky = float(lum(a[: h // 4]).mean())
    allm = float(lum(a).mean())
    return {"edge": edge, "disc": disc, "sky": sky, "mean": allm, "size": (w, h)}


def main():
    d = sys.argv[1]
    rows = []
    for p in sorted(glob.glob(os.path.join(d, "m_*.png"))):
        c = classify(p)
        resp = c["edge"] > 0.55
        dark = c["mean"] < 0.30
        rows.append((os.path.basename(p), c, resp, dark))
        print("%s 輪 %.2f 内 %.2f 空 %.2f 全体 %.2f → %s・%s" % (os.path.basename(p), c["edge"], c["disc"], c["sky"], c["mean"], "暗闇" if dark else "明るい", "復帰待ち" if resp else "試合中"))
    for nm, f in (("明るい・試合中", lambda r: not r[2] and not r[3]), ("明るい・復帰待ち", lambda r: r[2] and not r[3]), ("暗闇・試合中", lambda r: not r[2] and r[3]), ("暗闇・復帰待ち", lambda r: r[2] and r[3])):
        ls = [r[0] for r in rows if f(r)]
        print("== %s: %d 枚 %s" % (nm, len(ls), " ".join(ls[:40])))


if __name__ == "__main__":
    main()
