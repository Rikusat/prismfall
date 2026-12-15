# -*- coding: utf-8 -*-
"""HUD4c の直し 2（build_c1 の枚を測ってから）:
  3. 題字 VICTORY: 字の大きさは見本と同じ（152 px = 字の幅も同じ）・違いは字間 = 見本は字ごとに 約 4.5 px 広い（6 か所で 27 px）→ 0.030 em を 1 字ずつ置いて効かせる（MakeText は字間を描かない = HUD4b の学び）。
     墨の中心 = 見本 954.5 / UE 972（斜体の墨は置きの 960 より右）→ 置きを 942.5 へ
  4. 見本の場面の口（xgear.CCHudCoreMarkMock 1）: Ric の確認部屋の 3 枚目と同じ = 左の端に留めたコアの方向の印（争奪中 = 金）を味方の列と撃破の札の間（xgear.CCHudCoreMarkMockY 0.28）へ・
     撃破の札の 1 行目 = HARROW（xgear.CCHudMock 1 と一緒に使う）/ 計器: 同じ字の写し（妨害の色ずれ・影）は 24 px の内なら字どうしの重なりに数えない
  1・2. リスポーンの記録の行に HUD の時計（枚の刻みと同じ時計）= 枚の時刻を秒読みの時刻へ写す（倒れの始まり・5.00 の瞬間）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "H4Text(Canvas, BX(960.f), BY(372.f), TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 152.f * K * Ts, 1);",
        "{ FTrack TkV(0.030f); FTrackChar TkcV; H4Text(Canvas, BX(942.5f), BY(372.f), TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 152.f * K * Ts, 1); }   "
        "/* 🔴 HUD4c 直し 2: 見本 = 字の大きさは同じ・字ごとに 4.5 px 広い（0.030 em を 1 字ずつ）・墨の中心 954.5（UE の斜体は 960 の置きで 972）*/")
s = rep(s, "if (bMock) { Rows.Add({ TEXT(\"KLIO\"), TEXT(\"REON\"), Mine, 1 - Mine, 2,",
        "if (bMock) { Rows.Add({ XGearCCCfg::HudCoreMarkMock() != 0 ? TEXT(\"HARROW\") : TEXT(\"KLIO\"), TEXT(\"REON\"), Mine, 1 - Mine, 2,")
s = rep(s, "if (!Fx[j].bText || (Fx[i].Nm == Fx[j].Nm && FVector2f::Distance(Fx[i].B.Min, Fx[j].B.Min) < 6.f)) { continue; }",
        "if (!Fx[j].bText || (Fx[i].Nm == Fx[j].Nm && FVector2f::Distance(Fx[i].B.Min, Fx[j].B.Min) < 24.f)) { continue; }   // 🔴 直し 2: 同じ字の写し（妨害の色ずれ 8 px・影）は数えない")
s = rep(s, "（今 %.2f）｜ 見本の場面 %d\"),", "（今 %.2f）｜ 見本の場面 %d ｜ HUD の時計 %.3f 秒・倒れの始まり %.3f 秒（遅く %.1f）\"),")
s = rep(s, "GXGearCCResp4BlinkPeriod, GRespTitleBlink, Mock);", "GXGearCCResp4BlinkPeriod, GRespTitleBlink, Mock, NowR, RespT0, Slow);")
s = rep(s, "・0.35 秒で 1 周・頭 + 尾 6 つ（xgear.CCResp4Sweep %d）\"), Td, Rem, Rr, Tk, GXGearCCResp4Sweep); }",
        "・0.35 秒で 1 周・頭 + 尾 6 つ（xgear.CCResp4Sweep %d）・5.00 の瞬間 = HUD の時計 %.3f 秒（遅く %.1f）\"), Td, Rem, Rr, Tk, GXGearCCResp4Sweep, NowR - Td * Slow, Slow); }")
save(L, s)

Hc = "XGearCCHUD.cpp"
h = load(Hc)
h = rep(h, "\t\t\t\t\t// p184: 照準（画面の中央）に重ならない = 中央の近くでは上へずらす\n",
        "\t\t\t\t\t// 🔴 HUD4c 4（見本の場面・xgear.CCHudCoreMarkMock 1）: Ric の確認部屋の 3 枚目 = 左の端に留めたコアの方向の印（争奪中 = 金）が味方の列と撃破の札の間に来た瞬間\n"
        "\t\t\t\t\tif (XGearCCCfg::HudCoreMarkMock() != 0) { Mx = W * 0.07f; My = H * FMath::Clamp(XGearCCCfg::HudCoreMarkMockY(), 0.f, 1.f); Mc = FLinearColor(1.f, 0.78f, 0.28f, 0.92f); }\n"
        "\t\t\t\t\t// p184: 照準（画面の中央）に重ならない = 中央の近くでは上へずらす\n")
save(Hc, h)

Cc = "XGearCCCfg.cpp"
g = load(Cc)
g = ins_after(g, "static int32 GXGearCCHudLayerHits = 0;", [
    "static int32 GXGearCCHudCoreMarkMock = 0;   // 🔴 HUD4c 4（見本の場面）",
    "static FAutoConsoleVariableRef CVarXGearCCHudCoreMarkMock(TEXT(\"xgear.CCHudCoreMarkMock\"), GXGearCCHudCoreMarkMock, TEXT(\"CC HUD4c 4（見本の場面・Ric の確認部屋の 3 枚目）: 1 = コアの方向の印を左の端（0.07 W）・高さ xgear.CCHudCoreMarkMockY に争奪中の金で置き、撃破の札の 1 行目を HARROW に（xgear.CCHudMock 1 と使う）。描くだけ・既定 0\"));",
    "static float GXGearCCHudCoreMarkMockY = 0.28f;",
    "static FAutoConsoleVariableRef CVarXGearCCHudCoreMarkMockY(TEXT(\"xgear.CCHudCoreMarkMockY\"), GXGearCCHudCoreMarkMockY, TEXT(\"CC HUD4c 4: 見本の場面のコアの方向の印の高さ（画面の高さの比・既定 0.28 = 味方 4 人の列と撃破の札の間）\"));",
])
g = ins_after(g, "void NoteHudLayerHit() { ++GXGearCCHudLayerHits; }", [
    "int32 HudCoreMarkMock() { return GXGearCCHudCoreMarkMock; }   // 🔴 HUD4c 4",
    "float HudCoreMarkMockY() { return GXGearCCHudCoreMarkMockY; }",
])
save(Cc, g)
Ch = "XGearCCCfg.h"
e = load(Ch)
e = ins_after(e, "void NoteHudLayerHit();", [
    "int32 HudCoreMarkMock();            // 🔴 HUD4c 4: xgear.CCHudCoreMarkMock（見本の場面 = コアの方向の印を左の端の味方の列と撃破の札の間へ・既定 0）",
    "float HudCoreMarkMockY();           // xgear.CCHudCoreMarkMockY（その高さ・既定 0.28）",
])
save(Ch, e)
commit()
print("OK h4c fix2")
