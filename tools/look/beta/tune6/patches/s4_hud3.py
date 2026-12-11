# -*- coding: utf-8 -*-
# tune6 段 4（Ric 2026-12-11・docs/94 §2.12〜§2.14）: HUD の全刷新（HUD3）と照準・印 v5 の C++。
#   口 xgear.CCHud3（1 = 既定 / 0 = 前の HUD 全体）・書体の組 8（Chakra Petch 斜体 = Ric の 4 本）・v5 の絵の切り替え・上 / 左 / 左下 / 復帰待ちの描き
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB

# ═════════ XGearCCCfg.h / .cpp ═════════
s = tp.load("XGearCCCfg.h")
s = tp.ins_after(s, "int32 HudFontSet();", [
    "// 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.14）: HUD の全刷新（HUD3）",
    "int32 Hud3();                       // xgear.CCHud3（1 = 既定 = 新しい HUD / 0 = 前の HUD 全体）",
    "float Hud3Back();                   // xgear.CCHud3Back（枠の下に敷く暗い板の不透明度・既定 0.60）",
    "float HudDarkDim();                 // xgear.CCHudDarkDim（終盤の暗闇の中で HUD の明るさに掛ける数・既定 1.0 = 変えない）",
    "float HudXhair5();                  // xgear.CCHudXhair5（照準 v5 の大きさ = 画 256 に掛ける数・既定 0.35 = 1600 × 900 で約 90 px）",
    "int32 Hud3Ring();                   // xgear.CCHud3Ring（復帰待ちの輪: 0 = 既定 = 復帰に向けて満ちる / 1 = 残りが減る）",
    "void SetHud3Live(bool bLive);       // このフレームは HUD3 で描く（HUD がフレームの頭で置く）",
    "bool Hud3Live();",
])
tp.save("XGearCCCfg.h", s)

s = tp.load("XGearCCCfg.cpp")
s = tp.rep(s, "int32 HudFontSet() { return FMath::Clamp(GXGearCCHudFontSet, 0, 7); }", tp.NL.join([
    "// 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.14）: HUD の全刷新（HUD3）の口",
    "static int32 GXGearCCHud3 = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHud3(TEXT(\"xgear.CCHud3\"), GXGearCCHud3,",
    T + "TEXT(\"CC Ric 2026-12-11: 試合中の HUD。1 = 既定 = 全刷新（上の中央・味方の列・キルログ・自分のパネル・復帰待ちの輪 = HUD3 の部品 / 照準と印 = v5 / 字 = Chakra Petch 斜体）/ 0 = 前の HUD 全体\"));",
    "static float GXGearCCHud3Back = 0.60f;",
    "static FAutoConsoleVariableRef CVarXGearCCHud3Back(TEXT(\"xgear.CCHud3Back\"), GXGearCCHud3Back, TEXT(\"CC Ric 2026-12-11: HUD3 の枠の下に敷く暗い板の不透明度（既定 0.60・0 = 敷かない・1 = 濃い）\"));",
    "static float GXGearCCHudDarkDim = 1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCHudDarkDim(TEXT(\"xgear.CCHudDarkDim\"), GXGearCCHudDarkDim,",
    T + "TEXT(\"CC Ric 2026-12-11: 終盤の暗闇の中で HUD（一覧で描く板・字・線）の明るさに掛ける数（既定 1.0 = 変えない・例 0.7。照準と敵の印は下げない）\"));",
    "static float GXGearCCHudXhair5 = 0.35f;",
    "static FAutoConsoleVariableRef CVarXGearCCHudXhair5(TEXT(\"xgear.CCHudXhair5\"), GXGearCCHudXhair5, TEXT(\"CC Ric 2026-12-11: 照準 v5 の大きさ = 画 256 × 256 に掛ける数（既定 0.35 = 1600 × 900 の画面で約 90 px・画面の高さに合わせて伸び縮み）\"));",
    "static int32 GXGearCCHud3Ring = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCHud3Ring(TEXT(\"xgear.CCHud3Ring\"), GXGearCCHud3Ring, TEXT(\"CC Ric 2026-12-11: 復帰待ちの輪。0 = 既定 = 復帰に向けて上から時計回りに満ちる / 1 = 残りの分だけ光る（減っていく）\"));",
    "static bool GXGearCCHud3Live = false;",
    "int32 Hud3() { return GXGearCCHud3; }",
    "float Hud3Back() { return FMath::Clamp(GXGearCCHud3Back, 0.f, 1.f); }",
    "float HudDarkDim() { return FMath::Clamp(GXGearCCHudDarkDim, 0.2f, 1.f); }",
    "float HudXhair5() { return FMath::Clamp(GXGearCCHudXhair5, 0.10f, 1.50f); }",
    "int32 Hud3Ring() { return GXGearCCHud3Ring; }",
    "void SetHud3Live(bool bLive) { GXGearCCHud3Live = bLive; }",
    "bool Hud3Live() { return GXGearCCHud3Live; }",
    "// 書体の組: HUD3 で描くフレームは、口が既定（7）のままなら組 8（Chakra Petch 斜体）。口を 7 以外にしていればその組",
    "int32 HudFontSet() { const int32 S = FMath::Clamp(GXGearCCHudFontSet, 0, 8); return (GXGearCCHud3Live && S == 7) ? 8 : S; }",
]))
s = tp.rep(s, T + "Set = FMath::Clamp(Set, 0, 7);" + tp.NL + T + "Face = FMath::Clamp(Face, 0, 3);" + tp.NL + T + "if (Set == 7) { return Face == 3 ? Dy[4][2] : Dy[5][Face]; }",
           T + "Set = FMath::Clamp(Set, 0, 8);" + tp.NL + T + "Face = FMath::Clamp(Face, 0, 3);" + tp.NL + T + "if (Set == 8) { return Dy[2][FMath::Min(Face, 2)]; }   // 組 8 = Chakra Petch（組 2 と同じ書体の線）"
           + tp.NL + T + "if (Set == 7) { return Face == 3 ? Dy[4][2] : Dy[5][Face]; }")
s = tp.rep(s, T + "Set = FMath::Clamp(Set, 0, 7);" + tp.NL + T + "Face = FMath::Clamp(Face, 0, 3);" + tp.NL + T + "// 🔴 Ric 2026-11-25（docs/78 §5z）: 組 7",
           T + "Set = FMath::Clamp(Set, 0, 8);" + tp.NL + T + "Face = FMath::Clamp(Face, 0, 3);" + tp.NL + T + "// 🔴 Ric 2026-11-25（docs/78 §5z）: 組 7")
