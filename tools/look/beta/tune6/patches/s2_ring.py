# -*- coding: utf-8 -*-
# tune6 段 2（Ric 2026-12-11 03:04・docs/78 §5z-31）: コアの結晶の色の揺れを、結晶を囲む輪 2 本（電光の輪）へ移す。見えだけ（規則・複製の変数・口は足さない）。
#   口 xgear.CCCoreRing（1 = 既定 = 輪が持ち主と取り合いの進みを出す・結晶はいつも既定の色 / 0 = 前 = 結晶が揺れ、輪 B は持ち主の色）
#      xgear.CCRingRed（赤の候補 0 / 1 / 2）・xgear.CCRingSplit（1 = 案: 輪 A は元の色のまま・輪 B だけ揺れる）
#   値 = xgear.LBParam Neon*（芯・にじみ・裾・強さ）。混ぜ具合は結晶の時と同じ値（MPC GlowMix の場所 0・下限 0.33 秒はそのまま）。
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ---------------------------------------------------------------- 頭
h = tp.load("XGearCCBoardView.h")
h = tp.rep(h, "FLinearColor Mid = FLinearColor::White; int32 Site = -1; bool bANeutral = false; bool bMidSet = false; };",
           "FLinearColor Mid = FLinearColor::White; int32 Site = -1; bool bANeutral = false; bool bMidSet = false; int32 TeamA = -1, TeamB = -1; };")
h = tp.ins_after(h, "FCCGlow CoreGlow() const;", [
    "// 🔴 tune6 段 2（docs/78 §5z-31）: コアを囲む電光の輪。CoreGlowRaw = 前の読み（持ち主・取り合いの 3 色）/ CoreGlow = 結晶へ配る物（輪が入の間は中立のまま）",
    "FCCGlow CoreGlowRaw() const;",
    "bool CoreRingOn() const;",
    "FLinearColor RingTeamCol(int32 Team) const;",
    "void RingCols(int32 Ring, FLinearColor& A, FLinearColor& Mid, FLinearColor& B, float& Site, bool& bWob) const;",
    "float RingNightK() const;",
    "void TickCoreRing();",
    "UPROPERTY(Transient) TMap<FString, TObjectPtr<class UMaterialInstanceDynamic>> NeonMIDs;   // 殻の類（NEON_A・NEON_B）ごとの動的な材",
    "TArray<TWeakObjectPtr<class ULightComponent>> CoreLightsW;   // コアの染める灯（前から在る灯）",
    "bool bCoreLightsRead = false;",
    "mutable int32 NeonHave = -1;                                // 盤面に殻の類が在るか（−1 = まだ見ていない）",
    "FLinearColor RingLightLast = FLinearColor(-1.f, -1.f, -1.f);",
    "float RingGainLast = -1.f;",
])
tp.save("XGearCCBoardView.h", h)

# ---------------------------------------------------------------- 本体
s = tp.load("XGearCCBoardView.cpp")

# (a) 口
s = tp.ins_before(s, "static int32 GXGearCCRidgeFar = 1;", [
    "static int32 GXGearCCCoreRing = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCCoreRing(TEXT(\"xgear.CCCoreRing\"), GXGearCCCoreRing,",
    T + "TEXT(\"CC コアを囲む電光の輪（Ric 2026-12-11・docs/78 §5z-31）: 1 = 既定 = 持ち主と取り合いの進み（色の揺れ）を輪 2 本が出す・コアの結晶はいつも既定の色 / 0 = 前（結晶の内側の光が揺れ、外周の輪は持ち主の色だけ）。\"",
    T + "     \"色 = 実際のチームの色（青 = 電光の青 #47a0fd / 赤 = xgear.CCRingRed）・誰も取っていない = 白い弱い光。値 = xgear.LBParam NeonCoreK / NeonHaloK / NeonTailK / NeonHaloW / NeonGain / NeonGainNight / NeonNeutK / NeonRedK\"));",
    "static int32 GXGearCCRingRed = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCRingRed(TEXT(\"xgear.CCRingRed\"), GXGearCCRingRed,",
    T + "TEXT(\"CC 電光の輪の赤の候補（Ric が目で決める）: 0 = #ff4a6a（案・桃寄りの赤）/ 1 = #ff3046（まっすぐな赤）/ 2 = #ff5a36（朱寄りの赤）。青は #47a0fd のまま\"));",
    "static int32 GXGearCCRingSplit = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCRingSplit(TEXT(\"xgear.CCRingSplit\"), GXGearCCRingSplit,",
    T + "TEXT(\"CC 電光の輪の出し方の案: 0 = 既定 = 輪 2 本とも同じ色で揺れる（結晶の時と同じ値）/ 1 = 案 = 頂の輪 A は元の色のまま・外の輪 B だけが取っている側の色へ揺れる（参照の画の 2 色の輪に近い）\"));",
])

