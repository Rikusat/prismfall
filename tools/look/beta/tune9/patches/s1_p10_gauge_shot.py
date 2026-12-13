# -*- coding: utf-8 -*-
# tune9 段 1（網の監査 s1 の U-1 + 置き場の画）:
#   ① 撮る口 13（xgear.CCShotPair 13）= 時間を止めた同じ瞬間に、仮のブーストの計器の 案 1・無し・案 2・無し・案 1（2 枚目）・案 2（2 枚目）を撮る（はみ出しの画素を同じ瞬間の差で数える）
#   ② 案 1（照準の右の弧）= 細い線の継ぎ目で縞に見えた（t9_1e の画）→ 区切り 1 つを 6 本 → 16 本の線・太さ 3.2 → 4.5 px・暗い受けを少し太く
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCGameMode.cpp")
s = tp.rep(s, "else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 12))", "else if (ShotStep > 0 && (ShotMode >= 7 && ShotMode <= 13))   /* 🔴 tune9 段 1: 13 = 仮のブーストの計器 */")
s = tp.rep(s, T + T + T + "const int32 Nb = Items.Num();" + NL + T + T + T + "const int32 Ph = ShotStep - 1, Kk = Ph / 4, Jj = Ph % 4;",
           T + T + T + "// 🔴 tune9 段 1（網の監査 s1 の U-1）: 口 13 = 仮のブーストの計器（型 1・xgear.CCBoostGaugeShow 1 で出した状態で呼ぶ）のはみ出し = 同じ瞬間の 案 1・無し・案 2・無し・案 1・案 2（2 組 = 1 フレームのちらつきを数えない）" + NL
           + T + T + T + "//   🔴 時間を止めている間は計器の出入りの時計も止まる = 隠すのは置き場 0（描かない）で行う" + NL
           + T + T + T + "if (ShotMode == 13)" + NL + T + T + T + "{" + NL
           + T + T + T + T + "static const FShotItem T13[] = { { TEXT(\"gg_w0\"), TEXT(\"\") }, { TEXT(\"gg_w1\"), TEXT(\"\") }, { TEXT(\"gg_w2\"), TEXT(\"\") }," + NL
           + T + T + T + T + T + "{ TEXT(\"gg_p1\"), TEXT(\"xgear.CCBoostGaugePos=1\") }, { TEXT(\"gg_off\"), TEXT(\"xgear.CCBoostGaugePos=0\") }, { TEXT(\"gg_p2\"), TEXT(\"xgear.CCBoostGaugePos=2\") }," + NL
           + T + T + T + T + T + "{ TEXT(\"gg_off2\"), TEXT(\"xgear.CCBoostGaugePos=0\") }, { TEXT(\"gg_p1b\"), TEXT(\"xgear.CCBoostGaugePos=1\") }, { TEXT(\"gg_p2b\"), TEXT(\"xgear.CCBoostGaugePos=2\") } };" + NL
           + T + T + T + T + "for (const FShotItem& It : T13) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }" + NL
           + T + T + T + "}" + NL
           + T + T + T + "const int32 Nb = Items.Num();" + NL + T + T + T + "const int32 Ph = ShotStep - 1, Kk = Ph / 4, Jj = Ph % 4;")
tp.save("XGearCCGameMode.cpp", s)

s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, "const float Cx = W * 0.5f, Cy = H * 0.5f, R = H * 0.085f, Th = FMath::Max(2.f, 3.2f * U);",
           "const float Cx = W * 0.5f, Cy = H * 0.5f, R = H * 0.085f, Th = FMath::Max(2.5f, 4.5f * U);   // 🔴 tune9 段 1: 3.2 → 4.5 px（細い線の継ぎ目で縞に見えた）")
s = tp.rep(s, "for (int32 q = 0; q < 6; ++q) { const float B0 = From + (To - From) * float(q) / 6.f, B1 = From + (To - From) * float(q + 1) / 6.f;",
           "for (int32 q = 0; q < 16; ++q) { const float B0 = From + (To - From) * float(q) / 16.f, B1 = From + (To - From) * float(q + 1) / 16.f;")
s = tp.rep(s, "ArcSeg(Sa, Sb, FLinearColor(0.f, 0.f, 0.02f, 0.55f * Ae), Th + 2.f);", "ArcSeg(Sa, Sb, FLinearColor(0.f, 0.f, 0.02f, 0.60f * Ae), Th + 3.f);")
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
