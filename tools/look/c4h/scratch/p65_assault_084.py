# -*- coding: utf-8 -*-
"""C-4H 段 6（Ric 2026-11-18 AA の判定「アサルトが小さすぎる。1.0 倍と 0.68 倍の中間 = 0.84 倍」）:
RoleHullK の ASSAULT を 0.68 → 0.84。xgear.CCAssaultHullK はそのまま（部屋で値を動かせる）。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchlib import rd, wr, rep

s, crlf, p = rd("XGearCCTuning.h")
s = rep(s, "\tinline const float RoleHullK[] = { 0.68f, 1.00f, 1.00f, 1.00f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR\n",
        "\t//   🔴 C-4H 段 6（Ric 2026-11-18 AA の判定「アサルトが小さすぎる。縮める前（1.0 倍）と今（0.68 倍）の中間 = 0.84 倍にする（見た目と当たりの両方）」）:\n"
        "\t//      ASSAULT 0.68 → **0.84**。部屋では xgear.CCAssaultHullK（0.3〜2・1 = 縮める前・-1 = この表）で値を動かせる。乗っている画面の数 = REPORT_C4H_6\n"
        "\tinline const float RoleHullK[] = { 0.84f, 1.00f, 1.00f, 1.00f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR\n", name="tuning")
wr(p, s, crlf)

s, crlf, p = rd("XGearCCPawn.cpp")
old = 'TEXT("CC C-4H 段 5: ASSAULT の船体の倍率（-1 = 既定 = XGearCCTuning の RoleHullK / 1 = 縮める前）。見た目と当たりの箱が一緒に縮む・カメラのアームは倍率の前の船体から（= 前のまま）"));'
new = 'TEXT("CC C-4H 段 5〜6: ASSAULT の船体の倍率（-1 = 既定 = XGearCCTuning の RoleHullK = 0.84〔段 6〕/ 1 = 縮める前 / 0.3〜2 の値 = その倍率・段 5 は 0.68）。見た目と当たりの箱が一緒に縮む・カメラのアームは倍率の前の船体から（= 前のまま）"));'
s = rep(s, old, new, name="pawn cvar")
wr(p, s, crlf)
print("ok p65")