# (b) 前の読みの名前を替える + 結晶へ配る物
s = tp.rep(s, "AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlow() const" + NL + "{" + NL + T + "FCCGlow G;" + NL + T + "G.A = G.B = G.Mid = FLinearColor(0.936f, 0.957f, 1.f);",
           "AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlow() const" + NL + "{" + NL +
           T + "// 🔴 tune6 段 2: 輪が入の間、結晶そのものはいつも既定の色（中立・揺れない）。持ち主と取り合いは輪が出す（RingCols）" + NL +
           T + "if (CoreRingOn()) { FCCGlow N; N.A = N.B = N.Mid = FLinearColor(0.936f, 0.957f, 1.f); return N; }" + NL +
           T + "return CoreGlowRaw();" + NL + "}" + NL + NL +
           "AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlowRaw() const" + NL + "{" + NL + T + "FCCGlow G;" + NL + T + "G.A = G.B = G.Mid = FLinearColor(0.936f, 0.957f, 1.f);")
# (c) どのチームの色か（輪の色を引くため）
s = tp.rep(s, "if (M == 1) { G.A = G.B = GlowTeam(Local); }", "if (M == 1) { G.A = G.B = GlowTeam(Local); G.TeamA = G.TeamB = Local; }")
s = tp.rep(s, "else if (M == 2) { G.A = G.B = GlowTeam(1 - Local); }", "else if (M == 2) { G.A = G.B = GlowTeam(1 - Local); G.TeamA = G.TeamB = 1 - Local; }")
s = tp.rep(s, "G.bWobble = true; G.A = GlowTeam(Local); G.B = GlowTeam(1 - Local);", "G.bWobble = true; G.A = GlowTeam(Local); G.B = GlowTeam(1 - Local); G.TeamA = Local; G.TeamB = 1 - Local;")
s = tp.rep(s, "G.A = G.B = G.Mid = (OwnT >= 0) ? GlowTeam(OwnT) : Neu;", "G.A = G.B = G.Mid = (OwnT >= 0) ? GlowTeam(OwnT) : Neu;" + NL + T + "G.TeamA = G.TeamB = OwnT;")
s = tp.rep(s, T * 2 + "G.Site = Site;" + NL + T * 2 + "G.B = GlowTeam(CapT);", T * 2 + "G.Site = Site;" + NL + T * 2 + "G.B = GlowTeam(CapT);" + NL + T * 2 + "G.TeamB = CapT;")
s = tp.rep(s, T * 3 + "G.A = GlowTeam(From);", T * 3 + "G.A = GlowTeam(From);" + NL + T * 3 + "G.TeamA = From;")
s = tp.rep(s, T * 3 + "G.A = Neu;" + NL + T * 3 + "G.bANeutral = true;", T * 3 + "G.A = Neu;" + NL + T * 3 + "G.TeamA = -1;" + NL + T * 3 + "G.bANeutral = true;")

