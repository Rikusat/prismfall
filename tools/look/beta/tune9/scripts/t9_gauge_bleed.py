# -*- coding: utf-8 -*-
"""tune9 段 1（網の監査 s1 の U-1）: 仮のブーストの計器のはみ出しを画素で測る（ログでなく）。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_gauge_bleed.py <撮った dir>

  枚 = 同じ所で止まった機体の 計器なし a → 案 1 → 案 2 → 計器なし b（gauge_op.txt・0.6 秒おき）。
  差 = 色の最大の差 > 10（0〜255・tools/ui/xgear_ui_bleed.py の画面の段と同じ大きさ）。
  決めた形 = 案 1 = 照準（画面の中心）から半径 0.085 H ± 8 px・右の ±37° + 印の箱 / 案 2 = スキルの列の上の棒の箱（HUD の式の写し・+ 4 px）。
  はみ出し = 決めた形の外に在る差の画素。床 = 計器なしの 2 枚（a と b）の差の、同じ外の画素（世界の揺れ）。証人 = 決めた形の内に差の画素が在る。
"""
import math
import os
import sys

import numpy as np
from PIL import Image

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

DIFF = 10


def load(d, n):
    return np.asarray(Image.open(os.path.join(d, n)).convert("RGB")).astype(np.int16)


def diff(a, b):
    return np.abs(a - b).max(-1) > DIFF


def main():
    d = sys.argv[1]
    na, p1, p2, nb = (load(d, x) for x in ("t9g_03_none_a.png", "t9g_04_pos1.png", "t9g_05_pos2.png", "t9g_06_none_b.png"))
    H, W = na.shape[:2]
    U = H / 900.0
    yy, xx = np.mgrid[0:H, 0:W]
    # 案 1: 弧（中心 = 画面の中心・半径 0.085 H・右の −35〜+35°）+ 印（弧の下の端の右下）
    cx, cy, R = W * 0.5, H * 0.5, H * 0.085
    rr = np.hypot(xx - cx, yy - cy)
    ang = np.degrees(np.arctan2(yy - cy, xx - cx))
    m1 = (np.abs(rr - R) <= 8 * U) & (np.abs(ang) <= 37.0)
    gx, gy = cx + R * math.cos(math.radians(35)) + 10 * U, cy + R * math.sin(math.radians(35)) + 8 * U
    m1 |= (np.abs(xx - gx) <= 12 * U) & (np.abs(yy - gy) <= 12 * U)
    # 案 2: スキルの列の上の棒（4 枠 = 右クリックの技あり・HUD の式の写し）+ 字
    S, Pitch, Ys = H * 0.080, W * 0.058, H * 0.855
    X0 = W * 0.331 - S * 0.5
    Wb = 3 * Pitch + S
    St = 0.55 * U
    Ty = Ys - 12 * U - 55 * St
    m2 = (xx >= X0 - 4) & (xx <= X0 + Wb + 4) & (yy >= Ty - 14 * U) & (yy <= Ty + 55 * St + 4)
    floor = diff(na, nb)
    out = []
    for name, img, m in (("案 1（照準の右の弧）", p1, m1), ("案 2（スキルの列の上の棒）", p2, m2)):
        dd = diff(na, img)
        inside = int((dd & m).sum())
        outside = int((dd & ~m).sum())
        fl = int((floor & ~m).sum())
        out.append((name, inside, outside, fl))
        print("[T9-GAUGE-BLEED] %s ｜ 決めた形の内の差 %d 画素（証人）｜ 外の差 %d 画素 ｜ 床（計器なしの 2 枚の差・同じ外）%d 画素 ｜ 外 − 床 = %+d %s" % (
            name, inside, outside, fl, outside - fl, "✅" if (inside > 0 and outside - fl <= max(50, int(0.1 * fl))) else "🔴"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
