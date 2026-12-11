# -*- coding: utf-8 -*-
# tune7 段 A-5 の追記 2（Ric 2026-12-11 20:59）: デフォルメの機体 v5 = 2 層（地 _base・機首の側 _front）。
#   描く順 = 地 → チームの色のひし形の枠の線 → 機首の側 = 枠の線が機体の後ろ半分の上・前半分の下を通る（機体が枠をくぐる）。
#   絵 = 512 四方（384 に余白を足した物）・ひし形 = 中央の 256 = 画の半分 → ひし形の半分の対角 R に対して、画は 4R 四方で置く。機体はひし形の外へ最大 R / 2 出る。
#   受けの在る所（味方の列・自分のパネル）= 暗い板 → 地 → 枠の絵（受けの線を含む）→ 機首の側。枠を線で描く所（キルログ・名札）= 地（板の層）→ 線 → 機首の側（線の上の層）。
#   口 xgear.CCHudChibiVer（既定 5 / 1 = v1 の 1 層の画）。場所ごとの口 xgear.CCHudChibi はそのまま。確かめの並べ xgear.CCHudChibiSheet（出荷の版に無い）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

s = tp.load("XGearCCCfg.cpp")
s = tp.ins_after(s, 'static FAutoConsoleVariableRef CVarXGearCCHudChibiTest(', [
    'static int32 GXGearCCHudChibiVer = 5;',
    'static FAutoConsoleVariableRef CVarXGearCCHudChibiVer(TEXT("xgear.CCHudChibiVer"), GXGearCCHudChibiVer, TEXT("CC Ric 2026-12-11 20:59: デフォルメの機体の画の版。5 = 既定 = v5（2 層 = 機体が枠をくぐる・T_CC_HC5B_ / HC5F_）/ 1 = v1（1 層・ひし形に切り出した画 T_CC_HC_）"));',
])
s = tp.rep(s, 'int32 HudChibiTest() { return GXGearCCHudChibiTest; }', 'int32 HudChibiTest() { return GXGearCCHudChibiTest; }' + NL + 'int32 HudChibiVer() { return GXGearCCHudChibiVer; }')
tp.save("XGearCCCfg.cpp", s)
s = tp.load("XGearCCCfg.h")
s = tp.ins_after(s, 'int32 HudChibiTest();', ['int32 HudChibiVer();                // xgear.CCHudChibiVer（5 = v5 の 2 層 / 1 = v1 の 1 層）'])
tp.save("XGearCCCfg.h", s)

