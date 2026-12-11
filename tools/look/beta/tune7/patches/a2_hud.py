# -*- coding: utf-8 -*-
# tune7 段 A（Ric 2026-12-11 17:21・17:30・docs/94 §2.14 の末尾）: HUD の直し。どれも口で前へ戻せる。
#   A1 枠の色 = 自チームの色（赤の版 T_CC_H3_<名前>_red）= xgear.CCHud3TeamFrame（既定 1）
#   A2 終盤までの時計（砂時計）を外す = xgear.CCHud3Hourglass（既定 0）
#   A3 照準の大きさ 0.35 → 0.175 = xgear.CCHudXhair5
#   A4 左下のパネル = 受けを左へ寄せた絵を 3 つに割って右へ伸ばす + 棒を伸ばす = xgear.CCHud3Panel（既定 1）/ 印を受けに当てはめる = xgear.CCHud3Fit（既定 1）
#   A5 デフォルメの機体の画の受け口 = xgear.CCHudChibi（場所のビット・既定 15）・xgear.CCHudChibiTest（試しの画・既定 0）
#   A6 復帰の輪の印 = 自分を倒した敵のロールの印（敵チームの色）・輪の上へ離す = xgear.CCHud3Killer（既定 1）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

# ════ 設定 ════
s = tp.load("XGearCCCfg.cpp")
s = tp.rep(s, 'static float GXGearCCHudXhair5 = 0.35f;', 'static float GXGearCCHudXhair5 = 0.175f;   // 🔴 tune7（Ric 2026-12-11 17:21「クロスヘアの大きさは全てのロールで 2 分の 1」）: 0.35 → 0.175')
s = tp.rep(s, 'TEXT("CC Ric 2026-12-11: 照準 v5 の大きさ = 画 256 × 256 に掛ける数（既定 0.35 = 1600 × 900 の画面で約 90 px・画面の高さに合わせて伸び縮み）"));',
           'TEXT("CC Ric 2026-12-11: 照準 v5 の大きさ = 画 256 × 256 に掛ける数（既定 0.175 = 1600 × 900 の画面で約 45 px・前の既定 = 0.35・画面の高さに合わせて伸び縮み）"));')
s = tp.ins_after(s, 'static FAutoConsoleVariableRef CVarXGearCCHud3Ring(', [
    '// 🔴 tune7（Ric 2026-12-11 17:21・17:30・docs/94 §2.14 の末尾）: HUD の直しの口（どれも前へ戻せる）',
    'static int32 GXGearCCHud3TeamFrame = 1;',
    'static FAutoConsoleVariableRef CVarXGearCCHud3TeamFrame(TEXT("xgear.CCHud3TeamFrame"), GXGearCCHud3TeamFrame, TEXT("CC Ric 2026-12-11: HUD3 の枠の色。1 = 既定 = 自チームの色（自チームが赤 = 赤の版の部品・赤の版が無い部品は青のまま）/ 0 = 前 = いつも青の絵"));',
    'static int32 GXGearCCHud3Hourglass = 0;',
    'static FAutoConsoleVariableRef CVarXGearCCHud3Hourglass(TEXT("xgear.CCHud3Hourglass"), GXGearCCHud3Hourglass, TEXT("CC Ric 2026-12-11: 制圧の棒の下の、終盤までの時計（砂時計 + 残り）。0 = 既定 = 出さない / 1 = 前 = 出す"));',
    'static int32 GXGearCCHud3Panel = 1;',
    'static FAutoConsoleVariableRef CVarXGearCCHud3Panel(TEXT("xgear.CCHud3Panel"), GXGearCCHud3Panel, TEXT("CC Ric 2026-12-11: 左下の自分のパネル。1 = 既定 = ひし形の受けを左へ寄せ、板を Q のスキルの手前の余白まで右へ伸ばし、HP と SHIELD の棒を伸ばす / 0 = 前の形"));',
    'static int32 GXGearCCHud3Fit = 1;',
    'static FAutoConsoleVariableRef CVarXGearCCHud3Fit(TEXT("xgear.CCHud3Fit"), GXGearCCHud3Fit, TEXT("CC Ric 2026-12-11: ひし形の受けの中の印（v5）の置き方。1 = 既定 = 印の形がひし形にちょうど収まる中心と大きさで置く（絵から測った数）/ 0 = 前 = 絵の中心で置く"));',
    'static int32 GXGearCCHudChibi = 15;',
    'static FAutoConsoleVariableRef CVarXGearCCHudChibi(TEXT("xgear.CCHudChibi"), GXGearCCHudChibi, TEXT("CC Ric 2026-12-11: デフォルメの機体の画（T_CC_HC_<役>・1 ロール 1 枚）を出す所のビット: 1 味方の列 / 2 自分のパネル / 4 キルログ / 8 味方の頭上の名札（既定 15 = 全部・0 = 全部 今のひし形の印）。画が無い役は今の印のまま"));',
    'static int32 GXGearCCHudChibiTest = 0;',
    'static FAutoConsoleVariableRef CVarXGearCCHudChibiTest(TEXT("xgear.CCHudChibiTest"), GXGearCCHudChibiTest, TEXT("CC 確かめ: 1 = デフォルメの画の代わりに試しの画（T_CC_HCT_<役> = 役の番号の数の白い丸・縁の市松）を出す = 受け口の位置と大きさを見る（既定 0）"));',
    'static int32 GXGearCCHud3Killer = 1;',
    'static FAutoConsoleVariableRef CVarXGearCCHud3Killer(TEXT("xgear.CCHud3Killer"), GXGearCCHud3Killer, TEXT("CC Ric 2026-12-11: 復帰の輪の印。1 = 既定 = 自分を倒した敵のロールの印（敵チームの色）を輪の上に離して出す・倒した相手が居ない時は出さない / 0 = 前 = 自分のロールの印を輪の上の端に重ねて出す"));',
])
s = tp.rep(s, 'int32 Hud3Ring() { return GXGearCCHud3Ring; }',
           'int32 Hud3Ring() { return GXGearCCHud3Ring; }' + NL
           + 'int32 Hud3TeamFrame() { return GXGearCCHud3TeamFrame; }' + NL
           + 'int32 Hud3Hourglass() { return GXGearCCHud3Hourglass; }' + NL
           + 'int32 Hud3Panel() { return GXGearCCHud3Panel; }' + NL
           + 'int32 Hud3Fit() { return GXGearCCHud3Fit; }' + NL
           + 'int32 HudChibi() { return GXGearCCHudChibi & 15; }' + NL
           + 'int32 HudChibiTest() { return GXGearCCHudChibiTest; }' + NL
           + 'int32 Hud3Killer() { return GXGearCCHud3Killer; }')