s = tp.rep(s, "static UFont* GSet[7][3] = {};", "static UFont* GSet[9][3] = {};")
s = tp.rep(s, "static bool bTried[7][3] = {};", "static bool bTried[9][3] = {};")
s = tp.rep(s, "static const TCHAR* Lat[7][3] = {", "static const TCHAR* Lat[9][3] = {")
s = tp.rep(s, "{ TEXT(\"TitilliumWeb-SemiBoldItalic.ttf\"), TEXT(\"TitilliumWeb-Light.ttf\"), TEXT(\"TitilliumWeb-BoldItalic.ttf\") } };",
           "{ TEXT(\"TitilliumWeb-SemiBoldItalic.ttf\"), TEXT(\"TitilliumWeb-Light.ttf\"), TEXT(\"TitilliumWeb-BoldItalic.ttf\") }, {},"
           + tp.NL + T + "                                  // 🔴 tune6 段 4（Ric 2026-12-11）: 組 8 = HUD3 = Chakra Petch 斜体（Ric の 4 本のうち 2 本・許諾 = SIL OFL 1.1 = docs/97）"
           + tp.NL + T + "                                  { TEXT(\"ChakraPetch-Italic-SemiBold.ttf\"), TEXT(\"ChakraPetch-Italic-SemiBold.ttf\"), TEXT(\"ChakraPetch-Italic-Bold.ttf\") } };")
s = tp.rep(s, "static const TCHAR* Jp[7][2] = {", "static const TCHAR* Jp[9][2] = {")
s = tp.rep(s, T + "                                 { TEXT(\"MPLUS1p-Medium.ttf\"), TEXT(\"MPLUS1p-Light.ttf\") } };",
           T + "                                 { TEXT(\"MPLUS1p-Medium.ttf\"), TEXT(\"MPLUS1p-Light.ttf\") }, {}, { TEXT(\"IBMPlexSansJP-Medium.ttf\"), TEXT(\"IBMPlexSansJP-Light.ttf\") } };")
tp.save("XGearCCCfg.cpp", s)

s = tp.load("XGearCCHudWidget.cpp")
s = tp.rep(s, "void UXGearCCHudWidget::SetFontSet(int32 Set) { GFontSet = FMath::Clamp(Set, 0, 7); }", "void UXGearCCHudWidget::SetFontSet(int32 Set) { GFontSet = FMath::Clamp(Set, 0, 8); }")
tp.save("XGearCCHudWidget.cpp", s)

# ═════════ XGearCCDark: 今の暗闇の重み（HUD が読む）═════════
s = tp.load("XGearCCDark.h")
s = tp.ins_after(s, "void ResetWorld();", [
    "// tune6 段 4: 今 画面に出ている暗闇の重み 0〜1（盤面の見えが毎フレーム置く・HUD の明るさの口 xgear.CCHudDarkDim が読む）",
    "void SetShown(float W);",
    "float Shown();",
])
tp.save("XGearCCDark.h", s)
s = tp.load("XGearCCDark.cpp")
s = tp.rep(s, "void XGearCCDark::ResetWorld()" + tp.NL + "{" + tp.NL + T + "bHeard = false;",
           "static float GXGearCCDarkShown = 0.f;" + tp.NL + "void XGearCCDark::SetShown(float W) { GXGearCCDarkShown = FMath::Clamp(W, 0.f, 1.f); }" + tp.NL + "float XGearCCDark::Shown() { return GXGearCCDarkShown; }"
           + tp.NL + "void XGearCCDark::ResetWorld()" + tp.NL + "{" + tp.NL + T + "GXGearCCDarkShown = 0.f;" + tp.NL + T + "bHeard = false;")
tp.save("XGearCCDark.cpp", s)
s = tp.load("XGearCCBoardView.cpp")
s = tp.rep(s, T + "DarkNow = D;" + tp.NL, T + "DarkNow = D;" + tp.NL + T + "XGearCCDark::SetShown(D);   // tune6 段 4: HUD の明るさの口が読む" + tp.NL)
tp.save("XGearCCBoardView.cpp", s)

# ═════════ XGearCCHUD.h ═════════
s = tp.load("XGearCCHUD.h")
s = tp.ins_after(s, "void DrawGlassSelf(class AXGearCCPawn* Me, const class AXGearCCGameState* G);", [
    "// 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.14）: HUD の全刷新（HUD3 の部品）= 上の中央・味方の列・キルログ・自分のパネル・復帰待ちの輪",
    "void DrawH3Top(class AXGearCCPawn* Me, const class AXGearCCGameState* G);",
    "void DrawH3Allies(class AXGearCCPawn* Me, const class AXGearCCGameState* G);",
    "int32 DrawH3Feed(class AXGearCCPawn* Me, const class AXGearCCGameState* G);",
    "void DrawH3Self(class AXGearCCPawn* Me, const class AXGearCCGameState* G);",
    "void DrawH3Respawn(class AXGearCCPawn* Me, const class AXGearCCGameState* G, float RemR);",
    "float LookRespawnTot = 0.f, LookH3LogT = -99.f;   // 復帰待ちの始めの残り秒（輪の満ち = 1 − 残り ÷ これ）・HUD3 の記録の時刻",
])
tp.save("XGearCCHUD.h", s)

# ═════════ XGearCCHUD.cpp: v5 の絵・照準の大きさ・中央の撃破の札 ═════════
s = tp.load("XGearCCHUD.cpp")
s = tp.rep(s, T + "static UTexture2D* Tex[3][2][5] = {};" + tp.NL + T + "static bool bTried[3][2][5] = {};" + tp.NL + T + "static bool bSaid = false;" + tp.NL
           + T + "static const TCHAR* const Pre[3] = { TEXT(\"HX\"), TEXT(\"HM\"), TEXT(\"HB\") };",
           T + "// 🔴 tune6 段 4a（Ric 2026-12-11）: HUD3 の間は v5 の絵（T_CC_H5X_ / H5M_ / H5B_）。前の HUD（xgear.CCHud3 0）・v5 が無い = v2 の絵" + tp.NL
           + T + "static UTexture2D* Tex[2][3][2][5] = {};" + tp.NL + T + "static bool bTried[2][3][2][5] = {};" + tp.NL + T + "static bool bSaid = false;" + tp.NL
           + T + "static const TCHAR* const PreV[2][3] = { { TEXT(\"HX\"), TEXT(\"HM\"), TEXT(\"HB\") }, { TEXT(\"H5X\"), TEXT(\"H5M\"), TEXT(\"H5B\") } };" + tp.NL
           + T + "const int32 V = XGearCCHudV5() ? 1 : 0;" + tp.NL + T + "const TCHAR* const* Pre = PreV[V];")
