# -*- coding: utf-8 -*-
"""射線（2D・機体の高さ）: 遮る物 = 低い遮蔽 1.8m・コア・尖塔・陰の結晶列・ハローの柱（空洞と柵は遮らない = 既定の推奨）。射程 66m。
① 側面の道の中心線のうち、中央レーンのどこかから 66m 以内で見通せる割合（青・赤 × 西・東）
② 制圧エリアの縁（r=20）から 66m 以内で見通せる走れる面（青の半分 y<0 / 赤の半分 y>0）
"""
import math
import numpy as np
import n1_model as m
from n1_layout import grid

RANGE = 66.0
Wr, Cr, Or = m.build(False); Wr, Cr, Or = m.expand(Wr), m.expand(Cr), m.expand(Or)
res = 1.0
X, Y, xs = grid(res)
walk = np.zeros(X.shape, bool); named = {}
for r in Wr:
    mm = m.fp(r, X, Y); walk |= mm; named.setdefault(r[1], mm)
blk = np.zeros(X.shape, bool)
for r in Cr + Or:
    z0, z1 = m.zr(r)
    if z0 <= 1.0 and z1 >= 1.2:      # 機体の高さ（0.15〜1.0m）を塞ぐもの
        blk |= m.fp(r, X, Y)
free = walk & ~blk

def idx(x, y):
    return int(round((y - xs[0]) / res)), int(round((x - xs[0]) / res))

def clear(a, b):
    (x0, y0), (x1, y1) = a, b
    n = int(math.hypot(x1 - x0, y1 - y0) / 0.2) + 1
    for k in range(1, n):
        t = k / n
        i, j = idx(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        if blk[i, j]:
            return False
    return True

def arc_pts(C, R, a0, a1, step=2.0):
    n = int(R * math.radians(abs(a1 - a0)) / step) + 1
    return [(C[0] + R * math.cos(math.radians(a0 + (a1 - a0) * k / n)), C[1] + R * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]

lane_pts_B = [(x, y) for y in np.arange(-174, -46, 2.0) for x in np.arange(-10, 10.1, 4.0)]
def flank_exposure(sx, sy):
    C = (m.FC[0] * sx, m.FC[1] * sy)
    a0, a1 = m.FA0, m.FA1
    if sx < 0: a0, a1 = 180 - a1, 180 - a0
    if sy < 0: a0, a1 = -a1, -a0
    pts = arc_pts(C, m.FR, a0, a1)
    lane = [(x, y * sy * -1 if sy < 0 else y) for x, y in lane_pts_B]
    lane = [(x, -y) if sy < 0 else (x, y) for x, y in lane_pts_B]  # 青の中央レーン（y<0）→ 赤なら写す
    exp = 0
    for p in pts:
        ok = False
        for q in lane:
            if math.hypot(p[0] - q[0], p[1] - q[1]) <= RANGE and clear(p, q):
                ok = True; break
        exp += ok
    return exp / len(pts), len(pts)

# 青 = 中央レーン y<0 と 側面の道（青の西 = FC そのまま / 青の東 = x 写し）。赤 = y 写し
for nm, sx, sy in (("青 西", 1, 1), ("青 東", -1, 1), ("赤 西", 1, -1), ("赤 東", -1, -1)):
    # FC は青の西の道の円の中心。x 写し = 東・y 写し = 赤
    C = (m.FC[0] * (1 if sx == 1 else -1), m.FC[1] * (1 if sy == 1 else -1))
    a0, a1 = m.FA0, m.FA1
    if sx == -1: a0, a1 = 180 - a1, 180 - a0
    if sy == -1: a0, a1 = -a1, -a0
    pts = arc_pts(C, m.FR, a0, a1)
    lane = lane_pts_B if sy == 1 else [(x, -y) for x, y in lane_pts_B]
    exp = sum(1 for p in pts if any(math.hypot(p[0] - q[0], p[1] - q[1]) <= RANGE and clear(p, q) for q in lane))
    print(f"① {nm}の側面の道: 中心線 {len(pts)} 点のうち 中央レーンから 66m 以内で見通せる {100*exp/len(pts):.1f}%")

# ② 制圧エリアの縁（r=20 の 48 点）から見える走れる面
zone_pts = [(20 * math.cos(math.radians(a)), 20 * math.sin(math.radians(a))) for a in range(0, 360, 7)]
vis = np.zeros(X.shape, bool)
R = np.hypot(X, Y)
cand = np.argwhere(free & (R <= 20 + RANGE) & (R > 20))
for i, j in cand:
    p = (xs[j], xs[i])
    for q in zone_pts:
        if math.hypot(p[0] - q[0], p[1] - q[1]) <= RANGE and clear(q, p):
            vis[i, j] = True; break
blue = vis & (Y < 0); red = vis & (Y > 0)
print(f"② 制圧エリアの縁から 66m 以内で見通せる走れる面: 青の半分 {blue.sum():,} m² / 赤の半分 {red.sum():,} m²（差 {100*(red.sum()/blue.sum()-1):+.2f}%）・西の半分 {(vis & (X<0)).sum():,} / 東 {(vis & (X>0)).sum():,}")
print(f"   見通せる面のうち 広場の外（r>50）= {(vis & (R > 50)).sum():,} m²（口の遮蔽で切れる量の目安）")