s = tp.load("XGearCCHUDLook.cpp")
# --- 手: v5 の名前と置き方 ---
s = tp.ins_before(s, '// ════ 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2）: ガラスの板の部品を描く手 ════', [
    '// 🔴 デフォルメの機体 v5（Ric 2026-12-11 20:59）= 2 層。true = この場所は v5 で描く（口・場所のビット・その役の 2 層が在る）。試しの画の口が入の間は v1 の道（試しの画）',
    'bool H3Chibi5(int32 Role, int32 Place, const TCHAR*& OutBase, const TCHAR*& OutFront)',
    '{',
    T + 'static const TCHAR* Bs[5] = { TEXT("HC5B_assault"), TEXT("HC5B_defender"), TEXT("HC5B_support"), TEXT("HC5B_operator"), TEXT("HC5B_jammer") };',
    T + 'static const TCHAR* Fs[5] = { TEXT("HC5F_assault"), TEXT("HC5F_defender"), TEXT("HC5F_support"), TEXT("HC5F_operator"), TEXT("HC5F_jammer") };',
    T + 'const int32 N5 = XGearCCHudPartsGen::HudChibi5_N;',
    T + 'if (XGearCCCfg::HudChibiVer() != 5 || XGearCCCfg::HudChibiTest() != 0 || N5 <= 0 || (XGearCCCfg::HudChibi() & Place) == 0 || Role < 0) { return false; }',
    T + 'const int32 Ri = FMath::Clamp(Role, 0, 4);',
    T + 'if (!HasPart(Bs[Ri]) || !HasPart(Fs[Ri])) { return false; }',
    T + 'OutBase = Bs[Ri]; OutFront = Fs[Ri];',
    T + 'return true;',
    '}',
    '// v5 の 1 層を置く: 中心・ひし形の半分の対角 R（ひし形 = 画の半分 = 画は 4R 四方）',
    'void H3Chibi5At(const TCHAR* Id, float Cx, float Cy, float R, float Alpha, float Bright = 1.f, bool bOver = false)',
    '{',
    T + 'if (R > 0.5f) { LTex(Cx - R * 2.f, Cy - R * 2.f, R * 4.f, R * 4.f, Id, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver); }',
    '}',
])
# --- 枠の部品を「暗い板」と「枠の絵」に分ける ---
a0 = s.index(T + "void H3Part(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)")
a1 = s.index(T + "// 塗った円（下敷き）= 3 画素の横の帯を重ねずに並べる")
assert a0 < a1
PART = [
    'void H3PartBack(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false)',
    '{',
    T + 'const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(H3RedId(Id)));',
    T + 'if (!Tx || S <= 0.f) { return; }',
    T + 'const float Wd = float(Tx->GetSizeX()) * S, Hd = float(Tx->GetSizeY()) * S;',
    T + 'const FString Bk = FString(Id).EndsWith(TEXT("_m")) ? FString(Id).LeftChop(2) + TEXT("_back_m") : FString(Id) + TEXT("_back");',
    T + 'const float Ba = XGearCCCfg::Hud3Back();',
    T + 'if (Ba > 0.01f && HasPart(*Bk)) { LTex(X, Y, Wd, Hd, *Bk, FLinearColor(1.f, 1.f, 1.f, Alpha * Ba), 0.f, bOver); }',
    '}',
    'void H3PartFrame(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)',
    '{',
    T + 'const TCHAR* Fr = H3RedId(Id);   // 🔴 tune7: 枠の色 = 自チームの色（赤の版が在る枠だけ・暗い板は同じ物）',
    T + 'const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(Fr));',
    T + 'if (!Tx || S <= 0.f) { return; }',
    T + 'LTex(X, Y, float(Tx->GetSizeX()) * S, float(Tx->GetSizeY()) * S, Fr, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver);',
    '}',
    '// 暗い板 → 枠の絵（デフォルメの機体 v5 の地は、この 2 つの間に挟む = H3PartBack → 地 → H3PartFrame → 機首の側）',
    'void H3Part(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)',
    '{',
    T + 'H3PartBack(Id, X, Y, S, Alpha, bOver);',
    T + 'H3PartFrame(Id, X, Y, S, Alpha, bOver, Bright);',
    '}',
]
s = s[:a0] + NL.join(T + x for x in PART) + NL + s[a1:]
# --- 名札 ---
s = tp.rep(s, T + "const TCHAR* ChbT = (XGearCCCfg::Hud3Live() && MarkTeam >= 0) ? H3ChibiId(Ri, 8) : nullptr;" + NL + T + "if (ChbT) {",
           T + "const TCHAR* C5bT = nullptr; const TCHAR* C5fT = nullptr;" + NL
           + T + "const bool b5T = XGearCCCfg::Hud3Live() && MarkTeam >= 0 && H3Chibi5(Ri, 8, C5bT, C5fT);" + NL
           + T + "const TCHAR* ChbT = (XGearCCCfg::Hud3Live() && MarkTeam >= 0) ? H3ChibiId(Ri, 8) : nullptr;" + NL
           + T + "if (b5T) { const float ThT = FMath::Max(1.5f, H * 0.0018f), R5 = Es * 0.66f; H3Chibi5At(C5bT, X0 + Es * 0.5f, Cy, R5, Col.A); GlyphDiamond(X0 + Es * 0.5f, Cy, R5, Col, ThT); H3Chibi5At(C5fT, X0 + Es * 0.5f, Cy, R5, Col.A, 1.f, true); ++GH3ChibiN[3]; }   // 🔴 v5: 地 → 枠の線 → 機首の側（線の上の層）" + NL
           + T + "else if (ChbT) {")
# --- 味方の列 ---
s = tp.rep(s, T + T + 'H3Part(TEXT("H3_ally_row"), X0, Y0, Sa, 1.f, false, A->bDead ? 0.50f : 1.f);   // 倒れている行 = 枠の色だけ暗く',
           T + T + 'H3PartBack(TEXT("H3_ally_row"), X0, Y0, Sa);   // 🔴 v5: 暗い板 → 機体の地 → 枠の絵（受けの線）→ 機首の側。枠の絵は下で描く')
