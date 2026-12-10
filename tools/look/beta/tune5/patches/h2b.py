# -*- coding: utf-8 -*-
# Ric 2026-12-10（試合中の HUD の部品）: 撮るための口 2 つ。
#   xgear.CCVfxDo png:<名前> = HUD 込みの枚を 1 枚（Saved/Screenshots/XGearAuto/<名前>.png・FlowShot と同じ道）= 台本から何枚でも撮れる（xgear.CCHudShot は 1 試合に 1 枚だけ）
#   xgear.CCHudTeamArt 2 = 絵だけ逆（自分 = 赤の絵・相手 = 青の絵）= 自機は今の作りでは必ずチーム A = 「自分が赤チームの時の絵」を確かめる口（色の決め方 1 でチーム B に居る時と同じ絵）
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
g = tp.load("XGearCCGameMode.cpp")
g = tp.ins_before(g, 'if (What.StartsWith(TEXT("skill:")))', [
    'if (What.StartsWith(TEXT("png:"))) { FlowShot(*What.RightChop(4)); return; }   // Ric 2026-12-10: 台本から HUD 込みの枚を名前つきで撮る（試合中の HUD の部品の前と後）',
])
tp.save("XGearCCGameMode.cpp", g)

h = tp.load("XGearCCHUD.cpp")
h = tp.rep(h, "static int32 XGearCCHudArtCol(int32 Team, int32 LocalTeam) { return (GXGearCCHudTeamArt != 0) ? ((Team == 0) ? 0 : 1) : ((Team == LocalTeam) ? 0 : 1); }",
           NL.join([
               "static int32 XGearCCHudArtCol(int32 Team, int32 LocalTeam)",
               "{",
               T + "if (GXGearCCHudTeamArt == 1) { return (Team == 0) ? 0 : 1; }   // チームの番号で決める（A = 青の絵・B = 赤の絵）",
               T + "const int32 Rel = (Team == LocalTeam) ? 0 : 1;               // 画面の色の決まり（自分のチーム = 青・相手 = 赤）",
               T + "return (GXGearCCHudTeamArt == 2) ? (1 - Rel) : Rel;          // 2 = 絵だけ逆（確かめの口 = 自分が赤チームの時の絵）",
               "}",
           ]))
h = tp.rep(h, "1 = チームの番号で決める（A = 青の絵・B = 赤の絵）", "1 = チームの番号で決める（A = 青の絵・B = 赤の絵）/ 2 = 確かめの口 = 絵だけ逆（自分 = 赤の絵・相手 = 青の絵）")
tp.save("XGearCCHUD.cpp", h)
tp.commit()
