# -*- coding: utf-8 -*-
"""tune7 段 A: 口ごとの「切ると狙った所だけ変わる」を、時計の字と世界の動きに埋もれない数え方で測る（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune7/scripts/t7_revert_uniq.py <hud_revert.txt のランの枚のフォルダ>

  t7_revert_diff.py は「基準の枚（3 秒目）との違う画素」= 後の枚ほど時計の字と世界の動きが積もる（上の中央の箱は基準へ戻した枚でも 2,000 前後）。
  この道具は、口を切った枚 X を「その口だけが違う相手の枚 P」と比べる（P = 時刻の近い枚。表 PAIRS）。
  数 = 箱の中で |X − P| > 24 の画素。物差し = 同じ箱の「口に関わりの無い組」（NOISE = 時刻の差が同じくらいで、その箱に効く口が同じ 2 枚）。
  箱（1600 × 900 の比）: 砂時計 = 制圧の棒の下だけ（時計の字を含めない）/ 照準 = 真ん中 / 味方の列 / パネルの受け / パネルの板と棒。
"""
import os
import sys

import numpy as np
from PIL import Image

BOX = {
    "味方の列": (0.005, 0.035, 0.170, 0.160),
    "砂時計の所": (0.46, 0.150, 0.54, 0.190),   # 測った = 砂時計と残りの字は x 765〜844・y 140〜161（1600 × 900）
    "照準": (0.46, 0.43, 0.54, 0.57),
    "パネルの受け": (0.010, 0.800, 0.085, 0.965),
    "パネルの板と棒": (0.085, 0.800, 0.305, 0.965),
}
# （名前・口を切った枚・相手の枚・効くはずの箱）
PAIRS = [
    ("CCHud3TeamFrame 0", "01_teamframe0", "00_base", ("味方の列", "パネルの受け", "パネルの板と棒")),
    ("CCHud3Hourglass 1", "02_hourglass1", "03_xhair035", ("砂時計の所",)),
    ("CCHudXhair5 0.35", "03_xhair035", "02_hourglass1", ("照準",)),
    ("CCHud3Panel 0", "04_panel0", "03_xhair035", ("パネルの受け", "パネルの板と棒")),
    ("CCHud3Fit 0（デフォルメを切った上で）", "05_fit0_chibi0", "06_chibi0", ("味方の列", "パネルの受け")),
    ("CCHudChibi 0", "06_chibi0", "06b_chibi3", ("味方の列", "パネルの受け")),
    ("CCHudChibiVer 1", "06c_chibiver1", "06b_chibi3", ("味方の列", "パネルの受け")),
    ("CCHudChibiTest 1", "07_chibitest1", "08_base_again", ("味方の列", "パネルの受け")),
]
NOISE = [("基準 → 戻した枚 1", "00_base", "08_base_again"), ("戻した枚 1 → 2", "08_base_again", "10_base_third"), ("口に関わりの無い隣の枚", "06b_chibi3", "08_base_again")]


def load(d, n):
    return np.asarray(Image.open(os.path.join(d, "hm_rv_%s.png" % n)).convert("RGB")).astype(int)


def cnt(a, b):
    h, w = a.shape[:2]
    r = {}
    for nm, (x0, y0, x1, y1) in BOX.items():
        sl = (slice(int(y0 * h), int(y1 * h)), slice(int(x0 * w), int(x1 * w)))
        r[nm] = int((np.abs(a[sl] - b[sl]).max(axis=2) > 24).sum())
    return r


def main():
    d = sys.argv[1]
    print("数 = 箱の中で、相手の枚と色の差（3 色の最大）が 24 を越える画素 ｜ ★ = その口が効くはずの箱")
    print("| 組 | " + " | ".join(BOX) + " |")
    nz = {k: 0 for k in BOX}
    for (nm, a, b) in NOISE:
        r = cnt(load(d, a), load(d, b))
        for k in BOX:
            nz[k] = max(nz[k], r[k])
        print("| 物差し: %s | %s |" % (nm, " | ".join("%d" % r[k] for k in BOX)))
    bad = 0
    for (nm, a, b, hit) in PAIRS:
        r = cnt(load(d, a), load(d, b))
        cells = []
        for k in BOX:
            if k in hit:
                ok = r[k] > max(3 * nz[k], nz[k] + 60)
                bad += 0 if ok else 1
                cells.append("★ %d %s" % (r[k], "✅" if ok else "🔴"))
            else:
                cells.append("%d" % r[k])
        print("| %s | %s |" % (nm, " | ".join(cells)))
    print("物差しの最大（箱ごと）: " + " ・ ".join("%s %d" % (k, nz[k]) for k in BOX))
    print("[REVERT-UNIQ] %s（★ の箱 = 物差しの 3 倍と +60 の大きい方を越える事）" % ("✅ 全部" if bad == 0 else "🔴 %d 箱" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