# 新しい関数（SubGlow の前）
FN = [
    "// ════ tune6 段 2（Ric 2026-12-11・docs/78 §5z-31）: コアを囲む電光の輪 ════",
    "//   見えだけ。読むのは CoreGlowRaw（= 全員に配られている持ち主・取っている側）と、結晶の時と同じ混ぜ具合（TickGlowMix の場所 0）。新しい決まり・複製の値は足さない。",
    "bool AXGearCCBoardView::CoreRingOn() const",
    "{",
    T + "if (GXGearCCCoreRing == 0 || !IsKitBoard() || GetNetMode() == NM_DedicatedServer) { return false; }",
    T + "if (NeonHave < 0)",
    T + "{",
    T * 2 + "NeonHave = 0;",
    T * 2 + "for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It) { if (It->Tags.Contains(FName(TEXT(\"CCK_CLS_NEON_B\")))) { NeonHave = 1; break; } }",
    T * 2 + "if (NeonHave == 0) { UE_LOG(LogTemp, Error, TEXT(\"[CC-RING] 🔴 電光の輪の殻（類 NEON_B）が盤面に無い = 前の輪と結晶の揺れのまま（content 18 を建て直す）\")); }",
    T + "}",
    T + "return NeonHave == 1;",
    "}",
    "",
    "FLinearColor AXGearCCBoardView::RingTeamCol(int32 Team) const",
    "{",
    T + "// 輪の光の色（線形・強さ込み）。青 = 電光の青 #47a0fd・赤 = その青と同じ強さの電光の赤（候補 3 つ）・誰も取っていない = 白い弱い光。実際のチームの色（docs/100 §7.1）",
    T + "if (Team < 0) { const float K = XGearLookLB::P(TEXT(\"NeonNeutK\"), 0.30f); return FLinearColor(0.93f * K, 0.96f * K, 1.f * K, 1.f); }",
    T + "static const FColor NeonBlue(0x47, 0xA0, 0xFD);",
    T + "static const FColor NeonRed[3] = { FColor(0xFF, 0x4A, 0x6A), FColor(0xFF, 0x30, 0x46), FColor(0xFF, 0x5A, 0x36) };",
    T + "const bool bBlue = XGearCCCfg::TeamIsBlue(Team, XGearCCCfg::LocalTeam(GetWorld()));",
    T + "FLinearColor C = bBlue ? FLinearColor(NeonBlue) : FLinearColor(NeonRed[FMath::Clamp(GXGearCCRingRed, 0, 2)]);   // sRGB → 線形",
    T + "const float Mx = FMath::Max3(C.R, C.G, C.B);",
    T + "const float K = (bBlue ? XGearLookLB::P(TEXT(\"NeonBlueK\"), 1.f) : XGearLookLB::P(TEXT(\"NeonRedK\"), 1.f)) / FMath::Max(Mx, 1e-3f);   // いちばん強い成分を 1 にならす = 青と赤が同じ強さ",
    T + "return FLinearColor(C.R * K, C.G * K, C.B * K, 1.f);",
    "}",
    "",
    "void AXGearCCBoardView::RingCols(int32 Ring, FLinearColor& A, FLinearColor& Mid, FLinearColor& B, float& Site, bool& bWob) const",
    "{",
    T + "// 輪の 3 色（元の色 → 間の色 → 取っている側の色）と、混ぜ具合を読む場所。結晶の内側の光と同じ読み（CoreGlowRaw）から。Ring 0 = 頂の輪 A / 1 = 外の輪 B",
    T + "const FCCGlow G = CoreGlowRaw();",
    T + "A = RingTeamCol(G.TeamA);",
    T + "B = G.bWobble ? RingTeamCol(G.TeamB) : A;",
    T + "if (G.bWobble && G.bMidSet)",
    T + "{",
    T * 2 + "// 取り返し = 元の持ち主の色 → 菫（電光）→ 取り返す側の色",
    T * 2 + "const float K = XGearLookLB::P(TEXT(\"NeonMidK\"), 1.f);",
    T * 2 + "Mid = FLinearColor(0.42f * K, 0.20f * K, 1.f * K, 1.f);",
    T + "}",
    T + "else { Mid = FLinearColor((A.R + B.R) * 0.5f, (A.G + B.G) * 0.5f, (A.B + B.B) * 0.5f, 1.f); }",
    T + "Site = G.bWobble ? float(G.Site) : -1.f;",
    T + "bWob = G.bWobble;",
    T + "if (GXGearCCRingSplit != 0 && Ring == 0) { B = Mid = A; Site = -1.f; bWob = false; }   // 案: 頂の輪は元の色のまま",
    "}",
    "",
    "float AXGearCCBoardView::RingNightK() const",
    "{",
    T + "// 今の空の夜の重み（0 = 昼まで・1 = 夜）= 輪の強さを空の明るさに合わせる",
    T + "if (bSkyFlowWas) { float Wt[4]; XGearCCSkyFlow::Weights(SkyApplied, Wt); return FMath::Clamp(Wt[3], 0.f, 1.f); }",
    T + "return FMath::Clamp(NightApplied, 0.f, 1.f);",
    "}",
    "",
    "void AXGearCCBoardView::TickCoreRing()",
    "{",
    T + "if (!CoreRingOn()) { return; }",
    T + "UWorld* W = GetWorld();",
    T + "if (!W) { return; }",
    T + "// 強さ: 昼 → 夜で露出が上がる分を下げる（xgear.LBParam NeonGain × NeonGainDay / NeonGainNight）",
    T + "const float Gain = XGearLookLB::P(TEXT(\"NeonGain\"), 1.f) * FMath::Lerp(XGearLookLB::P(TEXT(\"NeonGainDay\"), 1.f), XGearLookLB::P(TEXT(\"NeonGainNight\"), 0.6f), RingNightK());",
    T + "if (!FMath::IsNearlyEqual(Gain, RingGainLast, 1e-3f))",
    T + "{",
    T * 2 + "RingGainLast = Gain;",
    T * 2 + "for (TPair<FString, TObjectPtr<UMaterialInstanceDynamic>>& KV : NeonMIDs) { if (KV.Value) { KV.Value->SetScalarParameterValue(TEXT(\"NeonGain\"), Gain); } }",
    T + "}",
    T + "// 周りの床と結晶への淡い照り返し = 前から在るコアの染める灯（足さない）の色を、輪の今の色へ",
    T + "FLinearColor A, Md, B;",
    T + "float Site = -1.f;",
    T + "bool bWob = false;",
    T + "RingCols(1, A, Md, B, Site, bWob);",
    T + "float Mm = 0.f;",
    T + "if (bWob)",
    T + "{",
    T * 2 + "if (GXGearCCGlowHold >= 0.f) { Mm = FMath::Clamp(GXGearCCGlowHold, 0.f, 1.f); }",
    T * 2 + "else if (Site > -0.5f) { Mm = FMath::Clamp(GlowMixNow[FMath::Clamp(FMath::RoundToInt(Site), 0, 2)], 0.f, 1.f); }",
    T * 2 + "else { Mm = 0.5f - 0.5f * FMath::Cos(6.2831853f * float(W->GetTimeSeconds()) / FMath::Clamp(XGearLookLB::P(TEXT(\"GlowWobbleSec\"), XGearTuning::LB::CC::GlowWobbleSec), 0.33f, 30.f)); }",
    T + "}",
    T + "const FLinearColor P0 = (Mm < 0.5f) ? A : Md, P1 = (Mm < 0.5f) ? Md : B;",
    T + "const float U = (Mm < 0.5f) ? Mm * 2.f : Mm * 2.f - 1.f;",
    T + "const FLinearColor C(FMath::Lerp(P0.R, P1.R, U), FMath::Lerp(P0.G, P1.G, U), FMath::Lerp(P0.B, P1.B, U), 1.f);",
    T + "if (C.Equals(RingLightLast, 0.004f)) { return; }",
    T + "RingLightLast = C;",
    T + "if (!bCoreLightsRead)",
    T + "{",
    T * 2 + "bCoreLightsRead = true;",
    T * 2 + "for (TActorIterator<APointLight> It(W); It; ++It) { if (It->Tags.Contains(FName(TEXT(\"CCK_LB_CORELIGHT\")))) { if (ULightComponent* LC = It->GetLightComponent()) { CoreLightsW.Add(LC); } } }",
    T + "}",
    T + "const float Mx = FMath::Max3(C.R, C.G, C.B);",
    T + "// 灯の色 = 輪の色を白へ少し寄せる（照り返しは淡く・床と機体をチームの色で濃く染めない）",
    T + "const float Wk = FMath::Clamp(XGearLookLB::P(TEXT(\"NeonLightWhite\"), 0.35f), 0.f, 1.f);",
    T + "const FLinearColor L = (Mx > 1e-4f) ? FLinearColor(FMath::Lerp(C.R / Mx, 1.f, Wk), FMath::Lerp(C.G / Mx, 1.f, Wk), FMath::Lerp(C.B / Mx, 1.f, Wk), 1.f) : FLinearColor::White;",
    T + "for (const TWeakObjectPtr<ULightComponent>& Lw : CoreLightsW) { if (ULightComponent* LC = Lw.Get()) { LC->SetLightColor(L, /*bSRGB=*/false); } }",
    "}",
    "",
]
s = tp.ins_before(s, "AXGearCCBoardView::FCCGlow AXGearCCBoardView::SubGlow(const FVector& WorldPos) const", FN)

