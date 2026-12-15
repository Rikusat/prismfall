# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 13（批評役 5 回目 = critic/G_round5.md・陰性対照を 5 回とも名指し / 危険の縁 9 点で閉じた）。作りの差だけを直す
  （光の帯 630 px・畳み 40 px の先行は UE の枚と見本のコマの時刻の差 12〜14 ms = 刻みで名指し = 作りの差でない）。
  🔴 字間の口が描きに効いていなかった（CORE CONQUEST の幅が字間 0.35 と 0.50 で同じ 257 px）= Slate の MakeText は LetterSpacing を使わない。
     → 字間は 1 字ずつ置く（段 G の字だけ = FTrackChar）。段 A〜F の字間（名簿の名前 0.30・撃破の行 0.14 など）も一度も描かれていなかった
     = 全部に効かせる口 xgear.CCHudTrackAll（既定 0 = 今の見え / 1 = 1 字ずつ）は Ric の判断（合格を取った見えが変わる）
  妨害: 直し 11 の「1.3 秒で引く」は体力の板だけを見た読み違い（見本は 1.2 秒でも得点・時計・名前・ストア・地図が裂けている）→ 0.95 秒保つ → 1.75 秒で直線（直し 10 の形）/
        色ずれが太くて字が二重に読めない（「24」が「224」）→ 色ずれ 10 → 3.5 px（見本 = 細い 3 色のにじみ）/「妨害」の札の字 26 → 20 px（見本の字の幅 19 px）
  行: 名前の色を濃く（見本 247,103,143 / UE 236,131,148）・字を太く（線 2 → 3 px）・行頭の印 1.6 倍・行末の斜線 1.2 倍・板と 1 行目の間 +6 px・行の右端を板の右端にそろえる（+21 px）
  帯: 字は太らせない（線 6〜7 / 見本 5 px）・主の字 40 → 38 px・出撃の字 0.88 → 0.84 倍 / 字の開き 0.02 秒早く・消え始めを直線 0.07 秒 /
      端の丸 = 線が伸びきった時（95 %）に一気に出る（見本 0.63〜0.67 秒 / 前 = 6 割で描き始めた）・内側を中心に描く = 出ていく時は外側の半分から消える
  勝利: 光の帯 17 → 40 本（段が見えた）/ 斜線 1.28 倍で寝かせる（高さ 58 → 74・傾き 22 → 34）/ 横切る線は x 200 まで（見本 = 左端まで行かない）/ CORE CONQUEST の字間 0.14 em（1 字ずつ）
  秒読み: 残り 5 秒で輪を回る光の尾を消す（見本に無い = 読み違い・灰色の破線の弧に見えた）/ 見出し「倒されました」は 0.68〜0.80 秒で消す"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

# ==== 字間を 1 字ずつ ====
C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCHudStamp = 0;\n",
        "static int32 GXGearCCHudStamp = 0;\n"
        "static int32 GXGearCCHudTrackAll = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHudTrackAll(TEXT(\"xgear.CCHudTrackAll\"), GXGearCCHudTrackAll, TEXT(\"CC HUD4b 段 G 直し 13: 字間（FTrack）を全部の字で 1 字ずつ置いて効かせる（Slate の MakeText は LetterSpacing を描きに使わない = 段 A〜F の名簿の名前・撃破の行の字間は一度も描かれていなかった）。0 = 既定 = 今の見え（段 G の CORE CONQUEST だけ効かせる）/ 1 = 全部\"));\n")
c = rep(c, "int32 HudStamp() { return GXGearCCHudStamp; }\n", "int32 HudStamp() { return GXGearCCHudStamp; }\nint32 HudTrackAll() { return GXGearCCHudTrackAll; }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tint32 HudStamp();", "\tint32 HudTrackAll();                // 🔴 HUD4b 段 G 直し 13: xgear.CCHudTrackAll（字間を全部の字で効かせる・既定 0）\n\tint32 HudStamp();")
save(Hh, h)
WH = "XGearCCHudWidget.h"
wh = load(WH)
wh = rep(wh, "float ClipY0 = 0.f, ClipY1 = 0.f;", "float ClipY0 = 0.f, ClipY1 = 0.f; bool bTrackChar = false; /* 🔴 HUD4b 段 G 直し 13: 字間を 1 字ずつ置いて効かせる */")
wh = rep(wh, "\tstatic FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0, float Track = 0.f);",
         "\tstatic FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0, float Track = 0.f, bool bPerChar = false);")
