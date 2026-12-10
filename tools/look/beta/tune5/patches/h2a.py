# -*- coding: utf-8 -*-
# Ric 2026-12-10 17:30〜17:52（試合中の HUD = クロスヘアと敵の印の差し替え・docs/94 §2.12）: XGearCCHUD.cpp
#   照準 = 部品 T_CC_HX_<色>_<役>（自分のロールの形）。位置は画面の中心のまま・絵の狙いの点 = 板の真ん中（tools/ui/xgear_ui_prep.py が測って置いた）
#   敵の印 = 部品 T_CC_HM_<色>_<役>（役の印つきの盾）+ 体力の棒 T_CC_HB_<色>（塗りの割合で切る）。🔴 出る条件・値の出どころは前のまま（描く形だけ替える）
#   色 = xgear.CCHudTeamArt 0（既定）= 画面の色の決まりに合わせる（自分のチーム = blue・相手 = red = 相対色）/ 1 = チームの番号で決める（A = blue・B = red）
#   口 xgear.CCHudMatchParts 1（既定）/ 0 = 前の線の形。部品が無い = 🔴 を 1 回出して前の線の形で描く。今の見え（見え 5 以上のガラスの見え）だけ = 前の見えは触らない
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
s = tp.load("XGearCCHUD.cpp")

s = tp.ins_after(s, '#include "Engine/Texture2D.h"', ['#include "XGearCCHudPartsGen.h"   // Ric 2026-12-10: 試合中の HUD の部品の数（絵の箱・棒の芯）'])

HELP = [
    "// ════ 🔴 Ric 2026-12-10（docs/94 §2.12）: 試合中の HUD の部品 = クロスヘア（自分のロール）と敵の印（相手のロール）+ 体力の棒 ════",
    "static int32 GXGearCCHudMatchParts = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCHudMatchParts(TEXT(\"xgear.CCHudMatchParts\"), GXGearCCHudMatchParts,",
    T + "TEXT(\"CC Ric 2026-12-10: 1 = 照準と敵の印を部品の絵で描く（既定・照準 = 自分のロールの形 / 敵の印 = 相手のロールの印 + 体力の棒）/ 0 = 前の線の形\"));",
    "static int32 GXGearCCHudTeamArt = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCHudTeamArt(TEXT(\"xgear.CCHudTeamArt\"), GXGearCCHudTeamArt,",
    T + "TEXT(\"CC Ric 2026-12-10: 部品の色の決め方。0 = 画面の色の決まりに合わせる（既定・自分のチーム = 青の絵・相手 = 赤の絵 = 機体の光・括弧と同じ色）/ 1 = チームの番号で決める（A = 青の絵・B = 赤の絵）\"));",
    "static float GXGearCCHudXhairK = 1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCHudXhairK(TEXT(\"xgear.CCHudXhairK\"), GXGearCCHudXhairK, TEXT(\"CC Ric 2026-12-10: 部品の照準の大きさの倍率（既定 1.0 = 板の一辺が画面の高さの 0.105）\"));",
    "static float GXGearCCHudMarkK = 1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCHudMarkK(TEXT(\"xgear.CCHudMarkK\"), GXGearCCHudMarkK, TEXT(\"CC Ric 2026-12-10: 部品の敵の印の大きさの倍率（既定 1.0 = 絵の幅が画面の高さの 0.064〔40 m の内〕〜 0.038〔遠く〕）\"));",
    "static int32 GXGearCCHudMatchN[4] = { 0, 0, 0, 0 };   // 記録: 部品の照準を描いたフレーム・部品の敵の印・部品の体力の棒・前の線の形の敵の印",
    "// 色の番号（0 = 青の絵 / 1 = 赤の絵）",
    "static int32 XGearCCHudArtCol(int32 Team, int32 LocalTeam) { return (GXGearCCHudTeamArt != 0) ? ((Team == 0) ? 0 : 1) : ((Team == LocalTeam) ? 0 : 1); }",
    "// 部品の絵（Kind 0 = 照準 HX / 1 = 敵の印 HM / 2 = 体力の棒 HB〔Role は見ない〕）。無い = 🔴 を 1 回出して nullptr（呼ぶ側は前の線の形で描く）",
    "static UTexture2D* XGearCCHudMatchTex(int32 Kind, int32 Col, int32 Role)",
    "{",
    T + "static UTexture2D* Tex[3][2][5] = {};",
    T + "static bool bTried[3][2][5] = {};",
    T + "static bool bSaid = false;",
    T + "static const TCHAR* const Pre[3] = { TEXT(\"HX\"), TEXT(\"HM\"), TEXT(\"HB\") };",
    T + "static const TCHAR* const RoleKey[5] = { TEXT(\"assault\"), TEXT(\"defender\"), TEXT(\"support\"), TEXT(\"operator\"), TEXT(\"jammer\") };   // XGearCC::Roles の順",
    T + "const int32 K = FMath::Clamp(Kind, 0, 2), C = FMath::Clamp(Col, 0, 1), R = (K == 2) ? 0 : FMath::Clamp(Role, 0, 4);",
    T + "if (!bTried[K][C][R])",
    T + "{",
    T + T + "bTried[K][C][R] = true;",
    T + T + "const FString Nm = (K == 2) ? FString::Printf(TEXT(\"%s_%s\"), Pre[K], C == 0 ? TEXT(\"blue\") : TEXT(\"red\")) : FString::Printf(TEXT(\"%s_%s_%s\"), Pre[K], C == 0 ? TEXT(\"blue\") : TEXT(\"red\"), RoleKey[R]);",
    T + T + "Tex[K][C][R] = UXGearCCHudWidget::PartTex(FName(*Nm));",
    T + T + "if (!Tex[K][C][R] && !bSaid) { bSaid = true; UE_LOG(LogTemp, Error, TEXT(\"[CC-HUD] 🔴 試合中の HUD の部品が無い: T_CC_%s（tools/ue/25_import_cc_ui_parts.py が取り込む）→ この所は前の線の形で描く\"), *Nm); }",
    T + "}",
    T + "return Tex[K][C][R];",
    "}",
    "static void XGearCCHudTexTile(UCanvas* C, UTexture2D* Tx, float X, float Y, float Wd, float Ht, float U0, float V0, float U1, float V1, const FLinearColor& Col)",
    "{",
    T + "if (!C || !Tx || !Tx->GetResource() || Wd <= 0.f || Ht <= 0.f) { return; }",
    T + "FCanvasTileItem Ti(FVector2D(X, Y), Tx->GetResource(), FVector2D(Wd, Ht), FVector2D(U0, V0), FVector2D(U1, V1), Col);",
    T + "Ti.BlendMode = SE_BLEND_Translucent;",
    T + "C->DrawItem(Ti);",
    "}",
]
s = tp.ins_before(s, "// 🔴 docs/78 §5z-15: 衛星攻撃の対象が在るか（手元で分かる物だけ", HELP)