# (d) 見えの規則（1 か所 = ShowKitActor）: 輪が入 = 殻を出し、前の輪（RINGA・MARK・MARK2）を隠す / 切 = 逆
s = tp.ins_after(s, "if (GXGearCCCanyon == 0 && A->Tags.Contains(FName(TEXT(\"CCK_CANYON\")))) { return false; }", [
    "{",
    T + "// 🔴 tune6 段 2（docs/78 §5z-31）: コアを囲む電光の輪。ジオメトリ表示の間は殻を出さない（類の色の枚を前と同じに保つ）",
    T + "const bool bNeonCls = A->Tags.Contains(FName(TEXT(\"CCK_CLS_NEON_A\"))) || A->Tags.Contains(FName(TEXT(\"CCK_CLS_NEON_B\")));",
    T + "const bool bOldRing = A->Tags.Contains(FName(TEXT(\"CCK_CLS_RINGA\"))) || A->Tags.Contains(FName(TEXT(\"CCK_CLS_MARK\"))) || A->Tags.Contains(FName(TEXT(\"CCK_CLS_MARK2\")));",
    T + "if (bNeonCls || bOldRing)",
    T + "{",
    T * 2 + "const bool bRing = CoreRingOn() && GXGearCCKitGeom == 0;",
    T * 2 + "if (bNeonCls && !bRing) { return false; }",
    T * 2 + "if (bOldRing && bRing) { return false; }",
    T + "}",
    "}",
])