s = tp.rep(s, T + "if (!bTried[K][C][R])" + tp.NL + T + "{" + tp.NL + T + T + "bTried[K][C][R] = true;", T + "if (!bTried[V][K][C][R])" + tp.NL + T + "{" + tp.NL + T + T + "bTried[V][K][C][R] = true;")
s = tp.rep(s, T + T + "Tex[K][C][R] = UXGearCCHudWidget::PartTex(FName(*Nm));" + tp.NL + T + T + "if (!Tex[K][C][R] && !bSaid)", T + T + "Tex[V][K][C][R] = UXGearCCHudWidget::PartTex(FName(*Nm));" + tp.NL + T + T + "if (!Tex[V][K][C][R] && !bSaid)")
s = tp.rep(s, T + "}" + tp.NL + T + "return Tex[K][C][R];" + tp.NL + "}", T + "}" + tp.NL + T + "return Tex[V][K][C][R];" + tp.NL + "}")
s = tp.ins_before(s, "// 部品の絵（Kind 0 = 照準 HX / 1 = 敵の印 HM / 2 = 体力の棒 HB", [
    "// 🔴 tune6 段 4a（Ric 2026-12-11・docs/94 §2.14）: 照準と印 v5 を使うか = HUD3 で描くフレーム + v5 の絵が在る（1 回だけ調べる・資産は世界をまたいで同じ）",
    "static bool XGearCCHudV5()",
    "{",
    T + "static int32 Has = -1;",
    T + "if (Has < 0)",
    T + "{",
    T + T + "Has = (UXGearCCHudWidget::PartTex(FName(TEXT(\"H5X_blue_assault\"))) && UXGearCCHudWidget::PartTex(FName(TEXT(\"H5M_blue_assault\"))) && UXGearCCHudWidget::PartTex(FName(TEXT(\"H5B_blue\")))) ? 1 : 0;",
    T + T + "if (Has == 0) { UE_LOG(LogTemp, Error, TEXT(\"[CC-HUD] 🔴 照準と印 v5 の絵が無い（T_CC_H5X_ / H5M_ / H5B_ = tools/ue/25_import_cc_ui_parts.py が取り込む）→ v2 の絵で描く\")); }",
    T + "}",
    T + "return Has == 1 && XGearCCCfg::Hud3Live();",
    "}",
    "// 印の絵の箱・棒の芯の箱（板の画素）= 版ごとの測りの数",
    "static const float* XGearCCHudMBox(int32 Ci, int32 Ri) { return XGearCCHudV5() ? XGearCCHudPartsGen::H5M_Box[Ci][Ri] : XGearCCHudPartsGen::HM_Box[Ci][Ri]; }",
    "static const float* XGearCCHudBCore(int32 Ci) { return XGearCCHudV5() ? XGearCCHudPartsGen::H5B_Core[Ci] : XGearCCHudPartsGen::HB_Core[Ci]; }",
])
n1 = s.count("XGearCCHudPartsGen::HM_Box[MkCi][MkRi]")
n2 = s.count("XGearCCHudPartsGen::HB_Core[MkCi]")
assert n1 >= 2 and n2 >= 2, (n1, n2)
s = s.replace("XGearCCHudPartsGen::HM_Box[MkCi][MkRi]", "XGearCCHudMBox(MkCi, MkRi)").replace("XGearCCHudPartsGen::HB_Core[MkCi]", "XGearCCHudBCore(MkCi)")
assert s.count("HM_Box[") == 1 and s.count("HB_Core[") == 1, (s.count("HM_Box["), s.count("HB_Core["))
# 印の名前（自分のパネル・味方の列・キルログ・名札）
s = tp.rep(s, T + "const int32 C = XGearCCHudArtCol(Team, LocalTeam), R = FMath::Clamp(Role, 0, 4);" + tp.NL + T + "return XGearCCHudMatchTex(1, C, R) ? Nm[C][R] : NAME_None;",
           T + "static const FName Nm5[2][5] = {" + tp.NL
           + T + T + "{ FName(TEXT(\"H5M_blue_assault\")), FName(TEXT(\"H5M_blue_defender\")), FName(TEXT(\"H5M_blue_support\")), FName(TEXT(\"H5M_blue_operator\")), FName(TEXT(\"H5M_blue_jammer\")) }," + tp.NL
           + T + T + "{ FName(TEXT(\"H5M_red_assault\")), FName(TEXT(\"H5M_red_defender\")), FName(TEXT(\"H5M_red_support\")), FName(TEXT(\"H5M_red_operator\")), FName(TEXT(\"H5M_red_jammer\")) } };" + tp.NL
           + T + "const int32 C = XGearCCHudArtCol(Team, LocalTeam), R = FMath::Clamp(Role, 0, 4);" + tp.NL
           + T + "return XGearCCHudMatchTex(1, C, R) ? (XGearCCHudV5() ? Nm5[C][R] : Nm[C][R]) : NAME_None;")
# 照準の大きさ
s = tp.rep(s, "const float Sx = 2.f * FMath::RoundToFloat(H * 0.105f * FMath::Clamp(GXGearCCHudXhairK, 0.3f, 3.f) * 0.5f);",
           "// 🔴 tune6 段 4a: v5 = 画 256 × 256 の真ん中が狙う点・大きさ = 画 × xgear.CCHudXhair5（既定 0.35 = 1600 × 900 で約 90 px）。一辺は偶数の画素" + tp.NL
           + T * 4 + "const float Sx = XGearCCHudV5() ? 2.f * FMath::RoundToFloat(256.f * XGearCCCfg::HudXhair5() * (H / 900.f) * 0.5f) : 2.f * FMath::RoundToFloat(H * 0.105f * FMath::Clamp(GXGearCCHudXhairK, 0.3f, 3.f) * 0.5f);")
# 中央の撃破の札
s = tp.rep(s, "else if (LookIsGlass()) { LookKillPopAt(Cx, H * 0.722f, Kv, Kvt, Me->Team); }",
           "else if (LookIsGlass()) { if (!XGearCCCfg::Hud3Live()) { LookKillPopAt(Cx, H * 0.722f, Kv, Kvt, Me->Team); } }   // 🔴 tune6 段 4b: HUD3 = 中央の撃破の札は出さない（声と音は TickSounds = そのまま）/ 前の HUD =")
tp.save("XGearCCHUD.cpp", s)

