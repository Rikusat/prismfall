# -*- coding: utf-8 -*-
"""C-4H 段 6: E18 塔の頂の軸受け（CC_TB_PIVOT_01・conform 済み = 影の写し）の受け口と軸の頭を局所の形から読む（読むだけ）。
   局所 = cc_stage2.local（u = 長手 X・v = 短手〔glTF z〕・h = 上・外接の箱の中心の底が原点）。
   py -3 -X utf8 e18_probe.py <影の根>"""
import os, sys
import numpy as np
SH = sys.argv[1]
sys.path.insert(0, os.path.join(SH, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(SH, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_stage2 as S2  # noqa: E402
import cc_face_fit as FF  # noqa: E402
assert os.path.normcase(S2.KI.OUT_SUB).startswith(os.path.normcase(SH)), "🔴 影の写しの conform を読んでいない"
for key in ("CC_TB_PIVOT_01", "CC_TB_CABLE_EYE_01", "CC_TB_HEAD_CORBEL_01", "CC_TB_RIB_01", "CC_TB_BUFFER_01", "CC_TB_SADDLE_01",
            "CC_PIER_BASE_01", "CC_PIER_SHAFT_02", "CC_PIER_CAPITAL_01", "CC_TB_LIFTBEAM_01", "CC_TB_TOWER_01"):
    tris, ext, c = S2.local(key)
    print("%-22s 局所 L %.4f × T %.4f × H %.4f ｜ glb の原点から箱の中心の底 (%.4f, %.4f, %.4f)" % (key, ext[0], ext[1], ext[2], c[0], c[1], c[2]))
tris, ext, c = S2.local("CC_TB_PIVOT_01")
T = np.asarray(tris)
P = T.reshape(-1, 3)
L, W, H = ext
# 高さの帯ごとの u・v の差し渡し（20 段）
print("E18 高さの帯ごとの差し渡し（u 長手 / v 短手・m の原寸 ÷ 外接）:")
for k in range(20):
    m = (P[:, 2] >= k * H / 20) & (P[:, 2] < (k + 1) * H / 20 + 1e-9)
    if m.sum() > 3:
        print("   h %.2f〜%.2f: u %+.3f〜%+.3f（%.2f）・v %+.3f〜%+.3f（%.2f）・点 %d" % (k / 20, (k + 1) / 20, P[m, 0].min() / L, P[m, 0].max() / L, (P[m, 0].max() - P[m, 0].min()) / L,
                                                                     P[m, 1].min() / W, P[m, 1].max() / W, (P[m, 1].max() - P[m, 1].min()) / W, m.sum()))
# 上から見た高さの地図（u・v の格子 40 × 32）= 受け口の底・壁の頂
lo, hi = np.array([-L / 2, -W / 2, 0.0]), np.array([L / 2, W / 2, H])
maps = FF.depth_maps(tris, lo, hi)
dmin2, dmax2 = maps[2]
N = FF.N
top = np.where(np.isfinite(dmax2), dmax2, np.nan)
print("E18 上から見た頂の高さ（÷ H）: u の向きの断面（v の中央 ±10%）と v の向きの断面（u の中央 ±10%）")
vc = slice(int(N * 0.4), int(N * 0.6))
uc = slice(int(N * 0.4), int(N * 0.6))
print("   u 断面（u = −0.5 → +0.5・20 点）: %s" % [round(float(np.nanmedian(top[i * N // 20:(i + 1) * N // 20, vc])), 3) for i in range(20)])
print("   v 断面（v = −0.5 → +0.5・20 点）: %s" % [round(float(np.nanmedian(top[uc, i * N // 20:(i + 1) * N // 20])), 3) for i in range(20)])
# 軸の頭 = 本体の箱の外へ出ている所（高さ 0.6H 以上）: u の外へ・v の外へ
upper = P[P[:, 2] >= 0.6 * H]
for ax, nm in ((0, "u"), (1, "v")):
    for sg in (-1, 1):
        q = upper[sg * upper[:, ax] > 0]
        far = q[np.argsort(-sg * q[:, ax])][:200]
        print("   %s%s の端の点（上 40%%・外の 200 点）: %s %+.3f〜%+.3f ・ 高さ %.3f〜%.3f（÷H %.2f〜%.2f）・ 他の軸 %+.3f〜%+.3f" % (
            "+" if sg > 0 else "−", nm, nm, far[:, ax].min(), far[:, ax].max(), far[:, 2].min(), far[:, 2].max(), far[:, 2].min() / H, far[:, 2].max() / H,
            far[:, 1 - ax].min(), far[:, 1 - ax].max()))
