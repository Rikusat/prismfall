# -*- coding: utf-8 -*-
# Ric 2026-12-10 20:05 の追記 2（試合中の HUD の変更・見えだけ・規則と網は変えない）: XGearCCHUD.h・XGearCCHUD.cpp・XGearCCHUDLook.cpp
#   ② 左下の自分のパネルの自分のロールの印（窓の大きい印・左上の札の小さい印）= 部品の印（ひし形の枠 + 役の印 = T_CC_HM_<色>_<役>）。口 xgear.CCHudSelfMark 1 既定 / 0 = 前
#   ③ キルログ: 倒した側と倒された側の印 = 同じ部品の印（それぞれのチームの色）。口 xgear.CCHudFeedMark。置き場 = 右上 → 左の味方の列の下。口 xgear.CCHudFeedLeft 1 既定 / 0 = 右上（前）
#   ④ スキルの列の右の丸 = 右クリックの資源の残量（% のまま）。口 xgear.CCHudRingAlt 1 既定 / 0 = 奥の手の進み（前）。丸から外れた奥の手の % は F の枠の真ん中へ移す
#      🔴 奥の手の「残り秒」の行は作らない（溜まり方が時間だけでない = +1 /s・コアの内部 +1 /s・与ダメと回復 40 ごとに +1 = 秒に直せない = Ric の文の止める条件）
#   右クリックを押している間 = 右クリックの枠が少し沈む（7% 縮む + 暗く・押す 100 ms 減速・離す 150 ms で戻る）。口 xgear.CCHudAltPress 1 既定 / 0 = 前
#   色 = 前の追記と同じ決まり（xgear.CCHudTeamArt）。部品が無い・xgear.CCHudMatchParts 0 = 前の印へ戻る
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ---- ヘッダ ----
h = tp.load("XGearCCHUD.h")
h = tp.ins_after(h, "static const TCHAR* LookRoleMark(int32 R);", [
    "static FName HudMarkPart(int32 Team, int32 LocalTeam, int32 Role);   // 🔴 Ric 2026-12-10: 部品の印（ひし形の枠 + 役の印）の名前 HM_<色>_<役>。色 = xgear.CCHudTeamArt の決まり・無い / xgear.CCHudMatchParts 0 = NAME_None（呼ぶ側は前の印を描く）",
])
tp.save("XGearCCHUD.h", h)

# ---- HUD.cpp: 名前を返す口 ----
s = tp.load("XGearCCHUD.cpp")
lines = s.split(NL)
i0 = [i for i, l in enumerate(lines) if l.startswith("static void XGearCCHudTexTileSh(UCanvas* C, UTexture2D* Tx")]
assert len(i0) == 1
j = i0[0]
while lines[j] != "}":
    j += 1
lines[j + 1:j + 1] = [
    "// 🔴 Ric 2026-12-10 20:05（追記 2）: 部品の印の名前（自分のパネル・キルログ = XGearCCHUDLook.cpp が描く）。チームが分からない（−1）・部品が無い・口 0 = NAME_None",
    "FName AXGearCCHUD::HudMarkPart(int32 Team, int32 LocalTeam, int32 Role)",
    "{",
    T + "if (GXGearCCHudMatchParts == 0 || Team < 0 || Role < 0) { return NAME_None; }",
    T + "static const FName Nm[2][5] = {",
    T + T + "{ FName(TEXT(\"HM_blue_assault\")), FName(TEXT(\"HM_blue_defender\")), FName(TEXT(\"HM_blue_support\")), FName(TEXT(\"HM_blue_operator\")), FName(TEXT(\"HM_blue_jammer\")) },",
    T + T + "{ FName(TEXT(\"HM_red_assault\")), FName(TEXT(\"HM_red_defender\")), FName(TEXT(\"HM_red_support\")), FName(TEXT(\"HM_red_operator\")), FName(TEXT(\"HM_red_jammer\")) } };",
    T + "const int32 C = XGearCCHudArtCol(Team, LocalTeam), R = FMath::Clamp(Role, 0, 4);",
    T + "return XGearCCHudMatchTex(1, C, R) ? Nm[C][R] : NAME_None;",
    "}",
]
s = NL.join(lines)
tp.save("XGearCCHUD.cpp", s)

