# -*- coding: utf-8 -*-
"""C-4H 段 6: E18 の「塔の頂より上で腕が E18 の中へ入る点」の場所を名指しする（読むだけ）。
   E18 の局所 = u（軸の頭の向き = 橋の軸）・v（受け口の向き = 腕の向き）・z。腕を振れ 0〜36° で回し、E18 の頂の面より下かつ塔の頂より上の点の v・u・z の分布と、
   E18 の上から見た頂の高さの v の断面（受け口の中ほど）を並べる = 受け口の両端の盛り上がり（発注 = open at both ends）に集まるか。
   py -3 -X utf8 e18_where.py <影の根> <scratch の作業 dir>"""
import contextlib, io, math, os, sys
SH, WORK = sys.argv[1], sys.argv[2]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools", "c2n", "designer"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import numpy as np  # noqa: E402
import export_ue as EU  # noqa: E402
import cc_stage5 as S5  # noqa: E402
import cc_stage6 as S6  # noqa: E402
import cc_face_fit as FF  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
r5 = S5.build(B)
res = S6.build(B, r5)
inst = res["instances"]
pv = next(p for p in res["report"]["pivot"] if p["bridge"] == "SE" and p["side"] == 0)
br = next(b for b in B.bridges if b["name"] == "SE")
ax = np.array([br["axis"][0], br["axis"][1], 0.0]); ax /= np.linalg.norm(ax)
vdir = np.cross([0.0, 0.0, 1.0], ax)
Pv = np.asarray(pv["pv"])
beams = [i for i in r5["instances"] if i["key"] == S6.KEY_BEAM and math.hypot(i["x"] - br["pivot"][0], i["y"] - br["pivot"][1]) <= 60
         and (((i["x"] - br["pivot"][0]) * ax[0] + (i["y"] - br["pivot"][1]) * ax[1]) >= 0) == False]
A_, B_, C_ = (np.concatenate([S5.world_tris(i)[:, q] for i in beams]) for q in range(3))
Wb = np.concatenate([A_, B_, C_, (A_ + B_) / 2, (B_ + C_) / 2, (C_ + A_) / 2, (A_ + B_ + C_) / 3])
e18 = next(i for i in inst if i["name"] == "pivot_SE_0")
W18 = S5.world_tris(e18)
def loc(X):
    d = X - Pv
    return np.stack([d @ ax, d @ vdir, X[..., 2]], -1)
L18 = loc(W18.reshape(-1, 3)).reshape(W18.shape)
lo, hi = L18.reshape(-1, 3).min(0), L18.reshape(-1, 3).max(0)
N = FF.N
mp = FF.depth_maps(L18, lo, hi)
top = np.where(np.isfinite(mp[2][1]), lo[2] + mp[2][1] * (hi[2] - lo[2]), np.nan)
uu = lo[0] + (np.arange(N) + 0.5) / N * (hi[0] - lo[0])
vv = lo[1] + (np.arange(N) + 0.5) / N * (hi[1] - lo[1])
mid = np.abs(uu) < 0.5
vprof = np.nanmedian(top[mid], axis=0)
print("E18 SE 側 0: 局所の範囲 u %.2f〜%.2f・v %.2f〜%.2f・z %.2f〜%.2f ｜ 支点 z %.2f・塔の頂 z 26.05" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], Pv[2]))
print("   受け口の中ほど（|u| < 0.5m）の頂の高さの v の断面（v = %.2f → %.2f・16 点）: %s" % (lo[1], hi[1], [round(float(np.nanmedian(vprof[k * N // 16:(k + 1) * N // 16])), 2) for k in range(16)]))
TOW = 26.05
for dlt in (0.0, 18.0, 36.0):
    a = math.radians(dlt)
    v_ = Wb - Pv
    Wr = v_ * math.cos(a) + np.cross(ax, v_) * math.sin(a) + np.outer(v_ @ ax, ax) * (1 - math.cos(a)) + Pv
    q = loc(Wr)
    m = (q[:, 0] > lo[0]) & (q[:, 0] < hi[0]) & (q[:, 1] > lo[1]) & (q[:, 1] < hi[1])
    q = q[m]
    iu = np.clip(((q[:, 0] - lo[0]) / (hi[0] - lo[0]) * N).astype(int), 0, N - 1)
    iv = np.clip(((q[:, 1] - lo[1]) / (hi[1] - lo[1]) * N).astype(int), 0, N - 1)
    t18 = top[iu, iv]
    pen = np.isfinite(t18) & (q[:, 2] < t18) & (q[:, 2] > TOW)
    p = q[pen]
    if not len(p):
        print("   振れ %4.1f°: 見える食い合い 0" % dlt)
        continue
    h, e = np.histogram(p[:, 1], bins=8, range=(lo[1], hi[1]))
    print("   振れ %4.1f°: 見える食い合いの点 %d ｜ v の分布（%.2f〜%.2f を 8 等分）%s ｜ u %.2f〜%.2f・z %.2f〜%.2f ｜ |v| > %.2f（受け口の平らな底の外 = 両端の盛り上がり）の割合 %.0f%%" % (
        dlt, len(p), lo[1], hi[1], h.tolist(), p[:, 0].min(), p[:, 0].max(), p[:, 2].min(), p[:, 2].max(), 0.2 * (hi[1] - lo[1]) / 0.652 * 0.652 / 1.0,
        100.0 * float((np.abs(p[:, 1]) > 0.2 * (hi[1] - lo[1])).mean())))
