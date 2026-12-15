# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 7（批評役 2 回目 = critic/G_round2.md・陰性対照 X4 を全部の段で名指し）の指摘を見本を測ってから直す:
  ① 帯の板（2 回続いた指摘 = 灰色の箱に見える）: 見本 = 板の内と帯の前の明るさの差 ±4 % = ほぼ透明・見えるのは上の縁の線だけ /
     UE = +31〜52 %（後ろの明るい灯をぼかした灰が浮く）→ 帯の板はすりガラスを描かず線だけ（口 xgear.CCH4BandGlass 1 = 前）
  ② 線の端の丸: 見本 = 線が伸びきる所で C 字に描かれて閉じ、出ていく時は C 字に開く → 丸を弧で描く（線の伸び 0.6〜1.0 で 0〜1 周）
  ③ 帯の斜線: 見本 = 右から先に光る → 右を先に
  ④ 秒読み: 「倒されました」は 0 の 0.70〜0.85 秒で消える（見本 = 0.77 秒で見え 0.87 秒で無い / UE = 暗い板と一緒に 1.17〜1.34 秒）
  ⑤ 勝利: 光の帯 = 見本の位置の一様な半透明の帯（V 0.17 = y 267〜370・x 126〜1354 / V 0.20 = y 354〜421・x 341〜1805）/
     畳む = 題字は V 3.25 まで不透明のまま（見本 = 3.18 で機体の上に 0.6 倍・3.25 で札の上・3.31 で札だけ）→ 3.25〜3.31 で消える・斜線と CORE CONQUEST は畳み始めで消える /
     CORE CONQUEST は最初は輪郭だけ（見本 V 0.37〜0.97）→ V 1.0 で塗る（字の輪郭だけを描く仕組みを足した）/
     カメラ = 斜め前（距離 360・高さ 105・横 125・見る所 +28 cm）= 4 + 4 通りを並べて見本の構図（題字の下に横に大きく）にいちばん近い物
  ⑥ 妨害: 暗い箱が硬く背景を隠す → 0.40 → 0.22 / 「妨害」の札の印 = 見本は赤 → 敵の色のロゴ
  ⑦ 行: 行の後ろの帯がまだ見える → 板は描かない（斜めの印の線だけ）・名前と「の」の間 4 → 10 px（見本 = 空きがある）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
# ① 帯の板
s = rep(s, "static float GXGearCCH4BandDark = 0.50f;\n",
        "static float GXGearCCH4BandDark = 0.50f;\n"
        "static int32 GXGearCCH4BandGlass = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4BandGlass(TEXT(\"xgear.CCH4BandGlass\"), GXGearCCH4BandGlass, TEXT(\"CC HUD4b 段 G 直し 7: 出来事の帯の板のすりガラス（0 = 既定 = 線だけ = 見本の板はほぼ透明 / 1 = 前 = すりガラス + 暗さ）\"));\n")
s = rep(s, "\t\tconst float PrevDim = GH4Dim;\n"
           "\t\tGH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));   // 🔴 直し 2: 帯の板だけ暗い紺へ（見本）\n"
           "\t\tH4Part3(TEXT(\"band_plate\"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, 110.f, 110.f, Pk);\n"
           "\t\tGH4Dim = PrevDim;\n",
        "\t\tif (GXGearCCH4BandGlass != 0)\n"
        "\t\t{\n"
        "\t\t\tconst float PrevDim = GH4Dim;\n"
        "\t\t\tGH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));   // 🔴 直し 2: 帯の板だけ暗い紺へ\n"
        "\t\t\tH4Part3(TEXT(\"band_plate\"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, 110.f, 110.f, Pk);\n"
        "\t\t\tGH4Dim = PrevDim;\n"
        "\t\t}\n"
        "\t\telse   // 🔴 直し 7: 見本の板はほぼ透明（板の内と帯の前の差 ±4 %）= 線だけ\n"
        "\t\t{\n"
        "\t\t\tH4Lines(TEXT(\"band_plate\"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, FLinearColor(1.f, 1.f, 1.f, Pk), 110.f, 110.f, false, false);\n"
        "\t\t}\n")
