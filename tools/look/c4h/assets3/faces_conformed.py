# -*- coding: utf-8 -*-
"""C-4H 段 4: conform 後の局所（cc_stage2.local = u 長手〔glTF X〕・v 短手〔glTF Z〕・h 上）で、
   小屋の口（太鼓が見える開いた長い面）と塔の溝（鎖の縦の溝）がどちらの面（−T / +T・−L / +L）に在るかを測る（影の conform 済み・読むだけ）。
   測り方 = cc_face_fit.depth_maps の面ごとのくぼみ: 面の真ん中の帯（幅の中央 30%・高さ 25〜75%）で、外接の面から奥へ 15% 超入っている画素の割合。"""
import os, sys
import numpy as np
SH = sys.argv[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(SH, "tools", "c2n", "kit"), os.path.join(SH, "tools")):
    sys.path.insert(0, p)
import cc_stage2 as S2  # noqa: E402
import cc_face_fit as FF  # noqa: E402
for key in ("CC_TB_WINCH_01", "CC_TB_TOWER_01"):
    tris, e, c = S2.local(key)
    lo, hi = np.array([-e[0] / 2, -e[1] / 2, 0.0]), np.array([e[0] / 2, e[1] / 2, e[2]])
    maps = FF.depth_maps(tris, lo, hi)
    N = FF.N
    zz = (np.arange(N) + 0.5) / N
    mid = (zz >= 0.35) & (zz <= 0.65)
    hb = (zz >= 0.25) & (zz <= 0.75)
    out = []
    for ax, nm in ((1, "T"), (0, "L")):
        dmin, dmax = maps[ax]
        for sg, arr in (("-", dmin), ("+", 1.0 - dmax)):
            sub = arr[mid][:, hb]
            fin = np.isfinite(sub)
            deep = float(((sub > 0.15) & fin).sum() / sub.size)
            thru = float((~fin).mean())
            out.append("%s%s くぼみ > 15%% %.0f%%・抜け %.0f%%" % (sg, nm, 100 * deep, 100 * thru))
    print("%s（conform 後の局所 L %.3f × T %.3f × H %.3f）: %s" % (key, e[0], e[1], e[2], " ｜ ".join(out)))
