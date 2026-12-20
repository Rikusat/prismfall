# -*- coding: utf-8 -*-
"""RI1 段 1b: 確認部屋 ① で「大きい束が味方の機体の手前に重なる」置き方を探す（UE なし）。
  杭の網 ice_spikes2 の束の中心（乱数の順をそのまま写す）+ 場の向き（C++ の MakeField の種 = 場の位置から決まる）+ 動かない味方（data/cc_halo_b.txt の spawn）から、
  自機の位置と向き（xgear.CCRiDemoAt）を総当たりして、自機 → 味方の線の上・味方の 1.5〜4.5 m 手前に大きい束（中心から 6 m より外 = 等倍）が来る物を出す。
使い方: py -3 -X utf8 room_place.py"""
import math
import random
import sys

sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/vfx")
import x2_meshes as xm  # noqa: E402

rng = random.Random(11)
cl = []
tries = 0
while len(cl) < 13 and tries < 6000:
    tries += 1
    a = rng.uniform(0, 2 * math.pi)
    d = 14.0 * math.sqrt(rng.uniform(0.04, 0.80))
    rf = 14.0 * xm.ice_lump(a)
    if d < 3.0 or d > rf * 0.87:
        continue
    u, v = d * math.cos(a), d * math.sin(a)
    if any(math.hypot(u - b[0], v - b[1]) < 3.2 for b in cl):
        continue
    if d < 6.0 and sum(1 for b in cl if math.hypot(b[0], b[1]) < 6.0) >= 2:
        continue
    cl.append((u, v))
big = [(u, v) for (u, v) in cl if math.hypot(u, v) >= 6.0]
print("束 %d・うち等倍の大 %d" % (len(cl), len(big)))

ALLY = [(-7.0, -184.0), (7.0, -184.0), (-14.0, -184.0)]   # 盤面の座標（自機の出撃点 (0, −184) は空く）
FWD = 16.0
out = []
for ax, ay in ALLY:
    for yaw in range(0, 360, 5):
        dx, dy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for L10 in range(120, 230, 5):
            L = L10 / 10.0
            ox, oy = ax - L * dx, ay - L * dy
            if math.hypot(ox, oy + 196.0) > 23.0:
                continue   # 自陣の円盤の外（確かめた点は中心から 26 m まで）
            # 世界 = (x, −y)・自機の前 = (dx, −dy)・場の中心
            cwx, cwy = ox + FWD * dx, -(oy + FWD * dy)
            px, py = cwx * 100.0, cwy * 100.0
            seed = float(abs(round(px * 0.013) * 31 + round(py * 0.017) * 17) % 97) / 97.0
            ya = math.radians(seed * 360.0)
            best = None
            for (u, v) in big:
                wx, wy = cwx + u * math.cos(ya) - v * math.sin(ya), cwy + u * math.sin(ya) + v * math.cos(ya)
                rx, ry = wx - ox, wy - (-oy)
                along, lat = rx * dx + ry * (-dy), -rx * (-dy) + ry * dx
                gap = L - along
                if 1.5 <= gap <= 4.5 and abs(lat) <= 0.35:
                    if best is None or abs(lat) < abs(best[1]):
                        best = (gap, lat)
            if best:
                out.append((abs(best[1]), ax, ay, yaw, L, ox, oy, best[0], best[1]))
out.sort()
for r in out[:12]:
    print("味方 (%.0f, %.0f)・向き %3d°・距離 %.1f m ｜ xgear.CCRiDemoAt %.1f:%.1f:%d ｜ 束は味方の %.1f m 手前・線から横へ %.2f m" % (r[1], r[2], r[3], r[4], r[5], r[6], r[3], r[7], r[8]))
print("当たり %d" % len(out))