# ---- HUDLook.cpp ----
k = tp.load("XGearCCHUDLook.cpp")
k = tp.ins_before(k, "const TCHAR* AXGearCCHUD::LookRoleMark(int32 R)", [
    "// ════ 🔴 Ric 2026-12-10 20:05（追記 2）: 自分のパネルの印・キルログの印と置き場・丸 = 右クリックの残量・右クリックの押し込み ════",
    "static int32 GXGearCCHudSelfMark = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudSelfMark(TEXT(\"xgear.CCHudSelfMark\"), GXGearCCHudSelfMark, TEXT(\"CC Ric 2026-12-10: 1 = 左下の自分のパネルのロールの印を部品の印（ひし形の枠 + 役の印）で描く（既定）/ 0 = 前の印\"));",
    "static int32 GXGearCCHudFeedMark = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudFeedMark(TEXT(\"xgear.CCHudFeedMark\"), GXGearCCHudFeedMark, TEXT(\"CC Ric 2026-12-10: 1 = キルログの倒した側・倒された側の印を部品の印で描く（既定）/ 0 = 前の印\"));",
    "static int32 GXGearCCHudFeedLeft = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudFeedLeft(TEXT(\"xgear.CCHudFeedLeft\"), GXGearCCHudFeedLeft, TEXT(\"CC Ric 2026-12-10: 1 = キルログを左の味方の列の下に出す（既定・右上を空ける）/ 0 = 右上（前）\"));",
    "static int32 GXGearCCHudRingAlt = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudRingAlt(TEXT(\"xgear.CCHudRingAlt\"), GXGearCCHudRingAlt, TEXT(\"CC Ric 2026-12-10: 1 = スキルの列の右の丸 = 右クリックの資源の残量 %（既定・奥の手の % は F の枠の真ん中へ）/ 0 = 丸 = 奥の手の進み（前）\"));",
    "static int32 GXGearCCHudAltPress = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudAltPress(TEXT(\"xgear.CCHudAltPress\"), GXGearCCHudAltPress, TEXT(\"CC Ric 2026-12-10: 1 = 右クリックを押している間、右クリックの枠が少し沈む（縮む + 暗く・既定）/ 0 = 前\"));",
    "static int32 GXGearCCHudP2N[4] = { 0, 0, 0, 0 };   // 記録: 自分のパネルの印（部品）・キルログの印（部品）・キルログの行（左）・右クリックを押していたフレーム",
    "// 部品の印を、中心 (Cx, Cy)・絵の幅 Wd で描く（板 256 四方の中の絵の幅 ≒ 203・絵の真ん中 = 板の真ん中）。返り = 描けたか",
    "static bool XGearCCHudMarkAt(FName Part, float Cx, float Cy, float Wd, float Alpha = 1.f)",
    "{",
    T + "if (Part.IsNone() || Wd <= 0.f) { return false; }",
    T + "const float Sc = Wd * 256.f / 203.f;",
    T + "LTex(Cx - Sc * 0.5f, Cy - Sc * 0.5f, Sc, Sc, *Part.ToString(), FLinearColor(1.f, 1.f, 1.f, Alpha));",
    T + "return true;",
    "}",
])

# ② 自分のパネル（見え 6 の窓・左上の札 / 見え 5 の札・窓）
a = "if (HasPart(RoleEmblem(Ri)) && !PartHidden(1024)) { LIcon((Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 0.94f, RoleEmblem(Ri), CM, 0.30f, 1.2f); }"
b = ("if (GXGearCCHudSelfMark != 0 && !PartHidden(1024) && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), (Wx0 + Wx1) * 0.5f, (Wy0 + Wy1) * 0.5f, FMath::Min(Wx1 - Wx0, Wy1 - Wy0) * 0.96f)) { ++GXGearCCHudP2N[0]; }   // 🔴 Ric 2026-12-10: 部品の印（自分のチームの色）" + NL +
     T * 2 + "else " + a)
k = tp.rep(k, a, b)
a = "LIcon(Tx0 + Ts * 0.62f, (Ty0 + Ty1) * 0.5f, Ts, RoleEmblem(Ri), CM, 0.30f, 1.15f); }"
b = "if (!(GXGearCCHudSelfMark != 0 && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), Tx0 + Ts * 0.62f, (Ty0 + Ty1) * 0.5f, Ts * 1.15f))) { LIcon(Tx0 + Ts * 0.62f, (Ty0 + Ty1) * 0.5f, Ts, RoleEmblem(Ri), CM, 0.30f, 1.15f); } }"
k = tp.rep(k, a, b)
a = "if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.034f, H * 0.827f, H * 0.034f, RoleEmblem(Ri), CM, 0.30f, 1.15f, 0.f, false, 1.f, 0.5f); }"
k = tp.rep(k, a, "if (GXGearCCHudSelfMark != 0 && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), W * 0.034f, H * 0.827f, H * 0.040f)) { } else " + a)
a = "if (HasPart(RoleEmblem(Ri))) { LIcon(W * 0.0425f, H * 0.912f, H * 0.078f, RoleEmblem(Ri), CM, 0.30f, 1.2f, 0.f, false, 1.f, 0.5f); }"
k = tp.rep(k, a, "if (GXGearCCHudSelfMark != 0 && XGearCCHudMarkAt(HudMarkPart(Mine, Mine, Ri), W * 0.0425f, H * 0.912f, H * 0.090f)) { ++GXGearCCHudP2N[0]; } else " + a)

