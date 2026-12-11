# -*- coding: utf-8 -*-
# tune6 段 4b の直し 2（批評 = 明るい床の上で沈む）: ① 倒れている間のパネル・味方の行 = 色で暗くして、下の暗い板は薄くしない（前 = 全体を半透明 = 白い床の上で乳白色に見えた）
#   ② 復帰待ちの輪と数字に暗い下敷き（輪の内側の暗い円 + 輪の下の暗い縁・濃さ = xgear.CCHud3Back に比例）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCHUDLook.cpp")
s = tp.rep(s, T + "void H3Part(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false)",
           T + "//   Bright < 1 = 枠の色だけ暗くする（倒れている間）= 下の暗い板は薄くしない（批評: 全体を半透明にすると白い床の上で乳白色に見えた）" + tp.NL
           + T + "void H3Part(const TCHAR* Id, float X, float Y, float S, float Alpha = 1.f, bool bOver = false, float Bright = 1.f)")
s = tp.rep(s, T + T + "LTex(X, Y, Wd, Hd, Id, FLinearColor(1.f, 1.f, 1.f, Alpha), 0.f, bOver);" + tp.NL + T + "}",
           T + T + "LTex(X, Y, Wd, Hd, Id, FLinearColor(Bright, Bright, Bright, Alpha), 0.f, bOver);" + tp.NL + T + "}" + tp.NL
           + T + "// 塗った円（下敷き）= 3 画素の横の帯を重ねずに並べる" + tp.NL
           + T + "void H3Disc(UCanvas* C, float Cx, float Cy, float R, const FLinearColor& Col)" + tp.NL + T + "{" + tp.NL
           + T + T + "if (R <= 2.f || Col.A <= 0.01f) { return; }" + tp.NL
           + T + T + "const float Step = 3.f;" + tp.NL
           + T + T + "for (float Y = FMath::FloorToFloat(Cy - R); Y < Cy + R; Y += Step)" + tp.NL + T + T + "{" + tp.NL
           + T + T + T + "const float Dy = (Y + Step * 0.5f) - Cy;" + tp.NL
           + T + T + T + "if (FMath::Abs(Dy) >= R) { continue; }" + tp.NL
           + T + T + T + "const float Hf = FMath::Sqrt(R * R - Dy * Dy);" + tp.NL
           + T + T + T + "LTile(C, FMath::RoundToFloat(Cx - Hf), Y, FMath::RoundToFloat(Hf * 2.f), Step, Col);" + tp.NL
           + T + T + "}" + tp.NL + T + "}")
# 味方の行
s = tp.rep(s, "H3Part(TEXT(\"H3_ally_row\"), X0, Y0, Sa, Al1);", "H3Part(TEXT(\"H3_ally_row\"), X0, Y0, Sa, 1.f, false, A->bDead ? 0.50f : 1.f);   // 倒れている行 = 枠の色だけ暗く")
s = tp.rep(s, "const float Y0 = 36.7f * U + Pitch * float(i), Al1 = A->bDead ? 0.55f : 1.f;", "const float Y0 = 36.7f * U + Pitch * float(i);")
# 自分のパネル
s = tp.rep(s, "H3Part(TEXT(\"H3_player_panel\"), X0, Y0, Sp, Al1);", "H3Part(TEXT(\"H3_player_panel\"), X0, Y0, Sp, 1.f, false, Al1);   // 倒れている間 = 枠の色だけ暗く（暗い板はそのまま）")
s = tp.rep(s, "LTex(Tx, Ty, 337.f * St, 55.f * St, TEXT(\"H3_bar_track\"), FLinearColor(1.f, 1.f, 1.f, Al1));", "LTex(Tx, Ty, 337.f * St, 55.f * St, TEXT(\"H3_bar_track\"), FLinearColor(Al1, Al1, Al1, 1.f));")
# 復帰待ちの下敷き
s = tp.rep(s, T + "{" + tp.NL + T + T + "const float Sr = Rr / 119.f, Tw = 283.f * Sr, Th = 284.f * Sr;",
           T + "{" + tp.NL
           + T + T + "// 🔴 批評（明るい床の上で数字と輪が沈む）: 暗い下敷き = 輪の内側の暗い円 + 輪の下の暗い縁。濃さは枠の下の暗い板の口（xgear.CCHud3Back）に比例（0 = 敷かない）" + tp.NL
           + T + T + "const float Ba = XGearCCCfg::Hud3Back();" + tp.NL
           + T + T + "if (Ba > 0.01f)" + tp.NL + T + T + "{" + tp.NL
           + T + T + T + "H3Disc(Canvas, Cx, Cy, Rr - 2.f * U, FLinearColor(0.f, 0.01f, 0.04f, Ba * 0.62f));" + tp.NL
           + T + T + T + "H3Arc(Cx, Cy, Rr, 1.f, FLinearColor(0.f, 0.f, 0.02f, Ba * 0.80f), 13.f * U);" + tp.NL
           + T + T + "}" + tp.NL
           + T + "}" + tp.NL
           + T + "{" + tp.NL + T + T + "const float Sr = Rr / 119.f, Tw = 283.f * Sr, Th = 284.f * Sr;")
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
print("s4c ok")
