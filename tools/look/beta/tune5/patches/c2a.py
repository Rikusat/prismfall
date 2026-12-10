# -*- coding: utf-8 -*-
# docs/100 §7・§7.1 段 A の生きている項（Ric 2026-12-10）:
#   味方の列（画面の左上）と味方の頭上の名札の印 = ひし形のロールの印（部品の印 T_CC_HM_<色>_<役>・自チームの色の版）。口 xgear.CCHudAllyMark 1 既定 / 0 = 前の印
#   奥の手が満ちた合図 = F の枠に金の縁の脈。口 xgear.CCHudUltPulse 1 既定 / 0 = 無し（前）
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
h = tp.load("XGearCCHUD.h")
h = tp.rep(h, "void LookTagAt(float Xc, float Yb, int32 RoleI, const FString& Name, const FLinearColor& Col);",
           "void LookTagAt(float Xc, float Yb, int32 RoleI, const FString& Name, const FLinearColor& Col, int32 MarkTeam = -1);   // MarkTeam ≥ 0（味方の札）= 役の印をひし形の部品の印で（docs/100 §7）")
tp.save("XGearCCHUD.h", h)

s = tp.load("XGearCCHUD.cpp")
s = tp.rep(s, "if (LookIsGlass()) { LookTagAt(Xc, Yt, Ot->RoleIdx, (DistM > 45.f) ? FString() : Ot->NameTag, TcA); }",
           "if (LookIsGlass()) { LookTagAt(Xc, Yt, Ot->RoleIdx, (DistM > 45.f) ? FString() : Ot->NameTag, TcA, int32(Ot->Team)); }")
s = tp.rep(s, "LookTagAt(Sp.X, By - Bh * 1.2f, Ot->RoleIdx, (bAlly && DistM <= 45.f) ? Ot->NameTag : FString(), Tc); }",
           "LookTagAt(Sp.X, By - Bh * 1.2f, Ot->RoleIdx, (bAlly && DistM <= 45.f) ? Ot->NameTag : FString(), Tc, bAlly ? int32(Ot->Team) : -1); }")
tp.save("XGearCCHUD.cpp", s)

k = tp.load("XGearCCHUDLook.cpp")
k = tp.ins_before(k, "static int32 GXGearCCHudP2N[4] = { 0, 0, 0, 0 };", [
    "static int32 GXGearCCHudAllyMark = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudAllyMark(TEXT(\"xgear.CCHudAllyMark\"), GXGearCCHudAllyMark, TEXT(\"CC docs/100 §7: 1 = 味方の列と味方の頭上の名札の印を、ひし形のロールの印（部品の印・自チームの色）で描く（既定）/ 0 = 前の印\"));",
    "static int32 GXGearCCHudUltPulse = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudUltPulse(TEXT(\"xgear.CCHudUltPulse\"), GXGearCCHudUltPulse, TEXT(\"CC docs/100 §7: 1 = 奥の手が満ちたら F の枠に金の縁の脈（既定）/ 0 = 無し（前）\"));",
    "static int32 GXGearCCHudAllyN[3] = { 0, 0, 0 };   // 記録: 味方の列の印（部品）・味方の名札の印（部品）・奥の手の脈のフレーム",
])
# 名札
k = tp.rep(k, "void AXGearCCHUD::LookTagAt(float Xc, float Yb, int32 RoleI, const FString& Name, const FLinearColor& Col)",
           "void AXGearCCHUD::LookTagAt(float Xc, float Yb, int32 RoleI, const FString& Name, const FLinearColor& Col, int32 MarkTeam)")