# ③ キルログ: 置き場と印
a = "Fx = W * 0.992f - Fw, Fy = H * (G5 ? 0.060f : 0.012f),"
b = "Fx = bFeedL ? W * 0.004f : W * 0.992f - Fw, Fy = bFeedL ? H * (0.071f + 0.060f * float(NAlF)) : H * (G5 ? 0.060f : 0.012f),"
k = tp.rep(k, a, b)
k = tp.ins_before(k, "Fx = bFeedL ? W * 0.004f : W * 0.992f - Fw", [
    "// 🔴 Ric 2026-12-10 20:05: 置き場 = 右上 → 左の味方の列の下（右上は後で入れる仕組みのために空ける）。味方の列（見え 5・6）= 0.067 H から 1 行 0.060 H・下の端 = 0.055 + 0.060 × 人数 → その 0.016 H 下から",
    "const bool bFeedL = GXGearCCHudFeedLeft != 0 && G5;",
    "int32 NAlF = 0;",
    "if (bFeedL)",
    "{",
    T + "const AXGearCCTeamState* TsF = AXGearCCTeamState::Get(GetWorld(), Mine);",
    T + "for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(TsF && TsF->Decoys.Contains(*It)) && It->MaxHP > 0.f) { ++NAlF; } }   // 味方の列と同じ数え方",
    T + "GXGearCCHudP2N[2] += Rows.Num();",
    "}",
])
a = "auto Emb = [&](float Cx, int32 Ro, const FLinearColor& C, float Br, float Al)" + NL + T * 2 + "{"
b = ("auto Emb = [&](float Cx, int32 Ro, const FLinearColor& C, float Br, float Al, int32 Tm)" + NL + T * 2 + "{" + NL +
     T * 3 + "if (GXGearCCHudFeedMark != 0 && XGearCCHudMarkAt(HudMarkPart(Tm, Mine, Ro), Cx, Cy, Es * 1.22f, Al)) { ++GXGearCCHudP2N[1]; return; }   // 🔴 Ric 2026-12-10: 部品の印（それぞれのチームの色）")
k = tp.rep(k, a, b)
k = tp.rep(k, "Emb(Fx + Fw * 0.20f, RoleOf(K.Killer), Kc, 1.15f, 1.f);", "Emb(Fx + Fw * 0.20f, RoleOf(K.Killer), Kc, 1.15f, 1.f, int32(K.KillerTeam));")
k = tp.rep(k, "Emb(Fx + Fw * 0.80f, RoleOf(K.Victim), Vc, 0.75f, 0.85f);", "Emb(Fx + Fw * 0.80f, RoleOf(K.Victim), Vc, 0.75f, 0.85f, int32(K.VictimTeam));")

# ④ 丸 = 右クリックの資源の残量
a = (T * 2 + "const int32 Ult = FMath::Clamp(int32(Me->NetSkill.Ult), 0, 100);" + NL + T * 2 + "const bool bUltOk = Ult >= 100;")
b = (T * 2 + "// 🔴 Ric 2026-12-10 20:05: 丸 = 右クリックの資源の残量（EN・オペレーターは手元の飛行の EN = 右クリックの枠と同じ出どころ）。口 0 = 奥の手の進み（前）" + NL +
     T * 2 + "const bool bRingAlt = GXGearCCHudRingAlt != 0;" + NL +
     T * 2 + "const float EnRing = (Me->RoleIdx == 3 && Me->Move) ? Me->Move->FlyEN : float(Me->NetSkill.EN);" + NL +
     T * 2 + "const int32 Ult = bRingAlt ? FMath::Clamp(FMath::RoundToInt(EnRing), 0, 100) : FMath::Clamp(int32(Me->NetSkill.Ult), 0, 100);" + NL +
     T * 2 + "const bool bUltOk = !bRingAlt && Ult >= 100;")