s = tp.rep(s, T + T + "const TCHAR* ChbA = H3ChibiId(Ri, 1);" + NL + T + T + "if (ChbA) {",
           T + T + "const TCHAR* ChbA = H3ChibiId(Ri, 1);" + NL
           + T + T + "const TCHAR* C5bA = nullptr; const TCHAR* C5fA = nullptr;" + NL
           + T + T + "const bool b5A = H3Chibi5(Ri, 1, C5bA, C5fA);" + NL
           + T + T + "const float AlA = A->bDead ? 0.55f : 1.f, BrA = A->bDead ? 0.55f : 1.f;" + NL
           + T + T + "if (b5A) { H3Chibi5At(C5bA, Mx, My, Mr, AlA, BrA); }" + NL
           + T + T + 'H3PartFrame(TEXT("H3_ally_row"), X0, Y0, Sa, 1.f, false, A->bDead ? 0.50f : 1.f);   // 倒れている行 = 枠の色だけ暗く' + NL
           + T + T + "if (b5A) { H3Chibi5At(C5fA, Mx, My, Mr, AlA, BrA); ++GH3ChibiN[0]; }" + NL
           + T + T + "else if (ChbA) {")
# --- キルログ ---
s = tp.rep(s, T + T + T + "const TCHAR* ChbK = (Tm >= 0 && Ro >= 0) ? H3ChibiId(Ro, 4) : nullptr;",
           T + T + T + "const TCHAR* C5bK = nullptr; const TCHAR* C5fK = nullptr;" + NL
           + T + T + T + "if (Tm >= 0 && Ro >= 0 && H3Chibi5(Ro, 4, C5bK, C5fK))" + NL
           + T + T + T + "{" + NL
           + T + T + T + T + "// 🔴 v5: 地 → そのチームの色のひし形の枠の線 → 機首の側（線の上の層）" + NL
           + T + T + T + T + "const FLinearColor Ck5 = XGearCCCfg::TeamColor(Tm, Mine); const float ThK5 = FMath::Max(1.5f, 1.6f * U), R5 = 12.f * U;" + NL
           + T + T + T + T + "H3Chibi5At(C5bK, Xc, Cy, R5, Al1); GlyphDiamond(Xc, Cy, R5, FLinearColor(Ck5.R, Ck5.G, Ck5.B, Al1), ThK5); H3Chibi5At(C5fK, Xc, Cy, R5, Al1, 1.f, true);" + NL
           + T + T + T + T + "++GH3ChibiN[2]; return;" + NL
           + T + T + T + "}" + NL
           + T + T + T + "const TCHAR* ChbK = (Tm >= 0 && Ro >= 0) ? H3ChibiId(Ro, 4) : nullptr;")
# --- 自分のパネル ---
s = tp.rep(s, T + "float PanelW = 395.f * Sp;",
           T + "float PanelW = 395.f * Sp;" + NL
           + T + "// 🔴 v5: 受けの中心と、デフォルメの機体の 2 層（枠の絵の前に地・後に機首の側を描くので、枠を描く前に決める）" + NL
           + T + "const float* SkE = bWide ? XGearCCHudPartsGen::H3_PP2_Sock : XGearCCHudPartsGen::H3_PP_Sock;" + NL
           + T + "const float MxE = X0 + ((bWide || bFitS) ? SkE[0] : 107.f) * Sp, MyE = Y0 + ((bWide || bFitS) ? SkE[1] : 95.f) * Sp, MrE = SkE[2] * Sp;" + NL
           + T + "const TCHAR* C5bS = nullptr; const TCHAR* C5fS = nullptr;" + NL
           + T + "const bool b5S = H3Chibi5(Ri, 2, C5bS, C5fS);" + NL
           + T + "const float AlS = bDead ? 0.55f : 1.f, BrS = bDead ? 0.55f : 1.f;")
s = tp.rep(s, T + T + 'LTex3(X0, Y0, PanelW, 194.f * Sp, H3RedId(TEXT("H3_player_panel2")), 190.f, 65.f, FLinearColor(Al1, Al1, Al1, 1.f));',
           T + T + "if (b5S) { H3Chibi5At(C5bS, MxE, MyE, MrE, AlS, BrS); }" + NL
           + T + T + 'LTex3(X0, Y0, PanelW, 194.f * Sp, H3RedId(TEXT("H3_player_panel2")), 190.f, 65.f, FLinearColor(Al1, Al1, Al1, 1.f));')