save(WH, wh)
W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face, float Track)\n{\n",
        "FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face, float Track, bool bPerChar)\n{\n"
        "\t// 🔴 HUD4b 段 G 直し 13: 字間を効かせる字 = 1 字ずつの幅の和 + 字間（Slate の Measure も LetterSpacing を数えない）\n"
        "\tif ((bPerChar || XGearCCCfg::HudTrackAll() != 0) && Face < 2 && FMath::Abs(Track) > 0.001f && S.Len() > 1 && FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer())\n"
        "\t{\n"
        "\t\tconst TSharedRef<FSlateFontMeasure> Fm1 = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();\n"
        "\t\tconst FSlateFontInfo F1 = FontOf(Px, 0, Face);\n"
        "\t\tfloat Wd = 0.f;\n"
        "\t\tfor (int32 i = 0; i < S.Len(); ++i) { Wd += float(Fm1->Measure(FString(1, &S[i]), F1, 1.f).X); }\n"
        "\t\treturn FVector2f(Wd + Track * Px * float(S.Len() - 1), float(Fm1->Measure(S, F1, 1.f).Y));\n"
        "\t}\n")
w = rep(w, "\t\t\tconst float Dy = XGearCCCfg::HudFaceDy(GFontSet, T.Face) * PxL;   // 🔴 2026-11-25: 字の縦の位置を書体 A（Tomorrow）にそろえる（Kanit は 0.15 字ぶん下にある）\n",
        "\t\t\tconst float Dy = XGearCCCfg::HudFaceDy(GFontSet, T.Face) * PxL;   // 🔴 2026-11-25: 字の縦の位置を書体 A（Tomorrow）にそろえる（Kanit は 0.15 字ぶん下にある）\n"
        "\t\t\t// 🔴 HUD4b 段 G 直し 13: 字間は 1 字ずつ置く（MakeText は LetterSpacing を描きに使わない）= 段 G の字（bTrackChar）か xgear.CCHudTrackAll 1\n"
        "\t\t\tconst bool bPerChar = (T.bTrackChar || XGearCCCfg::HudTrackAll() != 0) && T.Face < 2 && FMath::Abs(T.Track) > 0.001f && T.S.Len() > 1;\n"
        "\t\t\tauto RunW = [&](const FSlateFontInfo& Fx) { FSlateFontInfo F1 = Fx; F1.LetterSpacing = 0; float Wr = 0.f; for (int32 i = 0; i < T.S.Len(); ++i) { Wr += float(Fm->Measure(FString(1, &T.S[i]), F1, 1.f).X); } return Wr + T.Track * PxL * float(T.S.Len() - 1); };\n"
        "\t\t\tauto DrawRun = [&](float Xs, const FSlateFontInfo& Fx, const FLinearColor& Cx)\n"
        "\t\t\t{\n"
        "\t\t\t\tif (!bPerChar) { FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xs, T.Pos.Y * Inv + Dy))), T.S, Fx, ESlateDrawEffect::None, Cx); return; }\n"
        "\t\t\t\tFSlateFontInfo F1 = Fx; F1.LetterSpacing = 0;\n"
        "\t\t\t\tfloat Xc = Xs;\n"
        "\t\t\t\tfor (int32 i = 0; i < T.S.Len(); ++i)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tconst FString Ch(1, &T.S[i]);\n"
        "\t\t\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xc, T.Pos.Y * Inv + Dy))), Ch, F1, ESlateDrawEffect::None, Cx);\n"
        "\t\t\t\t\tXc += float(Fm->Measure(Ch, F1, 1.f).X) + T.Track * PxL;\n"
        "\t\t\t\t}\n"
        "\t\t\t};\n")
w = rep(w, "\t\t\t\tconst float Wd = float(Fm->Measure(T.S, Fa, 1.f).X);\n\t\t\t\tX -= (T.Align == 1) ? Wd * 0.5f : Wd;",
        "\t\t\t\tconst float Wd = bPerChar ? RunW(Fa) : float(Fm->Measure(T.S, Fa, 1.f).X);\n\t\t\t\tX -= (T.Align == 1) ? Wd * 0.5f : Wd;")
w = rep(w, "\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv + Dy))), T.S, Fi, ESlateDrawEffect::None, Tc);\n",
        "\t\t\tDrawRun(X, Fi, Tc);\n")
w = rep(w, "\t\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv + Dy))), T.S, Fb, ESlateDrawEffect::None, T.Col);\n",
        "\t\t\t\tDrawRun(X, Fb, T.Col);\n")
