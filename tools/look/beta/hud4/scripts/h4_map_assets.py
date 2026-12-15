# -*- coding: utf-8 -*-
"""HUD4b 段 H（Ric 2026-12-15・docs/94 §2.20）: 地図の絵 = 作戦会議の盤面の真上の絵（H4MC_board_halo_b = ±250 m・北が上・1024 四方）から、
  外の雑音（外環の外の地形のかけら）を消し、線（道・壁・段差・輪）だけを白に寄せた写し。ミニマップ（回す・寄せる・丸く切る = 材）と全体の地図（M 長押し）が使う。
  出力 = assets/ui/core_conquest/hud4_map_cc/gen/XGEAR_HUD4_map_halo_b.png（白い線・透過・1024 四方・±250 m）
  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_map_assets.py
"""
import os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
SRC = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_meeting_cc", "gen", "XGEAR_HUD4_board_halo_b.png")
OUT = os.path.join(ROOT, "assets", "ui", "core_conquest", "hud4_map_cc", "gen", "XGEAR_HUD4_map_halo_b.png")
HALF_M = 250.0          # 絵の半分の幅（m）
KEEP_M = 238.0          # これより外は消す（盤面 B の外環 = 歩ける範囲の 233 m の少し外）
FADE_M = 6.0


def main():
    a = np.asarray(Image.open(SRC).convert("RGBA")).astype(np.float32) / 255.0
    h, w = a.shape[:2]
    lum = (a[..., 0] * 0.3 + a[..., 1] * 0.55 + a[..., 2] * 0.15) * a[..., 3]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rm = np.hypot(xx - (w - 1) * 0.5, yy - (h - 1) * 0.5) * (HALF_M * 2.0 / w)
    keep = np.clip((KEEP_M + FADE_M - rm) / FADE_M, 0.0, 1.0)
    # 線 = 明るい所だけ（暗い面の塗りは落とす）・明るさを 0〜1 へ伸ばす
    line = np.clip((lum - 0.10) / 0.45, 0.0, 1.0) ** 0.8 * keep
    # 🔴 段 H 直し 5: コアの周りの灰色のざらついた帯（岩の絵・中心から 54〜86 画素の輪の内）は線でない = 明るい線（0.75 以上）でない画素を落とす
    #    （見本 = 道・壁・段差の線だけ / 全体のしきい値を 0.45 に上げると外の道と輪の破線まで「小さな塊」で消えた = 帯だけを落とす）
    rp = np.hypot(xx - (w - 1) * 0.5, yy - (h - 1) * 0.5)
    line[(rp >= 54) & (rp <= 86) & (lum < 0.75)] = 0.0
    line[(rp >= 34) & (rp <= 82)] = 0.0   # 🔴 段 H 直し 7・7b: 2 本の輪（中心から 26〜32 画素 = コアの区域・84〜90 画素 = 内の壁）の間の小さな輪（ミニマップで読めない字形「C」に見えた）を全部落とす
    # 小さな離れた点（結晶・灯の飾り = 道でも壁でも段差でもない）を消す = つながりの面積が 80 画素より小さい塊
    from scipy import ndimage
    line[line < 0.15] = 0.0   # 淡いにじみ（点の光の裾）は線でない
    lab, n = ndimage.label(line > 0.15, structure=np.ones((3, 3)))
    if n:
        sizes = ndimage.sum(np.ones_like(line), lab, index=np.arange(1, n + 1))
        small = np.zeros(n + 1, bool)
        small[1:] = sizes < 80
        # 🔴 段 H（Ric の「道・壁・段差の線だけ」）: 小さくまとまった塊 = 外接の箱が 26 px（= 約 13 m）より小さい物も消す（線は長い = 残る）
        for i, sl in enumerate(ndimage.find_objects(lab), start=1):
            if sl is not None and max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) < 26:
                small[i] = True
        drop = small[lab]
        line[drop] = 0.0
        print("小さな点を消した: %d 個（塊 %d のうち）" % (int(small.sum()), n))
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = 255
    out[..., 3] = (line * 255).astype(np.uint8)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(out, "RGBA").save(OUT)
    print("地図の絵:", OUT, "線の画素（不透明度 > 0.2）%.1f %%" % (100.0 * (line > 0.2).mean()), "・外を消した半径 %.0f m" % KEEP_M)


if __name__ == "__main__":
    main()
