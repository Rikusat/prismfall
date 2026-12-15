# -*- coding: utf-8 -*-
"""HUD4b 段 G 直し 11: 妨害の細かい粒の絵（見本 small_v1 の 6.15〜7.9 秒 = HUD の塊の上に濃い砂嵐の粒）。
  白の粒（不透明度だけ）512 × 512・種を固定（作り直しても同じ絵）。HUD は塊ごとに 1 枚を貼り、50 ms ごとに貼る場所（UV）をずらす。
  明るい粒 = 白で / 暗い粒 = 同じ絵を暗い色で別の場所から（1 枚で両方）。1 粒 = 画面の 2 画素（UV の幅 = 塊の画素 ÷ 1024）。
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_jam_noise.py → assets/ui/core_conquest/hud4_motion_cc/gen/XGEAR_HUD4_jam_noise.png
  → py -3 -X utf8 tools/ui/xgear_ui_prep.py（T_CC_H4MO_jam_noise）→ content の取り込み"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))))
OUT = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_motion_cc", "gen", "XGEAR_HUD4_jam_noise.png")


def main():
    rs = np.random.default_rng(20261215)
    n = 512
    a = np.zeros((n, n), np.float32)
    m = rs.random((n, n)) < 0.16                       # 粒の密度（見本の砂嵐 = 塊の面の約 1 割半）
    a[m] = rs.uniform(0.30, 1.0, int(m.sum()))
    h = rs.random((n, n)) < 0.025                       # 横に 2〜4 粒つながる筋（走査の乱れ）
    for y, x in zip(*np.nonzero(h)):
        L = int(rs.integers(2, 5))
        a[y, x:min(n, x + L)] = np.maximum(a[y, x:min(n, x + L)], rs.uniform(0.4, 0.9))
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = 255
    out[..., 3] = (a * 255).astype(np.uint8)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(out, "RGBA").save(OUT, optimize=True)
    print("written", OUT, os.path.getsize(OUT), "bytes", "粒の割合 %.3f" % (a > 0).mean())


if __name__ == "__main__":
    main()
