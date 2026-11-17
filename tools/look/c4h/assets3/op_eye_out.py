# -*- coding: utf-8 -*-
"""C-4H 段 4: conform 後の OPERATOR（影の出力）で、目の向きを測り直す（回転の式と独立の読み = 出力の網だけを見る）。
   頭 = 高さの 64% より上で胴から離れる中心線の塊（op_eye.py と同じ作り。出力では左右の軸 = X）。目 = その塊の画素のうちレンズの色。
   水平 8 方向から描いて、目の色の画素が最も多い向き = 目が向く向き。期待 = +Z（UE の +Y → 機首の補正 −90° で +X = 前）。
   + UE の中の寸法（XGearCCPawn::ApplyGear の式）と 3 機の比・接地。"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402
SH = sys.argv[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
G = V.load(os.path.join(SH, "assets", "ai_processed", "CC_OPERATOR_01_ai.glb"))
P, T = G["P"], G["T"]
lo, hi = P.min(0), P.max(0)
H = hi[1] - lo[1]
A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
cen = (A + B + C) / 3
cr = np.cross(B - A, C - A)
ar = 0.5 * np.linalg.norm(cr, axis=1)
nr = cr / np.maximum(2 * ar[:, None], 1e-15)
print("出力の外接の箱 X %.4f〜%.4f・Y %.4f〜%.4f・Z %.4f〜%.4f（左右 = X・前後 = Z）" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
key = np.round(P / 1e-5).astype(np.int64)
_, weld = np.unique(key, axis=0, return_inverse=True)
TW = weld.reshape(-1)[T]
mask = np.all(P[T][:, :, 1] >= lo[1] + 0.64 * H, axis=1)
idx = np.flatnonzero(mask)
parent = {}


def find(a):
    while parent.get(a, a) != a:
        parent[a] = parent.get(parent[a], parent[a])
        a = parent[a]
    return a


for t in idx:
    a_, b_, c_ = TW[t]
    for x, y in ((a_, b_), (b_, c_)):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[rx] = ry
comp = {}
for t in idx:
    comp.setdefault(find(TW[t][0]), []).append(t)
cl = [np.array(q) for q in comp.values() if abs(np.average(cen[q, 0], weights=ar[q])) < 0.03 and np.max(np.abs(cen[q, 0])) < 0.08]
hq = max(cl, key=lambda q: ar[q].sum())
hc = np.average(cen[hq], axis=0, weights=ar[hq])
print("頭 = 中心線の塊: 三角形 %d・重心 X %+.4f Y %+.4f Z %+.4f ｜ 前後（Z）の範囲 %+.4f〜%+.4f" % (len(hq), *hc, cen[hq, 2].min(), cen[hq, 2].max()))
inhead = np.zeros(len(T), bool)
inhead[hq] = True
best = None
for k in range(8):
    az = np.radians(45.0 * k)
    dvec = (-np.sin(az), -0.12, -np.cos(az))          # 0° = カメラが +Z の側（前）
    img, zb, tid, _ = V.render(G, dvec, (0, 1, 0), size=400, center=hc, half=0.13, light=(-dvec[0], 0.6, -dvec[2]))
    f = img.reshape(-1, 3) / 255.0
    mx, mn = f.max(1), f.min(1)
    d = mx - mn
    hh = np.zeros(len(f))
    nz = d > 1e-9
    r, g, b = f[:, 0], f[:, 1], f[:, 2]
    rr = nz & (mx == r); hh[rr] = (60 * ((g[rr] - b[rr]) / d[rr])) % 360
    gg = nz & (mx == g) & ~rr; hh[gg] = 60 * ((b[gg] - r[gg]) / d[gg]) + 120
    bb = nz & ~rr & ~gg; hh[bb] = 60 * ((r[bb] - g[bb]) / d[bb]) + 240
    ss = np.where(mx > 1e-9, d / np.maximum(mx, 1e-9), 0)
    tidf = tid.reshape(-1)
    hp = (tidf >= 0) & inhead[np.clip(tidf, 0, None)]
    lens = hp & (((hh >= 330) | (hh <= 40)) & (ss >= 0.45) & (mx >= 0.25))
    tids = np.unique(tidf[lens])
    n_ = np.average(nr[tids], axis=0, weights=ar[tids]) if len(tids) else np.zeros(3)
    nm = ["+Z（前の期待）", "+Z+X", "+X", "−Z+X", "−Z（後）", "−Z−X", "−X", "+Z−X"][k]
    print("  見る側 %-14s: 頭の画素 %6d・目の色の画素 %5d ｜ その三角形の法線の平均 (%+.3f, %+.3f, %+.3f)" % (nm, hp.sum(), lens.sum(), *n_))
    if best is None or lens.sum() > best[1]:
        best = (nm, lens.sum())
print("目の色の画素が最も多い見る側 = %s（%d 画素）" % best)

print()
print("UE の中の寸法（XGearCCPawn::ApplyGear = 最長の半辺 → 3.2m の半分・等倍・機首の補正 −90° = UE の +Y → +X）:")
for k in ("CC_ASSAULT_01", "CC_DEFENDER_01", "CC_OPERATOR_01"):
    Gk = V.load(os.path.join(SH, "assets", "ai_processed", k + "_ai.glb"), want_tex=False)
    e = Gk["P"].max(0) - Gk["P"].min(0)
    ex, ey, ez = e[0] * 50, e[2] * 50, e[1] * 50          # UE の半辺 cm（glTF X → UE X・glTF Z → UE Y・glTF Y → UE Z）
    RX, RY = ey, ex
    sc = 320.0 / (2 * max(RX, RY, ez))
    L, W, Hh = 2 * RX * sc / 100, 2 * RY * sc / 100, 2 * ez * sc / 100
    print("  %-15s 長 %.2f × 幅 %.2f × 高 %.2f m（×%.3f）・当たりの箱の上面 = 床 +%.2f m（浮き 0.15 + max(高さ, 0.60)）" % (k, L, W, Hh, sc, 0.15 + max(Hh, 0.60)))
print()
low = P[:, 1] <= lo[1] + 0.02 * H
print("接地（出力・底 = Y 0）: 底 2%% の点 %d・左右 X %+.3f〜%+.3f・前後 Z %+.3f〜%+.3f（前 = +Z）" % (low.sum(), P[low, 0].min(), P[low, 0].max(), P[low, 2].min(), P[low, 2].max()))
for f in (0.05, 0.10, 0.20, 0.30):
    m = P[:, 1] <= lo[1] + f * H
    print("  底から高さの %2.0f%% の内の点 %5d（全 %d の %.2f%%）・前後 Z %+.3f〜%+.3f・左右 X %+.3f〜%+.3f" % (100 * f, m.sum(), len(P), 100 * m.mean(), P[m, 2].min(), P[m, 2].max(), P[m, 0].min(), P[m, 0].max()))
wing = np.abs(P[:, 0]) > 0.35
print("  翼の先（|X| > 0.35）のいちばん低い点 = 高さの %.1f%%・胴の中心線（|X| < 0.07・前後 |Z| < 0.25）のいちばん低い点 = 高さの %.1f%%" % (
    100 * (P[wing, 1].min() - lo[1]) / H, 100 * (P[(np.abs(P[:, 0]) < 0.07) & (np.abs(P[:, 2]) < 0.25), 1].min() - lo[1]) / H))