# ═════════ XGearCCHUDLook.cpp ═════════
s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, "#include \"XGearCCHudWidget.h\"", "#include \"XGearCCHudWidget.h\"" + tp.NL + "#include \"XGearCCDark.h\"   // tune6 段 4: 暗闇の重み（HUD の明るさの口）", cnt=s.count("#include \"XGearCCHudWidget.h\""))
assert s.count("#include \"XGearCCDark.h\"") == 1
# フレームの頭: HUD3 で描くか
s = tp.rep(s, T + "UXGearCCHudWidget::SetFontSet(G4 ? XGearCCCfg::HudFontSet() : 0);", tp.NL.join([
    T + "{",
    T + T + "// 🔴 tune6 段 4（Ric 2026-12-11）: このフレームは HUD3 で描くか = 口 + 見え 6 + 部品が在る + 試合の中（役が決まっている・導線の画面でない・決着の前）",
    T + T + "const AXGearCCGameState* Gh = AXGearCCGameState::Get(GetWorld());",
    T + T + "const AXGearCCPawn* Pm = Cast<AXGearCCPawn>(GetOwningPawn());",
    T + T + "static int32 H3Parts = -1;",
    T + T + "if (H3Parts < 0 && G6) { H3Parts = (HasPart(TEXT(\"H3_score_plate\")) && HasPart(TEXT(\"H3_capture_bar\")) && HasPart(TEXT(\"H3_ally_row\")) && HasPart(TEXT(\"H3_player_panel\")) && HasPart(TEXT(\"H3_respawn_ring_track\"))) ? 1 : 0;",
    T + T + T + "if (H3Parts == 0) { UE_LOG(LogTemp, Error, TEXT(\"[CC-HUD3] 🔴 HUD3 の部品が無い（T_CC_H3_* = tools/ue/25_import_cc_ui_parts.py が取り込む）→ 前の HUD で描く\")); } }",
    T + T + "XGearCCCfg::SetHud3Live(G6 && XGearCCCfg::Hud3() != 0 && H3Parts == 1 && Gh && Gh->Phase != EXGearCCPhase::Ended && Pm && Pm->MaxHP > 0.f && !XGearCCFlow::IsMenu());",
    T + "}",
    T + "UXGearCCHudWidget::SetFontSet(G4 ? XGearCCCfg::HudFontSet() : 0);",
]))
# 一覧を渡す前: 暗闇の中の明るさの口
s = tp.ins_before(s, "if (HudW) { if (bOverlay && !bLookOverlayList) { HudW->ClearList(); } else { HudW->SetList(MoveTemp(HudList)); } }", [
    "{",
    T + "// 🔴 tune6 段 4b（Ric 2026-12-11）: 終盤の暗闇の中で HUD の明るさを下げる案（xgear.CCHudDarkDim・既定 1.0 = 変えない）= 板・字・線の色に掛ける。照準と敵の印（Canvas）は下げない",
    T + "const float Dk = FMath::Lerp(1.f, XGearCCCfg::HudDarkDim(), FMath::Clamp(XGearCCDark::Shown(), 0.f, 1.f));",
    T + "if (Dk < 0.999f)",
    T + "{",
    T + T + "auto Dm = [Dk](FLinearColor& C) { C.R *= Dk; C.G *= Dk; C.B *= Dk; };",
    T + T + "for (FXGearCCHudPlate& P : HudList.Plates) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }",
    T + T + "for (FXGearCCHudPlate& P : HudList.Over) { Dm(P.Tint); Dm(P.FillCol); Dm(P.EdgeCol); }",
    T + T + "for (FXGearCCHudText& Tx : HudList.Texts) { Dm(Tx.Col); }",
    T + T + "for (FXGearCCHudLine& Ln : HudList.Lines) { Dm(Ln.Col); }",
    T + T + "for (FXGearCCHudPoly& Po : HudList.Polys) { Dm(Po.Col); }",
    T + "}",
    "}",
])
# 振り分け
s = tp.rep(s, T + "if (G5) { DrawRefTop(Me, G); }     //", T + "if (XGearCCCfg::Hud3Live()) { DrawH3Top(Me, G); }   // 🔴 tune6 段 4b: HUD3 = 得点の板・コアの印・制圧の棒" + tp.NL + T + "else if (G5) { DrawRefTop(Me, G); }     //")
s = tp.rep(s, T + "if (G4) { DrawGlassAllies(Me, G); }", T + "if (XGearCCCfg::Hud3Live()) { DrawH3Allies(Me, G); }   // 🔴 tune6 段 4b" + tp.NL + T + "else if (G4) { DrawGlassAllies(Me, G); }")
s = tp.rep(s, T + "if (G5) { DrawGlassSelf(Me, G); }", T + "if (XGearCCCfg::Hud3Live()) { DrawH3Self(Me, G); }   // 🔴 tune6 段 4b: 自分のパネル = HP とエナジーシールドの棒だけ" + tp.NL + T + "else if (G5) { DrawGlassSelf(Me, G); }")
s = tp.rep(s, "int32 AXGearCCHUD::DrawGlassFeed(AXGearCCPawn* Me, const AXGearCCGameState* G)" + tp.NL + "{",
           "int32 AXGearCCHUD::DrawGlassFeed(AXGearCCPawn* Me, const AXGearCCGameState* G)" + tp.NL + "{" + tp.NL + T + "if (XGearCCCfg::Hud3Live()) { return DrawH3Feed(Me, G); }   // 🔴 tune6 段 4b")
s = tp.rep(s, T + T + "const FString Line2 = RemR > 0.05f ? FString::Printf(TEXT(\"復帰まで %.0f 秒 — 拠点から出る\"), FMath::CeilToFloat(RemR)) : FString(TEXT(\"復帰を待っている\"));" + tp.NL + T + T + "if (G4)",
           T + T + "const FString Line2 = RemR > 0.05f ? FString::Printf(TEXT(\"復帰まで %.0f 秒 — 拠点から出る\"), FMath::CeilToFloat(RemR)) : FString(TEXT(\"復帰を待っている\"));" + tp.NL
           + T + T + "if (XGearCCCfg::Hud3Live()) { DrawH3Respawn(Me, G, RemR); }   // 🔴 tune6 段 4b: 円のゲージ" + tp.NL + T + T + "else if (G4)")

