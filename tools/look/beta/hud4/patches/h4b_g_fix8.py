# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 8（批評役 3 回目 = critic/G_round3.md・陰性対照 X5 を全部の段で名指し）を見本を測ってから直す:
  帯の板: 直し 7（線だけ）で板が見えなくなった = 見本の板は線の間の明るさを 64 → 39（約 4 割暗く）にする（直し 7 の測りは背景の暗い所だけを見ていた）
          → ぼかさない暗い半透明の板（形の絵を #0A0E16 の 0.42 で塗る）+ 板の線は淡く（見本 = 灰）・9 px 下・30 px 広く /
          添えの字を早く（0.08 秒で開く）/ 左の斜線は右の 0.14 秒後（見本 = 右だけが先）
  妨害: 直し 6 は見本の始まりを 5.6 秒と読み違えた（本当は 6.15 秒）= 正しくは 0.8 秒まで最も強く → 1.9 秒で消える（直線）/
        「妨害」の札 = 見本は 1.4 倍・白い字・体力の板のすぐ上
  勝利: 光の帯は 2 本とも右から左へ一気に横切る（コマごとに見た = 上 V 0.11〜0.19・下 V 0.165〜0.245・長さ約 1300・直し 7 の動かない帯は誤り）/
        畳む = 等速（3.11 = 0.8 倍・3.18 = 0.6 倍・3.25 = 0.4 倍・y 864）・CORE CONQUEST は畳む間も残る・札は 3.15 から /
        VICTORY 140 → 158 px（UE の字は書体から計算した幅より約 1 割小さく出た）・CORE CONQUEST 40 → 32 px・輪郭 2 px・横切る線 4 px
  危険の縁: 見本 = 一定の明るさ + 始まりの 0.8 秒後から 1 秒ごとに短い光（約 0.2 秒）/ 六角は一定
  秒読み: 外の細い輪と目盛りを明るく（見本 210 / UE 155）・暗い板とぼけは 1.12〜1.28 秒で消える（見本 1.14〜1.28）
  行: 斜めの印 = 字と同じ高さの白い斜線 1 本（見本）・行を 12 px 上・「与えたダメージ」14 → 17 px"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
# ---- 帯 ----
s = rep(s, "\tconst float PwFull = (HalfLine * 2.f - 66.f) * K;", "\tconst float PwFull = (HalfLine * 2.f - 36.f) * K;   // 🔴 直し 8: 見本 = 板は 30 px 広い")
s = rep(s, "\t\telse   // 🔴 直し 7: 見本の板はほぼ透明（板の内と帯の前の差 ±4 %）= 線だけ\n"
           "\t\t{\n"
           "\t\t\tH4Lines(TEXT(\"band_plate\"), H4I_band_plate, Cx - Pw * 0.5f, Cy - 92.f * Sc, Pw, H4H[H4I_band_plate] * Sc, FLinearColor(1.f, 1.f, 1.f, Pk), 110.f, 110.f, false, false);\n"
           "\t\t}\n",
        "\t\telse   // 🔴 直し 7・8: 見本 = ぼかさない暗い半透明の板（線の間の明るさ 64 → 39 = 約 4 割暗く）+ 板の線は淡い灰・9 px 下\n"
        "\t\t{\n"
        "\t\t\tconst float Yp = Cy - 92.f * Sc + 9.f * K, Hp = H4H[H4I_band_plate] * Sc, Mg = 110.f / FMath::Max(1.f, H4W[H4I_band_plate]);\n"
        "\t\t\tFXGearCCHudPlate Pd; Pd.Pos = FVector2f(Cx - Pw * 0.5f, Yp); Pd.Size = FVector2f(Pw, Hp); Pd.Style = 3; Pd.Axis = 0; Pd.Margin = FVector4f(Mg, 0.f, Mg, 0.f);\n"
        "\t\t\tPd.Tex = H4Nm(TEXT(\"band_plate\"), TEXT(\"_mask\")); Pd.Tint = FLinearColor(0.039f, 0.055f, 0.086f, 0.42f * Pk);\n"
        "\t\t\tGL->Plates.Add(Pd);\n"
        "\t\t\tH4Lines(TEXT(\"band_plate\"), H4I_band_plate, Cx - Pw * 0.5f, Yp, Pw, Hp, FLinearColor(0.72f, 0.75f, 0.80f, 0.70f * Pk), 110.f, 110.f, false, false);\n"
        "\t\t}\n")