# (e) 鍵
s = tp.rep(s, "TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d|R%d|W%d|H%d|M%d\")", "TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d|R%d|W%d|H%d|M%d|N%d\")")
s = tp.rep(s, "GXGearCCRidgeHide, GXGearCCMesaFar);   // 🔴 β（docs/80 13.20 ①④）", "GXGearCCRidgeHide, GXGearCCMesaFar, GXGearCCCoreRing * 100 + GXGearCCRingRed * 10 + GXGearCCRingSplit);   // 🔴 β（docs/80 13.20 ①④）+ tune6 段 2（電光の輪の口）")

# (f) 毎フレーム
s = tp.rep(s, T + "TickGlowMix();" + NL + T + "UWorld* W = GetWorld();", T + "TickGlowMix();" + NL + T + "TickCoreRing();   // 🔴 tune6 段 2: 輪の強さと照り返しの色" + NL + T + "UWorld* W = GetWorld();")

# (g) コアの染める灯
s = tp.rep(s, "if (ULightComponent* LC = It->GetLightComponent()) { LC->SetLightColor(StateCol[FMath::Clamp(M, 0, 3)], /*bSRGB=*/true); }",
           "if (ULightComponent* LC = It->GetLightComponent()) { if (CoreRingOn()) { RingLightLast = FLinearColor(-1.f, -1.f, -1.f); } else { LC->SetLightColor(StateCol[FMath::Clamp(M, 0, 3)], /*bSRGB=*/true); } }   // tune6 段 2: 輪が入 = TickCoreRing が輪の色を配る")
s = tp.rep(s, "if (bCoreL) { LC->SetLightColor(StateCol[FMath::Clamp(RingStateEff(), 0, 3)], /*bSRGB=*/true); }",
           "if (bCoreL) { if (CoreRingOn()) { RingLightLast = FLinearColor(-1.f, -1.f, -1.f); } else { LC->SetLightColor(StateCol[FMath::Clamp(RingStateEff(), 0, 3)], /*bSRGB=*/true); } }")
