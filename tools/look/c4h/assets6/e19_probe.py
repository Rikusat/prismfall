# -*- coding: utf-8 -*-
"""C-4H 段 6: E19 索の留め金具（影の conform）の目環の面と中心を読む（読むだけ）。局所 = cc_stage2.local（u = 長手・v = 短手 = 厚み・h = 上）。
   面ごと（±v）に、外接の面から奥への深さの地図（u × h）→ 深さ > 2cm（原寸）の所 = 目環のくぼみ → その重心（u, h）と最大の深さ。"""
import os, sys
import numpy as np
SH = sys.argv[1]
sys.path.insert(0, os.path.join(SH, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(SH, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_stage2 as S2  # noqa: E402
import cc_face_fit as FF  # noqa: E402
for key in ("CC_TB_CABLE_EYE_01", "CC_TB_HEAD_CORBEL_01"):
    tris, ext, c = S2.local(key)
    L, T, H = ext
    lo, hi = np.array([-L / 2, -T / 2, 0.0]), np.array([L / 2, T / 2, H])
    maps = FF.depth_maps(tris, lo, hi)
    N = FF.N
    dmin, dmax = maps[1]                      # 軸 1 = v（厚み）。格子 = (u, h)
    uu = ((np.arange(N) + 0.5) / N - 0.5) * L
    hh = (np.arange(N) + 0.5) / N * H
    U, Hh = np.meshgrid(uu, hh, indexing="ij")
    for nm, d in (("-v", dmin * T), ("+v", (1.0 - dmax) * T)):
        fin = np.isfinite(d)
        rec = fin & (d > 0.02)
        print("%s %s 面: 深さ（外接の面から・原寸）中央 %.4f・p95 %.4f・最大 %.4f ｜ 2cm 超の割合 %.1f%%%s" % (
            key.replace("CC_TB_", ""), nm, float(np.median(d[fin])), float(np.percentile(d[fin], 95)), float(d[fin].max()), 100 * rec.mean(),
            ("・重心 u %+.3f（÷L %+.2f）h %.3f（÷H %.2f）・u %+.3f〜%+.3f・h %.3f〜%.3f" % (U[rec].mean(), U[rec].mean() / L, Hh[rec].mean(), Hh[rec].mean() / H,
                                                                                      U[rec].min(), U[rec].max(), Hh[rec].min(), Hh[rec].max())) if rec.any() else ""))
    emin, emax = maps[0]
    for nm, d in (("-u", emin * L), ("+u", (1.0 - emax) * L)):
        fin = np.isfinite(d)
        print("%s %s 端: 深さ 中央 %.4f・p95 %.4f・最大 %.4f" % (key.replace("CC_TB_", ""), nm, float(np.median(d[fin])), float(np.percentile(d[fin], 95)), float(d[fin].max())))