save(W, w)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tfloat GTrack = 0.f;\n",
        "\tfloat GTrack = 0.f;\n\tbool GTrackChar = false;   // 🔴 HUD4b 段 G 直し 13: 字間を 1 字ずつ置いて効かせる（FTrackChar の間）\n"
        "\tstruct FTrackChar { bool Prev; FTrackChar() : Prev(GTrackChar) { GTrackChar = true; } ~FTrackChar() { GTrackChar = Prev; } };\n")
s = rep(s, "T.bBold = GTextBold;", "T.bBold = GTextBold; T.bTrackChar = GTrackChar;")
s = rep(s, "const float Wd = UXGearCCHudWidget::MeasurePx(S, T.Px, T.Face, T.Track).X;", "const float Wd = UXGearCCHudWidget::MeasurePx(S, T.Px, T.Face, T.Track, T.bTrackChar).X;")
s = rep(s, "UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), Fc, Fc < 2 ? GTrack : 0.f).X;", "UXGearCCHudWidget::MeasurePx(S, FMath::Max(KPx * Scale, LookMinPx), Fc, Fc < 2 ? GTrack : 0.f, GTrackChar).X;")
# ==== 帯 ====
s = rep(s, "static int32 GXGearCCH4BandBold = 1;", "static int32 GXGearCCH4BandBold = 0;   /* 🔴 直し 13: 見本 = 太らせない（線 5 px / 太らせると 6〜7 px）*/")
s = rep(s, "const float PxA = 40.f * K, PxB = 25.f * K, Gap = 3.f * K;", "const float PxA = 38.f * K, PxB = 25.f * K, Gap = 3.f * K;   /* 🔴 直し 13: 見本の高さ 36 / UE 38 */")
s = rep(s, "H4CenterBand(TEXT(\"出撃\"), TEXT(\"・リスポーン\"), true, 0.88f);", "H4CenterBand(TEXT(\"出撃\"), TEXT(\"・リスポーン\"), true, 0.84f);")
s = rep(s, "const float Rv = FMath::Clamp((T - 0.45f) / 0.08f, 0.f, 1.f);", "const float Rv = FMath::Clamp((T - 0.43f) / 0.08f, 0.f, 1.f);")
s = rep(s, "\tconst float OutTxt = 1.f - H4EaseI((T - Th) / 0.05f);", "\tconst float OutTxt = 1.f - FMath::Clamp((T - Th + 0.01f) / 0.07f, 0.f, 1.f);   // 🔴 直し 13: 見本 = 3.85〜3.93 秒で直線に薄れる")
s = rep(s, "\tauto Rule = [&](float Y, float Kx, float Dir)\n\t{\n",
        "\t// 🔴 直し 13: 端の丸 = 内側（線とつながる側）を中心に左右へ伸びる弧 = 出る時は線から回り込み、出ていく時は外側の半分から消える（見本）\n"
        "\tauto CArc = [&](float Ax, float Ay, float Ang0, float Fr, float Rn)\n"
        "\t{\n"
        "\t\tif (Fr <= 0.002f) { return; }\n"
        "\t\tconst int32 Ns = FMath::Max(4, FMath::CeilToInt(32.f * Fr));\n"
        "\t\tconst float Sp = UE_PI * Fr, Da = 2.f * Sp / float(Ns);\n"
        "\t\tfor (int32 k = 0; k < Ns; ++k)\n"
        "\t\t{\n"
        "\t\t\tconst float A0 = Ang0 - Sp + Da * float(k) - (k > 0 ? Da * 0.3f : 0.f), A1 = Ang0 - Sp + Da * float(k + 1) + (k < Ns - 1 ? Da * 0.3f : 0.f);\n"
        "\t\t\tLLine(nullptr, Ax + FMath::Cos(A0) * Rn, Ay + FMath::Sin(A0) * Rn, Ax + FMath::Cos(A1) * Rn, Ay + FMath::Sin(A1) * Rn, Lc, Th1 * 0.85f);\n"
        "\t\t}\n"
        "\t};\n"
        "\tauto Rule = [&](float Y, float Kx, float Dir)\n\t{\n")
s = rep(s, "\t\tif (Kx > 0.60f && RingK > 0.f)\n\t\t{\n\t\t\tconst float Fr = FMath::Clamp((Kx - 0.60f) / 0.40f, 0.f, 1.f) * RingK, Rn = 10.f * K;",
        "\t\tif (Kx > 0.95f && RingK > 0.f)   // 🔴 直し 13（30 fps のコマ）: 見本 = 丸は線が伸びきった時（0.63〜0.67 秒）に一気に出る（前 = 6 割で描き始めた）\n\t\t{\n\t\t\tconst float Fr = FMath::Clamp((Kx - 0.95f) / 0.05f, 0.f, 1.f) * RingK, Rn = 10.f * K;")