tp.save("XGearCCCfg.cpp", s)

s = tp.load("XGearCCCfg.h")
s = tp.rep(s, 'float HudXhair5();                  // xgear.CCHudXhair5（照準 v5 の大きさ = 画 256 に掛ける数・既定 0.35 = 1600 × 900 で約 90 px）',
           'float HudXhair5();                  // xgear.CCHudXhair5（照準 v5 の大きさ = 画 256 に掛ける数・既定 0.175 = 1600 × 900 で約 45 px〔tune7・前 = 0.35〕）')
s = tp.ins_after(s, 'int32 Hud3Ring();', [
    'int32 Hud3TeamFrame();              // xgear.CCHud3TeamFrame（1 = 枠の色 = 自チームの色 / 0 = いつも青の絵）',
    'int32 Hud3Hourglass();              // xgear.CCHud3Hourglass（0 = 終盤までの時計を出さない / 1 = 出す）',
    'int32 Hud3Panel();                  // xgear.CCHud3Panel（1 = 左下のパネルを右へ伸ばす / 0 = 前の形）',
    'int32 Hud3Fit();                    // xgear.CCHud3Fit（1 = 受けの中の印を、形がひし形に収まる中心と大きさで置く / 0 = 絵の中心）',
    'int32 HudChibi();                   // xgear.CCHudChibi（デフォルメの画を出す所のビット: 1 味方の列 / 2 自分のパネル / 4 キルログ / 8 名札）',
    'int32 HudChibiTest();               // xgear.CCHudChibiTest（1 = 試しの画）',
    'int32 Hud3Killer();                 // xgear.CCHud3Killer（1 = 復帰の輪の印 = 自分を倒した敵のロールの印 / 0 = 自分のロールの印）',
])
tp.save("XGearCCCfg.h", s)

# ════ HUD の欄 ════
s = tp.load("XGearCCHUD.h")
s = tp.ins_after(s, 'float LookRespawnTot = 0.f, LookH3LogT = -99.f;', [
    '// 🔴 tune7: スキルの列の Q の枠の左の端と枠どうしのすき間（前のフレームに置いた所 = 自分のパネルの右の端を決める）・自分を倒した相手（キルログの行から 1 度だけ控える = 新しく配る値は無い）',
    'float LookSkillX0 = -1.f, LookSkillGap = 0.f;',
    'float LookDeadT = -1.f, LookKillerDt = 99.f;',
    'int32 LookKillerTeam = -1, LookKillerRole = -1;',
    'FString LookKillerName;',
])
tp.save("XGearCCHUD.h", s)