BODY = r'''

// ═════════════════════════════════════════════════════════════════════
// 🔴 tune6 段 4b（Ric 2026-12-11・docs/94 §2.14・docs/78 §5z-31）: HUD の全刷新（HUD3）
//   部品 = assets/ui/core_conquest/hud3/（T_CC_H3_<名前>・枠の下に敷く暗い板 = T_CC_H3_<名前>_back）。字と棒の中身と輪の満ちはゲームが描く（絵に字は無い）。
//   寸法の単位 U = 画面の高さ ÷ 900（完成の画 1600 × 900 の 1 画素）。左の物は左の端から・真ん中の物は画面の中心から置く。
//   色 = 実際のチームの色（得点の板は自チームがいつも左 = 自チームが赤なら鏡の絵・コアの印と輪は青 / 赤 / 中立の絵）。枠の色は絵のまま（チームで変えない）。
//   作り直さない物 = スキルの列・右の丸・マップ（前の描きのまま）。口 xgear.CCHud3 0 = 前の HUD 全体。
// ═════════════════════════════════════════════════════════════════════
namespace
{
	// 枠の部品: 絵の左上 (X, Y)・絵の 1 画素 = S 画素。暗い板（在れば）を先に敷く
	void H3Part(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false)
	{
		const UTexture2D* Tx = UXGearCCHudWidget::PartTex(FName(Id));
		if (!Tx || S <= 0.f) { return; }
		const float Wd = float(Tx->GetSizeX()) * S, Hd = float(Tx->GetSizeY()) * S;
		const FString Bk = FString(Id).EndsWith(TEXT("_m")) ? FString(Id).LeftChop(2) + TEXT("_back_m") : FString(Id) + TEXT("_back");
		const float Ba = XGearCCCfg::Hud3Back();
		if (Ba > 0.01f && HasPart(*Bk)) { LTex(X, Y, Wd, Hd, *Bk, FLinearColor(1.f, 1.f, 1.f, Alpha * Ba), 0.f, bOver); }
		LTex(X, Y, Wd, Hd, Id, FLinearColor(1.f, 1.f, 1.f, Alpha), 0.f, bOver);
	}
	// 字: 縦の真ん中 Cy・em の画素 Px（字の下限 LookMinPx より小さくはならない）
	float H3Text(UCanvas* C, float X, float Cy, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0)
	{
		const float PxE = FMath::Max(Px, LookMinPx);
		return LText(C, XGearCCCfg::HudFont(), X, Cy - PxE * 0.63f, S, Col, Px / KPx, Align);
	}
	float H3TextW(UCanvas* C, const FString& S, float Px) { return LTextW(C, XGearCCCfg::HudFont(), S, Px / KPx); }
	// 斜めの棒の中身（平行四辺形）: 下の辺の左の端 X・上の端 Y・幅 Wd・高さ Hd・上の辺は右へ Sl ずれる。細い横の帯を重ねて描く
	void H3Bar(UCanvas* C, float X, float Y, float Wd, float Hd, float Sl, const FLinearColor& Col)
	{
		if (Wd <= 0.5f || Hd <= 0.5f) { return; }
		const int32 N = FMath::Clamp(FMath::CeilToInt(Hd / 2.f), 2, 10);
		for (int32 i = 0; i < N; ++i)
		{
			const float Tm = (float(i) + 0.5f) / float(N);
			LTile(C, X + Sl * (1.f - Tm), Y + Hd * float(i) / float(N), Wd, Hd / float(N) + 0.35f, Col);
		}
	}
	// 輪の弧（上から時計回りに Frac の分）= 折れ線 1 本（継ぎ目が出ない）
	void H3Arc(float Cx, float Cy, float R, float Frac, const FLinearColor& Col, float Th)
	{
		Frac = FMath::Clamp(Frac, 0.f, 1.f);
		if (!GL || Frac <= 0.002f) { return; }
		FXGearCCHudPoly Po; Po.Col = Col; Po.Th = Th;
		const int32 N = FMath::Max(3, FMath::CeilToInt(120.f * Frac));
		Po.Pts.Reserve(N + 1);
		for (int32 k = 0; k <= N; ++k) { const float A = -UE_HALF_PI + UE_TWO_PI * Frac * float(k) / float(N); Po.Pts.Add(FVector2f(Cx + FMath::Cos(A) * R, Cy + FMath::Sin(A) * R)); }
		GL->Polys.Add(MoveTemp(Po));
	}
	// ひし形の印（v5）: 中心・絵の幅 Wd。無い = 前の役の印
	bool H3Mark(FName Part, float Cx, float Cy, float Wd, float Alpha, bool bOver = false)
	{
		if (Part.IsNone() || Wd <= 0.f) { return false; }
		const float Sc = Wd * 256.f / 203.f;
		LTex(Cx - Sc * 0.5f, Cy - Sc * 0.5f, Sc, Sc, *Part.ToString(), FLinearColor(1.f, 1.f, 1.f, Alpha), 0.f, bOver);
		return true;
	}
	const FLinearColor H3Ice(0.86f, 0.93f, 1.f, 1.f);      // 字の色（名前・見出し）
	const FLinearColor H3Sub(0.66f, 0.76f, 0.90f, 1.f);    // 補足の字
}

void AXGearCCHUD::DrawH3Top(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Cx = W * 0.5f, Rt = GetWorld()->GetTimeSeconds();
	const int32 Mine = Me->Team, Theirs = 1 - Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine), CT = XGearCCCfg::TeamColor(Theirs, Mine);
	const bool bMineBlue = XGearCCCfg::TeamIsBlue(Mine, Mine);
	const float Rem = (G->MatchStartTime >= 0.f) ? G->Remaining() : G->MatchLengthSec;
	const bool bEndg = G->Phase == EXGearCCPhase::Endgame, bOver = G->Phase == EXGearCCPhase::Overtime;
	// ① 得点の板（絵 778 × 120・青が左 = 自チームが青 / 鏡の絵 = 自チームが赤）+ 得点 2 つ + 時計
	{
		const float Ss = 0.784f * U, Px0 = Cx - 389.f * Ss, Py0 = -18.f * U;
		H3Part(bMineBlue ? TEXT("H3_score_plate") : TEXT("H3_score_plate_m"), Px0, Py0, Ss);
		FBigNum Bn;
		const float Ys = Py0 + 62.f * Ss;
		H3Text(Canvas, Cx - 105.f * U, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Mine))), Lift(CM, 0.45f), 31.f * U, 1);
		H3Text(Canvas, Cx + 105.f * U, Ys, FString::Printf(TEXT("%d"), FMath::FloorToInt(G->Score(Theirs))), Lift(CT, 0.45f), 31.f * U, 1);
		const FLinearColor ClockC = bOver ? Hot : (bEndg ? Amber : FLinearColor::White);
		H3Text(Canvas, Cx, Ys - 4.f * U, FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60), ClockC, 29.f * U, 1);
	}
	// ② コアの印 3 つ（サブ 1・コア・サブ 2 の持ち主 = 青 / 赤 / 中立の絵）。制圧の進み = 印の周りの弧（制圧している側の色）・争奪 = 琥珀色の脈
	{
		const float Yc = 78.f * U;
		auto Mark = [&](float Xc, float Sz, int8 OwnS, int8 Cap, float Pg, bool bContest)
		{
			const TCHAR* Id = OwnS < 0 ? TEXT("H3_coremark_neutral") : (XGearCCCfg::TeamIsBlue(OwnS, Mine) ? TEXT("H3_coremark_blue") : TEXT("H3_coremark_red"));
			LTex(Xc - Sz * 0.5f, Yc - Sz * 0.5f, Sz, Sz, Id);
			const float Rr = Sz * 0.31f;
			if (bContest) { const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f)); H3Arc(Xc, Yc, Rr, 1.f, FLinearColor(Amber.R, Amber.G, Amber.B, Pu), 2.f * U); }
			else if (Cap >= 0 && OwnS != Cap && Pg > 0.f) { const FLinearColor Cc = XGearCCCfg::TeamColor(Cap, Mine); H3Arc(Xc, Yc, Rr, Pg, FLinearColor(Cc.R, Cc.G, Cc.B, 0.98f), 2.f * U); }
		};
		Mark(Cx - 60.f * U, 68.f * U, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
		Mark(Cx, 76.f * U, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
		Mark(Cx + 60.f * U, 68.f * U, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);
	}
	// ③ コアの制圧の棒（絵 605 × 84 = 枠だけ・見本の中身は抜いてある）。中身 = 自チームが左から・相手が右から（前の棒と同じ数え方）
	{
		const float Sb2 = 0.78f * U, X0 = Cx - 302.5f * Sb2, Y0 = 85.f * U;
		H3Part(TEXT("H3_capture_bar"), X0, Y0, Sb2);
		const int8 OwnC = G->CoreOwner, Cap = G->CoreCapTeam;
		const float Pg = FMath::Clamp(G->CoreProgress, 0.f, 1.f);
		float Km = 0.f, Kt = 0.f;
		if (OwnC == Mine) { Km = 1.f; if (Cap == Theirs) { Kt = Pg; Km = 1.f - Pg; } }
		else if (OwnC == Theirs) { Kt = 1.f; if (Cap == Mine) { Km = Pg; Kt = 1.f - Pg; } }
		else { if (Cap == Mine) { Km = Pg; } else if (Cap == Theirs) { Kt = Pg; } }
		const float Fx = X0 + 40.f * Sb2, Fw = 516.f * Sb2, Fy = Y0 + 36.5f * Sb2, Fh = 12.f * Sb2, Sl = 6.f * Sb2;
		H3Bar(Canvas, Fx, Fy, Fw, Fh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.45f));
		H3Bar(Canvas, Fx, Fy, Fw * Km, Fh, Sl, FLinearColor(CM.R, CM.G, CM.B, 0.96f));
		H3Bar(Canvas, Fx + Fw * (1.f - Kt), Fy, Fw * Kt, Fh, Sl, FLinearColor(CT.R, CT.G, CT.B, 0.96f));
		if (Km > 0.005f && Km < 0.995f) { const float Xm = Fx + Fw * Km; LLine(Canvas, Xm + Sl + 1.f, Fy - 2.f * U, Xm - 1.f, Fy + Fh + 2.f * U, FLinearColor(1.f, 1.f, 1.f, 0.92f), 2.f * U); }
		if (G->bCoreContested)
		{
			const float Pu = 0.55f + 0.45f * (0.5f + 0.5f * FMath::Sin(Rt * 7.f));
			const FLinearColor Ac(Amber.R, Amber.G, Amber.B, Pu);
			LLine(Canvas, Fx + Sl, Fy - 2.f, Fx + Sl + Fw, Fy - 2.f, Ac, 2.f); LLine(Canvas, Fx, Fy + Fh + 2.f, Fx + Fw, Fy + Fh + 2.f, Ac, 2.f);
		}
		FBigNum Bn;
		const float Yp = Y0 + 42.f * Sb2;
		H3Text(Canvas, X0 + 12.f * Sb2, Yp, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Km * 100.f)), Lift(CM, 0.35f), 22.f * U, 2);
		H3Text(Canvas, X0 + 593.f * Sb2, Yp, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Kt * 100.f)), Lift(CT, 0.35f), 22.f * U, 0);
	}
	// ④ 終盤までの時計（砂時計 + 残り）= 棒の下（前と同じ知らせ・板を作らない）。帯が出ている間は出さない
	if (!bLookBannerOn)
	{
		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yc = 152.f * U, Gr = 7.f * U;
		if (G->Phase == EXGearCCPhase::Playing && G->MatchStartTime >= 0.f && ToEnd > 0.f)
		{
			const FLinearColor C = ToEnd <= 20.f ? Amber : FLinearColor(0.82f, 0.87f, 0.96f, 1.f);
			const FString S = FString::Printf(TEXT("%d:%02d"), FMath::FloorToInt(ToEnd) / 60, FMath::FloorToInt(ToEnd) % 60);
			const float Tw = H3TextW(Canvas, S, 18.f * U), X0 = Cx - (Gr * 2.f + 6.f * U + Tw) * 0.5f;
			GlyphHourglass(X0 + Gr, Yc, Gr, C, 2.f);
			H3Text(Canvas, X0 + Gr * 2.f + 6.f * U, Yc, S, C, 18.f * U, 0);
		}
		else if (bEndg) { GlyphHourglass(Cx, Yc, Gr, Amber, 2.5f); }
		else if (bOver) { const float Pu = 0.6f + 0.4f * FMath::Sin(Rt * 6.f); GlyphHourglass(Cx, Yc, Gr, FLinearColor(Hot.R, Hot.G, Hot.B, Pu), 2.5f); }
	}
	if (Rt < LookH3LogT - 11.f) { LookH3LogT = -99.f; }   // 世界が替わると時刻が 0 へ戻る
	if (Rt - LookH3LogT >= 10.f)
	{
		LookH3LogT = Rt;
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD3] HUD の全刷新で描いた（xgear.CCHud3 %d・暗い板 %.2f・書体の組 %d・暗闇の中の明るさ × %.2f〔暗闇の重み %.2f〕）: 画面 %.0f × %.0f・単位 U %.3f・自チーム = %s（得点の板 = %s）・復帰待ち %d"),
		       XGearCCCfg::Hud3(), XGearCCCfg::Hud3Back(), UXGearCCHudWidget::FontSet(), XGearCCCfg::HudDarkDim(), XGearCCDark::Shown(), W, H, U,
		       bMineBlue ? TEXT("青") : TEXT("赤"), bMineBlue ? TEXT("そのまま") : TEXT("鏡の絵"), Me->bDead ? 1 : 0);
	}
}

void AXGearCCHUD::DrawH3Allies(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 左上: 味方の列 = 1 行 = 枠 ally_row + ひし形の印（v5・自チームの色）+ 名前 + 細い体力の棒。🔴 行の数は居る味方の数（今 3・5 対 5 なら 4 = 同じ刻みで下へ伸びる・キルログはその下）
	const float H = Canvas->ClipY, U = H / 900.f;
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine);
	TArray<AXGearCCPawn*> Al;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }
	Al.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.NameTag < B.NameTag; });
	const float Sa = 0.635f * U, Pitch = 57.f * U, X0 = 14.f * U;
	for (int32 i = 0; i < Al.Num(); ++i)
	{
		const AXGearCCPawn* A = Al[i];
		int32 Hp = -1;
		if (MyTs) { for (const FXGearCCTeamHP& R : MyTs->AllyHP) { if (R.Who == A) { Hp = R.HP; } } }
		const float Y0 = 36.7f * U + Pitch * float(i), Al1 = A->bDead ? 0.55f : 1.f;
		const int32 Ri = FMath::Clamp(int32(A->RoleIdx), 0, RoleCount() - 1);
		H3Part(TEXT("H3_ally_row"), X0, Y0, Sa, Al1);
		const float Mx = X0 + 66.f * Sa, My = Y0 + 65.f * Sa;
		if (H3Mark(HudMarkPart(A->Team, Mine, Ri), Mx, My, 40.f * U, A->bDead ? 0.40f : 1.f)) { ++GXGearCCHudAllyN[0]; }
		else if (HasPart(RoleEmblem(Ri))) { LIcon(Mx, My, 30.f * U, RoleEmblem(Ri), CM, 0.30f, A->bDead ? 0.40f : 1.15f, 0.f, false, A->bDead ? 0.7f : 1.f, 0.5f); }
		const float Nx = X0 + 128.f * Sa, Nx1 = X0 + 342.f * Sa;
		H3Text(Canvas, Nx, Y0 + 53.f * Sa, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : H3Ice, 17.f * U, 0);
		const float By = Y0 + 79.f * Sa, Bh = 5.f * U, Sl = 4.f * U;
		H3Bar(Canvas, Nx - 4.f * U, By, Nx1 - Nx, Bh, Sl, FLinearColor(0.f, 0.f, 0.02f, 0.55f));
		if (A->bDead) { if (HasPart(TEXT("H3_destroyed_glyph"))) { const float Gs = 34.f * U; LTex(Nx1 - Gs * 0.8f, Y0 + 50.f * Sa - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT("H3_destroyed_glyph"), FLinearColor(1.f, 1.f, 1.f, 0.9f)); } }
		else
		{
			const float K = Hp >= 0 ? FMath::Clamp(float(Hp) / FMath::Max(1.f, A->MaxHP), 0.f, 1.f) : 0.f;
			H3Bar(Canvas, Nx - 4.f * U, By, (Nx1 - Nx) * K, Bh, Sl, K > 0.25f ? FLinearColor(0.30f, 0.95f, 0.78f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f));
		}
	}
}

int32 AXGearCCHUD::DrawH3Feed(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// キルログ = 味方の列の下（8 秒以内・5 行まで = 前と同じ決まり）。1 行 = 枠 killlog_row + 倒した側の印と名前 + 撃破の印 destroyed_glyph + 倒された側の印と名前
	const float H = Canvas->ClipY, U = H / 900.f, Now = G->Now();
	const int32 Mine = Me->Team;
	TArray<const FXGearCCKillRow*> Rows;
	for (int32 i = G->KillFeed.Num() - 1; i >= 0 && Rows.Num() < 5; --i) { if (Now - G->KillFeed[i].Time <= 8.f) { Rows.Add(&G->KillFeed[i]); } }
	if (Rows.Num() == 0) { return 0; }
	auto RoleOf = [this](const FString& Nm) -> int32
	{
		if (Nm.IsEmpty()) { return -1; }
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->NameTag == Nm) { return int32(It->RoleIdx); } }
		return -1;
	};
	int32 NAl = 0;
	{
		const AXGearCCTeamState* TsF = AXGearCCTeamState::Get(GetWorld(), Mine);
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(TsF && TsF->Decoys.Contains(*It)) && It->MaxHP > 0.f) { ++NAl; } }   // 味方の列と同じ数え方
	}
	GXGearCCHudP2N[2] += Rows.Num();
	const float Sk = 0.64f * U, Pitch = 36.f * U, Cy0 = (91.f + 57.f * float(NAl)) * U, X0 = 10.f * U;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	for (int32 r = 0; r < Rows.Num(); ++r)
	{
		const FXGearCCKillRow& K = *Rows[r];
		const float Cy = Cy0 + Pitch * float(r);
		H3Part(TEXT("H3_killlog_row"), X0, Cy - 54.5f * Sk, Sk);
		if (K.Killer == Me->NameTag) { LTile(Canvas, X0 + 27.f * Sk, Cy - 15.f * U, 336.f * Sk, 30.f * U, FLinearColor(CM.R, CM.G, CM.B, 0.16f)); }
		else if (K.Victim == Me->NameTag) { LTile(Canvas, X0 + 27.f * Sk, Cy - 15.f * U, 336.f * Sk, 30.f * U, FLinearColor(Hot.R, Hot.G, Hot.B, 0.16f)); }
		auto Emb = [&](float Xc, int32 Ro, int32 Tm, float Al1)
		{
			if (Tm >= 0 && Ro >= 0 && H3Mark(HudMarkPart(Tm, Mine, Ro), Xc, Cy, 22.f * U, Al1)) { ++GXGearCCHudP2N[1]; return; }
			const FLinearColor C = Tm >= 0 ? XGearCCCfg::TeamColor(Tm, Mine) : FLinearColor(0.85f, 0.87f, 0.92f, 1.f);
			GlyphDiamond(Xc, Cy, 8.f * U, FLinearColor(C.R, C.G, C.B, Al1), 2.f);
		};
		float X = X0 + 40.f * U;
		Emb(X, RoleOf(K.Killer), int32(K.KillerTeam), 1.f);
		X += 18.f * U;
		X += H3Text(Canvas, X, Cy, K.Killer.IsEmpty() ? FString(TEXT("—")) : K.Killer, H3Ice, 15.f * U, 0);
		X = FMath::Max(X + 22.f * U, X0 + 145.f * U);
		if (HasPart(TEXT("H3_destroyed_glyph"))) { const float Gs = 34.f * U; LTex(X - Gs * 0.53f, Cy - Gs * 0.5f, Gs * 110.f / 104.f, Gs, TEXT("H3_destroyed_glyph")); }
		else { LLine2(X - 5.f * U, Cy - 5.f * U, X + 5.f * U, Cy + 5.f * U, Amber, 2.f); LLine2(X + 5.f * U, Cy - 5.f * U, X - 5.f * U, Cy + 5.f * U, Amber, 2.f); }
		X += 40.f * U;
		Emb(X, RoleOf(K.Victim), int32(K.VictimTeam), 0.90f);
		X += 18.f * U;
		H3Text(Canvas, X, Cy, K.Victim, FLinearColor(H3Ice.R, H3Ice.G, H3Ice.B, 0.92f), 15.f * U, 0);
	}
	return Rows.Num();
}

void AXGearCCHUD::DrawH3Self(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 左下: 自分のパネル = 枠 player_panel + 大きなひし形の印（v5・自分のロール）+ HP の棒 + エナジーシールドの棒だけ（ターボの棒は無い・EN は右の丸）。
	//   棒 = bar_track の上に中身をゲームが描く。🔴 エナジーシールドは今は値が無い = 0 のまま出す（docs/100・新しく配る値は足していない）。倒れている間 = 暗くして残す（復帰待ちの画）
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Rt = GetWorld()->GetTimeSeconds(), Dt = GetWorld()->GetDeltaSeconds();
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const bool bDead = Me->bDead;
	if (!bDead) { LookRespawnTot = 0.f; }
	const float Al1 = bDead ? 0.50f : 1.f;
	const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
	const float Sp = 1.05f * U, X0 = -1.f * U, Y0 = 691.f * U;
	H3Part(TEXT("H3_player_panel"), X0, Y0, Sp, Al1);
	const float Mx = X0 + 107.f * Sp, My = Y0 + 95.f * Sp;
	if (H3Mark(HudMarkPart(Mine, Mine, Ri), Mx, My, 84.f * U, bDead ? 0.45f : 1.f)) { ++GXGearCCHudP2N[0]; }
	else if (HasPart(RoleEmblem(Ri))) { LIcon(Mx, My, 70.f * U, RoleEmblem(Ri), CM, 0.30f, bDead ? 0.5f : 1.2f); }
	const float K = bDead ? 0.f : FMath::Clamp(Me->HP / FMath::Max(1.f, Me->MaxHP), 0.f, 1.f);
	LookHpGhost = (K >= LookHpGhost) ? K : FMath::Max(K, LookHpGhost - Dt * 0.6f);
	const float Lx = X0 + 172.f * Sp, Rx = X0 + 352.f * Sp, St = (Rx - Lx) / 294.f;
	const FLinearColor Lab = bDead ? FLinearColor(0.55f, 0.60f, 0.68f, 1.f) : H3Sub, Num = bDead ? FLinearColor(0.62f, 0.66f, 0.74f, 1.f) : (K > 0.25f ? FLinearColor::White : FLinearColor(1.f, 0.5f, 0.45f));
	auto Row = [&](float Yt, float Yb, const TCHAR* Label, const FString& S1, const FString& S2, float Kf, float Kg, const FLinearColor& Fc)
	{
		H3Text(Canvas, Lx + 6.f * U, Yt, Label, Lab, 17.f * U, 0);
		const float W2 = S2.IsEmpty() ? 0.f : H3TextW(Canvas, S2, 16.f * U);
		if (!S2.IsEmpty()) { H3Text(Canvas, Rx, Yt + 1.f * U, S2, FLinearColor(Lab.R, Lab.G, Lab.B, 0.95f), 16.f * U, 2); }
		H3Text(Canvas, Rx - W2, Yt - 1.f * U, S1, Num, 21.f * U, 2);
		const float Tx = Lx - 22.f * St, Ty = Yb - 28.f * St;
		LTex(Tx, Ty, 337.f * St, 55.f * St, TEXT("H3_bar_track"), FLinearColor(1.f, 1.f, 1.f, Al1));
		const float Fx = Tx + 27.f * St, Fw = 276.f * St, Fy = Ty + 22.f * St, Fh = 13.f * St, Sl = 7.6f * St;
		if (Kg > Kf) { H3Bar(Canvas, Fx, Fy, Fw * Kg, Fh, Sl, FLinearColor(1.f, 1.f, 1.f, 0.30f)); }
		H3Bar(Canvas, Fx, Fy, Fw * Kf, Fh, Sl, Fc);
	};
	const FLinearColor HpC = K > 0.5f ? FLinearColor(0.30f, 0.95f, 0.62f, 0.96f) : (K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f));
	Row(Y0 + 62.f * Sp, Y0 + 84.f * Sp, TEXT("HP"), FString::Printf(TEXT("%d"), bDead ? 0 : FMath::CeilToInt(Me->HP)), FString::Printf(TEXT(" / %d"), FMath::RoundToInt(Me->MaxHP)), K, LookHpGhost, HpC);
	const float Ks = 0.f;   // エナジーシールド = 今は値が無い（docs/100 = 実装の前）= 0 のまま出す
	Row(Y0 + 112.f * Sp, Y0 + 134.f * Sp, TEXT("SHIELD"), FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Ks * 100.f)), FString(), Ks, 0.f, FLinearColor(0.35f, 0.80f, 1.f, 0.96f));
	if (!bDead && K < 0.25f)
	{
		// 体力の少ない知らせ = 画面の上下の縁の光（前と同じ）
		const float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));
		LTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));
		LTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));
	}
}

void AXGearCCHUD::DrawH3Respawn(AXGearCCPawn* Me, const AXGearCCGameState* G, float RemR)
{
	// 復帰待ち = 円のゲージ: 輪の軌道 respawn_ring_track の上に自チームの色の輪（上から時計回り）・輪の中に残り秒の大きな数字と「RESPAWN」・輪の上に respawn_socket + 自分のロールの印。
	//   輪の満ち = 1 − 残り ÷ 倒された時の残り（手元で覚える = 新しく配る値は無い）。xgear.CCHud3Ring 1 = 残りの分だけ光る
	const float H = Canvas->ClipY, W = Canvas->ClipX, U = H / 900.f, Cx = W * 0.5f, Cy = 447.f * U, Rr = 128.f * U;
	const int32 Mine = Me->Team;
	const FLinearColor CM = XGearCCCfg::TeamColor(Mine, Mine);
	const float Rem = FMath::Max(0.f, RemR);
	if (Rem > LookRespawnTot) { LookRespawnTot = Rem; }
	const float K0 = LookRespawnTot > 0.1f ? FMath::Clamp(1.f - Rem / LookRespawnTot, 0.f, 1.f) : 1.f, Frac = XGearCCCfg::Hud3Ring() == 1 ? 1.f - K0 : K0;
	{
		const float Sr = Rr / 119.f, Tw = 283.f * Sr, Th = 284.f * Sr;
		LTex(Cx - 141.f * Sr, Cy - 141.f * Sr, Tw, Th, TEXT("H3_respawn_ring_track"));
	}
	H3Arc(Cx, Cy, Rr, Frac, FLinearColor(CM.R, CM.G, CM.B, 0.22f), 11.f * U);
	H3Arc(Cx, Cy, Rr, Frac, FLinearColor(Lift(CM, 0.15f).R, Lift(CM, 0.15f).G, Lift(CM, 0.15f).B, 0.98f), 5.f * U);
	H3Arc(Cx, Cy, Rr, Frac, FLinearColor(1.f, 1.f, 1.f, 0.80f), 1.6f * U);
	{
		const float Ss = 0.85f * U, Sy = Cy - Rr;
		H3Part(TEXT("H3_respawn_socket"), Cx - 70.7f * Ss, Sy - 69.2f * Ss, Ss, 1.f, true);
		const int32 Ri = FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1);
		if (!H3Mark(HudMarkPart(Mine, Mine, Ri), Cx, Sy, 58.f * U, 1.f, true) && HasPart(RoleEmblem(Ri))) { LIcon(Cx, Sy, 44.f * U, RoleEmblem(Ri), CM, 0.30f, 1.2f, 0.f, true); }
	}
	{
		FBigNum Bn;
		H3Text(Canvas, Cx, Cy - 22.f * U, FString::Printf(TEXT("%d"), FMath::Max(0, FMath::CeilToInt(Rem))), FLinearColor::White, 104.f * U, 1);
	}
	LLine(Canvas, Cx - 72.f * U, Cy + 40.f * U, Cx + 72.f * U, Cy + 40.f * U, FLinearColor(0.80f, 0.90f, 1.f, 0.55f), 1.5f);
	H3Text(Canvas, Cx, Cy + 62.f * U, TEXT("RESPAWN"), H3Ice, 21.f * U, 1);
}
'''
s = s + BODY.replace("\n", tp.NL)
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
print("s4_hud3 ok")
