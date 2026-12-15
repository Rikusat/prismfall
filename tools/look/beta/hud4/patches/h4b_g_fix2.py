# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 2（G1 出来事の帯を見本の動画に合わせる = UE を 10 倍遅くして撮った枚と、見本の同じ時刻のコマを並べて見つけた 3 つ）:
  ① 時間: 見本（hud4_motion_banner_v1_20261215.mp4・30 fps を 60 fps で取り出して画素で測った）=
     線の伸び始め 0.51 秒・字が出きる 1.07 秒（帯の時刻 0.56）・字が消え始める 3.85 秒（帯の時刻 3.34）・字が消える 0.05 秒・線と板が縮みきる 4.07 秒。
     前の数（保つ 3.1 秒・字 0.12 秒 → 線と板 0.18 秒）は 0.46 秒長かった → 保つ 2.7 秒（字が出きる 0.62 秒から）・字 0.06 秒 → 0.08 秒から線と板 0.14 秒（出ていく全部 0.22 秒）。
  ② 字: 見本は主の字が約 1.25 倍・太字（幅を測った = UE 187 px ↔ 見本 235 px）・添えの字が約 1.15 倍 → 主 32 → 40 px・添え 22 → 25 px・
     主の字を太らせる（Slate は同じ字の色の 1 画素の縁取りでもう 1 回描く = 書体に太字の日本語が無い）= 口 xgear.CCH4BandBold（1 / 0 = 前）。
  ③ 板: 見本は暗い紺でほぼ不透明（字の無い所の平均 RGB 25, 33, 48 / UE 40, 40, 60 = 後ろの明るい灯がぼけて灰に見えた）→
     帯の板だけ暗さを足す（R の画面と同じ GH4Dim の仕組み）= 口 xgear.CCH4BandDark（既定 0.50 = 暗さ 0.18 → 0.59 / 0 = 前）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

WH = "XGearCCHudWidget.h"
w = load(WH)
w = rep(w, "bool bName = false; bool bSmall = false;", "bool bName = false; bool bSmall = false; bool bBold = false; /* 🔴 HUD4b 段 G 直し 2: 太らせる字（同じ色の 1 画素の縁取りでもう 1 回描く）*/")
save(WH, w)
WC = "XGearCCHudWidget.cpp"
x = load(WC)
x = rep(x, "\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv + Dy))), T.S, Fi, ESlateDrawEffect::None, T.Col);\n\t\t}\n",
        "\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv + Dy))), T.S, Fi, ESlateDrawEffect::None, T.Col);\n"
        "\t\t\tif (T.bBold)   // 🔴 HUD4b 段 G 直し 2: 太らせる = 同じ字を字の色の 1 画素の縁取りでもう 1 回（暗い縁は外側の 1 画素が残る）\n"
        "\t\t\t{\n"
        "\t\t\t\tFSlateFontInfo Fb = Fi;\n"
        "\t\t\t\tFb.OutlineSettings = FFontOutlineSettings(1, T.Col);\n"
        "\t\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv + Dy))), T.S, Fb, ESlateDrawEffect::None, T.Col);\n"
        "\t\t\t}\n"
        "\t\t}\n")
save(WC, x)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tfloat GTextMinK = 1.f;", "\tbool GTextBold = false;          // 🔴 HUD4b 段 G 直し 2: 太らせる字（帯の主の字が置いて戻す）\n\tfloat GTextMinK = 1.f;")
s = rep(s, "T.Col = Col; T.Align = Align; T.Face = FaceOf(S);", "T.Col = Col; T.Align = Align; T.Face = FaceOf(S); T.bBold = GTextBold;")
s = rep(s, "static float GXGearCCH4BandHold = 3.1f;\n", "static float GXGearCCH4BandHold = 2.7f;   // 🔴 直し 2: 見本の実測（字が出きる 0.62 秒から字が消え始めるまで）\n"
        "static float GXGearCCH4BandDark = 0.50f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4BandDark(TEXT(\"xgear.CCH4BandDark\"), GXGearCCH4BandDark, TEXT(\"CC HUD4b 段 G 直し 2: 出来事の帯の板に足す暗さ（既定 0.50 = 見本の暗い紺 / 0 = 前 = ほかの板と同じ）\"));\n"
        "static int32 GXGearCCH4BandBold = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4BandBold(TEXT(\"xgear.CCH4BandBold\"), GXGearCCH4BandBold, TEXT(\"CC HUD4b 段 G 直し 2: 出来事の帯の主の字を太らせる（1 = 既定 = 見本の太字 / 0 = 前）\"));\n")
s = rep(s, "TEXT(\"CC HUD4b 段 G1: 出来事の帯を保つ秒（既定 3.1 = 見本）\")", "TEXT(\"CC HUD4b 段 G1: 出来事の帯を保つ秒（字が出きってから・既定 2.7 = 見本の動画を画素で測った）\")")
s = rep(s, "\tconst float Th = 0.62f + Hold, Tend = Th + 0.30f;\n", "\tconst float Th = 0.62f + Hold, Tend = Th + 0.22f;   // 🔴 直し 2: 出ていく = 字 0.06 秒 → 0.08 秒から線と板 0.14 秒（見本の実測）\n")
s = rep(s, "\tconst float OutTxt = 1.f - H4EaseI((T - Th) / 0.12f);\n\tconst float OutAll = 1.f - H4EaseI((T - Th - 0.12f) / 0.18f);\n",
        "\tconst float OutTxt = 1.f - H4EaseI((T - Th) / 0.06f);\n\tconst float OutAll = 1.f - H4EaseI((T - Th - 0.08f) / 0.14f);\n")
s = rep(s, "\t\tH4Part3(TEXT(\"band_plate\"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, 110.f, 110.f, Pk);\n",
        "\t\tconst float PrevDim = GH4Dim;\n"
        "\t\tGH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));   // 🔴 直し 2: 帯の板だけ暗い紺へ（見本）\n"
        "\t\tH4Part3(TEXT(\"band_plate\"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, 110.f, 110.f, Pk);\n"
        "\t\tGH4Dim = PrevDim;\n")
s = rep(s, "\t\tconst float PxA = 32.f * K, PxB = 22.f * K, Gap = 6.f * K;\n", "\t\tconst float PxA = 40.f * K, PxB = 25.f * K, Gap = 8.f * K;   // 🔴 直し 2: 見本 = 主 約 1.25 倍・添え 約 1.15 倍\n")
s = rep(s, "\t\tH4Text(Canvas, X0, Cy, A.Left(FMath::Min(Nn, Na)), FLinearColor(Ca.R, Ca.G, Ca.B, OutTxt), PxA, 0);\n",
        "\t\tGTextBold = GXGearCCH4BandBold != 0;   // 🔴 直し 2: 主の字 = 太字（見本）\n"
        "\t\tH4Text(Canvas, X0, Cy, A.Left(FMath::Min(Nn, Na)), FLinearColor(Ca.R, Ca.G, Ca.B, OutTxt), PxA, 0);\n"
        "\t\tGTextBold = false;\n")
s = rep(s, "> 0.62f + FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f) + 0.30f) { bGBandCur = false; }", "> 0.62f + FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f) + 0.22f) { bGBandCur = false; }")
save(L, s)
commit()
print("OK g fix2")