# ════ 描き ════
s = tp.load("XGearCCHUDLook.cpp")
# --- 早い所の手: 赤の枠の旗・3 つに割る絵・デフォルメの画 ---
s = tp.ins_before(s, '// ════ 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2）: ガラスの板の部品を描く手 ════', [
    '// ════ 🔴 tune7（Ric 2026-12-11 17:21・docs/94 §2.14 の末尾）: HUD3 の直しの手 ════',
    'bool GH3Red = false;            // このフレームは枠を赤の版で描く（自チームが赤で描かれる・xgear.CCHud3TeamFrame 1）= LookFrameBegin が決める',
    'int32 GH3ChibiN[4] = { 0, 0, 0, 0 };   // 記録: デフォルメの画を描いた数（味方の列・自分のパネル・キルログ・名札）',
    'int32 GH3KillerN = 0;           // 記録: 復帰の輪に「倒した敵の印」を描いたフレーム',
    '// 赤の版が在る枠（hud3/parts_red/ のうちゲームが描く物）。在る名前だけを探す = 「部品が無い」の行を出さない',
    'const TCHAR* H3RedId(const TCHAR* Id)',
    '{',
    T + 'static const TCHAR* Pairs[][2] = { { TEXT("H3_ally_row"), TEXT("H3_ally_row_red") }, { TEXT("H3_killlog_row"), TEXT("H3_killlog_row_red") }, { TEXT("H3_player_panel"), TEXT("H3_player_panel_red") },',
    T + '                                     { TEXT("H3_player_panel2"), TEXT("H3_player_panel2_red") }, { TEXT("H3_respawn_socket"), TEXT("H3_respawn_socket_red") } };',
    T + 'if (!GH3Red) { return Id; }',
    T + 'for (const auto& Pr : Pairs) { if (FCString::Strcmp(Id, Pr[0]) == 0) { return HasPart(Pr[1]) ? Pr[1] : Id; } }',
    T + 'return Id;',
    '}',
    '// 横に 3 つに割って真ん中だけ伸ばす絵: 左の端 CapL・右の端 CapR（絵の画素）は伸ばさない = 角の切り欠きを保つ。Hd = 描く高さ（倍率 = Hd ÷ 絵の高さ）',
    'void LTex3(float X, float Y, float Wd, float Hd, const TCHAR* Id, float CapL, float CapR, const FLinearColor& Tint = FLinearColor::White, bool bOver = false)',
    '{',
    T + 'const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(Id));',
    T + 'if (!GL || !Tx || Wd <= 0.f || Hd <= 0.f) { return; }',
    T + 'const float Tw = float(FMath::Max(1, Tx->GetSizeX()));',
    T + 'FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Style = 3; P.Axis = 0; P.Tex = FName(Id); P.Tint = Tint;',
    T + 'P.Margin = FVector4f(CapL / Tw, 0.f, CapR / Tw, 0.f);',
    T + '(bOver ? GL->Over : GL->Plates).Add(P);',
    '}',
    '// デフォルメの機体の画（1 ロール 1 枚・256 × 256・ひし形に切り出し済み）。Place = 場所のビット（1 味方の列 / 2 自分のパネル / 4 キルログ / 8 味方の頭上の名札）。',
    '//   返り = 部品の名前・nullptr = その場所は口で切ってある か その役の画が無い（呼ぶ側は今のひし形の印を出す）。画の数が 0 の組は探さない',
    'const TCHAR* H3ChibiId(int32 Role, int32 Place)',
    '{',
    T + 'static const TCHAR* Real[5] = { TEXT("HC_assault"), TEXT("HC_defender"), TEXT("HC_support"), TEXT("HC_operator"), TEXT("HC_jammer") };',
    T + 'static const TCHAR* Test[5] = { TEXT("HCT_assault"), TEXT("HCT_defender"), TEXT("HCT_support"), TEXT("HCT_operator"), TEXT("HCT_jammer") };',
    T + 'if ((XGearCCCfg::HudChibi() & Place) == 0 || Role < 0) { return nullptr; }',
    T + 'const int32 Ri = FMath::Clamp(Role, 0, 4), NReal = XGearCCHudPartsGen::HudChibi_N, NTest = XGearCCHudPartsGen::HudChibiTest_N;',
    T + 'if (XGearCCCfg::HudChibiTest() != 0 && NTest > 0 && HasPart(Test[Ri])) { return Test[Ri]; }',
    T + 'if (NReal > 0 && HasPart(Real[Ri])) { return Real[Ri]; }',
    T + 'return nullptr;',
    '}',
    '// デフォルメの画を置く: 中心・ひし形の半分の対角 R（画の頂点が (±R, 0)・(0, ±R) に来る）',
    'void H3ChibiAt(const TCHAR* Id, float Cx, float Cy, float R, float Alpha, float Bright = 1.f, bool bOver = false)',
    '{',
    T + 'if (R > 0.5f) { LTex(Cx - R, Cy - R, R * 2.f, R * 2.f, Id, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver); }',
    '}',
])
# --- フレームの頭: 赤の枠の旗 ---
s = tp.ins_after(s, 'XGearCCCfg::SetHud3Live(G6 && XGearCCCfg::Hud3() != 0 && H3Parts == 1', [
    'GH3Red = XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3TeamFrame() != 0 && Pm && !XGearCCCfg::TeamIsBlue(Pm->Team, Pm->Team);   // 🔴 tune7: 枠の色 = 自チームの色',
])
# --- スキルの列: Q の枠の左の端を控える ---
s = tp.ins_after(s, 'const float Xc0 = G5 ? (bAlt5 ? W * 0.331f : W * 0.340f) + float(k) * Pitch : W * 0.5f + (float(k) - 0.5f * float(NSl - 1)) * Pitch;', [
    'if (k == 0) { LookSkillX0 = Xc0 - S * 0.5f; LookSkillGap = Pitch - S; }   // 🔴 tune7: 自分のパネルの右の端を決める（次のフレームが読む）',
])
# --- 名札: 味方の頭上 = デフォルメの画 + チームの色の小さなひし形の枠 ---
s = tp.rep(s, T + 'if (GXGearCCHudAllyMark != 0 && MarkTeam >= 0 && XGearCCHudMarkAt(HudMarkPart(MarkTeam, XGearCCCfg::LocalTeam(GetWorld()), Ri), X0 + Es * 0.5f, Cy, Es * 1.30f, Col.A)) { ++GXGearCCHudAllyN[1]; }',
           T + '// 🔴 tune7（Ric 2026-12-11 17:30）: 味方の頭上の名札 = デフォルメの機体の画 + チームの色の小さなひし形の枠（画が無い・xgear.CCHudChibi のビット 8 を切った = 下の今の印）' + NL
           + T + 'const TCHAR* ChbT = (XGearCCCfg::Hud3Live() && MarkTeam >= 0) ? H3ChibiId(Ri, 8) : nullptr;' + NL
           + T + 'if (ChbT) { H3ChibiAt(ChbT, X0 + Es * 0.5f, Cy, Es * 0.60f, Col.A); GlyphDiamond(X0 + Es * 0.5f, Cy, Es * 0.68f, Col, FMath::Max(1.5f, H * 0.0018f)); ++GH3ChibiN[3]; }' + NL
           + T + 'else if (GXGearCCHudAllyMark != 0 && MarkTeam >= 0 && XGearCCHudMarkAt(HudMarkPart(MarkTeam, XGearCCCfg::LocalTeam(GetWorld()), Ri), X0 + Es * 0.5f, Cy, Es * 1.30f, Col.A)) { ++GXGearCCHudAllyN[1]; }')
