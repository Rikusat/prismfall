# -*- coding: utf-8 -*-
# tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34 末尾）: ブーストの計器 = 新しい走行（型 1）の地上では出さない。飛行・突進の間だけ出る仮の計器（新規）を付け、置き場の案を 2 つ（口で切り替え）。
#   置き場 = xgear.CCBoostGaugePos 1 = 照準の右の弧 / 2 = スキルの列の上の棒（既定）/ 0 = 出さない。xgear.CCBoostGaugeShow 1 = 地上でも出す（画を撮る時だけ）。
#   HUD3 の部品（棒の受け H3_bar_track・斜めの棒）と色（docs/94 §2.14: 電光の青 #47a0fd・芯 #a6ffff・点火できない = 灰）。照準と左下のパネルにかぶらない。型 0 = 前のまま（HUD3 は計器を出さない）。
#   動き（決まり xgear-vfx-motion-rules）: 出る 0.15 秒（減速）・離れて 0.6 秒の後 0.35 秒で消える（加速）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCHUDLook.cpp")
s = tp.ins_before(s, "void AXGearCCHUD::DrawH3Self(AXGearCCPawn* Me, const AXGearCCGameState* G)", [
    "// 🔴 tune9 段 1（Ric 2026-12-13 08:05）: 新しい走行（型 1）の仮のブーストの計器（飛行・突進の間だけ）。置き場の案 2 つ = Ric が画で決める",
    "static int32 GXGearCCBoostGaugePos = 2, GXGearCCBoostGaugeShow = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCBoostGaugePos(TEXT(\"xgear.CCBoostGaugePos\"), GXGearCCBoostGaugePos, TEXT(\"CC tune9 仮のブーストの計器（型 1 の飛行・突進の間だけ）の置き場: 1 = 照準の右の弧 / 2 = スキルの列の上の棒（既定）/ 0 = 出さない\"));",
    "static FAutoConsoleVariableRef CVarXGearCCBoostGaugeShow(TEXT(\"xgear.CCBoostGaugeShow\"), GXGearCCBoostGaugeShow, TEXT(\"CC tune9 仮のブーストの計器: 1 = 型 1 なら地上でも出す（置き場の画を撮る時だけ・既定 0）\"));",
    "",
])
_B = [
    "// 🔴 tune9 段 1（Ric 2026-12-13 08:05・docs/78 §5z-34 末尾）: 新しい走行（型 1）の仮のブーストの計器 = 飛行・突進の間だけ（地上の Space は残量を使わない = 出さない）。",
    "//    置き場 = xgear.CCBoostGaugePos（1 = 照準の右の弧 / 2 = スキルの列の上の棒）。HUD3 の部品と色（電光の青・Space の間 = 芯の色・点火できない = 灰）。照準と左下のパネルにかぶらない",
    "{",
    "\tstatic float GBtA = 0.f, GBtHold = 0.f;",
    "\tconst UXGearCCMovement* Mb = Me->Move;",
    "\tconst bool bKind1 = Mb && Mb->MoveKind == 1 && Mb->HasBoost() && GXGearCCBoostGaugePos != 0;",
    "\tconst bool bOnB = bKind1 && !bDead && (Mb->bFlying || Mb->DashT > 0.f || GXGearCCBoostGaugeShow != 0);",
    "\tif (bOnB) { GBtHold = 0.6f; GBtA = FMath::Min(1.f, GBtA + Dt / 0.15f); }",
    "\telse if (GBtHold > 0.f && bKind1) { GBtHold -= Dt; }",
    "\telse { GBtHold = 0.f; GBtA = FMath::Max(0.f, GBtA - Dt / 0.35f); }",
    "\tif (GBtA > 0.001f && Mb && bKind1)",
    "\t{",
    "\t\tconst float Ae = bOnB ? (1.f - FMath::Square(1.f - GBtA)) : (GBtA * GBtA);   // 出る = 減速・消える = 加速",
    "\t\tconst float Km = FMath::Clamp(Mb->BoostMeter, 0.f, 1.f);",
    "\t\tconst bool bLowB = Mb->BoostMeter < Mb->BoostMinStart || Mb->bBoostLock;",
    "\t\tconst FLinearColor FillB = bLowB ? FLinearColor(0.55f, 0.58f, 0.64f, 0.92f * Ae) : (Mb->bBoosting ? FLinearColor(0.65f, 1.f, 1.f, 0.98f * Ae) : FLinearColor(0.28f, 0.63f, 0.99f, 0.95f * Ae));",
    "\t\tif (GXGearCCBoostGaugePos == 1)",
    "\t\t{",
    "\t\t\t// 案 1 = 照準の右の弧: 中心 = 画面の中心（照準）・半径 = 高さ × 0.085（照準 v5 の 0.175 倍 = 幅 1600 で約 45 px の外）・右の −35°〜+35°・6 つに区切って下から満ちる",
    "\t\t\tconst float Cx = W * 0.5f, Cy = H * 0.5f, R = H * 0.085f, Th = FMath::Max(2.f, 3.2f * U);",
    "\t\t\tconst float A0 = FMath::DegreesToRadians(35.f), Seg = FMath::DegreesToRadians(70.f) / 6.f, Gp = FMath::DegreesToRadians(2.f);",
    "\t\t\tauto ArcSeg = [&](float From, float To, const FLinearColor& Cl, float Tk)",
    "\t\t\t{",
    "\t\t\t\tfor (int32 q = 0; q < 6; ++q) { const float B0 = From + (To - From) * float(q) / 6.f, B1 = From + (To - From) * float(q + 1) / 6.f; LLine(Canvas, Cx + FMath::Cos(B0) * R, Cy + FMath::Sin(B0) * R, Cx + FMath::Cos(B1) * R, Cy + FMath::Sin(B1) * R, Cl, Tk); }",
    "\t\t\t};",
    "\t\t\tfor (int32 Sg = 0; Sg < 6; ++Sg)",
    "\t\t\t{",
    "\t\t\t\tconst float Sa = A0 - float(Sg) * Seg, Sb = Sa - Seg + Gp;   // 画面の y は下向き = +35° が下 → 下から上へ満ちる",
    "\t\t\t\tconst float Fk = FMath::Clamp(Km * 6.f - float(Sg), 0.f, 1.f);",
    "\t\t\t\tArcSeg(Sa, Sb, FLinearColor(0.f, 0.f, 0.02f, 0.55f * Ae), Th + 2.f);",
    "\t\t\t\tif (Fk > 0.f) { ArcSeg(Sa, Sa - (Seg - Gp) * Fk, FillB, Th); }",
    "\t\t\t}",
    "\t\t\tGlyphBoost(Cx + R * FMath::Cos(A0) + 10.f * U, Cy + R * FMath::Sin(A0) + 8.f * U, H * 0.0065f, FLinearColor(0.80f, 0.90f, 1.f, Ae), 1.6f);",
    "\t\t}",
    "\t\telse",
    "\t\t{",
    "\t\t\t// 案 2 = スキルの列の上の棒: 左 = スキルの列の左の端・幅 = 列の幅・列の上（棒の受け H3_bar_track + 斜めの棒 = HP と同じ作り・6 つに区切る線）",
    "\t\t\tconst bool bAlt5b = G && (G->Rule5t & 1) != 0;",
    "\t\t\tconst float Sk = H * 0.080f, Pitch = W * (bAlt5b ? 0.058f : 0.078f), Ys = H * 0.855f;",
    "\t\t\tconst float Xb0 = (LookSkillX0 > 0.f) ? LookSkillX0 : ((bAlt5b ? W * 0.331f : W * 0.340f) - Sk * 0.5f);",
    "\t\t\tconst float Wb = float(bAlt5b ? 3 : 2) * Pitch + Sk;",
    "\t\t\tconst float St = 0.55f * U, Ty = Ys - 12.f * U - 55.f * St, Tx = Xb0, Tw = Wb;",
    "\t\t\tconst FLinearColor Tr(Ae, Ae, Ae, Ae);",
    "\t\t\tif (HasPart(TEXT(\"H3_bar_track\"))) { LTex3(Tx, Ty, Tw, 55.f * St, TEXT(\"H3_bar_track\"), 48.f, 48.f, Tr); }",
    "\t\t\telse { LTile(Canvas, Tx, Ty + 18.f * St, Tw, 21.f * St, FLinearColor(0.f, 0.f, 0.02f, 0.55f * Ae)); }",
    "\t\t\tconst float Fx = Tx + 27.f * St, Fw = Tw - 61.f * St, Fy = Ty + 22.f * St, Fh = 13.f * St, Sl = 7.6f * St;",
    "\t\t\tH3Bar(Canvas, Fx, Fy, Fw * Km, Fh, Sl, FillB);",
    "\t\t\tfor (int32 Sg = 1; Sg < 6; ++Sg) { const float Xs = Fx + Fw * float(Sg) / 6.f; LLine(Canvas, Xs + Sl * 0.5f, Fy - 1.f, Xs - Sl * 0.5f, Fy + Fh + 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae), FMath::Max(1.f, 2.f * U)); }",
    "\t\t\tconst float Xm = Fx + Fw * Mb->BoostMinStart;",
    "\t\t\tLLine(Canvas, Xm, Fy - 3.f * U, Xm, Fy + Fh + 3.f * U, FLinearColor(1.f, 1.f, 1.f, 0.7f * Ae), 1.5f);",
    "\t\t\tH3Text(Canvas, Fx, Ty + 4.f * U, TEXT(\"BOOST\"), FLinearColor(H3Sub.R, H3Sub.G, H3Sub.B, Ae), 15.f * U, 0);",
    "\t\t\tH3Text(Canvas, Fx + Fw, Ty + 4.f * U, FString::Printf(TEXT(\"%d%%\"), FMath::RoundToInt(Km * 100.f)), FLinearColor(1.f, 1.f, 1.f, Ae), 15.f * U, 2);",
    "\t\t}",
    "\t}",
    "}",
]
s = tp.rep(s, NL + "}" + NL + NL + "void AXGearCCHUD::DrawH3Respawn(",
           NL + NL.join((T + x) if x else x for x in _B) + NL + "}" + NL + NL + "void AXGearCCHUD::DrawH3Respawn(")
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
