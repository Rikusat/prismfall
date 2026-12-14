# -*- coding: utf-8 -*-
"""HUD4 段 A の差し込み 3: HUD の描き（XGearCCHUDLook.cpp・XGearCCHUD.h・XGear5.Build.cs）。
   配置・情報・見やすさ = HUD3 のまま / 見え = HUD4 の部品（白い線・すりガラス・ロールのロゴ・ストアの品の絵）。口 xgear.CCHud4 0 = HUD3。"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

# ---- Build.cs: post buffer の設定（USlateRHIRendererSettings）= SlateRHIRenderer ----
BP = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear5.Build.cs"
b = io.open(BP, encoding="utf-8", newline="").read()
old_b = 'PrivateDependencyModuleNames.AddRange(new string[] { "Synthesis" });'
assert b.count(old_b) == 1 or b.count('"Synthesis", "SlateRHIRenderer"') == 1
b = b.replace(old_b,'PrivateDependencyModuleNames.AddRange(new string[] { "Synthesis", "SlateRHIRenderer" });   // 🔴 HUD4（2026-12-14）: SlateRHIRenderer = すりガラスの 1 枚のぼかし（Slate の post buffer の設定）')
io.open(BP, "w", encoding="utf-8", newline="").write(b)

# ---- ヘッダ ----
H = "XGearCCHUD.h"
h = load(H)
h = rep(h, "\tfloat LookRespawnTot = 0.f, LookH3LogT = -99.f;",
        "\t// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16）: HUD3 の配置のまま見えを HUD4 の部品へ（本体 = XGearCCHUDLook.cpp の DrawH4*・口 xgear.CCHud4）\n"
        "\tvoid DrawH4Top(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
        "\tvoid DrawH4Allies(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
        "\tint32 DrawH4Feed(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
        "\tvoid DrawH4Panel(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 左下の自分のパネル（ブーストの計器は HUD3 の手のまま = DrawH3Self の後半）\n"
        "\tvoid DrawH4Store(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 右上のストア（ガワ = 購入の仕組みはまだ無い）\n"
        "\tvoid H4PostSync();                  // xgear.CCHud4Blur 2 の間だけ、post buffer の写し（SPostBufferUpdate）をウィジェットの下に置く\n"
        "\tTSharedPtr<class SWidget> H4PostW;\n"
        "\tfloat LookH4LogT = -99.f;\n"
        "\tfloat LookRespawnTot = 0.f, LookH3LogT = -99.f;")
save(H, h)

C = "XGearCCHUDLook.cpp"
c = load(C)
c = rep(c, '#include "Engine/GameViewportClient.h"   // 🔴 2026-11-24: 入口の画面の記録（世界の描画を止めているか）',
        '#include "Engine/GameViewportClient.h"   // 🔴 2026-11-24: 入口の画面の記録（世界の描画を止めているか）\n'
        '#include "Slate/SPostBufferUpdate.h"     // 🔴 HUD4: すりガラスの 1 枚のぼかし（試合の画を post buffer へ写す）\n'
        '#include "SlateRHIRendererSettings.h"    // 🔴 HUD4: post buffer の解像度（半分）')
# フレームの旗
c = rep(c, "\tbool GP = false;   // このフレームは部品の見え\n",
        "\tbool GP = false;   // このフレームは部品の見え\n"
        "\tbool GH4Live = false;    // 🔴 HUD4: このフレームは HUD4 で描く（LookFrameBegin が決める）\n"
        "\tfloat GH4Scale = 1.f;    // 🔴 HUD4: 見本 1672 × 941 の 1 画素 = 画面の画素（画面の高さ ÷ 941）\n")
# スキルの枠 = H4_skill_slot（白い線）
c = rep(c, "\t\tP.EdgeCol = FLinearColor(0.80f, 0.93f, 1.0f, bGlow ? 1.0f : 0.f);\n\t\tGL->Plates.Add(P);",
        "\t\tP.EdgeCol = FLinearColor(0.80f, 0.93f, 1.0f, bGlow ? 1.0f : 0.f);\n"
        "\t\tif (GH4Live)\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4: 枠 = H4_skill_slot（白い線・穴と角の落とし = 生成物の測り）・Pad 1.13 = 線の箱の大きさを HUD3 の枠の線にそろえる・板 = #0A0E16 の暗いガラス\n"
        "\t\t\tusing namespace XGearCCHudPartsGen;\n"
        "\t\t\tP.Tex2 = FName(TEXT(\"H4_skill_slot\"));\n"
        "\t\t\tP.Margin = FVector4f(H4_SKILL_Hole[0], H4_SKILL_Hole[1], H4_SKILL_Hole[2], H4_SKILL_Hole[3]);\n"
        "\t\t\tP.V2 = FVector4f(H4_SKILL_HoleCh[0], H4_SKILL_HoleCh[1], H4_SKILL_HoleCh[2], H4_SKILL_HoleCh[3]);\n"
        "\t\t\tP.Fill = 1.13f;\n"
        "\t\t\tP.Tint = FLinearColor(0.0030f, 0.0044f, 0.0080f, 0.82f);\n"
        "\t\t}\n"
        "\t\tGL->Plates.Add(P);")
# ヘルパー（HUD3 の手の後）
c = rep(c, "\tconst FLinearColor H3Sub(0.66f, 0.76f, 0.90f, 1.f);    // 補足の字\n",
        "\tconst FLinearColor H3Sub(0.66f, 0.76f, 0.90f, 1.f);    // 補足の字\n"
        "\t// ════ 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16・assets/ui/core_conquest/hud4/README.txt）の手 ════\n"
        "\t//   重ねる順（下から）= 景色 → 板の形にすりガラス（ぼかし = xgear.CCHud4Blur）→ 縁の照り → 線（parts・自チームが赤 = parts_red）→ 字\n"
        "\tint32 GH4N[6] = { 0, 0, 0, 0, 0, 0 };   // 記録（10 秒ごとに 0）: 部品・板ごとのぼかし・ロゴ・品の絵・撃破の札・名札の札\n"
        "\tFName H4Nm(const TCHAR* Core, const TCHAR* Suf = TEXT(\"\")) { return FName(*FString::Printf(TEXT(\"H4_%s%s\"), Core, Suf)); }\n"
        "\tFName H4LineNm(const TCHAR* Core, int32 Ix) { return (GH3Red && Ix >= 0 && XGearCCHudPartsGen::H4HasRed[Ix]) ? H4Nm(Core, TEXT(\"_red\")) : H4Nm(Core); }\n"
        "\tFName H4LogoNm(int32 Role) { static const FName N[5] = { FName(TEXT(\"H4L_assault\")), FName(TEXT(\"H4L_defender\")), FName(TEXT(\"H4L_support\")), FName(TEXT(\"H4L_operator\")), FName(TEXT(\"H4L_jammer\")) }; return N[FMath::Clamp(Role, 0, 4)]; }\n"
        "\tFName H4LogoTeamNm(int32 Role, bool bBlue)\n"
        "\t{\n"
        "\t\tstatic const FName N[2][5] = { { FName(TEXT(\"H4LT_assault_blue\")), FName(TEXT(\"H4LT_defender_blue\")), FName(TEXT(\"H4LT_support_blue\")), FName(TEXT(\"H4LT_operator_blue\")), FName(TEXT(\"H4LT_jammer_blue\")) },\n"
        "\t\t                                { FName(TEXT(\"H4LT_assault_red\")), FName(TEXT(\"H4LT_defender_red\")), FName(TEXT(\"H4LT_support_red\")), FName(TEXT(\"H4LT_operator_red\")), FName(TEXT(\"H4LT_jammer_red\")) } };\n"
        "\t\treturn N[bBlue ? 0 : 1][FMath::Clamp(Role, 0, 4)];\n"
        "\t}\n"
        "\tFName H4ChipNm(int32 Role, bool bBlue)\n"
        "\t{\n"
        "\t\tstatic const FName N[2][5] = { { FName(TEXT(\"H4C_assault_blue\")), FName(TEXT(\"H4C_defender_blue\")), FName(TEXT(\"H4C_support_blue\")), FName(TEXT(\"H4C_operator_blue\")), FName(TEXT(\"H4C_jammer_blue\")) },\n"
        "\t\t                                { FName(TEXT(\"H4C_assault_red\")), FName(TEXT(\"H4C_defender_red\")), FName(TEXT(\"H4C_support_red\")), FName(TEXT(\"H4C_operator_red\")), FName(TEXT(\"H4C_jammer_red\")) } };\n"
        "\t\treturn N[bBlue ? 0 : 1][FMath::Clamp(Role, 0, 4)];\n"
        "\t}\n"
        "\t// すりガラス = ぼかし（xgear.CCHud4Blur 1 = 板の形の外接の箱を角の落としの分だけ内へ = Slate のぼかし 1 つ / 2 = 材が post buffer を読む）+ 板の層（種類 9）\n"
        "\t//   箱 (X, Y, Wd, Hd) = 部品の絵の外枠。CapL・CapR（絵の画素）≥ 0 = 横に 3 つに割って真ん中だけ伸ばす\n"
        "\tvoid H4Glass(const TCHAR* Core, int32 Ix, float X, float Y, float Wd, float Hd, float Alpha, float CapL, float CapR, bool bMirror, bool bOver)\n"
        "\t{\n"
        "\t\tusing namespace XGearCCHudPartsGen;\n"
        "\t\tif (!GL || Ix < 0 || Ix >= Hud4_N || !H4HasMask[Ix] || Wd <= 0.f || Hd <= 0.f || Alpha <= 0.01f) { return; }\n"
        "\t\tconst float Tw = H4W[Ix], Th = H4H[Ix], Ky = Hd / FMath::Max(1.f, Th);\n"
        "\t\tconst float* Mb = H4MB[Ix];\n"
        "\t\tconst int32 Mode = XGearCCCfg::Hud4Blur();\n"
        "\t\tconst float Sig = XGearCCCfg::Hud4BlurPx() * GH4Scale;\n"
        "\t\tTArray<FXGearCCHudPlate>& Arr = bOver ? GL->Over : GL->Plates;\n"
        "\t\tif (Mode == 1 && Sig > 0.f)\n"
        "\t\t{\n"
        "\t\t\tauto MapX = [&](float u)\n"
        "\t\t\t{\n"
        "\t\t\t\tif (CapL < 0.f) { const float Kx = Wd / FMath::Max(1.f, Tw); return X + (bMirror ? (Tw - u) : u) * Kx; }\n"
        "\t\t\t\tif (u <= CapL) { return X + u * Ky; }\n"
        "\t\t\t\tif (u >= Tw - CapR) { return X + Wd - (Tw - u) * Ky; }\n"
        "\t\t\t\tconst float Mid = (Wd - (CapL + CapR) * Ky) / FMath::Max(1.f, Tw - CapL - CapR);\n"
        "\t\t\t\treturn X + CapL * Ky + (u - CapL) * Mid;\n"
        "\t\t\t};\n"
        "\t\t\tconst float Ax = MapX(Mb[0]), Bx = MapX(Mb[2]);\n"
        "\t\t\tconst float Bx0 = FMath::Min(Ax, Bx), Bx1 = FMath::Max(Ax, Bx), By0 = Y + Mb[1] * Ky, By1 = Y + Mb[3] * Ky;\n"
        "\t\t\tconst float Ch = H4MC[Ix] * Ky, In = Ch * 0.30f;\n"
        "\t\t\tFXGearCCHudPlate Pb; Pb.Pos = FVector2f(Bx0 + In, By0 + In); Pb.Size = FVector2f(Bx1 - Bx0 - In * 2.f, By1 - By0 - In * 2.f); Pb.Style = 8; Pb.Chamfer = Ch * 0.70f; Pb.Fill = Sig;\n"
        "\t\t\tif (Pb.Size.X > 2.f && Pb.Size.Y > 2.f) { Arr.Add(Pb); ++GH4N[1]; }\n"
        "\t\t}\n"
        "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Style = 9;\n"
        "\t\tP.Tex = H4Nm(Core, TEXT(\"_mask\")); P.Tex2 = H4HasGlint[Ix] ? H4Nm(Core, TEXT(\"_glint\")) : NAME_None;\n"
        "\t\tP.P0 = XGearCCCfg::Hud4White(); P.P1 = XGearCCCfg::Hud4Dark(); P.P2 = XGearCCCfg::Hud4Glint(); P.P3 = XGearCCCfg::Hud4Refl();\n"
        "\t\tP.FillCol = FLinearColor(0.0030f, 0.0044f, 0.0080f, 1.f);   // #0A0E16（線形）\n"
        "\t\tP.Tint = FLinearColor(1.f, 1.f, 1.f, Alpha);\n"
        "\t\tP.V2 = FVector4f(0.75f, 0.45f, 0.42f, 0.10f);              // 斜めの反射の帯 = 向き（x, y）・位置・幅（絵の UV）\n"
        "\t\tP.Sweep = (Mode == 2) ? 1.f : 0.f; P.Fill = Sig;\n"
        "\t\tP.bMirrorX = bMirror;\n"
        "\t\tif (CapL >= 0.f) { P.Axis = 0; P.Margin = FVector4f(CapL / FMath::Max(1.f, Tw), 0.f, CapR / FMath::Max(1.f, Tw), 0.f); } else { P.Axis = -1; }\n"
        "\t\tArr.Add(P);\n"
        "\t}\n"
        "\t// 線の層（白い線・節・チームの色の帯）\n"
        "\tvoid H4Lines(const TCHAR* Core, int32 Ix, float X, float Y, float Wd, float Hd, const FLinearColor& Tint, float CapL, float CapR, bool bMirror, bool bOver)\n"
        "\t{\n"
        "\t\tusing namespace XGearCCHudPartsGen;\n"
        "\t\tif (!GL || Ix < 0 || Ix >= Hud4_N || Wd <= 0.f || Hd <= 0.f) { return; }\n"
        "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Wd, Hd); P.Tex = H4LineNm(Core, Ix); P.Tint = Tint; P.bMirrorX = bMirror;\n"
        "\t\tif (CapL >= 0.f) { P.Style = 3; P.Axis = 0; P.Margin = FVector4f(CapL / FMath::Max(1.f, H4W[Ix]), 0.f, CapR / FMath::Max(1.f, H4W[Ix]), 0.f); } else { P.Style = 2; }\n"
        "\t\t(bOver ? GL->Over : GL->Plates).Add(P);\n"
        "\t\t++GH4N[0];\n"
        "\t}\n"
        "\t// 部品 = すりガラス + 線（S = 絵の 1 画素の画面の画素）\n"
        "\tvoid H4Part(const TCHAR* Core, int32 Ix, float X, float Y, float S, float Alpha = 1.f, float Bright = 1.f, bool bMirror = false, bool bOver = false)\n"
        "\t{\n"
        "\t\tif (Ix < 0 || Ix >= XGearCCHudPartsGen::Hud4_N) { return; }\n"
        "\t\tconst float Wd = XGearCCHudPartsGen::H4W[Ix] * S, Hd = XGearCCHudPartsGen::H4H[Ix] * S;\n"
        "\t\tH4Glass(Core, Ix, X, Y, Wd, Hd, Alpha, -1.f, -1.f, bMirror, bOver);\n"
        "\t\tH4Lines(Core, Ix, X, Y, Wd, Hd, FLinearColor(Bright, Bright, Bright, Alpha), -1.f, -1.f, bMirror, bOver);\n"
        "\t}\n"
        "\tvoid H4Part3(const TCHAR* Core, int32 Ix, float X, float Y, float Wd, float Hd, float CapL, float CapR, float Alpha = 1.f, float Bright = 1.f, bool bOver = false)\n"
        "\t{\n"
        "\t\tH4Glass(Core, Ix, X, Y, Wd, Hd, Alpha, CapL, CapR, false, bOver);\n"
        "\t\tH4Lines(Core, Ix, X, Y, Wd, Hd, FLinearColor(Bright, Bright, Bright, Alpha), CapL, CapR, false, bOver);\n"
        "\t}\n"
        "\t// 正方形の絵（ロゴ・札・品）: 中心・一辺（ロゴの絵の箱 = ひし形の外接の箱 = README）\n"
        "\tvoid H4Img(FName Id, float Cx, float Cy, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)\n"
        "\t{\n"
        "\t\tif (!GL || S <= 0.f || Id.IsNone()) { return; }\n"
        "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(Cx - S * 0.5f, Cy - S * 0.5f); P.Size = FVector2f(S, S); P.Style = 2; P.Tex = Id; P.Tint = FLinearColor(Bright, Bright, Bright, Alpha);\n"
        "\t\t(bOver ? GL->Over : GL->Plates).Add(P);\n"
        "\t}\n"
        "\t// 字（字の後ろの淡い暗い影 = xgear.CCHud4TextShadow > 0 の時だけ）\n"
        "\tfloat H4Text(UCanvas* C, float X, float Cy, const FString& S, const FLinearColor& Col, float Px, int32 Align = 0)\n"
        "\t{\n"
        "\t\tconst float Sh = XGearCCCfg::Hud4TextShadow();\n"
        "\t\tif (Sh > 0.01f) { H3Text(C, X + 1.5f, Cy + 1.5f, S, FLinearColor(0.f, 0.f, 0.02f, Col.A * Sh), Px, Align); }\n"
        "\t\treturn H3Text(C, X, Cy, S, Col, Px, Align);\n"
        "\t}\n"
        "\t// キーの札 = keycap（絵 100 × 56・線の箱 16〜83 × 9〜43 = 中心 49.5, 26）: 線の箱の高さ = Kw × 1.25\n"
        "\tvoid H4Key(float Xc, float Ky, float Kw, bool bOn)\n"
        "\t{\n"
        "\t\tconst float S = Kw * 1.25f / 34.f;\n"
        "\t\tH4Part(TEXT(\"keycap\"), XGearCCHudPartsGen::H4I_keycap, Xc - 49.5f * S, Ky + Kw * 0.5f - 26.f * S, S, 1.f, bOn ? 1.f : 0.55f);\n"
        "\t}\n"
        "\tFString H4Num(int32 V) { return V >= 1000 ? FString::Printf(TEXT(\"%d,%03d\"), V / 1000, V % 1000) : FString::Printf(TEXT(\"%d\"), V); }\n"
        "\t// 見本の場面（xgear.CCHudMock 1）の味方 4 人 = 見本の名前とロール（HARROW ディフェンダー・KLIO サポート・ORRERY オペレーター・VEX ジャマー）\n"
        "\tstruct FH4MockAlly { const TCHAR* Name; int32 Role; float Hp; };\n"
        "\tconst FH4MockAlly H4MockAllies[4] = { { TEXT(\"HARROW\"), 1, 1.f }, { TEXT(\"KLIO\"), 2, 1.f }, { TEXT(\"ORRERY\"), 3, 1.f }, { TEXT(\"VEX\"), 4, 1.f } };\n")
# フレームの頭: HUD4 で描くか
c = rep(c, "\t\tGH3Red = XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3TeamFrame() != 0 && Pm && !XGearCCCfg::TeamIsBlue(Pm->Team, Pm->Team);   // 🔴 tune7: 枠の色 = 自チームの色\n",
        "\t\tGH3Red = XGearCCCfg::Hud3Live() && XGearCCCfg::Hud3TeamFrame() != 0 && Pm && !XGearCCCfg::TeamIsBlue(Pm->Team, Pm->Team);   // 🔴 tune7: 枠の色 = 自チームの色\n"
        "\t\t// 🔴 HUD4（Ric 2026-12-14）: HUD3 で描くフレーム + 口 + 部品が在る + すりガラスの材が在る = HUD4 で描く（部品か材が無い = HUD3 のまま・名指しの行 1 回）\n"
        "\t\tstatic int32 H4Parts = -1;\n"
        "\t\tif (H4Parts < 0 && XGearCCCfg::Hud3Live())\n"
        "\t\t{\n"
        "\t\t\tH4Parts = (XGearCCHudPartsGen::Hud4_N > 0 && HasPart(TEXT(\"H4_player_panel\")) && HasPart(TEXT(\"H4_score_emblem_mask\")) && HasPart(TEXT(\"H4L_assault\")) && HasPart(TEXT(\"H4I_condenser\"))) ? 1 : 0;\n"
        "\t\t\tif (H4Parts == 0) { UE_LOG(LogTemp, Error, TEXT(\"[CC-HUD4] 🔴 HUD4 の部品が無い（T_CC_H4_* = tools/ue/25_import_cc_ui_parts.py が取り込む）→ HUD3 で描く\")); }\n"
        "\t\t}\n"
        "\t\tXGearCCCfg::SetHud4Live(XGearCCCfg::Hud3Live() && XGearCCCfg::Hud4() != 0 && H4Parts == 1 && UXGearCCHudWidget::Glass4Ready());\n"
        "\t\tGH4Live = XGearCCCfg::Hud4Live();\n"
        "\t\tGH4Scale = Canvas ? Canvas->ClipY / 941.f : 1.f;\n")
# post buffer の写しを置く（フレームの終わり・HUD を描いたフレーム）
c = rep(c, "\tbLookFrameOpen = false;\n\tAPlayerController* PC = GetOwningPlayerController();\n",
        "\tbLookFrameOpen = false;\n\tH4PostSync();   // 🔴 HUD4: xgear.CCHud4Blur 2 の間だけ post buffer の写しを置く\n\tAPlayerController* PC = GetOwningPlayerController();\n")
# 呼ぶ所
c = rep(c, "\tif (XGearCCCfg::Hud3Live()) { DrawH3Top(Me, G); }   // 🔴 tune6 段 4b: HUD3 = 得点の板・コアの印・制圧の棒",
        "\tif (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); }   // 🔴 HUD4: 得点の紋・コアの印・制圧の棒・右上のストア\n"
        "\telse if (XGearCCCfg::Hud3Live()) { DrawH3Top(Me, G); }   // 🔴 tune6 段 4b: HUD3 = 得点の板・コアの印・制圧の棒")
c = rep(c, "\tif (XGearCCCfg::Hud3Live()) { DrawH3Allies(Me, G); }   // 🔴 tune6 段 4b",
        "\tif (XGearCCCfg::Hud4Live()) { DrawH4Allies(Me, G); }   // 🔴 HUD4: 味方の列 = ally_list4 / ally_row + ロゴ（自チームの色）\n"
        "\telse if (XGearCCCfg::Hud3Live()) { DrawH3Allies(Me, G); }   // 🔴 tune6 段 4b")
c = rep(c, "\tif (XGearCCCfg::Hud3Live()) { return DrawH3Feed(Me, G); }   // 🔴 tune6 段 4b",
        "\tif (XGearCCCfg::Hud4Live()) { return DrawH4Feed(Me, G); }   // 🔴 HUD4: 撃破の札 = 行の板 + ロゴの札（それぞれのチームの色）\n"
        "\tif (XGearCCCfg::Hud3Live()) { return DrawH3Feed(Me, G); }   // 🔴 tune6 段 4b")
# 自分のパネル = HUD4 の時は DrawH4Panel（ブーストの計器は HUD3 の手のまま共通）
c = rep(c, "\tif (!bDead) { LookRespawnTot = 0.f; LookDeadT = -1.f; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }\n\tconst float Al1 = bDead ? 0.50f : 1.f;\n",
        "\tif (!bDead) { LookRespawnTot = 0.f; LookDeadT = -1.f; LookKillerDt = 99.f; LookKillerTeam = -1; LookKillerRole = -1; LookKillerName.Reset(); }\n"
        "\tif (XGearCCCfg::Hud4Live()) { DrawH4Panel(Me, G); }   // 🔴 HUD4: 自分のパネル（下のブーストの計器は共通）\n"
        "\telse\n"
        "\t{\n"
        "\tconst float Al1 = bDead ? 0.50f : 1.f;\n")
c = rep(c, "\t// 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34 末尾）: 新しい走行（型 1）の仮のブーストの計器 = 飛行・突進の間だけ",
        "\t}   // 🔴 HUD4: ここまで HUD3 の自分のパネル\n"
        "\t// 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34 末尾）: 新しい走行（型 1）の仮のブーストの計器 = 飛行・突進の間だけ")
# ブーストの計器（案 2）の受け = boost_gauge
c = rep(c, "\t\t\t\tif (HasPart(TEXT(\"H3_bar_track\"))) { LTex3(Tx, Ty, Tw, 55.f * Stb, TEXT(\"H3_bar_track\"), 48.f, 48.f, Tr); }",
        "\t\t\t\tif (GH4Live) { const float Sg = (13.f * Stb) / 28.f; H4Part3(TEXT(\"boost_gauge\"), XGearCCHudPartsGen::H4I_boost_gauge, Tx + 27.f * Stb - 16.f * Sg, Ty + 22.f * Stb - 15.f * Sg, (Tw - 61.f * Stb) + 32.f * Sg, 59.f * Sg, 60.f, 60.f, Ae); }   // 🔴 HUD4: 溝 = 中身の箱\n"
        "\t\t\t\t\telse if (HasPart(TEXT(\"H3_bar_track\"))) { LTex3(Tx, Ty, Tw, 55.f * Stb, TEXT(\"H3_bar_track\"), 48.f, 48.f, Tr); }")
# キーの札
c = rep(c, "\t\t\t\tif (G6 && HasPart(TEXT(\"U88\"))) { LPart(TEXT(\"U88\"), 64, Xc - Kw * XGearCCHudPartsGen::U88_Aspect * 0.5f, Ky, Kw * XGearCCHudPartsGen::U88_Aspect, Kw, XGearCCHudPartsGen::U88_Box, 1.f, bReadyA ?",
        "\t\t\t\tif (GH4Live) { H4Key(Xc, Ky, Kw, bReadyA); }   // 🔴 HUD4: キーの札 = keycap\n"
        "\t\t\t\telse if (G6 && HasPart(TEXT(\"U88\"))) { LPart(TEXT(\"U88\"), 64, Xc - Kw * XGearCCHudPartsGen::U88_Aspect * 0.5f, Ky, Kw * XGearCCHudPartsGen::U88_Aspect, Kw, XGearCCHudPartsGen::U88_Box, 1.f, bReadyA ?")
c = rep(c, "\t\t\t\tif (G6 && HasPart(TEXT(\"U88\"))) { LPart(TEXT(\"U88\"), 64, Xc - Kw * XGearCCHudPartsGen::U88_Aspect * 0.5f, Ky, Kw * XGearCCHudPartsGen::U88_Aspect, Kw, XGearCCHudPartsGen::U88_Box, 1.f, bReady ?",
        "\t\t\t\tif (GH4Live) { H4Key(Xc, Ky, Kw, bReady); }   // 🔴 HUD4: キーの札 = keycap\n"
        "\t\t\t\telse if (G6 && HasPart(TEXT(\"U88\"))) { LPart(TEXT(\"U88\"), 64, Xc - Kw * XGearCCHudPartsGen::U88_Aspect * 0.5f, Ky, Kw * XGearCCHudPartsGen::U88_Aspect, Kw, XGearCCHudPartsGen::U88_Box, 1.f, bReady ?")
# 右の丸 = ult_ring
c = rep(c, "\t\tif (bU89)\n\t\t{\n\t\t\t// 🔴 見え 6: 右の円 = ガラスの輪 U89",
        "\t\tif (GH4Live)\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4: 右の丸 = ult_ring（点線の輪・輪の中心と半径 = 生成物の測り）+ すりガラス。溜まりの弧は輪の内（半径 0.80）\n"
        "\t\t\tusing namespace XGearCCHudPartsGen;\n"
        "\t\t\tconst float Sr = R5 / FMath::Max(1.f, H4_ULT_Ring[2]);\n"
        "\t\t\tH4Part(TEXT(\"ult_ring\"), H4I_ult_ring, Cx5 - H4_ULT_Ring[0] * Sr, Cy5 - H4_ULT_Ring[1] * Sr, Sr);\n"
        "\t\t\tRa = R5 * 0.80f;\n"
        "\t\t}\n"
        "\t\telse if (bU89)\n\t\t{\n\t\t\t// 🔴 見え 6: 右の円 = ガラスの輪 U89")
# 地図の枠 = minimap_frame
c = rep(c, "\tif (G6 && HasPart(TEXT(\"U87\")))\n\t{\n\t\t// 🔴 見え 6（Ric 2026-11-25）: 地図 = ガラスの八角 U87",
        "\tif (GH4Live)\n"
        "\t{\n"
        "\t\t// 🔴 HUD4: 地図の枠 = minimap_frame（八角・線の箱 8〜422 × 13〜422 = 中心 215, 217.5）を八角の箱に合わせる + すりガラス\n"
        "\t\tconst float Sm = FMath::Min(Ow5 / 414.f, Oh5 / 409.f);\n"
        "\t\tH4Part(TEXT(\"minimap_frame\"), XGearCCHudPartsGen::H4I_minimap_frame, Ox5 + Ow5 * 0.5f - 215.f * Sm, Oy5 + Oh5 * 0.5f - 217.5f * Sm, Sm);\n"
        "\t}\n"
        "\telse if (G6 && HasPart(TEXT(\"U87\")))\n\t{\n\t\t// 🔴 見え 6（Ric 2026-11-25）: 地図 = ガラスの八角 U87")
# 味方の名札 = chip/（自チームの色）
c = rep(c, "\tif (b5T) { const float ThT = FMath::Max(1.5f, H * 0.0018f), R5 = Es * 0.66f;",
        "\tif (XGearCCCfg::Hud4Live() && MarkTeam >= 0) { H4Img(H4ChipNm(Ri, XGearCCCfg::TeamIsBlue(MarkTeam, XGearCCCfg::LocalTeam(GetWorld()))), X0 + Es * 0.5f, Cy, Es * 1.32f, Col.A); ++GH4N[5]; }   // 🔴 HUD4（Ric 2026-12-14 02:02）: 味方の名札 = ロゴの札 chip/（自チームの色）\n"
        "\telse if (b5T) { const float ThT = FMath::Max(1.5f, H * 0.0018f), R5 = Es * 0.66f;")
# 復帰の輪: HUD4 = respawn_ring（輪 + 台）+ 倒した敵の logo_team
c = rep(c, "\t\tLTex(Cx - 141.f * Sr, Cy - 141.f * Sr, Tw, Th, TEXT(\"H3_respawn_ring_track\"));",
        "\t\t\tif (XGearCCCfg::Hud4Live())\n"
        "\t\t\t{\n"
        "\t\t\t\t// 🔴 HUD4: 復帰の輪 = respawn_ring（二重の輪 + 角だけのひし形の台・輪の中心と半径 = 生成物の測り）+ すりガラス\n"
        "\t\t\t\tusing namespace XGearCCHudPartsGen;\n"
        "\t\t\t\tconst float S4 = Rr / FMath::Max(1.f, H4_RR_Ring[2]);\n"
        "\t\t\t\tH4Part(TEXT(\"respawn_ring\"), H4I_respawn_ring, Cx - H4_RR_Ring[0] * S4, Cy - H4_RR_Ring[1] * S4, S4, 1.f, 1.f, false, true);\n"
        "\t\t\t}\n"
        "\t\t\telse { LTex(Cx - 141.f * Sr, Cy - 141.f * Sr, Tw, Th, TEXT(\"H3_respawn_ring_track\")); }")
c = rep(c, "\t\tif (LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine)\n\t\t{\n\t\t\tconst float* SkR = XGearCCHudPartsGen::H3_RS_Sock;",
        "\t\t\tif (LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine && XGearCCCfg::Hud4Live())\n"
        "\t\t\t{\n"
        "\t\t\t\t// 🔴 HUD4（Ric 2026-12-14 02:02）: 復帰の輪の印 = 自分を倒した敵のロールの logo_team/（その敵のチームの色）を、輪の上のひし形の台の中へ\n"
        "\t\t\t\tusing namespace XGearCCHudPartsGen;\n"
        "\t\t\t\tconst float S4 = Rr / FMath::Max(1.f, H4_RR_Ring[2]);\n"
        "\t\t\t\tconst float Sx = Cx + (H4_RR_Sock[0][0] - H4_RR_Ring[0]) * S4, Sy4 = Cy + (H4_RR_Sock[0][1] - H4_RR_Ring[1]) * S4;\n"
        "\t\t\t\tH4Img(H4LogoTeamNm(LookKillerRole, XGearCCCfg::TeamIsBlue(LookKillerTeam, Mine)), Sx, Sy4, H4_RR_Sock[0][2] * 2.f * 0.86f * S4, 1.f, true);\n"
        "\t\t\t\t++GH3KillerN; ++GH4N[2];\n"
        "\t\t\t}\n"
        "\t\t\telse if (LookKillerRole >= 0 && LookKillerTeam >= 0 && LookKillerTeam != Mine)\n\t\t\t{\n\t\t\t\tconst float* SkR = XGearCCHudPartsGen::H3_RS_Sock;")
save(C, c)
commit()
print("OK p3 (本体の関数は p4)")