# --- H3Part: 赤の版 ---
s = tp.rep(s, T + T + 'const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(Id));' + NL + T + T + 'if (!Tx || S <= 0.f) { return; }' + NL + T + T + 'const float Wd = float(Tx->GetSizeX()) * S, Hd = float(Tx->GetSizeY()) * S;',
           T + T + 'const TCHAR* Fr = H3RedId(Id);   // 🔴 tune7: 枠の色 = 自チームの色（赤の版が在る枠だけ・暗い板は同じ物）' + NL
           + T + T + 'const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(Fr));' + NL + T + T + 'if (!Tx || S <= 0.f) { return; }' + NL + T + T + 'const float Wd = float(Tx->GetSizeX()) * S, Hd = float(Tx->GetSizeY()) * S;')
s = tp.rep(s, T + T + 'LTex(X, Y, Wd, Hd, Id, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver);' + NL + T + '}',
           T + T + 'LTex(X, Y, Wd, Hd, Fr, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver);' + NL + T + '}')
# --- 印を受けに当てはめる手（H3Mark の後）---
s = tp.ins_before(s, 'const FLinearColor H3Ice(0.86f, 0.93f, 1.f, 1.f);      // 字の色（名前・見出し）', [
    '// 🔴 tune7（Ric「左下のアイコンがずれている」）: v5 の印は逆三角の宝石の形 = 絵の中心で置くと、ひし形の受けの中で上へ寄って見える。',
    '//   → 印の形がちょうど収まるひし形の中心と半径（生成物 H5M_Fit = 絵から測った数）を、受けの中心と内側の半径 R に合わせて置く。v5 の絵でない時 = false（呼ぶ側が前の置き方で描く）',
    'bool H3MarkFit(int32 Team, int32 Mine, int32 Role, float Cx, float Cy, float R, float Alpha, bool bOver = false)',
    '{',
    T + 'if (XGearCCCfg::Hud3Fit() == 0 || R <= 0.5f || Role < 0) { return false; }',
    T + 'const FName Part = AXGearCCHUD::HudMarkPart(Team, Mine, Role);',
    T + 'if (Part.IsNone() || !Part.ToString().StartsWith(TEXT("H5M_"))) { return false; }',
    T + 'const float* F = XGearCCHudPartsGen::H5M_Fit[XGearCCCfg::TeamIsBlue(Team, Mine) ? 0 : 1][FMath::Clamp(Role, 0, 4)];',
    T + 'const float Sc = R / FMath::Max(1.f, F[2]);   // 絵の 1 画素 = Sc 画素',
    T + 'LTex(Cx - F[0] * Sc, Cy - F[1] * Sc, 256.f * Sc, 256.f * Sc, *Part.ToString(), FLinearColor(1.f, 1.f, 1.f, Alpha), 0.f, bOver);',
    T + 'return true;',
    '}',
])
# --- 上の中央: 砂時計 ---
s = tp.rep(s, T + '// ④ 終盤までの時計（砂時計 + 残り）= 棒の下（前と同じ知らせ・板を作らない）。帯が出ている間は出さない' + NL + T + 'if (!bLookBannerOn)',
           T + '// ④ 終盤までの時計（砂時計 + 残り）= 棒の下。🔴 tune7（Ric 2026-12-11 16:45「砂時計は外す」）: 既定は出さない（xgear.CCHud3Hourglass 1 = 前 = 出す）。帯が出ている間は出さない' + NL
           + T + 'if (!bLookBannerOn && XGearCCCfg::Hud3Hourglass() != 0)')