s = rep(s, "const float Rv = FMath::Clamp((T - 0.45f) / 0.11f, 0.f, 1.f);", "const float Rv = FMath::Clamp((T - 0.45f) / 0.08f, 0.f, 1.f);   /* 🔴 直し 8: 添えの字も早く（見本）*/")
s = rep(s, "\t\t\tconst float Dir = Side == 0 ? -1.f : 1.f;\n",
        "\t\t\tconst float Dir = Side == 0 ? -1.f : 1.f;\n"
        "\t\t\tconst float SkS = (Side == 0) ? H4EaseO((T - 0.62f) / 0.12f) * OutTxt : Sk;   // 🔴 直し 8: 見本 = 右が先・左は 0.14 秒後\n")
s = rep(s, "(0.50f + 0.45f * Run) * Sk));", "(0.50f + 0.45f * Run) * SkS));")
# ---- 秒読み ----
s = rep(s, "Out = 1.f - H4EaseI((Tp - 1.17f * Ak2) / (0.17f * Ak2));", "Out = 1.f - H4EaseI((Tp - 1.12f * Ak2) / (0.16f * Ak2));   /* 🔴 直し 8: 見本 1.14〜1.28 */")
s = rep(s, "FLinearColor(0.92f, 0.95f, 1.f, 0.75f * Ko * Kr0), FMath::Max(1.f, 1.4f * K));", "FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Ko * Kr0), FMath::Max(1.f, 1.8f * K));   // 🔴 直し 8: 見本 = 明るい")
s = rep(s, "const float Al = (0.90f - 0.65f * Dk) * Ka * Kr0;", "const float Al = (1.0f - 0.65f * Dk) * Ka * Kr0;")
# ---- 勝利 ----
s = rep(s, "\t\tconst float U = (V - 0.11f - 0.03f * float(i)) / 0.12f;   // 🔴 直し 7: 見本 = V 0.17 に y 267〜370・x 126〜1354 / V 0.20 に y 354〜421・x 341〜1805 の一様な半透明の帯\n\t\tif (U > 0.f && U < 1.f)\n\t\t{\n"
           "\t\t\tconst float Xa = (i == 0 ? 126.f : 341.f) * K, Xb = (i == 0 ? 1354.f : 1805.f) * K, Ya = (i == 0 ? 267.f : 354.f) * K, Hb = (i == 0 ? 103.f : 67.f) * K, Ab = FMath::Sin(U * UE_PI);\n"
           "\t\t\tLTile(Canvas, Xa, Ya, Xb - Xa, Hb, FLinearColor(0.85f, 0.90f, 1.f, 0.30f * Ab));\n"
           "\t\t\tLTex(Xa - 80.f * K, Ya, Xb - Xa + 160.f * K, Hb, TEXT(\"H4MO_light_band\"), FLinearColor(1.f, 1.f, 1.f, 0.55f * Ab));\n",
        "\t\tconst float U = (V - (i == 0 ? 0.11f : 0.165f)) / 0.08f;   // 🔴 直し 8（コマごとに見た）: 2 本とも右から左へ一気に横切る（上 = V 0.11〜0.19・下 = V 0.165〜0.245・長さ約 1300）\n\t\tif (U > 0.f && U < 1.f)\n\t\t{\n"
        "\t\t\tconst float Bw = 1300.f * K, Xa = FMath::Lerp(W, -Bw, U), Ya = (i == 0 ? 267.f : 354.f) * K, Hb = (i == 0 ? 103.f : 67.f) * K;\n"
        "\t\t\tLTile(Canvas, Xa, Ya, Bw, Hb, FLinearColor(0.85f, 0.90f, 1.f, 0.30f));\n"
        "\t\t\tLTex(Xa - 80.f * K, Ya, Bw + 160.f * K, Hb, TEXT(\"H4MO_light_band\"), FLinearColor(1.f, 1.f, 1.f, 0.55f));\n")