s = rep(s, "\t\t\tH3Arc(Cx - Hw - Rn, Y, Rn, Fr, Lc, Th1 * 0.85f);\n\t\t\tH3Arc(Cx + Hw + Rn, Y, Rn, Fr, Lc, Th1 * 0.85f);\n",
        "\t\t\tCArc(Cx - Hw - Rn, Y, 0.f, Fr, Rn);\n\t\t\tCArc(Cx + Hw + Rn, Y, UE_PI, Fr, Rn);\n")
# ==== 勝利 ====
s = rep(s, "for (int32 sl = 0; sl < 17; ++sl) { const float U0 = float(sl) / 17.f, Um = (float(sl) + 0.5f) / 17.f, Ab = 0.28f * FMath::Square(FMath::Sin(Um * UE_PI)); LTile(Canvas, Xc - Bl * 0.5f + Bl * U0, Ya, Bl / 17.f + 1.f, Hb, FLinearColor(0.88f, 0.92f, 1.f, Ab)); }",
        "for (int32 sl = 0; sl < 40; ++sl) { const float U0 = float(sl) / 40.f, Um = (float(sl) + 0.5f) / 40.f, Ab = 0.28f * FMath::Square(FMath::Sin(Um * UE_PI)); LTile(Canvas, Xc - Bl * 0.5f + Bl * U0, Ya, Bl / 40.f + 1.f, Hb, FLinearColor(0.88f, 0.92f, 1.f, Ab)); }   /* 🔴 直し 13: 17 本では明るさの段が見えた */")
s = rep(s, "\t\t\tFTrack Tk(0.50f);", "\t\t\tFTrack Tk(0.14f); FTrackChar Tkc;   // 🔴 直し 13: 字間が描きに効いていなかった = 1 字ずつ・見本の幅 314 px（字間なし 257 px）→ 0.14 em")
s = rep(s, "\t\t\t\tconst float Xs = X0 + 34.f * float(i) + (1.f - Ks) * 12.f * (g == 0 ? -1.f : 1.f);",
        "\t\t\t\tconst float Xs = X0 + 44.f * float(i) + (1.f - Ks) * 12.f * (g == 0 ? -1.f : 1.f) - (g == 0 ? 40.f : 0.f);   // 🔴 直し 13: 見本 = 1.28 倍・間も広い")
s = rep(s, "H4Slash(Canvas, BX(Xs), BY(Y0), 14.f * K * Bs, 58.f * K * Bs, 22.f * K * Bs, 1.f, Sc2);",
        "H4Slash(Canvas, BX(Xs), BY(Y0 - 8.f), 18.f * K * Bs, 74.f * K * Bs, 34.f * K * Bs, 1.f, Sc2);   /* 🔴 直し 13: 見本 = 高さ 74・寝かせる */")
s = rep(s, "const float Xs = W * 1.02f - W * 1.05f * H4EaseO(FMath::Min(Uj, 1.f));",
        "const float Xs = W * 1.02f - (W * 1.02f - 200.f * K) * H4EaseO(FMath::Min(Uj, 1.f));   // 🔴 直し 13（30 fps のコマ）: 見本 = 左端まで行かず x 約 200 で止まる")
# ==== 妨害 ====
s = rep(s, "if (Tj < 0.03f) { I = Tj / 0.03f; } else if (Tj < 0.85f) { I = 1.f; } else if (Tj < 1.30f) { I = 1.f - 0.75f * (Tj - 0.85f) / 0.45f; } else if (Tj < 1.75f) { I = 0.25f * (1.f - (Tj - 1.30f) / 0.45f); }",
        "if (Tj < 0.03f) { I = Tj / 0.03f; } else if (Tj < 0.95f) { I = 1.f; } else if (Tj < 1.75f) { I = 1.f - (Tj - 0.95f) / 0.80f; }   /* 🔴 直し 13: 直し 11 の「1.3 秒で引く」は体力の板だけを見た読み違い（見本は 1.2 秒でも全体が裂けている）= 塊ごとの差の平均の形へ戻す */")