s = tp.rep(s, 'TEXT("[CC-HUD3] HUD の全刷新で描いた（xgear.CCHud3 %d・暗い板 %.2f・書体の組 %d・暗闇の中の明るさ × %.2f〔暗闇の重み %.2f〕）: 画面 %.0f × %.0f・単位 U %.3f・自チーム = %s（得点の板 = %s）・復帰待ち %d"),',
           'TEXT("[CC-HUD3] HUD の全刷新で描いた（xgear.CCHud3 %d・暗い板 %.2f・書体の組 %d・暗闇の中の明るさ × %.2f〔暗闇の重み %.2f〕）: 画面 %.0f × %.0f・単位 U %.3f・自チーム = %s（得点の板 = %s）・復帰待ち %d ｜ tune7: 枠 = %s（口 %d）・砂時計 %d・照準 × %.3f・パネル %d（右の線 %.0f px）・当てはめ %d・デフォルメ（口 %d・試し %d・画 %d）この 10 秒に描いた数 列 %d / パネル %d / キルログ %d / 名札 %d・倒した敵の印（口 %d）%d フレーム"),')
s = tp.rep(s, T + T + '       bMineBlue ? TEXT("青") : TEXT("赤"), bMineBlue ? TEXT("そのまま") : TEXT("鏡の絵"), Me->bDead ? 1 : 0);',
           T + T + '       bMineBlue ? TEXT("青") : TEXT("赤"), bMineBlue ? TEXT("そのまま") : TEXT("鏡の絵"), Me->bDead ? 1 : 0,' + NL
           + T + T + '       GH3Red ? TEXT("赤の版") : TEXT("青の版"), XGearCCCfg::Hud3TeamFrame(), XGearCCCfg::Hud3Hourglass(), XGearCCCfg::HudXhair5(), XGearCCCfg::Hud3Panel(), LookPanelRightPx, XGearCCCfg::Hud3Fit(),' + NL
           + T + T + '       XGearCCCfg::HudChibi(), XGearCCCfg::HudChibiTest(), int32(XGearCCHudPartsGen::HudChibi_N), GH3ChibiN[0], GH3ChibiN[1], GH3ChibiN[2], GH3ChibiN[3], XGearCCCfg::Hud3Killer(), GH3KillerN);' + NL
           + T + T + 'GH3ChibiN[0] = GH3ChibiN[1] = GH3ChibiN[2] = GH3ChibiN[3] = 0; GH3KillerN = 0;')
# --- 味方の列 ---
s = tp.rep(s, T + T + 'const float Mx = X0 + 66.f * Sa, My = Y0 + 65.f * Sa;' + NL
           + T + T + 'if (H3Mark(HudMarkPart(A->Team, Mine, Ri), Mx, My, 40.f * U, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }',
           T + T + '// 🔴 tune7: 受けの中 = デフォルメの画（在れば・ビット 1）/ v5 の印を受けに当てはめる（xgear.CCHud3Fit 1）/ 前の置き方' + NL
           + T + T + 'const bool bFitA = XGearCCCfg::Hud3Fit() != 0;' + NL
           + T + T + 'const float* SkA = XGearCCHudPartsGen::H3_AR_Sock;' + NL
           + T + T + 'const float Mx = X0 + (bFitA ? SkA[0] : 66.f) * Sa, My = Y0 + (bFitA ? SkA[1] : 65.f) * Sa, Mr = SkA[2] * Sa;' + NL
           + T + T + 'const TCHAR* ChbA = H3ChibiId(Ri, 1);' + NL
           + T + T + 'if (ChbA) { H3ChibiAt(ChbA, Mx, My, Mr - 2.f * Sa, A->bDead ? 0.50f : 1.f, A->bDead ? 0.60f : 1.f); ++GH3ChibiN[0]; }' + NL
           + T + T + 'else if (H3MarkFit(A->Team, Mine, Ri, Mx, My, (Mr - 3.f * Sa) * 0.92f, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }' + NL
           + T + T + 'else if (H3Mark(HudMarkPart(A->Team, Mine, Ri), Mx, My, 40.f * U, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }')
