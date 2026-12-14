# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 4（shot_a2 と見本の並べ = pair_a2_m035.jpg）:
   ① 名前と見出しの字の字間（HUD4 の決まり「見出しの字は字間を広げ、計器に刻んだ見え」= docs/94 §2.15 ラフ D）= 字の一覧に字間の欄 Track（em の比）を足し、Slate の LetterSpacing で描く（数字の升の字には掛けない）
   ② 得点と時計 = 見本より小さく色が淡い → 時計 46 U・得点 40 U・チームの色を濃く（白への寄せ 0.45 → 0.15）
   ③ ラベル（HP・SHIELD）の色 = 冷たい灰と銀（見本）= (0.80, 0.85, 0.92)"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCHudWidget.h"
h = load(H)
h = rep(h, "int32 Align = 0; int32 Face = 0; };", "int32 Align = 0; int32 Face = 0; float Track = 0.f; };   // 🔴 HUD4: Track = 字間（em の比・Slate の LetterSpacing）")
h = rep(h, "\tstatic FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0);", "\tstatic FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0, float Track = 0.f);")
save(H, h)

C = "XGearCCHudWidget.cpp"
c = load(C)
c = rep(c, "FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face)", "FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face, float Track)")
c = rep(c, "\tconst FSlateFontInfo Fi = FontOf(Px, 0, Face);\n\tconst FVector2D Sz = Fm->Measure(S, Fi, 1.f);",
        "\tFSlateFontInfo Fi = FontOf(Px, 0, Face);\n\tFi.LetterSpacing = int32(Track * 1000.f);   // 🔴 HUD4: 字間（描くときと同じ）\n\tconst FVector2D Sz = Fm->Measure(S, Fi, 1.f);")
c = rep(c, "\t\t\tconst FSlateFontInfo Fi = FontOf(PxL, (T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1), T.Face);",
        "\t\t\tFSlateFontInfo Fi = FontOf(PxL, (T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1), T.Face);\n\t\t\tFi.LetterSpacing = (T.Face < 2) ? int32(T.Track * 1000.f) : 0;   // 🔴 HUD4: 字間（数字の升の字には掛けない）")
c = rep(c, "\t\t\t\tconst float Wd = float(Fm->Measure(T.S, FontOf(PxL, 0, T.Face), 1.f).X);",
        "\t\t\t\tFSlateFontInfo Fa = FontOf(PxL, 0, T.Face);\n\t\t\t\tFa.LetterSpacing = Fi.LetterSpacing;\n\t\t\t\tconst float Wd = float(Fm->Measure(T.S, Fa, 1.f).X);")
save(C, c)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tstruct FBigNum { bool Prev; FBigNum() : Prev(GBig) { GBig = true; } ~FBigNum() { GBig = Prev; } };\n",
        "\tstruct FBigNum { bool Prev; FBigNum() : Prev(GBig) { GBig = true; } ~FBigNum() { GBig = Prev; } };\n"
        "\t// 🔴 HUD4: 字間（em の比）= 次の字に掛ける（数字の升の字には掛けない）\n"
        "\tfloat GTrack = 0.f;\n"
        "\tstruct FTrack { float Prev; explicit FTrack(float K) : Prev(GTrack) { GTrack = K; } ~FTrack() { GTrack = Prev; } };\n")
s = rep(s, "\t\t\tT.Pos = FVector2f(X, Y); T.S = S; T.Px = FMath::Max(KPx * Scale, LookMinPx); T.Col = Col; T.Align = Align; T.Face = FaceOf(S);\n\t\t\tconst float Wd = UXGearCCHudWidget::MeasurePx(S, T.Px, T.Face).X;",
        "\t\t\tT.Pos = FVector2f(X, Y); T.S = S; T.Px = FMath::Max(KPx * Scale, LookMinPx); T.Col = Col; T.Align = Align; T.Face = FaceOf(S);\n"
        "\t\t\tT.Track = (T.Face < 2) ? GTrack : 0.f;   // 🔴 HUD4: 字間\n"
        "\t\t\tconst float Wd = UXGearCCHudWidget::MeasurePx(S, T.Px, T.Face, T.Track).X;")