# ② 端の丸 = 弧
s = rep(s, "\t\tif (Kx > 0.90f)\n\t\t{\n"
           "\t\t\tconst float Ak = (Kx - 0.90f) / 0.10f, Rn = 10.f * K;   // 🔴 直し 3: 端の丸 = 見本の半径 10\n"
           "\t\t\tH3Arc(Cx - Hw - Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1 * 0.85f);\n"
           "\t\t\tH3Arc(Cx + Hw + Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1 * 0.85f);\n",
        "\t\tif (Kx > 0.60f)\n\t\t{\n"
        "\t\t\tconst float Fr = FMath::Clamp((Kx - 0.60f) / 0.40f, 0.f, 1.f), Rn = 10.f * K;   // 🔴 直し 7: 見本 = 端の丸は C 字に描かれて閉じ・出ていく時に C 字に開く（半径 10）\n"
        "\t\t\tH3Arc(Cx - Hw - Rn, Y, Rn, Fr, Lc, Th1 * 0.85f);\n"
        "\t\t\tH3Arc(Cx + Hw + Rn, Y, Rn, Fr, Lc, Th1 * 0.85f);\n")
# ③ 斜線 = 右が先
s = rep(s, "const float U = (T - R0 - 0.30f * float(Side) - 0.06f * float(i)) / 0.30f;   /* 🔴 直し 6: 左と右を交互に */",
        "const float U = (T - R0 - 0.30f * float(1 - Side) - 0.06f * float(i)) / 0.30f;   /* 🔴 直し 6・7: 左と右を交互に（見本 = 右が先）*/")
# ④ 倒されました
s = rep(s, "\tfloat Out = 1.f, RingA = 1.f, RingS = 1.f;", "\tfloat Out = 1.f, RingA = 1.f, RingS = 1.f, HeadA = 1.f;   // 🔴 直し 7: HeadA = 見出し「倒されました」")
s = rep(s, "RingS = 1.f - 0.10f * H4EaseO((Tp - 0.60f * Ak2) / (0.12f * Ak2));",
        "RingS = 1.f - 0.10f * H4EaseO((Tp - 0.60f * Ak2) / (0.12f * Ak2));\n"
        "\t\t\tHeadA = 1.f - H4EaseI((Tp - 0.70f * Ak2) / (0.15f * Ak2));   // 🔴 直し 7: 見本 = 見出しは 0.70〜0.85 秒で消える")
s = rep(s, "\tconst float Kti = EaseOut((T - 0.30f) / 0.25f) * Out * Kfg;", "\tconst float Kti = EaseOut((T - 0.30f) / 0.25f) * Out * Kfg * HeadA;")
# ⑤ 勝利
s = rep(s, "\t\tconst float U = (V - 0.08f - 0.05f * float(i)) / 0.20f;   // 🔴 直し 6: 見本 = 上の 3 分の 1 を横切る広い帯（y 267〜370・354〜421）\n\t\tif (U > 0.f && U < 1.f)\n\t\t{\n"
           "\t\t\tconst float Bw = 1500.f * K, X = FMath::Lerp(W * 1.05f, -Bw - W * 0.05f, H4EaseIO(U));\n"
           "\t\t\tLTex(X, (i == 0 ? 268.f : 352.f) * K, Bw, (i == 0 ? 100.f : 70.f) * K, TEXT(\"H4MO_light_band\"), FLinearColor(1.f, 1.f, 1.f, 0.85f * FMath::Sin(U * UE_PI)));\n",
        "\t\tconst float U = (V - 0.11f - 0.03f * float(i)) / 0.12f;   // 🔴 直し 7: 見本 = V 0.17 に y 267〜370・x 126〜1354 / V 0.20 に y 354〜421・x 341〜1805 の一様な半透明の帯\n\t\tif (U > 0.f && U < 1.f)\n\t\t{\n"
        "\t\t\tconst float Xa = (i == 0 ? 126.f : 341.f) * K, Xb = (i == 0 ? 1354.f : 1805.f) * K, Ya = (i == 0 ? 267.f : 354.f) * K, Hb = (i == 0 ? 103.f : 67.f) * K, Ab = FMath::Sin(U * UE_PI);\n"
        "\t\t\tLTile(Canvas, Xa, Ya, Xb - Xa, Hb, FLinearColor(0.85f, 0.90f, 1.f, 0.30f * Ab));\n"
        "\t\t\tLTex(Xa - 80.f * K, Ya, Xb - Xa + 160.f * K, Hb, TEXT(\"H4MO_light_band\"), FLinearColor(1.f, 1.f, 1.f, 0.55f * Ab));\n")
