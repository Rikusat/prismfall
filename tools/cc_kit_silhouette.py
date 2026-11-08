#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cc_kit_silhouette.py — C-2N-D: 資産の見た目が置き場の箱をどれだけ埋めるか（R-3 = 見た目 = 判定）。

  conform 済みの資産（assets/ai_processed/cc_kit/<鍵>_ai.glb）を各軸の倍率で置き場の箱へ合わせ（cc_slots と同じ）、
  箱の 3 つの面（正面 = 長手 × 高さ / 側面 = 奥 × 高さ / 上 = 長手 × 奥）へ三角形を写して塗り、面の何割を埋めるかを数える。
  遮蔽（当たり = 設計の箱 10 × 2 × 1.8 / 6 × 2 × 1.8）は「見た目が当たりの箱を埋める割合」= 1 に近いほど見た目 = 判定。
  標準ライブラリ + PIL。原本・出力は読むだけ。
  py -3 -X utf8 tools/cc_kit_silhouette.py [--res 0.02]
"""
from __future__ import annotations

import argparse
import os
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cc_kit_intake as KI  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def fill(P, T, ua, va, us, vs, res):
    """三角形を (ua, va) の面へ写して塗る。us・vs = 面の寸法 m（資産の座標 × 倍率 = m）"""
    W, H = max(8, int(us / res)), max(8, int(vs / res))
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    lo_u = min(p[ua] for p in P)
    lo_v = min(p[va] for p in P)
    su = W / max(1e-9, (max(p[ua] for p in P) - lo_u))
    sv = H / max(1e-9, (max(p[va] for p in P) - lo_v))
    for a, b, c in T:
        d.polygon([((P[k][ua] - lo_u) * su, H - (P[k][va] - lo_v) * sv) for k in (a, b, c)], fill=255)
    px = im.getdata()
    return sum(1 for v in px if v) / float(W * H)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--res", type=float, default=0.02, help="面の格子 m（既定 2cm）")
    a = ap.parse_args()
    orders = KI.order_table()
    print("[CCKIT-SIL] 見た目が置き場の箱を埋める割合（正面 = 長手 × 高さ・側面 = 奥 × 高さ・上 = 長手 × 奥）。1 = 箱いっぱい")
    for r in KI.registry():
        p = os.path.join(KI.OUT_SUB, r["key"] + "_ai.glb")
        if not os.path.exists(p) or r["key"] not in orders:
            continue
        js, bn, _ = KI.read_glb(p)
        P, T = KI.geometry(js, bn)
        W_, D_, H_ = orders[r["key"]]["dims"]
        L_, T_ = max(W_, D_), min(W_, D_)
        # conform 済み: X = 長手・Z = 奥・Y = 高さ
        f_front = fill(P, T, 0, 1, L_, H_, a.res)
        f_side = fill(P, T, 2, 1, T_, H_, a.res)
        f_top = fill(P, T, 0, 2, L_, T_, a.res)
        print("  %-20s 箱 %.1f × %.1f × %.1f m ｜ 正面 %.1f%%・側面 %.1f%%・上 %.1f%%" % (r["key"], L_, T_, H_, 100 * f_front, 100 * f_side, 100 * f_top))


if __name__ == "__main__":
    main()