s = rep(s, "\t\tif (GL) { return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), FaceOf(S)).X; }",
        "\t\tif (GL) { const int32 Fc = FaceOf(S); return UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), Fc, Fc < 2 ? GTrack : 0.f).X; }")
# 得点と時計
s = rep(s, "\t\tH4Text(Canvas, Xw, Y0 + 62.f * S, FString::Printf(TEXT(\"%d\"), Sm), Lift(CM, 0.45f), 34.f * U, 1);\n\t\tH4Text(Canvas, 2.f * Cx - Xw, Y0 + 62.f * S, FString::Printf(TEXT(\"%d\"), St), Lift(CT, 0.45f), 34.f * U, 1);",
        "\t\tH4Text(Canvas, Xw, Y0 + 62.f * S, FString::Printf(TEXT(\"%d\"), Sm), Lift(CM, 0.15f), 40.f * U, 1);   // 🔴 見本 = 大きく・チームの色を濃く\n"
        "\t\tH4Text(Canvas, 2.f * Cx - Xw, Y0 + 62.f * S, FString::Printf(TEXT(\"%d\"), St), Lift(CT, 0.15f), 40.f * U, 1);")
s = rep(s, "ClockC, 40.f * U, 1);\n\t}\n\t// ② コアの印 3 つ（HUD3 と同じ所",
        "ClockC, 46.f * U, 1);\n\t}\n\t// ② コアの印 3 つ（HUD3 と同じ所")
# 字間: 味方の名前・撃破の札の名前・パネルの見出し
s = rep(s, "\t\tH4Text(Canvas, Bx0 + Sl + 3.f * U, By0 - 12.f * S, R.Name,",
        "\t\tFTrack Tk(0.14f);   // 名前 = 字間を広げる（見本）\n\t\tH4Text(Canvas, Bx0 + Sl + 3.f * U, By0 - 12.f * S, R.Name,")
s = rep(s, "\t\tX += H4Text(Canvas, X, Cy, K.Killer.IsEmpty() ? FString(TEXT(\"—\")) : K.Killer, H3Ice, 15.f * U, 0);",
        "\t\t{ FTrack Tk(0.08f); X += H4Text(Canvas, X, Cy, K.Killer.IsEmpty() ? FString(TEXT(\"—\")) : K.Killer, H3Ice, 15.f * U, 0); }")
s = rep(s, "\t\tH4Text(Canvas, X, Cy, K.Victim, FLinearColor(H3Ice.R, H3Ice.G, H3Ice.B, 0.92f), 15.f * U, 0);",
        "\t\t{ FTrack Tk(0.08f); H4Text(Canvas, X, Cy, K.Victim, FLinearColor(H3Ice.R, H3Ice.G, H3Ice.B, 0.92f), 15.f * U, 0); }")
s = rep(s, "\t\tH4Text(Canvas, Bx0 + Sl + 8.f * U, Yt, Label, Lab, 17.f * U, 0);",
        "\t\t{ FTrack Tk(0.16f); H4Text(Canvas, Bx0 + Sl + 8.f * U, Yt, Label, Lab, 17.f * U, 0); }   // 見出し = 字間を広げる（見本）")
s = rep(s, "\tconst FLinearColor Lab = bDead ? FLinearColor(0.55f, 0.60f, 0.68f, 1.f) : H3Sub;\n\tauto Bar = [&](const float* B,",
        "\tconst FLinearColor Lab = bDead ? FLinearColor(0.55f, 0.60f, 0.68f, 1.f) : FLinearColor(0.80f, 0.85f, 0.92f, 1.f);   // 🔴 見本 = 冷たい灰と銀\n\tauto Bar = [&](const float* B,")
save(L, s)
commit()
print("OK text")