s = rep(s, "BA = 1.f - FMath::Clamp((Fd - 0.75f) / 0.25f, 0.f, 1.f);   // 🔴 直し 6: 見本 = 不透明のまま縮んで下りる",
        "BA = 1.f - FMath::Clamp((V - 3.25f) / 0.06f, 0.f, 1.f);   // 🔴 直し 6・7: 見本 = 不透明のまま縮んで下り、3.25〜3.31 で札と入れ替わる")
s = rep(s, "const FLinearColor Sc2 = (i % 2 == 0) ? FLinearColor(0.95f, 0.97f, 1.f, 0.90f * Ks * BA) : FLinearColor(0.70f, 0.73f, 0.80f, 0.70f * Ks * BA);",
        "const float Kg = 1.f - FMath::Clamp((V - 3.05f) / 0.06f, 0.f, 1.f);   // 🔴 直し 7: 見本 = 斜線は畳み始めで消える\n"
        "\t\t\t\tconst FLinearColor Sc2 = (i % 2 == 0) ? FLinearColor(0.95f, 0.97f, 1.f, 0.90f * Ks * BA * Kg) : FLinearColor(0.70f, 0.73f, 0.80f, 0.70f * Ks * BA * Kg);")
s = rep(s, "\t\t\tH4Text(Canvas, BX(960.f), BY(270.f), TEXT(\"CORE CONQUEST\"), FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA), 40.f * K * Bs, 1);   // 🔴 直し 3: 見本 = 約 1.8 倍",
        "\t\t\tGTextHollow = 1.f - FMath::Clamp((V - 0.97f) / 0.10f, 0.f, 1.f);   // 🔴 直し 7: 見本 = 最初は輪郭だけ（V 0.37〜0.97）→ V 1.0 で塗る\n"
        "\t\t\tH4Text(Canvas, BX(960.f), BY(270.f), TEXT(\"CORE CONQUEST\"), FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA * (1.f - FMath::Clamp((V - 3.05f) / 0.10f, 0.f, 1.f))), 40.f * K * Bs, 1);   // 🔴 直し 3: 約 1.8 倍 / 直し 7: 畳み始めで消える\n"
        "\t\t\tGTextHollow = 0.f;")
# ⑥ 妨害
s = rep(s, "Dk.Tint = FLinearColor(0.01f, 0.015f, 0.03f, 0.40f * I * Kb);", "Dk.Tint = FLinearColor(0.01f, 0.015f, 0.03f, 0.22f * I * Kb);   /* 🔴 直し 7: 硬い暗い箱が背景を隠した = 淡く */")
s = rep(s, "H4Img(H4LogoNm(4), Bx + 128.f * Sc, By, 50.f * Sc, TagA);", "H4Img(H4LogoTeamNm(4, XGearCCCfg::TeamIsBlue(1 - Me->Team, Me->Team)), Bx + 128.f * Sc, By, 50.f * Sc, TagA);   // 🔴 直し 7: 見本 = 敵の色（赤）のジャマーの印")
# ⑦ 行
s = rep(s, "H4Glass(TEXT(\"notif_bar\"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Bw, H4H[H4I_notif_bar] * Sc, A * 0.25f, -1.f, -1.f, true, false);   // 🔴 直し 6: 板と照りは淡く",
        "/* 🔴 直し 7: 行の板は描かない（見本 = 行の後ろに帯は見えない）= 斜めの印の線だけ */")