# ---- 敵の印 ----
MK = [
    "// 🔴 Ric 2026-12-10（docs/94 §2.12）: 敵の印 = 部品（相手のロールの印つきの盾 + 体力の棒）。出る条件（透明・見通し・印・当てた 2 秒）と値の出どころは上と下のまま = 描く形だけ替える",
    "//    影分身も本物と同じ絵（読むのは前と同じ Ot->RoleIdx・Ot->Team）。大きさ = 距離で変える（40 m の内 = 絵の幅 0.064 H・遠く = 0.038 H が下限）",
    "UTexture2D* MkTex = (GXGearCCHudMatchParts != 0 && LookIsList() && LookIsGlass() && !bAlly) ? XGearCCHudMatchTex(1, XGearCCHudArtCol(Ot->Team, Me->Team), Ot->RoleIdx) : nullptr;",
    "UTexture2D* MkBar = MkTex ? XGearCCHudMatchTex(2, XGearCCHudArtCol(Ot->Team, Me->Team), 0) : nullptr;",
    "const int32 MkCi = XGearCCHudArtCol(Ot->Team, Me->Team), MkRi = FMath::Clamp(int32(Ot->RoleIdx), 0, 4);",
    "const float MkW = H * FMath::Clamp(0.064f * 40.f / FMath::Max(DistM, 20.f), 0.038f, 0.064f) * FMath::Clamp(GXGearCCHudMarkK, 0.3f, 3.f);   // 絵の幅（画素）",
    "const float MkBarS = MkW * 0.92f * 256.f / FMath::Max(1.f, XGearCCHudPartsGen::HB_Core[MkCi][2] - XGearCCHudPartsGen::HB_Core[MkCi][0]);   // 棒の板（256 × 64）の幅 = 芯の幅が絵の幅の 0.92",
    "const float MkBarH = MkBarS * (XGearCCHudPartsGen::HB_Core[MkCi][3] - XGearCCHudPartsGen::HB_Core[MkCi][1]) / 256.f;   // 棒の芯の高さ",
    "const float MkBarTop = float(Sp.Y) + R - MkBarH;   // 棒の芯の上の端（下の端 = 前の ▽ の下の端 = 括弧の上の辺のすぐ上）。棒が出ていない間も場所は空けておく = 印が上下に跳ねない",
]
s = tp.ins_after(s, "const float MkT = bV2 ? 4.f : 2.5f;", MK)