# --- キルログ ---
s = tp.rep(s, T + T + T + 'if (Tm >= 0 && Ro >= 0 && H3Mark(HudMarkPart(Tm, Mine, Ro), Xc, Cy, 22.f * U, Al1)) { ++GXGearCCHudP2N[1]; return; }',
           T + T + T + '// 🔴 tune7: デフォルメの画（在れば・ビット 4）+ そのチームの色の小さなひし形の枠' + NL
           + T + T + T + 'const TCHAR* ChbK = (Tm >= 0 && Ro >= 0) ? H3ChibiId(Ro, 4) : nullptr;' + NL
           + T + T + T + 'if (ChbK) { const FLinearColor Ck = XGearCCCfg::TeamColor(Tm, Mine); H3ChibiAt(ChbK, Xc, Cy, 11.f * U, Al1); GlyphDiamond(Xc, Cy, 12.5f * U, FLinearColor(Ck.R, Ck.G, Ck.B, Al1), FMath::Max(1.5f, 1.6f * U)); ++GH3ChibiN[2]; return; }' + NL
           + T + T + T + 'if (Tm >= 0 && Ro >= 0 && H3Mark(HudMarkPart(Tm, Mine, Ro), Xc, Cy, 22.f * U, Al1)) { ++GXGearCCHudP2N[1]; return; }')