s = tp.ins_after(s, "CG.State, CG.bWobble ? TEXT(\"（揺れる）\") : TEXT(\"\"), *Live,", [
    "if (CoreRingOn())",
    "{",
    T + "FLinearColor Ra, Rm, Rb;",
    T + "float RSite = -1.f;",
    T + "bool bRWob = false;",
    T + "RingCols(1, Ra, Rm, Rb, RSite, bRWob);",
    T + "const FCCGlow RG = CoreGlowRaw();",
    T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-RING] 輪の色（結晶は既定の色のまま）: 元の色のチーム %d・取っている側 %d（−1 = 誰も取っていない）%s ｜ A %.2f, %.2f, %.2f → 間 %.2f, %.2f, %.2f → B %.2f, %.2f, %.2f ｜ 混ぜ具合の場所 %.0f ｜ 青で描くチーム %d\"),",
    T + "       RG.TeamA, RG.TeamB, bRWob ? TEXT(\"（揺れる）\") : TEXT(\"\"), Ra.R, Ra.G, Ra.B, Rm.R, Rm.G, Rm.B, Rb.R, Rb.G, Rb.B, RSite, XGearCCCfg::ColorTeam(W));",
    "}",
], rel=0)
# 🔴 UE_LOG は 2 行 = 2 行目（引数の行）の後へ入れる

# (h) 状態だけの回に回す類
s = tp.rep(s, "|| Cls.StartsWith(TEXT(\"ISL_\")) || Cls.StartsWith(TEXT(\"SUBTREE_\"));",
           "|| Cls.StartsWith(TEXT(\"ISL_\")) || Cls.StartsWith(TEXT(\"SUBTREE_\")) || Cls.StartsWith(TEXT(\"NEON_\")) || Cls == TEXT(\"RINGA\");   // tune6 段 2: 電光の輪")

# (i) 材を配る
s = tp.rep(s, T + "int32 NCore = 0;                    // C-2N-C: コアの動的な材を配った数",
           T + "int32 NCore = 0;                    // C-2N-C: コアの動的な材を配った数" + NL +
           T + "int32 NNeon = 0, NNeonShown = 0, NRingOld = 0, NRingOldShown = 0;   // tune6 段 2: 電光の輪の殻 / 前の輪（RINGA・MARK・MARK2）" + NL +
           T + "const bool bRingOn = CoreRingOn();")
NEON_BR = [
    "else if (Cls.StartsWith(TEXT(\"NEON_\")))",
    "{",
    T + "// 🔴 tune6 段 2: 電光の輪の殻 = 色（3 点）・混ぜ具合の場所・形の値を動的な材へ。強さ（NeonGain）は TickCoreRing が空の明るさで配る",
    T + "if (UMaterialInterface* Base = Orig.Num() > 0 ? Orig[0].Get() : nullptr)",
    T + "{",
    T * 2 + "TObjectPtr<UMaterialInstanceDynamic>& MID = NeonMIDs.FindOrAdd(Cls);",
    T * 2 + "if (!MID || MID->Parent != Base) { MID = UMaterialInstanceDynamic::Create(Base, this); RingGainLast = -1.f; }",
    T * 2 + "FLinearColor Ra, Rm, Rb;",
    T * 2 + "float RSite = -1.f;",
    T * 2 + "bool bRWob = false;",
    T * 2 + "RingCols(Cls.EndsWith(TEXT(\"_A\")) ? 0 : 1, Ra, Rm, Rb, RSite, bRWob);",
    T * 2 + "MID->SetVectorParameterValue(TEXT(\"NeonA\"), Ra);",
    T * 2 + "MID->SetVectorParameterValue(TEXT(\"NeonMid\"), Rm);",
    T * 2 + "MID->SetVectorParameterValue(TEXT(\"NeonB\"), Rb);",
    T * 2 + "MID->SetScalarParameterValue(TEXT(\"NeonSite\"), RSite);",
    T * 2 + "MID->SetScalarParameterValue(TEXT(\"NeonHold\"), bRWob ? GXGearCCGlowHold : -1.f);",
    T * 2 + "MID->SetScalarParameterValue(TEXT(\"NeonWobF\"), (bRWob && RSite < -0.5f) ? 1.f / FMath::Clamp(XGearLookLB::P(TEXT(\"GlowWobbleSec\"), XGearTuning::LB::CC::GlowWobbleSec), 0.33f, 30.f) : 0.f);   // 🔴 下限 0.33 秒 = 1 秒に 3 回まで",
    T * 2 + "MID->SetVectorParameterValue(TEXT(\"NeonShape\"), FLinearColor(XGearLookLB::P(TEXT(\"NeonCoreK\"), 14.f), XGearLookLB::P(TEXT(\"NeonHaloK\"), 2.6f), XGearLookLB::P(TEXT(\"NeonTailK\"), 0.55f), 1.f));",
    T * 2 + "MID->SetScalarParameterValue(TEXT(\"NeonHaloW\"), XGearLookLB::P(TEXT(\"NeonHaloW\"), 0.22f));",
    T * 2 + "FLinearColor Dim;",
    T * 2 + "if (Base->GetVectorParameterValue(FHashedMaterialParameterInfo(TEXT(\"NeonDim\")), Dim))",
    T * 2 + "{",
    T * 3 + "// 殻と芯の半径 = 材の既定（設計の値）。芯の太さの倍率・裾の指数だけ口で振れる",
    T * 3 + "MID->SetVectorParameterValue(TEXT(\"NeonDim\"), FLinearColor(Dim.R, Dim.G * XGearLookLB::P(TEXT(\"NeonCoreW\"), 1.f), XGearLookLB::P(TEXT(\"NeonTailP\"), Dim.B), 1.f));",
    T * 2 + "}",
    T * 2 + "Use = MID;",
    T * 2 + "++NNeon;",
    T + "}",
    "}",
]
s = tp.ins_before(s, "else if (Cls == TEXT(\"CORE\") && BoardName)", NEON_BR)
s = tp.rep(s, "MID->SetScalarParameterValue(TEXT(\"State\"), static_cast<float>(GXGearCCMarkState));",
           "MID->SetScalarParameterValue(TEXT(\"State\"), static_cast<float>(bRingOn ? 0 : GXGearCCMarkState));   // tune6 段 2: 輪が入 = 結晶は既定の色", cnt=2)