s = rep(s, "const float Os = 10.f * K * I;   // 🔴 直し 6: 見本の色ずれは大きい", "const float Os = 3.5f * K * I;   // 🔴 直し 13: 見本 = 細い 3 色のにじみ（10 px では字が二重に読めた）   // 🔴 直し 6: 見本の色ずれは大きい")
s = rep(s, "const float Ot = (b == 4) ? 0.45f : 0.8f, At = (b == 4) ? 0.45f : 0.75f;", "const float Ot = (b == 4) ? 0.6f : 1.0f, At = (b == 4) ? 0.45f : 0.75f;")
s = rep(s, "TEXT(\"妨害\"), FLinearColor(0.95f, 0.97f, 1.f, TagA), 26.f * K, 0);", "TEXT(\"妨害\"), FLinearColor(0.95f, 0.97f, 1.f, TagA), 20.f * K, 0);   /* 🔴 直し 13: 見本の字の幅 19 px */")
# ==== 行 ====
s = rep(s, "H4Slash(Canvas, X1 - 48.f * K, Y0 + Rh * 0.5f - 14.f * K, 11.f * K, 20.f * K, 10.f * K, -1.f, FLinearColor(0.95f, 0.97f, 1.f, 0.95f * A));",
        "H4Slash(Canvas, X1 - 26.f * K, Y0 + Rh * 0.5f - 16.f * K, 13.f * K, 24.f * K, 12.f * K, -1.f, FLinearColor(0.95f, 0.97f, 1.f, 0.95f * A));   /* 🔴 直し 13: 見本 = 行の右端は板の右端にそろう・斜線 1.2 倍 */")
s = rep(s, "const FLinearColor Ec = Lift(XGearCCCfg::Hud4TeamColor(Nn.Team, Me->Team), 0.15f);", "const FLinearColor Ec = Lift(XGearCCCfg::Hud4TeamColor(Nn.Team, Me->Team), 0.03f);   // 🔴 直し 13: 見本 = 濃い（247,103,143 / 前 236,131,148）")
s = rep(s, "const float Xt = X1 - 72.f * K - Tw;", "const float Xt = X1 - 51.f * K - Tw;")
s = rep(s, "\t\t\tH4Text(Canvas, Xt, Y0 + Rh * 0.5f - 4.f * K, TEXT(\"のシールドを割った\"), FLinearColor(0.90f, 0.93f, 0.97f, A), 18.f * K, 0);\n",
        "\t\t\tGTextBold = true;   // 🔴 直し 13: 見本 = 字の線 3 px（UE 2 px）\n\t\t\tH4Text(Canvas, Xt, Y0 + Rh * 0.5f - 4.f * K, TEXT(\"のシールドを割った\"), FLinearColor(0.90f, 0.93f, 0.97f, A), 18.f * K, 0);\n")
s = rep(s, "\t\t\tH4Img(H4LogoTeamNm(FMath::Clamp(Nn.Role, 0, 4), bBlueK), Xt - 10.f * K - Nw - 16.f * K, Y0 + Rh * 0.5f - 4.f * K, 24.f * K, A);\n",
        "\t\t\tGTextBold = false;\n\t\t\tH4Img(H4LogoTeamNm(FMath::Clamp(Nn.Role, 0, 4), bBlueK), Xt - 10.f * K - Nw - 22.f * K, Y0 + Rh * 0.5f - 4.f * K, 38.f * K, A);   // 🔴 直し 13: 見本 = 行頭の印 16 px（UE 10 px）\n")
s = rep(s, "NotY = Y0 + 190.f * Sc - 6.f * K;", "NotY = Y0 + 190.f * Sc + 0.f * K;   // 🔴 直し 13: 見本 = 板と 1 行目の間 13 px（UE 7 px）")
# ==== 秒読み ====
s = rep(s, "static int32 GXGearCCResp4V4 = 1;\n",
        "static int32 GXGearCCResp4V4 = 1;\n"
        "static int32 GXGearCCResp4Sweep = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4Sweep(TEXT(\"xgear.CCResp4Sweep\"), GXGearCCResp4Sweep, TEXT(\"CC HUD4b 段 G 直し 13: 残り 5 秒で輪の上を回る光の尾（0 = 既定 = 描かない = 見本に無い / 1 = 前）\"));\n")
s = rep(s, "\t\tif (Td < 0.35f)\n\t\t{\n\t\t\tconst float U = Td / 0.35f, Head",
        "\t\tif (GXGearCCResp4Sweep != 0 && Td < 0.35f)   // 🔴 直し 13: 輪を回る光の尾は見本に無い（読み違い・灰色の破線の弧に見えた）= 既定は描かない\n\t\t{\n\t\t\tconst float U = Td / 0.35f, Head")
s = rep(s, "HeadA = 1.f - H4EaseI((Tp - 0.70f * Ak2) / (0.15f * Ak2));", "HeadA = 1.f - H4EaseI((Tp - 0.68f * Ak2) / (0.12f * Ak2));   /* 🔴 直し 13: 0.85 秒の枚でまだ薄く残った */")
save(L, s)
commit()
print("OK g fix13")