# --- 自分のパネル ---
a0 = s.index(T + 'if (!bDead) { LookRespawnTot = 0.f; }')
a1 = s.index(T + 'const FLinearColor HpC = K > 0.5f ? FLinearColor(0.30f, 0.95f, 0.62f, 0.96f)')
assert a0 < a1
SELF = [
    'if (!bDead) { LookRespawnTot = 0.f; LookDeadT = -1.f; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }',
    'const float Al1 = bDead ? 0.50f : 1.f;',
    'const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);',
    'const float Sp = 1.05f * U, X0 = -1.f * U, Y0 = 691.f * U;',
    '// 🔴 tune7（Ric 2026-12-11 17:21）: 新しい形（xgear.CCHud3Panel 1）= ひし形の受けを左へ寄せた絵（T_CC_H3_player_panel2）を 3 つに割り、真ん中だけ伸ばして、',
    '//   板の右の線を「Q のスキルの枠の左の端 − 枠どうしのすき間」まで伸ばす（角の切り欠き = 左右の端は伸ばさない）。空いた分 HP と SHIELD の棒を伸ばす。0 = 前の形',
    'const float* Frm = XGearCCHudPartsGen::H3_PP_Frame;',
    'const bool bWide = XGearCCCfg::Hud3Panel() != 0 && XGearCCHudPartsGen::H3_PP2_N > 0 && HasPart(TEXT("H3_player_panel2"));',
    'const bool bFitS = XGearCCCfg::Hud3Fit() != 0;',
    'float PanelW = 395.f * Sp;',
    'if (bWide)',
    '{',
    T + 'const bool bAlt5 = G && (G->Rule5t & 1) != 0;',
    T + 'const float Xq = LookSkillX0 > 0.f ? LookSkillX0 : (bAlt5 ? W * 0.331f : W * 0.340f) - H * 0.040f;        // スキルの列が前のフレームに置いた所（まだ無い = 同じ式）',
    T + 'const float Gq = LookSkillGap > 0.f ? LookSkillGap : W * (bAlt5 ? 0.058f : 0.078f) - H * 0.080f;',
    T + 'const float XrLine = FMath::Max(X0 + Frm[2] * Sp, Xq - Gq);   // 伸ばすだけ（狭い画面で縮めない）',
    T + 'PanelW = (XrLine - X0) + (395.f - Frm[2]) * Sp;',
    T + 'const float Ba = XGearCCCfg::Hud3Back();',
    T + 'if (Ba > 0.01f && HasPart(TEXT("H3_player_panel_back"))) { LTex3(X0, Y0, PanelW, 194.f * Sp, TEXT("H3_player_panel_back"), 190.f, 65.f, FLinearColor(1.f, 1.f, 1.f, Ba)); }',
    T + 'LTex3(X0, Y0, PanelW, 194.f * Sp, H3RedId(TEXT("H3_player_panel2")), 190.f, 65.f, FLinearColor(Al1, Al1, Al1, 1.f));   // 倒れている間 = 枠の色だけ暗く（暗い板はそのまま）',
    '}',
    'else { H3Part(TEXT("H3_player_panel"), X0, Y0, Sp, 1.f, false, Al1); }',
    'const float XrLine = X0 + PanelW - (395.f - Frm[2]) * Sp;',
    'LookPanelRightPx = XrLine;',
    'const float* SkS = bWide ? XGearCCHudPartsGen::H3_PP2_Sock : XGearCCHudPartsGen::H3_PP_Sock;',
    'const float Mx = X0 + ((bWide || bFitS) ? SkS[0] : 107.f) * Sp, My = Y0 + ((bWide || bFitS) ? SkS[1] : 95.f) * Sp, Mr = SkS[2] * Sp;',
    'const TCHAR* ChbS = H3ChibiId(Ri, 2);',
    'if (ChbS) { H3ChibiAt(ChbS, Mx, My, Mr - 2.5f * Sp, bDead ? 0.50f : 1.f, bDead ? 0.60f : 1.f); ++GH3ChibiN[1]; }   // 🔴 tune7: デフォルメの画（在れば・ビット 2）= 受けの枠の内側に頂点が付く',
    'else if (H3MarkFit(Mine, Mine, Ri, Mx, My, (Mr - 3.f * Sp) * 0.92f, bDead ? 0.45f : 1.f)) { ++GXGearCCHudP2N[0]; }',
    'else if (H3Mark(HudMarkPart(Mine, Mine, Ri), Mx, My, 84.f * U, bDead ? 0.45f : 1.f)) { ++GXGearCCHudP2N[0]; }',
    'else if (HasPart(RoleEmblem(Ri))) { LIcon(Mx, My, 70.f * U, RoleEmblem(Ri), CM, 0.30f, bDead ? 0.5f : 1.2f); }',
    'const float K = bDead ? 0.f : FMath::Clamp(Me->HP / FMath::Max(1.f, Me->MaxHP), 0.f, 1.f);',
    'LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);',
    '// 棒: 新しい形 = 受けの右の頂点の少し右から、板の右の線の手前まで（太さは前のまま = 長さだけ伸ばす・棒の受け bar_track も 3 つに割って伸ばす）',
    'const float Lx = bWide ? Mx + Mr + 22.f * Sp : X0 + 172.f * Sp, Rx = bWide ? XrLine - 16.f * Sp : X0 + 352.f * Sp, St = bWide ? (180.f * Sp / 294.f) : (Rx - Lx) / 294.f;',
    'if (bWide) { const float Xd = Mx + Mr + 10.f * Sp; LLine(Canvas, Xd, Y0 + (Frm[1] + 26.f) * Sp, Xd, Y0 + (Frm[3] - 26.f) * Sp, FLinearColor(0.80f, 0.90f, 1.f, 0.34f * Al1), FMath::Max(1.f, 1.2f * U)); }   // 受けと棒の間の細い仕切り（完成の画）',
    'const FLinearColor Lab = bDead ? FLinearColor(0.55f, 0.60f, 0.68f, 1.f) : H3Sub, Num = bDead ? FLinearColor(0.62f, 0.66f, 0.74f, 1.f) : (K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f));',
    'auto Row = [&](float Yt, float Yb, const TCHAR* Label, const FString& S1, const FString& S2, float Kf, float Kg, const FLinearColor& Fc)',
    '{',
    T + 'H3Text(Canvas, Lx + 6.f * U, Yt, Label, Lab, 17.f * U, 0);',
    T + 'const float W2 = S2.IsEmpty() ? 0.f : H3TextW(Canvas, S2, 16.f * U);',
    T + 'if (!S2.IsEmpty()) { H3Text(Canvas, Rx, Yt + 1.f * U, S2, FLinearColor(Lab.R, Lab.G, Lab.B, 0.95f), 16.f * U, 2); }',
    T + 'H3Text(Canvas, Rx - W2, Yt - 1.f * U, S1, Num, 21.f * U, 2);',
    T + 'const float Tx = Lx - 22.f * St, Ty = Yb - 28.f * St, Tw = (Rx - Lx) + 43.f * St;   // 棒の受けの絵 337 × 55 = 中身の溝 27〜303（前の形: Rx − Lx = 294 × St → 幅 337 × St = 前と同じ）',
    T + 'if (bWide) { LTex3(Tx, Ty, Tw, 55.f * St, TEXT("H3_bar_track"), 48.f, 48.f, FLinearColor(Al1, Al1, Al1, 1.f)); }',
    T + 'else { LTex(Tx, Ty, 337.f * St, 55.f * St, TEXT("H3_bar_track"), FLinearColor(Al1, Al1, Al1, 1.f)); }',
    T + 'const float Fx = Tx + 27.f * St, Fw = bWide ? Tw - 61.f * St : 276.f * St, Fy = Ty + 22.f * St, Fh = 13.f * St, Sl = 7.6f * St;',
    T + 'if (Kg > Kf) { H3Bar(Canvas, Fx, Fy, Fw * Kg, Fh, Sl, FLinearColor(1.f, 1.f, 1.f, 0.30f)); }',
    T + 'H3Bar(Canvas, Fx, Fy, Fw * Kf, Fh, Sl, Fc);',
    '};',
]
s = s[:a0] + NL.join(T + x for x in SELF) + NL + s[a1:]
# --- 復帰の輪の印 ---
b0 = s.index(T + '{' + NL + T + T + 'const float Ss = 0.85f * U, Sy = Cy - Rr;')
b1 = s.index(T + '{' + NL + T + T + 'FBigNum Bn;' + NL + T + T + 'if (bKnown) { H3Text(Canvas, Cx, Cy - 22.f * U')
assert b0 < b1
RESP = [
    'if (XGearCCCfg::Hud3Killer() != 0)',
    '{',
    T + '// 🔴 tune7（Ric 2026-12-11 17:30「自機アイコンではなく撃破された敵機体の新アイコンにすること」「表示をもう少し上にする（被らない）」）:',
    T + '//   自分を倒した敵のロールの印（敵チームの色の v5 の印）を、輪の上に離して出す。倒した相手が居ない（落下など）・味方 = 出さない。',
    T + '//   出どころ = キルログと同じ GameState の KillFeed（新しく配る値は無い）。倒された時刻にいちばん近い「倒されたのが自分の名前」の行を、倒されてから 1.5 秒の間だけ探して控える',
    T + '//   = 行が 1 フレーム遅れて届いても拾う・復帰待ちが行の寿命より長くても消えない・後から来た同じ名前の行（自分の分身）に替わらない',
    T + 'const float NowK = G->Now();',
    T + 'if (LookDeadT < 0.f) { LookDeadT = NowK; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }',
    T + 'if (NowK - LookDeadT <= 1.5f)',
    T + '{',
    T + T + 'for (int32 i = G->KillFeed.Num() - 1; i >= 0; --i)',
    T + T + '{',
    T + T + T + 'const FXGearCCKillRow& Kr = G->KillFeed[i];',
    T + T + T + 'const float Dk = FMath::Abs(Kr.Time - LookDeadT);',
    T + T + T + 'if (Kr.Victim == Me->NameTag && Dk <= 1.5f && Dk < LookKillerDt) { LookKillerDt = Dk; LookKillerName = Kr.Killer; LookKillerTeam = Kr.Killer.IsEmpty() ? -1 : int32(Kr.KillerTeam); LookKillerRole = -1; }',
    T + T + '}',
    T + T + 'if (LookKillerRole < 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine)',
    T + T + '{',
    T + T + T + 'for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == LookKillerName && int32(It->Team) == LookKillerTeam) { LookKillerRole = int32(It->RoleIdx); break; } }',
    T + T + '}',
    T + '}',
    T + 'if (LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine)',
    T + '{',
    T + T + 'const float* SkR = XGearCCHudPartsGen::H3_RS_Sock;',
    T + T + 'const float Ss = 0.85f * U, Sy = Cy - Rr - (SkR[2] + 14.f) * Ss - 8.f * U;   // 受けの下の頂点（にじみ込み）が、輪の外の縁から 8 U 離れる',
    T + T + 'H3Part(TEXT("H3_respawn_socket"), Cx - SkR[0] * Ss, Sy - SkR[1] * Ss, Ss, 1.f, true);',
    T + T + 'if (!H3MarkFit(LookKillerTeam, Mine, LookKillerRole, Cx, Sy, (SkR[2] - 3.f) * Ss * 0.92f, 1.f, true)) { H3Mark(HudMarkPart(LookKillerTeam, Mine, LookKillerRole), Cx, Sy, 58.f * U, 1.f, true); }',
    T + T + '++GH3KillerN;',
    T + '}',
    '}',
    'else',
    '{',
    T + 'const float Ss = 0.85f * U, Sy = Cy - Rr;',
    T + 'H3Part(TEXT("H3_respawn_socket"), Cx - 70.7f * Ss, Sy - 69.2f * Ss, Ss, 1.f, true);',
    T + 'const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);',
    T + 'if (!H3Mark(HudMarkPart(Mine, Mine, Ri), Cx, Sy, 58.f * U, 1.f, true) && HasPart(RoleEmblem(Ri))) { LIcon(Cx, Sy, 44.f * U, RoleEmblem(Ri), CM, 0.30f, 1.2f, 0.f, true); }',
    '}',
]
s = s[:b0] + NL.join(T + x for x in RESP) + NL + s[b1:]
assert s.count('const float Ss = 0.85f * U, Sy = Cy - Rr;') == 1
tp.save("XGearCCHUDLook.cpp", s)

s = tp.load("XGearCCHUD.h")
s = tp.ins_after(s, 'float LookSkillX0 = -1.f, LookSkillGap = 0.f;', ['float LookPanelRightPx = 0.f;   // 記録: 自分のパネルの板の右の線の位置（画素）'])
tp.save("XGearCCHUD.h", s)
tp.commit()
print("a2_hud ok")