s = tp.rep(s, "SetGlowParams(MID, CoreGlow(), MarkEff, false, FVector::ZeroVector, 0.f);", "SetGlowParams(MID, CoreGlow(), bRingOn ? 0 : MarkEff, false, FVector::ZeroVector, 0.f);")
s = tp.rep(s, T * 2 + "for (int32 i = 0; i < Orig.Num(); ++i) { C->SetMaterial(i, Use ? Use : Orig[i].Get()); }",
           T * 2 + "for (int32 i = 0; i < Orig.Num(); ++i) { C->SetMaterial(i, Use ? Use : Orig[i].Get()); }" + NL +
           T * 2 + "if (Cls.StartsWith(TEXT(\"NEON_\")) || Cls == TEXT(\"RINGA\") || Cls == TEXT(\"MARK\") || Cls == TEXT(\"MARK2\"))" + NL +
           T * 2 + "{" + NL +
           T * 3 + "// 🔴 tune6 段 2: 電光の輪 ↔ 前の輪の出し分け（規則 = ShowKitActor の 1 か所）" + NL +
           T * 3 + "const bool bShowR = ShowKitActor(*It);" + NL +
           T * 3 + "It->SetActorHiddenInGame(!bShowR);" + NL +
           T * 3 + "if (Cls.StartsWith(TEXT(\"NEON_\"))) { NNeonShown += bShowR ? 1 : 0; } else { ++NRingOld; NRingOldShown += bShowR ? 1 : 0; }" + NL +
           T * 2 + "}")
s = tp.ins_before(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-COREHEART] コアの結晶 v2 の芯の光（状態の色）", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-RING] コアを囲む電光の輪 xgear.CCCoreRing %d = %s（赤の候補 xgear.CCRingRed %d・出し方 xgear.CCRingSplit %d）｜ 殻の材を配った %d 類・出している %d ｜ 前の輪（RINGA・MARK・MARK2）在る %d・出している %d ｜ コアの結晶の体と内側の光 = %s\"),",
    "       GXGearCCCoreRing, bRingOn ? TEXT(\"入\") : TEXT(\"切\"), GXGearCCRingRed, GXGearCCRingSplit, NNeon, NNeonShown, NRingOld, NRingOldShown, bRingOn ? TEXT(\"既定の色のまま（揺れない）\") : TEXT(\"前の作り（状態の色・揺れる）\"));",
])
tp.save("XGearCCBoardView.cpp", s)
tp.commit()
print("s2_ring ok")
