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


def regions(H, W):
    U = H / 900.0
    yy, xx = np.mgrid[0:H, 0:W]
    cx, cy, R = W * 0.5, H * 0.5, H * 0.085
    rr = np.hypot(xx - cx, yy - cy)
    ang = np.degrees(np.arctan2(yy - cy, xx - cx))
    m1 = (np.abs(rr - R) <= 8 * U) & (np.abs(ang) <= 37.0)
    gx, gy = cx + R * math.cos(math.radians(35)) + 10 * U, cy + R * math.sin(math.radians(35)) + 8 * U
    m1 |= (np.abs(xx - gx) <= 12 * U) & (np.abs(yy - gy) <= 12 * U)
    S, Pitch, Ys = H * 0.080, W * 0.058, H * 0.855
    X0 = W * 0.331 - S * 0.5
    Wb = 3 * Pitch + S
    St = 0.55 * U
    Ty = Ys - 12 * U - 55 * St
    m2 = (xx >= X0 - 4) & (xx <= X0 + Wb + 4) & (yy >= Ty - 14 * U) & (yy <= Ty + 55 * St + 4)
    return m1, m2


def main():
    d = sys.argv[1]
    sfx = sys.argv[2] if len(sys.argv) > 2 else ""
    if sfx:
        # 🔴 時間を止めた同じ瞬間（撮る口 13）: 2 組（p1・off / p1b・off2）の両方で違う画素だけを数える（1 フレームのちらつきを数えない）
        L = lambda n: load(d, "%s_%s.png" % (n, sfx))
        p1, off, p2, off2, p1b, p2b = (L(n) for n in ("gg_p1", "gg_off", "gg_p2", "gg_off2", "gg_p1b", "gg_p2b"))
        H, W = off.shape[:2]
        m1, m2 = regions(H, W)
        floor = diff(off, off2)
        print("[T9-GAUGE-BLEED] %s ｜ 床（無しの 2 枚 = 同じ瞬間）の差 %d 画素" % (sfx, int(floor.sum())))
        ok = True
        for name, a1, b1, a2, b2, m in (("案 1（照準の右の弧）", p1, off, p1b, off2, m1), ("案 2（スキルの列の上の棒）", p2, off, p2b, off2, m2)):
            both = diff(a1, b1) & diff(a2, b2)
            inside, outside = int((both & m).sum()), int((both & ~m).sum())
            # 🔴 はみ出し = 決めた形のすぐ外（30 px の帯）に出る差（にじみ・光の輪）。帯の外の差は世界の揺れ（何も描かない対照の枚でも同じ数が出る）
            from scipy import ndimage
            band = ndimage.binary_dilation(m, iterations=30) & ~m
            near = int((both & band).sum())
            edge = int((both & ndimage.binary_dilation(m, iterations=3) & ~m).sum())   # 🔴 にじみ・光の輪は縁に沿って出る = 縁から 3 px の内（決めた形 = 芯 + 余白の箱）
            good = inside > 0 and edge == 0
            ok = ok and good
            print("[T9-GAUGE-BLEED] %s ｜ 決めた形の内の差 %d 画素（証人）｜ 縁から 3 px の内の差 %d 画素（はみ出し）｜ 30 px の帯の差 %d・帯の外の差 %d（世界の揺れ = 何も描かない対照の枚と比べる）%s" % (
                name, inside, edge, near, outside - near, "✅" if good else ("🔴 描かれていない（証人 0）" if inside == 0 else "🔴 はみ出し")))
        return 0 if ok else 1
    na, p1, p2, nb = (load(d, x) for x in ("t9g_03_none_a.png", "t9g_04_pos1.png", "t9g_05_pos2.png", "t9g_06_none_b.png"))
    H, W = na.shape[:2]
    m1, m2 = regions(H, W)
    floor = diff(na, nb)
    for name, img, m in (("案 1（照準の右の弧）", p1, m1), ("案 2（スキルの列の上の棒）", p2, m2)):
        dd = diff(na, img)
        inside = int((dd & m).sum())
        outside = int((dd & ~m).sum())
        fl = int((floor & ~m).sum())
        print("[T9-GAUGE-BLEED] %s ｜ 決めた形の内の差 %d 画素（証人）｜ 外の差 %d 画素 ｜ 床（計器なしの 2 枚の差・同じ外）%d 画素（🔴 時間を止めていない枚 = 床が大きい = 参考）" % (name, inside, outside, fl))
    return 0


if __name__ == "__main__":
    sys.exit(main())