k = tp.rep(k, a, b)
k = tp.sub_line(k, "CdK = float(Me->NetSkill.Ult) / 100.f; Why = (bUltReady || G5) ? FString()", "Why = (bUltReady || G5) ? FString()", "Why = (bUltReady || (G5 && GXGearCCHudRingAlt == 0)) ? FString()")
k = tp.ins_after(k, "LText(Canvas, F, Cx5, Cy5 - LTextH(Canvas, F, Sn5) * 0.50f, FString::Printf(TEXT(\"%d%%\"), Ult)", [
    "{",
    T + "// 記録（10 秒ごと・世界が替わると時刻が 0 へ戻る = 小さくなったら数え直す）",
    T + "static double NextP2 = 0.0;",
    T + "const double NowP2 = GetWorld()->GetTimeSeconds();",
    T + "if (NowP2 < NextP2 - 11.0) { NextP2 = 0.0; }",
    T + "if (NowP2 >= NextP2)",
    T + "{",
    T + T + "NextP2 = NowP2 + 10.0;",
    T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 追記 2 の HUD（口: 自分の印 %d・キルログの印 %d・キルログ左 %d・丸 = 右クリック %d・押し込み %d）: 役 %d・丸の値 %d%%（EN %d・奥の手 %d）｜ この 10 秒: 自分のパネルの印（部品）%d・キルログの印（部品）%d・キルログの行（左）%d・右クリックを押していたフレーム %d\"),",
    T + T + T + "GXGearCCHudSelfMark, GXGearCCHudFeedMark, GXGearCCHudFeedLeft, GXGearCCHudRingAlt, GXGearCCHudAltPress, int32(Me->RoleIdx), Ult, int32(Me->NetSkill.EN), int32(Me->NetSkill.Ult),",
    T + T + T + "GXGearCCHudP2N[0], GXGearCCHudP2N[1], GXGearCCHudP2N[2], GXGearCCHudP2N[3]);",
    T + T + "GXGearCCHudP2N[0] = GXGearCCHudP2N[1] = GXGearCCHudP2N[2] = GXGearCCHudP2N[3] = 0;",
    T + "}",
    "}",
])

# 右クリックの押し込み
a = "LSkill(Xs, Ys, S, bArtA ? FName(*ArtA) : NAME_None, bReadyA ? 0.f : FMath::Clamp(1.f - EnNow / 100.f, 0.f, 1.f), bReadyA ? 1.f : 0.f, 0.f, bReadyA ? 0.f : 0.55f, SweepA, 0.f);"
b = ("// 🔴 Ric 2026-12-10 20:05: 押している間 = 少し沈む（7% 縮む + 暗く）。押す = 100 ms で減速して沈む / 離す = 150 ms で戻る（docs/92 の動きの決まり = 小さな反応 80〜180 ms・等速にしない）" + NL +
     T * 4 + "static float AltPressK = 0.f;" + NL +
     T * 4 + "const bool bHeldA = GXGearCCHudAltPress != 0 && !Me->bDead && ((PlayerOwner && PlayerOwner->IsInputKeyDown(EKeys::RightMouseButton)) || ((Me->RigSkillMask & 8) != 0 && GetWorld()->GetTimeSeconds() < Me->RigSkillUntil));" + NL +
     T * 4 + "AltPressK = FMath::Clamp(AltPressK + GetWorld()->GetDeltaSeconds() * (bHeldA ? 1.f / 0.10f : -1.f / 0.15f), 0.f, 1.f);" + NL +
     T * 4 + "const float PeA = bHeldA ? 1.f - FMath::Square(1.f - AltPressK) : FMath::Square(AltPressK);" + NL +
     T * 4 + "const float SpA = S * (1.f - 0.07f * PeA), OfA = (S - SpA) * 0.5f;" + NL +
     T * 4 + "if (bHeldA) { ++GXGearCCHudP2N[3]; }" + NL +
     T * 4 + "LSkill(Xs + OfA, Ys + OfA, SpA, bArtA ? FName(*ArtA) : NAME_None, bReadyA ? 0.f : FMath::Clamp(1.f - EnNow / 100.f, 0.f, 1.f), bReadyA ? 1.f : 0.f, 0.f, FMath::Max(bReadyA ? 0.f : 0.55f, 0.24f * PeA), SweepA, 0.f);")
k = tp.rep(k, a, b)
tp.save("XGearCCHUDLook.cpp", k)
tp.commit()