a = "if (HasPart(RoleEmblem(Ri))) { LIcon(X0 + Es * 0.5f, Cy, Es, RoleEmblem(Ri), Col, 0.55f, 1.15f, 0.f, false, Col.A, 0.75f); }"
k = tp.rep(k, a, "if (GXGearCCHudAllyMark != 0 && MarkTeam >= 0 && XGearCCHudMarkAt(HudMarkPart(MarkTeam, XGearCCCfg::LocalTeam(GetWorld()), Ri), X0 + Es * 0.5f, Cy, Es * 1.30f, Col.A)) { ++GXGearCCHudAllyN[1]; }   // 🔴 docs/100 §7: 味方の名札の印 = ひし形の部品の印（自チームの色の版）" + NL + T + "else " + a)
# 味方の列（見え 6 の窓・見え 5 の 2 つ）
a = "if (HasPart(RoleEmblem(Ri)) && !PartHidden(1024)) { LIcon((Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 0.94f, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.15f, 0.f, false, A->bDead ? 0.7f : 1.f); }"
k = tp.rep(k, a, "if (GXGearCCHudAllyMark != 0 && !PartHidden(1024) && XGearCCHudMarkAt(HudMarkPart(A->Team, Mine, Ri), (Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 1.10f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }   // 🔴 docs/100 §7: 味方の列の印 = ひし形の部品の印" + NL + T * 4 + "else " + a)
a = "if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.006f + Fw5 * 0.5f, Yr + Rh5 * 0.5f, Rh5 * 0.86f, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.15f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }"
k = tp.rep(k, a, "if (GXGearCCHudAllyMark != 0 && XGearCCHudMarkAt(HudMarkPart(A->Team, Mine, Ri), W * 0.006f + Fw5 * 0.5f, Yr + Rh5 * 0.5f, Rh5 * 1.00f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }" + NL + T * 3 + "else " + a)
a = "if (HasPart(RoleEmblem(Ri))) { LIcon(Ex, Cy, Es, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.1f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }"
k = tp.rep(k, a, "if (GXGearCCHudAllyMark != 0 && XGearCCHudMarkAt(HudMarkPart(A->Team, Mine, Ri), Ex, Cy, Es * 1.20f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }" + NL + T * 2 + "else " + a)
# 奥の手の脈
k = tp.ins_after(k, "LSkill(Xs, Ys, S, bArt ? FName(*ArtId) : NAME_None", [
    "if (k == 2 && bUltReady && GXGearCCHudUltPulse != 0 && G5)",
    "{",
    T + "// 🔴 docs/100 §7（Ric 2026-12-10）: 奥の手が満ちた合図 = F の枠に金の縁の脈（丸が右クリックの残量になり、丸の金の脈が無くなった分）。脈 = sine（docs/92 の動きの決まり = 繰り返す脈）",
    T + "const float PuU = 0.50f + 0.50f * FMath::Sin(Rt * 5.f);",
    T + "LPlate(Canvas, Xs - S * 0.03f, Ys - S * 0.03f, S * 1.06f, S * 1.06f, FLinearColor(1.f, 0.85f, 0.40f, 0.f), FLinearColor(1.f, 0.85f, 0.40f, 0.35f + 0.65f * PuU), 0.30f);",
    T + "++GXGearCCHudAllyN[2];",
    "}",
])
# 記録の行に足す
k = tp.rep(k, "GXGearCCHudP2N[0] = GXGearCCHudP2N[1] = GXGearCCHudP2N[2] = GXGearCCHudP2N[3] = 0;",
           "UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 色と味方の印（口: 実際の色 %d・味方の印 %d・奥の手の脈 %d）: 青で描くチーム = %s・自チーム = %s ｜ この 10 秒: 味方の列の印（部品）%d・味方の名札の印（部品）%d・奥の手の脈 %d フレーム\"),"
           " XGearCCCfg::TeamColorAbs() ? 1 : 0, GXGearCCHudAllyMark, GXGearCCHudUltPulse, XGearCCCfg::BlueTeamNow() == 0 ? TEXT(\"A\") : TEXT(\"B\"), XGearCCCfg::TeamIsBlue(Me->Team, Me->Team) ? TEXT(\"青\") : TEXT(\"赤\"),"
           " GXGearCCHudAllyN[0], GXGearCCHudAllyN[1], GXGearCCHudAllyN[2]);" + NL + T * 4 +
           "GXGearCCHudAllyN[0] = GXGearCCHudAllyN[1] = GXGearCCHudAllyN[2] = 0;" + NL + T * 4 +
           "GXGearCCHudP2N[0] = GXGearCCHudP2N[1] = GXGearCCHudP2N[2] = GXGearCCHudP2N[3] = 0;")
tp.save("XGearCCHUDLook.cpp", k)
tp.commit()
