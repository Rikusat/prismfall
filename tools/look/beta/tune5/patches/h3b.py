# -*- coding: utf-8 -*-
# Ric の追記 2（2026-12-10 20:05）: 1 回目の枚（hud_b1）を見た直し。
#   ① 左へ移したキルログの印が小さい（絵の幅 0.034 H = 900p で 31 px = 役の印が読めない）→ 左の時は 1 行 0.042 H・幅 0.100 W（味方の列の 1 行 0.048 H に近づける）
#   ② 画面の中央の下に出る撃破の札（相手の位置に出せない時）の「倒された側の印」も部品の印へ（キルログと同じ口 xgear.CCHudFeedMark）
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

k = tp.load("XGearCCHUDLook.cpp")
k = tp.rep(k, "const float Rh = H * (G5 ? 0.034f : 0.038f), Fw = W * (G5 ? 0.084f : 0.090f),",
           "const float Rh = H * (bFeedL ? 0.042f : (G5 ? 0.034f : 0.038f)), Fw = W * (bFeedL ? 0.100f : (G5 ? 0.084f : 0.090f)),")
a = "if (Ro >= 0 && HasPart(RoleEmblem(Ro))) { LIcon(Cx + Is * 0.60f, Cy, Is * 0.9f, RoleEmblem(Ro), XGearCCCfg::TeamColor(VictimTeam, Mine), 0.55f, 0.8f, 0.f, false, 0.9f, 0.6f); }"
k = tp.rep(k, a, "if (GXGearCCHudFeedMark != 0 && XGearCCHudMarkAt(HudMarkPart(VictimTeam, Mine, Ro), Cx + Is * 0.60f, Cy, Is * 1.10f, 0.9f)) { ++GXGearCCHudP2N[1]; }   // 🔴 Ric 2026-12-10: 倒された側の印 = 部品の印" + tp.NL + tp.TAB + "else " + a)
tp.save("XGearCCHUDLook.cpp", k)
tp.commit()