T5, T6 = T * 5, T * 6
a = T5 + "if (LookIsList())" + NL + T5 + "{" + NL + T6 + "// 🔴 批評役 3 ラウンド目: 相手 = 逆三角 ▽・味方 = 菱形 ◇"
b = (T5 + "if (MkTex)" + NL + T5 + "{" + NL +
     T6 + "// 当てた直後（0.25 秒）= 印が 1.3 倍（前の「白く大きい菱形」の代わり = 当たった相手の側に出る手応え）" + NL +
     T6 + "float MkPop = 1.f;" + NL +
     T6 + "if (bV2) { if (const FVector2f* HsP = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot))) { if (HsP->X > 1.75f) { MkPop = 1.3f; } } }" + NL +
     T6 + "const float* Bx4 = XGearCCHudPartsGen::HM_Box[MkCi][MkRi];" + NL +
     T6 + "const float MkS = MkW * 256.f / FMath::Max(1.f, Bx4[2] - Bx4[0]);          // 印の板（256 四方）の一辺" + NL +
     T6 + "const float ArtH = MkS * (Bx4[3] - Bx4[1]) / 256.f;" + NL +
     T6 + "const float ArtCy = MkBarTop - H * 0.003f - ArtH * 0.5f;                  // 絵の真ん中（絵の下の先 = 棒の芯のすぐ上）" + NL +
     T6 + "const float Sd = MkS * MkPop;" + NL +
     T6 + "XGearCCHudTexTile(Canvas, MkTex, float(Sp.X) - Sd * (Bx4[0] + Bx4[2]) * 0.5f / 256.f, ArtCy - Sd * (Bx4[1] + Bx4[3]) * 0.5f / 256.f, Sd, Sd, 0.f, 0.f, 1.f, 1.f, FLinearColor::White);" + NL +
     T6 + "++GXGearCCHudMatchN[1];" + NL +
     T5 + "}" + NL +
     T5 + "else if (LookIsList())" + NL + T5 + "{" + NL + T6 + "if (!bAlly) { ++GXGearCCHudMatchN[3]; }" + NL + T6 + "// 🔴 批評役 3 ラウンド目: 相手 = 逆三角 ▽・味方 = 菱形 ◇")
s = tp.rep(s, a, b)

a = T5 + "if (bV2 && !bAlly)" + NL + T5 + "{" + NL + T6 + "// 🔴 段 6 b: 当てた直後（0.25 秒）= 印が白く大きく"
b = T5 + "if (bV2 && !bAlly && !MkTex)" + NL + T5 + "{" + NL + T6 + "// 🔴 段 6 b: 当てた直後（0.25 秒）= 印が白く大きく"
s = tp.rep(s, a, b)

s = tp.sub_line(s, "LookTagAt(Sp.X, Sp.Y - R - H * 0.004f, Ot->RoleIdx, FString(), Tc); }",
                "if (LookIsGlass()) { LookTagAt(Sp.X, Sp.Y - R - H * 0.004f", "if (MkTex) { }   /* 部品の印に役の印が入っている = 紋章は出さない */ else if (LookIsGlass()) { LookTagAt(Sp.X, Sp.Y - R - H * 0.004f")
s = tp.sub_line(s, "LookTagAt(Sp.X, By - Bh * 1.2f, Ot->RoleIdx, (bAlly && DistM <= 45.f) ? Ot->NameTag : FString(), Tc); }",
                "if (LookIsGlass()) { LookTagAt(Sp.X, By - Bh * 1.2f", "if (MkTex) { } else if (LookIsGlass()) { LookTagAt(Sp.X, By - Bh * 1.2f")

a = (T5 + "DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), Bx - 1.f, By - 1.f, Bw + 2.f, Bh + 2.f);" + NL +
     T5 + "DrawRect(Tc, Bx, By, Bw * FMath::Clamp(BarHP / Ot->MaxHP, 0.f, 1.f), Bh);")
