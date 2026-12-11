# -*- coding: utf-8 -*-
# tune6 段 4b の直し（1 回目の枚から）: ① 復帰待ちの輪の太い弧 = 短い線を重ねて描く（Slate の太い折れ線は短い区間で消えた = 細い芯だけ見えていた）
#   ② 復帰待ちの間は照準を描かない（輪の中の数字に重なった）③ 倒された最初のフレーム（復帰の時刻がまだ届いていない）= 数字と輪を出さない
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, T + "// 輪の弧（上から時計回りに Frac の分）= 折れ線 1 本（継ぎ目が出ない）" + tp.NL + T + "void H3Arc(float Cx, float Cy, float R, float Frac, const FLinearColor& Col, float Th)" + tp.NL + T + "{" + tp.NL
           + T + T + "Frac = FMath::Clamp(Frac, 0.f, 1.f);" + tp.NL + T + T + "if (!GL || Frac <= 0.002f) { return; }",
           T + "// 輪の弧（上から時計回りに Frac の分）。細い線 = 折れ線 1 本（継ぎ目が出ない）/ 太い線（3 画素より太い）= 短い線を少し重ねて並べる（Slate の太い折れ線は短い区間で消える = 1 回目の枚）" + tp.NL
           + T + "void H3Arc(float Cx, float Cy, float R, float Frac, const FLinearColor& Col, float Th)" + tp.NL + T + "{" + tp.NL
           + T + T + "Frac = FMath::Clamp(Frac, 0.f, 1.f);" + tp.NL + T + T + "if (!GL || Frac <= 0.002f) { return; }" + tp.NL
           + T + T + "if (Th > 3.f)" + tp.NL + T + T + "{" + tp.NL
           + T + T + T + "const int32 Ns = FMath::Max(2, FMath::CeilToInt(96.f * Frac));" + tp.NL
           + T + T + T + "const float Da = UE_TWO_PI * Frac / float(Ns), Ov = Da * 0.18f;" + tp.NL
           + T + T + T + "for (int32 k = 0; k < Ns; ++k)" + tp.NL + T + T + T + "{" + tp.NL
           + T + T + T + T + "const float A0 = -UE_HALF_PI + Da * float(k) - (k > 0 ? Ov : 0.f), A1 = -UE_HALF_PI + Da * float(k + 1) + (k < Ns - 1 ? Ov : 0.f);" + tp.NL
           + T + T + T + T + "FXGearCCHudLine Ln; Ln.A = FVector2f(Cx + FMath::Cos(A0) * R, Cy + FMath::Sin(A0) * R); Ln.B = FVector2f(Cx + FMath::Cos(A1) * R, Cy + FMath::Sin(A1) * R); Ln.Col = Col; Ln.Th = Th;" + tp.NL
           + T + T + T + T + "GL->Lines.Add(Ln);" + tp.NL + T + T + T + "}" + tp.NL + T + T + T + "return;" + tp.NL + T + T + "}")
s = tp.rep(s, T + "const float Rem = FMath::Max(0.f, RemR);" + tp.NL + T + "if (Rem > LookRespawnTot) { LookRespawnTot = Rem; }" + tp.NL
           + T + "const float K0 = LookRespawnTot > 0.1f ? FMath::Clamp(1.f - Rem / LookRespawnTot, 0.f, 1.f) : 1.f, Frac = XGearCCCfg::Hud3Ring() == 1 ? 1.f - K0 : K0;",
           T + "const float Rem = FMath::Max(0.f, RemR);" + tp.NL + T + "if (Rem > LookRespawnTot) { LookRespawnTot = Rem; }" + tp.NL
           + T + "const bool bKnown = LookRespawnTot > 0.1f;   // 倒された最初のフレーム = 復帰の時刻がまだ届いていない（残りが負）= 数字と輪を出さない" + tp.NL
           + T + "const float K0 = bKnown ? FMath::Clamp(1.f - Rem / LookRespawnTot, 0.f, 1.f) : 0.f, Frac = !bKnown ? 0.f : (XGearCCCfg::Hud3Ring() == 1 ? 1.f - K0 : K0);")
s = tp.rep(s, T + T + "FBigNum Bn;" + tp.NL + T + T + "H3Text(Canvas, Cx, Cy - 22.f * U, FString::Printf(TEXT(\"%d\"), FMath::Max(0, FMath::CeilToInt(Rem))), FLinearColor::White, 104.f * U, 1);",
           T + T + "FBigNum Bn;" + tp.NL + T + T + "if (bKnown) { H3Text(Canvas, Cx, Cy - 22.f * U, FString::Printf(TEXT(\"%d\"), FMath::Max(0, FMath::CeilToInt(Rem))), FLinearColor::White, 104.f * U, 1); }")
tp.save("XGearCCHUDLook.cpp", s)

s = tp.load("XGearCCHUD.cpp")
s = tp.rep(s, T + T + "bool bPartX = false;" + tp.NL + T + T + "if (GXGearCCHudMatchParts != 0 && LookIsGlass5())",
           T + T + "bool bPartX = false;" + tp.NL
           + T + T + "if (Me->bDead && XGearCCCfg::Hud3Live()) { bPartX = true; }   // 🔴 tune6 段 4b: 復帰待ちの間は照準を描かない（輪の中の数字に重なる・完成の画にも無い）/ 前の HUD = 前のまま" + tp.NL
           + T + T + "else if (GXGearCCHudMatchParts != 0 && LookIsGlass5())")
tp.save("XGearCCHUD.cpp", s)
tp.commit()
print("s4b ok")