s = rep(s, "const float Fd = H4EaseIO((V - 3.05f) / 0.20f);   // 🔴 直し 6: 見本 = V 3.05〜3.25",
        "const float Fd = FMath::Clamp((V - 3.05f) / 0.20f, 0.f, 1.f);   // 🔴 直し 6・8: 見本 = V 3.05〜3.25 を等速（3.11 = 0.8 倍・3.18 = 0.6 倍・3.25 = 0.4 倍）")
s = rep(s, "const float Bs = 1.f - 0.65f * Fd, BCy = FMath::Lerp(372.f, 982.f, Fd) * K,", "const float Bs = 1.f - 0.60f * Fd, BCy = FMath::Lerp(372.f, 864.f, Fd) * K,")
s = rep(s, "TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 140.f * K * Ts, 1);", "TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 158.f * K * Ts, 1);   // 🔴 直し 8: 見本の幅 = 1.13 倍")
s = rep(s, "FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA * (1.f - FMath::Clamp((V - 3.05f) / 0.10f, 0.f, 1.f))), 40.f * K * Bs, 1);",
        "FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA), 32.f * K * Bs, 1);   /* 🔴 直し 8: 見本 = 畳む間も残る・32 px */")
s = rep(s, "const float Kb = H4EaseO((V - 3.22f) / 0.12f);", "const float Kb = H4EaseO((V - 3.15f) / 0.12f);")
s = rep(s, "LLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La * 0.22f), FMath::Max(1.f, 7.f * K));",
        "LLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La * 0.22f), FMath::Max(1.f, 9.f * K));")
s = rep(s, "LLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La), FMath::Max(1.f, 2.5f * K));",
        "LLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La), FMath::Max(1.f, 4.f * K));   // 🔴 直し 8: 見本 = 4 px")
# ---- 妨害 ----
s = rep(s, "if (Tj < 0.05f) { I = Tj / 0.05f; } else if (Tj < 1.2f) { I = 1.f; } else if (Tj < 2.4f) { I = 1.f - H4EaseI((Tj - 1.2f) / 1.2f); }",
        "if (Tj < 0.05f) { I = Tj / 0.05f; } else if (Tj < 0.8f) { I = 1.f; } else if (Tj < 1.9f) { I = 1.f - (Tj - 0.8f) / 1.1f; }   /* 🔴 直し 8: 見本（始まり 6.15 秒）= 0.8 秒まで最も強く → 1.9 秒で消える */")
s = rep(s, "if (bStill && Tj >= 2.4f) { I = 0.22f + 0.08f * FMath::Sin(Tj * 23.f); }", "if (bStill && Tj >= 1.9f) { I = 0.22f + 0.08f * FMath::Sin(Tj * 23.f); }")
s = rep(s, "const float TagA = (bStill || Tj < 2.9f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 2.4f) / 0.5f, 0.f, 1.f)) : 0.f;",
        "const float TagA = (bStill || Tj < 2.4f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 1.9f) / 0.5f, 0.f, 1.f)) : 0.f;")
s = rep(s, "if (!bStill && Tj > 3.0f) { GJamT0 = -99.f; }", "if (!bStill && Tj > 2.5f) { GJamT0 = -99.f; }")
s = rep(s, "const float Sc = 0.30f * K, Bx = 28.f * K, By = 812.f * K;", "const float Sc = 0.42f * K, Bx = 48.f * K, By = 826.f * K;   // 🔴 直し 8: 見本 = 1.4 倍・体力の板のすぐ上")
s = rep(s, "H4Part3(TEXT(\"badge_plate\"), H4I_badge_plate, Bx, By - 106.f * Sc, 150.f * K, H4H[H4I_badge_plate] * Sc, 160.f, 120.f, TagA);",
        "H4Part3(TEXT(\"badge_plate\"), H4I_badge_plate, Bx, By - 106.f * Sc, 212.f * K, H4H[H4I_badge_plate] * Sc, 160.f, 120.f, TagA);")
s = rep(s, "H4Text(Canvas, Bx + 200.f * Sc, By, TEXT(\"妨害\"), FLinearColor(1.f, 0.82f, 0.45f, TagA), 20.f * K, 0);",
        "H4Text(Canvas, Bx + 200.f * Sc, By, TEXT(\"妨害\"), FLinearColor(0.95f, 0.97f, 1.f, TagA), 26.f * K, 0);   // 🔴 直し 8: 見本 = 白い字")