b = (T5 + "if (MkTex && MkBar)" + NL + T5 + "{" + NL +
     T6 + "// 体力の棒 = 部品（満タンの絵を薄く下に敷き、塗りの割合の所まで左から切って重ねる）。値 = 上の BarHP（前と同じ出どころ）" + NL +
     T6 + "const float* Cr = XGearCCHudPartsGen::HB_Core[MkCi];" + NL +
     T6 + "const float Kb = FMath::Clamp(BarHP / Ot->MaxHP, 0.f, 1.f);" + NL +
     T6 + "const float BX0 = float(Sp.X) - MkBarS * (Cr[0] + Cr[2]) * 0.5f / 256.f, BY0 = MkBarTop - MkBarS * Cr[1] / 256.f, BHt = MkBarS * 0.25f;" + NL +
     T6 + "XGearCCHudTexTile(Canvas, MkBar, BX0, BY0, MkBarS, BHt, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.35f, 0.35f, 0.40f, 0.55f));" + NL +
     T6 + "const float Ucut = (Cr[0] + (Cr[2] - Cr[0]) * Kb) / 256.f;" + NL +
     T6 + "if (Kb > 0.f) { XGearCCHudTexTile(Canvas, MkBar, BX0, BY0, MkBarS * Ucut, BHt, 0.f, 0.f, Ucut, 1.f, FLinearColor::White); }" + NL +
     T6 + "++GXGearCCHudMatchN[2];" + NL +
     T5 + "}" + NL +
     T5 + "else" + NL + T5 + "{" + NL +
     T5 + "DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), Bx - 1.f, By - 1.f, Bw + 2.f, Bh + 2.f);" + NL +
     T5 + "DrawRect(Tc, Bx, By, Bw * FMath::Clamp(BarHP / Ot->MaxHP, 0.f, 1.f), Bh);" + NL +
     T5 + "}")
s = tp.rep(s, a, b)

# ---- 照準 ----
XH = [
    "// 🔴 Ric 2026-12-10（docs/94 §2.12）: 照準 = 部品（自分のロールの形・色 = 自分のチーム）。位置は画面の中心のまま（狙いの決まり = 動かさない）。",
    "//    絵の狙いの点は板の真ん中に在る（道具が 1 枚ずつ測って置いた）・一辺は偶数の画素 = 板の真ん中が中心の画素の境に乗る。当たりの印・右クリックの線・被弾の弧は前のまま（別の所で描く）",
    "bool bPartX = false;",
    "if (GXGearCCHudMatchParts != 0 && LookIsGlass5())",
    "{",
    T + "if (UTexture2D* TxX = XGearCCHudMatchTex(0, XGearCCHudArtCol(Me->Team, Me->Team), Me->RoleIdx))",
    T + "{",
    T + T + "const float Sx = 2.f * FMath::RoundToFloat(H * 0.105f * FMath::Clamp(GXGearCCHudXhairK, 0.3f, 3.f) * 0.5f);",
    T + T + "XGearCCHudTexTile(Canvas, TxX, Cx - Sx * 0.5f, Cy - Sx * 0.5f, Sx, Sx, 0.f, 0.f, 1.f, 1.f, FLinearColor(1.f, 1.f, 1.f, 0.95f));",
    T + T + "bPartX = true;",
    T + T + "++GXGearCCHudMatchN[0];",
    T + T + "// 記録（10 秒ごと・世界が替わると時刻が 0 へ戻る = 小さくなったら数え直す）",
    T + T + "static double NextLog = 0.0;",
    T + T + "const double NowL = GetWorld()->GetTimeSeconds();",
    T + T + "if (NowL < NextLog - 11.0) { NextLog = 0.0; }",
    T + T + "if (NowL >= NextLog)",
    T + T + "{",
    T + T + T + "NextLog = NowL + 10.0;",
    T + T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 試合中の HUD の部品（xgear.CCHudMatchParts %d・色の決め方 xgear.CCHudTeamArt %d）: 照準 = 役 %d・%s の絵・一辺 %.0f px（画面 %.0f × %.0f・中心 %.1f, %.1f）｜ この 10 秒: 照準 %d フレーム・敵の印 %d・体力の棒 %d・前の線の形の敵の印 %d\"),",
    T + T + T + T + "GXGearCCHudMatchParts, GXGearCCHudTeamArt, int32(Me->RoleIdx), XGearCCHudArtCol(Me->Team, Me->Team) == 0 ? TEXT(\"青\") : TEXT(\"赤\"), Sx, W, H, Cx, Cy, GXGearCCHudMatchN[0], GXGearCCHudMatchN[1], GXGearCCHudMatchN[2], GXGearCCHudMatchN[3]);",
    T + T + T + "GXGearCCHudMatchN[0] = GXGearCCHudMatchN[1] = GXGearCCHudMatchN[2] = GXGearCCHudMatchN[3] = 0;",
    T + T + "}",
    T + "}",
    "}",
]
s = tp.ins_after(s, "const float D4[4][4] = { { -G - L, 0.f, -G, 0.f }", XH)
T2, T3 = T * 2, T * 3
a = T2 + "if (LookIsGlass5())" + NL + T2 + "{" + NL + T3 + "// 🔴 見え 5（お手本の照準）"
b = T2 + "if (bPartX) { }" + NL + T2 + "else if (LookIsGlass5())" + NL + T2 + "{" + NL + T3 + "// 🔴 見え 5（お手本の照準）"
s = tp.rep(s, a, b)

tp.save("XGearCCHUD.cpp", s)
tp.commit()