s = rep(s, "H4Text(Canvas, Xt - 4.f * K - Nw, ", "H4Text(Canvas, Xt - 10.f * K - Nw, ")
s = rep(s, "Xt - 4.f * K - Nw - 16.f * K", "Xt - 10.f * K - Nw - 16.f * K")
# 字の輪郭だけ（GTextHollow）
s = rep(s, "\tbool GTextBold = false;", "\tfloat GTextHollow = 0.f;         // 🔴 HUD4b 段 G 直し 7: 字の輪郭だけ（0 = 塗る / 1 = 輪郭だけ）\n\tbool GTextBold = false;")
s = rep(s, "T.bBold = GTextBold;", "T.bBold = GTextBold; T.Hollow = GTextHollow;")
save(L, s)

WH = "XGearCCHudWidget.h"
w = load(WH)
w = rep(w, "bool bBold = false; /*", "bool bBold = false; float Hollow = 0.f; /* 🔴 HUD4b 段 G 直し 7: Hollow = 輪郭だけ（0〜1）*/ /*")
save(WH, w)
WC = "XGearCCHudWidget.cpp"
x = load(WC)
x = rep(x, "\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv + Dy))), T.S, Fi, ESlateDrawEffect::None, T.Col);\n\t\t\tif (T.bBold)",
        "\t\t\tFLinearColor Tc = T.Col;\n"
        "\t\t\tif (T.Hollow > 0.01f)   // 🔴 HUD4b 段 G 直し 7: 輪郭だけの字 = 字の色の 1 画素の縁 + 中の塗りを薄く（塗りの不透明度を縁と分ける）\n"
        "\t\t\t{\n"
        "\t\t\t\tFi.OutlineSettings = FFontOutlineSettings(1, T.Col);\n"
        "\t\t\t\tFi.OutlineSettings.bSeparateFillAlpha = true;\n"
        "\t\t\t\tTc.A = T.Col.A * (1.f - FMath::Clamp(T.Hollow, 0.f, 1.f));\n"
        "\t\t\t}\n"
        "\t\t\tFSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(X, T.Pos.Y * Inv + Dy))), T.S, Fi, ESlateDrawEffect::None, Tc);\n\t\t\tif (T.bBold)")
save(WC, x)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static float GXGearCCH4VicCamDist = 420.f, GXGearCCH4VicCamH = 150.f, GXGearCCH4VicCamSide = 0.f, GXGearCCH4VicCamLookZ = 10.f;",
        "static float GXGearCCH4VicCamDist = 360.f, GXGearCCH4VicCamH = 105.f, GXGearCCH4VicCamSide = 125.f, GXGearCCH4VicCamLookZ = 28.f;   // 🔴 直し 7: 斜め前（8 通りを並べて見本の構図にいちばん近い物）")
c = rep(c, "勝ちのカメラの機体の前の距離（cm・既定 420 = 見本 / 前 520）", "勝ちのカメラの機体の前の距離（cm・既定 360 / 前 520）")
c = rep(c, "勝ちのカメラの高さ（cm・既定 150 = 見本 / 前 160）", "勝ちのカメラの高さ（cm・既定 105 / 前 160）")
c = rep(c, "勝ちのカメラの横のずれ（cm・既定 0 = 正面 = 見本 / 前 120 = 斜め前）", "勝ちのカメラの横のずれ（cm・既定 125 = 斜め前 / 前 120）")
c = rep(c, "勝ちのカメラが見る所の高さ（機体からの cm・既定 10 = 機体の下に床の余白 / 前 40）", "勝ちのカメラが見る所の高さ（機体からの cm・既定 28 / 前 40）")
save(C, c)
commit()
print("OK g fix7")