# ---- 行 ----
s = rep(s, "NotY = Y0 + 190.f * Sc + 6.f * K;", "NotY = Y0 + 190.f * Sc - 6.f * K;   // 🔴 直し 8: 見本 = 12 px 上")
s = rep(s, "TEXT(\"与えたダメージ\"), FLinearColor(0.85f, 0.88f, 0.93f, 0.95f), 14.f * K, 0, 0.64f);", "TEXT(\"与えたダメージ\"), FLinearColor(0.85f, 0.88f, 0.93f, 0.95f), 17.f * K, 0, 0.77f);")
s = rep(s, "H4Lines(TEXT(\"notif_bar\"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Bw, H4H[H4I_notif_bar] * Sc, FLinearColor(1.f, 1.f, 1.f, A), -1.f, -1.f, true, false);   // 斜めの印は白いまま（見本）",
        "H4Slash(Canvas, X1 - 20.f * K, Y0 + Rh * 0.5f - 15.f * K, 4.f * K, 22.f * K, 8.f * K, -1.f, FLinearColor(0.95f, 0.97f, 1.f, 0.95f * A));   // 🔴 直し 8: 見本 = 字と同じ高さの白い斜線 1 本")
# ---- 危険の縁 ----
s = rep(s, "static float GXGearCCH4BandDark = 0.50f;\n", "static float GXGearCCH4BandDark = 0.50f;\nstatic bool bGDangerOn = false;   // 🔴 直し 8: 危険の縁が始まった時刻（脈を始まりから数える）\nstatic float GDangerT0 = 0.f;\n")
s = rep(s, "\t\tconst float Ph = FMath::Fmod(Now / Sl, 1.f), Pulse = (Ph < 0.15f) ? Ph / 0.15f : 1.f - H4EaseO((Ph - 0.15f) / 0.85f) * 0.75f;   // 1.0 秒の脈（立ち上がり 0.15 秒）\n"
           "\t\tconst float Pz = FMath::Clamp((Pulse - 0.25f) / 0.75f, 0.f, 1.f);\n",
        "\t\tif (!bGDangerOn) { bGDangerOn = true; GDangerT0 = Now; }\n"
        "\t\tconst float Tdg = (Now - GDangerT0) / Sl, Ph = FMath::Fmod(FMath::Max(0.f, Tdg - 0.8f), 1.f);\n"
        "\t\tconst float Pulse = (Tdg < 0.8f) ? 0.f : (Ph < 0.08f ? Ph / 0.08f : FMath::Max(0.f, 1.f - (Ph - 0.08f) / 0.14f));   // 🔴 直し 8: 見本 = 一定 + 始まりの 0.8 秒後から 1 秒ごとに短い光（約 0.2 秒）\n"
        "\t\tconst float Pz = Pulse;\n")
s = rep(s, "LTex(0.f, 0.f, W, H, TEXT(\"H4MO_danger_hex\"), FLinearColor(1.f, 1.f, 1.f, 0.45f * Sk * Pulse));",
        "LTex(0.f, 0.f, W, H, TEXT(\"H4MO_danger_hex\"), FLinearColor(1.f, 1.f, 1.f, Sk * (0.40f + 0.15f * Pulse)));   // 🔴 直し 8: 見本 = 六角は一定")
s = rep(s, "\tif (Now - GSmLogT >= 10.f)\n", "\tif (!(XGearCCCfg::H4Danger() != 0 && HpK <= 0.30f && !Me->bDead)) { bGDangerOn = false; }\n\tif (Now - GSmLogT >= 10.f)\n")
save(L, s)

W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "\t\t\t\tFi.OutlineSettings = FFontOutlineSettings(1, T.Col);\n\t\t\t\tFi.OutlineSettings.bSeparateFillAlpha = true;",
        "\t\t\t\tFi.OutlineSettings = FFontOutlineSettings(2, T.Col);   // 🔴 直し 8: 輪郭 2 px（1 px は見えなかった）\n\t\t\t\tFi.OutlineSettings.bSeparateFillAlpha = true;")
save(W, w)
commit()
print("OK g fix8")
