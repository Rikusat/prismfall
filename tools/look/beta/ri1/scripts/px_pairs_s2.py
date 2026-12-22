# -*- coding: utf-8 -*-
"""RI1 段 2: 技 3 つの新しい見えの「切 / 入」の画素（UE なし・枚を読むだけ）。CLAUDE.md §8「見えの機能は画素で確かめる」。
  撮り方 = 確認部屋の台本 75 + 時刻のキー + 撮る口 17（時間を止めた同じ瞬間に 2 枚: on = xgear.CCRiLook 15 / off = 0）。
    xgear.CCShotEvery 1 = 試合の 1 秒ごとに 1 組（名前 on_m_NNN.png / off_m_NNN.png・NNN = 試合の秒）。
    px0 = 役 0（アサルト・W で杭の中へ・E でオーバードライブ・左クリック）= 霜の輪（自機の足元）・金の縁と秒（E の枠）・過熱の輪
    px2 = 役 2（サポート・Q を押し続けて前の味方へロック）= ロックの印
  読む物 = 組ごとに、どれかの色が 24 以上違う画素の割合（%）と箱（画面の割合）。
    🔴 陰性対照 = 同じランの中の、見えが無い時刻の組（技の前の秒）= 差 0 に近いこと。差が見えの在る秒にだけ出れば「描いている」。
使い方: py -3 -X utf8 px_pairs_s2.py <撮った dir> [<秒 から> <秒 まで>]"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.int16)


d = sys.argv[1]
lo = float(sys.argv[2]) if len(sys.argv) > 2 else -1.0
hi = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9
pairs = []
for on in sorted(glob.glob(os.path.join(d, "on_m_*.png"))):
    m = re.search(r"on_m_(\d+)\.png$", on)
    off = os.path.join(d, "off_m_%s.png" % m.group(1))
    if os.path.exists(off) and lo <= int(m.group(1)) <= hi:
        pairs.append((int(m.group(1)), on, off))
if not pairs:
    print("🔴 組が無い（on_m_*.png と off_m_*.png）: %s" % d)
    sys.exit(1)
print("組 %d（%s）" % (len(pairs), d))
print("  秒 ｜ 差の画素 % ｜ 箱（x0,y0〜x1,y1 = 画面の割合）｜ 下の 2 割（HUD の技の枠）の差の画素 %")
for t, on, off in pairs:
    a, b = load(on), load(off)
    if a.shape != b.shape:
        print("  %3d ｜ 🔴 大きさが違う %s / %s" % (t, a.shape, b.shape))
        continue
    mask = (np.abs(a - b) >= 24).any(axis=2)
    h, w = mask.shape
    frac = 100.0 * mask.mean()
    low = 100.0 * mask[int(h * 0.80):, :].mean()
    if mask.any():
        ys, xs = np.where(mask)
        box = "%.2f,%.2f〜%.2f,%.2f" % (xs.min() / w, ys.min() / h, xs.max() / w, ys.max() / h)
    else:
        box = "—"
    print("  %3d ｜ %7.3f ｜ %-22s ｜ %6.3f" % (t, frac, box, low))
