# -*- coding: utf-8 -*-
"""tune7 段 A-5: デフォルメの機体の画の「受け口」を確かめるための試しの画 5 枚を作る（本物の画ではない = ディレクターが後で渡す）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/mk_chibi_test.py

出す所 = assets/ui/core_conquest/hud_chibi/_test/XGEAR_HUD_chibitest_<役>.png（256 × 256・透過・ひし形 = 頂点が各辺の中点）。
  本物の名前（XGEAR_HUD_chibi_<役>.png）では書かない = 取り違えない。ゲームは xgear.CCHudChibiTest 1 の時だけこの画を使う。
  絵 = 役ごとに違う色の地（チームの色の青と赤は使わない）+ 役の番号の数だけの白い丸 + 縁の市松（切れ方が見える）。
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud_chibi", "_test")
ROLES = ["assault", "defender", "support", "operator", "jammer"]
COLS = [(232, 168, 60), (120, 200, 110), (170, 120, 220), (225, 225, 230), (70, 200, 190)]   # 琥珀・緑・紫・白・青緑


def main():
    os.makedirs(OUT, exist_ok=True)
    yy, xx = np.mgrid[0:256, 0:256].astype(np.float64)
    dd = np.abs(xx - 127.5) + np.abs(yy - 127.5)
    for i, (r, c) in enumerate(zip(ROLES, COLS)):
        a = np.zeros((256, 256, 4), np.float64)
        shade = 0.55 + 0.45 * (1.0 - yy / 255.0)
        for k in range(3):
            a[..., k] = c[k] / 255.0 * shade
        # 縁の市松（ひし形の縁から 14 画素）= 切れ方と大きさが見える
        edge = (dd > 114.0)
        chk = ((np.floor((xx + yy) / 12.0) + np.floor((xx - yy + 512.0) / 12.0)) % 2) > 0
        for k in range(3):
            a[..., k] = np.where(edge, np.where(chk, 0.95, 0.08), a[..., k])
        # 役の番号の数だけの白い丸（横に並べる）
        n = i + 1
        for j in range(n):
            cx = 127.5 + (j - (n - 1) * 0.5) * 34.0
            m = ((xx - cx) ** 2 + (yy - 127.5) ** 2) < 13.0 ** 2
            for k in range(3):
                a[..., k] = np.where(m, 1.0, a[..., k])
        a[..., 3] = np.clip(128.5 - dd, 0.0, 1.0)
        p = os.path.join(OUT, "XGEAR_HUD_chibitest_%s.png" % r)
        Image.fromarray((np.clip(a, 0, 1) * 255.0 + 0.5).astype(np.uint8), "RGBA").save(p)
        print("書いた", os.path.relpath(p, ROOT))


if __name__ == "__main__":
    main()