s = tp.rep(s, T + 'else { H3Part(TEXT("H3_player_panel"), X0, Y0, Sp, 1.f, false, Al1); }',
           T + 'else { H3PartBack(TEXT("H3_player_panel"), X0, Y0, Sp); if (b5S) { H3Chibi5At(C5bS, MxE, MyE, MrE, AlS, BrS); } H3PartFrame(TEXT("H3_player_panel"), X0, Y0, Sp, 1.f, false, Al1); }')
s = tp.rep(s, T + "const TCHAR* ChbS = H3ChibiId(Ri, 2);" + NL + T + "if (ChbS) {",
           T + "const TCHAR* ChbS = H3ChibiId(Ri, 2);" + NL
           + T + "if (b5S) { H3Chibi5At(C5fS, Mx, My, Mr, AlS, BrS); ++GH3ChibiN[1]; }   // 🔴 v5: 機首の側 = 枠の絵の後" + NL
           + T + "else if (ChbS) {")
# --- 記録と、確かめの並べ（出荷の版に無い）---
s = tp.rep(s, "・デフォルメ（口 %d・試し %d・画 %d）この 10 秒に描いた数", "・デフォルメ（口 %d・試し %d・画 v1 %d・版 %d・v5 の役 %d）この 10 秒に描いた数")
s = tp.rep(s, "XGearCCCfg::HudChibi(), XGearCCCfg::HudChibiTest(), int32(XGearCCHudPartsGen::HudChibi_N), GH3ChibiN[0]",
           "XGearCCCfg::HudChibi(), XGearCCCfg::HudChibiTest(), int32(XGearCCHudPartsGen::HudChibi_N), XGearCCCfg::HudChibiVer(), int32(XGearCCHudPartsGen::HudChibi5_N), GH3ChibiN[0]")
s = tp.ins_before(s, "if (Rt < LookH3LogT - 11.f) { LookH3LogT = -99.f; }   // 世界が替わると時刻が 0 へ戻る", [
    "#if !UE_BUILD_SHIPPING",
    "{",
    T + "// 🔴 確かめの並べ（xgear.CCHudChibiSheet 1・出荷の版に無い）: 5 ロールのデフォルメの機体 v5 を、出す 4 か所の大きさ（自分のパネル・味方の列・名札・キルログ）で、",
    T + "//   左 = 自チームの色の枠・右 = 相手チームの色の枠で並べる = アサルトとジャマーの見分け・小さい所の読みやすさを、今の場面の上で見る",
    T + "static int32 GSheet = 0;",
    T + 'static FAutoConsoleVariableRef CVarSheet(TEXT("xgear.CCHudChibiSheet"), GSheet, TEXT("CC 確かめ: 1 = デフォルメの機体 v5 の 5 ロールを 4 つの大きさ・2 つの枠の色で画面に並べる（既定 0）"));',
    T + "if (GSheet != 0)",
    T + "{",
    T + T + "const float Rs[4] = { XGearCCHudPartsGen::H3_PP2_Sock[2] * 1.05f * U, XGearCCHudPartsGen::H3_AR_Sock[2] * 0.635f * U, H * 0.026f * 0.66f, 12.f * U };",
    T + T + "const float Ys[4] = { 300.f * U, 425.f * U, 495.f * U, 550.f * U };",
    T + T + "for (int32 g = 0; g < 2; ++g)",
    T + T + "{",
    T + T + T + "const FLinearColor Cg = g == 0 ? CM : CT;",
    T + T + T + "for (int32 r = 0; r < 5; ++r)",
    T + T + T + "{",
    T + T + T + T + "const TCHAR* Sb = nullptr; const TCHAR* Sf = nullptr;",
    T + T + T + T + "if (!H3Chibi5(r, 15, Sb, Sf)) { continue; }",
    T + T + T + T + "const float Xc = Cx + (g == 0 ? -545.f : 45.f) * U + float(r) * 112.f * U + 28.f * U;",
    T + T + T + T + "for (int32 k = 0; k < 4; ++k)",
    T + T + T + T + "{",
    T + T + T + T + T + "H3Chibi5At(Sb, Xc, Ys[k], Rs[k], 1.f);",
    T + T + T + T + T + "GlyphDiamond(Xc, Ys[k], Rs[k], Cg, FMath::Max(1.5f, (k == 0 ? 2.6f : 1.6f) * U));",
    T + T + T + T + T + "H3Chibi5At(Sf, Xc, Ys[k], Rs[k], 1.f, 1.f, true);",
    T + T + T + T + "}",
    T + T + T + "}",
    T + T + "}",
    T + "}",
    "}",
    "#endif",
])
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
print("a7_chibi5 ok")
