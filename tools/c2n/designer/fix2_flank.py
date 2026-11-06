# -*- coding: utf-8 -*-
"""批評 1 ラウンドの直し 2（2a）: 側面の道を内へ膨らませた弧（s = 4m・中央レーン側）にしたときの
   ① 弧の幾何 ② 道のどこでコアが画面に入るか（向きの差）③ 陰の結晶が置ける区間と東西の影の割合 ④ 経路の折れ線と長さ。"""
import math
import sys

import numpy as np

import n1_model as M
from arcgeom import arc_through
from n1_layout import grid, erode, route, D, ROLES

S_IN = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
P1 = (-9.4, -180.0)
P2 = (108 * math.cos(math.radians(235)), 108 * math.sin(math.radians(235)))
d = (P2[0] - P1[0], P2[1] - P1[1]); n = math.hypot(*d)
inward = (d[1] / n, -d[0] / n) if (d[1] / n) > 0 else (-d[1] / n, d[0] / n)    # 東寄りの法線（中央レーン側）
FC, FR, A0, A1, CH, L = arc_through(P1, P2, S_IN, inward)
print("内へ膨らませた弧 s=%.1f: 中心 (%.2f, %.2f)・R %.2f・角 %.2f→%.2f・弧長 %.1f（弦 %.1f）・内向きの法線 (%.3f, %.3f)" % (S_IN, FC[0], FC[1], FR, A0, A1, L, CH, inward[0], inward[1]))
# どちらの端が拠点か
def pt(a, r=FR):
    return (FC[0] + r * math.cos(math.radians(a)), FC[1] + r * math.sin(math.radians(a)))
aB = A0 if math.hypot(pt(A0)[0] - P1[0], pt(A0)[1] - P1[1]) < 1 else A1
aS = A1 if aB == A0 else A0
print("拠点側の角 %.2f / 衛星側の角 %.2f" % (aB, aS))
# ② 道に沿ってコアとの向きの差
print("-- 道に沿って（u = 拠点からの割合）: 機体の向き・コアの方位・差（画角の半分 44°）")
for u in (0.1, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.8):
    a = aB + (aS - aB) * u
    x, y = pt(a)
    # 進む向き = 弧の接線（拠点 → 衛星）
    sgn = 1 if aS > aB else -1
    hd = (a + 90 * sgn) % 360
    cam = (x - 3 * math.cos(math.radians(hd)), y - 3 * math.sin(math.radians(hd)))
    core = math.degrees(math.atan2(-cam[1], -cam[0])) % 360
    diff = (core - hd + 180) % 360 - 180
    print("   u %.2f: 機体 (%.1f, %.1f)・向き %.1f°・コアの方位 %.1f°・差 %+.1f°（%s）" % (u, x, y, hd, core, diff, "画面の中" if abs(diff) < 40 else ("縁" if abs(diff) < 46 else "外")))

# ③ 走れる面（第 1 段の配置 + 弧だけ差し替え）と、陰の結晶の置ける区間・影の割合
M.FC, M.FR, M.FA0, M.FA1 = FC, FR, min(A0, A1), max(A0, A1)
W, C, O = M.build(False)
# build() の側面の道の行・胸壁・陰の結晶・遮蔽は外向きの弧を前提にしている → 差し替える
W = [r for r in W if r[1] != "flank"]
C = [r for r in C if r[1] not in ("flank_cov", "flank_parapet")]
O = [r for r in O if not r[1].startswith("shade_cr")]
W.append(("arc", "flank", FC[0], FC[1], FR - 7, FR + 7, min(A0, A1), max(A0, A1), 1, 1))
lo, hi = min(A0, A1), max(A0, A1)
# 胸壁 = 内側の縁（中央レーン側 = 中心から遠い側 = R + 7〜R + 8.5）の 8〜92%
pa0, pa1 = lo + (hi - lo) * 0.08, lo + (hi - lo) * 0.92
C.append(("carc", "flank_parapet", FC[0], FC[1], FR + 7, FR + 8.5, pa0, pa1, 1.8, 1, 1))
# 遮蔽 = 外側（中心寄り = R − 3.5）・衛星寄り 35%
ac = aS + (aB - aS) * 0.35
cx, cy = pt(ac, FR - 3.5)
C.append(("cbox", "flank_cov", cx, cy, 6, 2, ac, 1.8, 1, 1))
WR = M.expand(W)
X5, Y5, xs5 = grid(0.5)
walk5 = np.zeros(X5.shape, bool); named = {}
for r in WR:
    mm = M.fp(r, X5, Y5); walk5 |= mm; named.setdefault(r[1], mm)
ok = []
for k in range(0, 101):
    t = k / 100.0          # 衛星 0 → 拠点 1
    a = aS + (aB - aS) * t
    x, y = pt(a, FR + 7 + 4.5)
    box = ("obox", "t", x, y, 10, 6, a + 90, 0, 9, 0, 0)
    hit = (M.fp(box, X5, Y5) & walk5).any()
    if not hit:
        ok.append(t)
print("陰の結晶が置ける t（衛星 0 → 拠点 1）: %s〜%s（%d 点）" % (ok[0] if ok else None, ok[-1] if ok else None, len(ok)))
SH_T = [float(v) for v in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0.30, 0.45]
for k, t in enumerate(SH_T):
    a = aS + (aB - aS) * t
    x, y = pt(a, FR + 7 + 4.5)
    O.append(("obox", "shade_cr%d" % k, x, y, 8, 4, a + 90, -14, 9, 1, 1))
    print("   陰の結晶 %d: t %.2f 中心 (%.2f, %.2f) 向き %.2f°" % (k, t, x, y, a + 90))
CR, OR = M.expand(C), M.expand(O)
cov5 = np.zeros(X5.shape, bool)
for r in CR:
    cov5 |= M.fp(r, X5, Y5)
free5 = walk5 & ~cov5
S = M.shade_mask(OR + CR, X5, Y5, 0.5) & free5
f = lambda k: 100 * (S & named[k] & free5).sum() / max(1, (named[k] & free5).sum())
print("影: 西の道 %.1f%% / 東の道 %.1f%% / 中央 %.1f%% / 走れる面 %.1f%%" % (f("flank"), f("flank_x"), f("lane_c"), 100 * S.sum() / free5.sum()))
print("走れる面 %.0f m²" % (free5.sum() * 0.25))
# ④ 経路
X, Y, xs = grid(1.0)
walk = np.zeros(X.shape, bool)
for r in WR:
    walk |= M.fp(r, X, Y)
cov = np.zeros(X.shape, bool)
for r in CR:
    cov |= M.fp(r, X, Y)
P = erode(walk & ~cov, 2.0)
sat = (108 * math.cos(math.radians(235)), 108 * math.sin(math.radians(235)))
Lw, poly = route(P, xs, 1.0, [(-7, -184), sat], X, Y)
ds = " / ".join("%.2f" % D(Lw, v, a_) for _, v, a_ in ROLES)
print("経路 西の側面: %.1f m・D %s" % (Lw, ds))
print("折れ線: " + " ; ".join("%.1f,%.1f" % (xs[j], xs[i]) for i, j in poly))
Lc, _ = route(P, xs, 1.0, [(0, -184)], X, Y)
print("経路 中央: %.1f m → 側面の遠回り %+.1f%%" % (Lc, 100 * (Lw / Lc - 1)))
