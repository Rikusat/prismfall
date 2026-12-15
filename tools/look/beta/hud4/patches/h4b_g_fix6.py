# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 6（批評役 1 回目 = critic/G_round1.md・陰性対照 X1 を全部の段で名指し）の指摘を、見本の動画を 30〜60 fps で測ってから直す:
  G1 帯: 線は 0.17 秒で伸びる（見本 0.533 → 0.70 秒）/ 出ていく = 字 0.05 秒 → 線は 0.12 秒まで全長 → 0.10 秒で一気に縮む（見本 3.85 / 3.97 / 4.07 秒）/
         斜線は字と一緒に消える・1.4 倍・40 px 外・左と右を交互に光らせる / 字は味方の出来事も白（見本 = 白に近い）/「・東の門」の間 8 → 3 px
  G2 出撃: 0.00 を 0.60 秒保つ → 数と輪は 0.12 秒で溶ける・帯は 0.64 秒から（見本 0.66 秒で線が伸び始める）/ 小数 2 桁を 8 px 上（見本）
  G3 勝利: 光の帯 = 幅 1500・高さ 100 / 70・0.20 秒（見本 = 上の 3 分の 1 を横切る広い帯）/ 画面を横切る線 = 3 本（y 189・529・589 に右の端から左へ 0.06 秒・
         見本 V 0.68・0.76・0.82）= 前の 1 本は y 452 = 題字の板の下の線と重なって見えなかった / 畳む = V 3.05〜3.25（0.20 秒）で不透明のまま縮む・小さな札は 3.22 秒から /
         題字の板の上下の線 3 px（見本）/ 小さな札の字 26 → 34 px / カメラ = 距離 420・高さ 150・見る所 = 機体の 10 cm 上（xgear.CCH4VicCamLookZ）= 機体の下に床の余白（見本）
  G4: 妨害 = 1.2 秒まで最も強く → 1.2 秒で弱まり 2.4 秒で消える（見本 6.15 秒から・1.1 秒でまだ強い）・品の絵は 6 本に裂いて ±30 px・色ずれ 10 px・スキルの絵にも色ずれ・
         体力の板も乱す（0.45 → 0.65・数は二重にしない）/ 行 = 板の照りは淡く（0.25）斜めの印は白いまま / ダメージの板を 26 px 下（見本 = 品の列から約 50 px）/
         危険の縁の白い帯を少し広く（見本 = 縁から 5〜15 px で +43）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
# ---- G1 帯 ----
s = rep(s, "const float L1 = H4EaseO(T / 0.23f) * OutAll, L2 = H4EaseO((T - 0.033f) / 0.23f) * OutAll;",
        "const float L1 = H4EaseO(T / 0.17f) * OutAll, L2 = H4EaseO((T - 0.033f) / 0.17f) * OutAll;   // 🔴 直し 6: 見本 = 0.17 秒で伸びる")
s = rep(s, "\tconst float OutTxt = 1.f - H4EaseI((T - Th) / 0.06f);\n\tconst float OutAll = 1.f - H4EaseI((T - Th - 0.08f) / 0.14f);\n",
        "\tconst float OutTxt = 1.f - H4EaseI((T - Th) / 0.05f);\n\tconst float OutAll = 1.f - H4EaseI((T - Th - 0.12f) / 0.10f);   // 🔴 直し 6: 見本 = 線は 0.12 秒まで全長 → 0.10 秒で一気に縮む\n")
s = rep(s, "const float Sk = H4EaseO((T - 0.48f) / 0.12f) * OutAll;", "const float Sk = H4EaseO((T - 0.48f) / 0.12f) * OutTxt;   // 🔴 直し 6: 斜線は字と一緒に消える（見本）")
s = rep(s, "for (const float R0 : Runs) { const float U = (T - R0 - 0.06f * float(i)) / 0.30f;",
        "for (const float R0 : Runs) { const float U = (T - R0 - 0.30f * float(Side) - 0.06f * float(i)) / 0.30f;   /* 🔴 直し 6: 左と右を交互に */")
s = rep(s, "const float Xs = Cx + Dir * (PwFull * 0.5f + (16.f + 13.f * float(i)) * K + Run * 6.f * K) - (Dir < 0.f ? 7.f * K : 0.f);",
        "const float Xs = Cx + Dir * (PwFull * 0.5f + (56.f + 18.f * float(i)) * K + Run * 8.f * K) - (Dir < 0.f ? 10.f * K : 0.f);   // 🔴 直し 6: 見本 = 40 px 外・1.4 倍")
s = rep(s, "H4Slash(Canvas, Xs, Cy - 15.f * K, 6.f * K, 30.f * K, 12.f * K, Dir,", "H4Slash(Canvas, Xs, Cy - 21.f * K, 8.4f * K, 42.f * K, 17.f * K, Dir,")
s = rep(s, "const FLinearColor Ca = GBandCur.bOwn ? Lift(Co, 0.15f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);",
        "const FLinearColor Ca = GBandCur.bOwn ? Lift(Co, 0.85f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);   // 🔴 直し 6: 見本 = 味方の出来事も白に近い")
s = rep(s, "const FLinearColor Ca = GBandC.bOwn ? Lift(Co, 0.15f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);",
        "const FLinearColor Ca = GBandC.bOwn ? Lift(Co, 0.85f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f);   // 🔴 直し 6: 見本 = 出撃の字は白")
s = rep(s, "const float PxA = 40.f * K, PxB = 25.f * K, Gap = 8.f * K;", "const float PxA = 40.f * K, PxB = 25.f * K, Gap = 3.f * K;")
# ---- G2 出撃 ----
s = rep(s, "RingA = 1.f - H4EaseI((Tp - 0.64f * Ak2) / (0.16f * Ak2));", "RingA = 1.f - H4EaseI((Tp - 0.60f * Ak2) / (0.12f * Ak2));   /* 🔴 直し 6: 見本 0.58〜0.71 秒 */")
s = rep(s, "RingS = 1.f - 0.10f * H4EaseO((Tp - 0.64f * Ak2) / (0.16f * Ak2));", "RingS = 1.f - 0.10f * H4EaseO((Tp - 0.60f * Ak2) / (0.12f * Ak2));")
s = rep(s, "if (Tp >= 0.70f * Ak2 && !bGRespBand)", "if (Tp >= 0.64f * Ak2 && !bGRespBand)")
s = rep(s, "PYr(642.f) + 24.f * K * RingS, Sd,", "PYr(642.f) + 16.f * K * RingS, Sd,")
# ---- G3 勝利 ----
s = rep(s, "\t\tconst float U = (V - 0.10f - 0.04f * float(i)) / 0.17f;\n\t\tif (U > 0.f && U < 1.f)\n\t\t{\n"
           "\t\t\tconst float Bw = 1100.f * K, X = FMath::Lerp(W * 1.05f, -Bw - W * 0.05f, H4EaseIO(U));\n"
           "\t\t\tLTex(X, (300.f + 70.f * float(i)) * K, Bw, 80.f * K, TEXT(\"H4MO_light_band\"), FLinearColor(1.f, 1.f, 1.f, 0.85f * FMath::Sin(U * UE_PI)));\n",
        "\t\tconst float U = (V - 0.08f - 0.05f * float(i)) / 0.20f;   // 🔴 直し 6: 見本 = 上の 3 分の 1 を横切る広い帯（y 267〜370・354〜421）\n\t\tif (U > 0.f && U < 1.f)\n\t\t{\n"
        "\t\t\tconst float Bw = 1500.f * K, X = FMath::Lerp(W * 1.05f, -Bw - W * 0.05f, H4EaseIO(U));\n"
        "\t\t\tLTex(X, (i == 0 ? 268.f : 352.f) * K, Bw, (i == 0 ? 100.f : 70.f) * K, TEXT(\"H4MO_light_band\"), FLinearColor(1.f, 1.f, 1.f, 0.85f * FMath::Sin(U * UE_PI)));\n")
s = rep(s, "\t\t// ⑧ 画面を横切る自チームの色の線（0.60〜0.97 秒）\n"
           "\t\tconst float Ul = (V - 0.60f) / 0.37f;\n"
           "\t\tif (Ul > 0.f)\n"
           "\t\t{\n"
           "\t\t\tconst float Xe = FMath::Lerp(-0.05f * W, 1.05f * W, H4EaseO(FMath::Min(Ul, 1.f)));\n"
           "\t\t\tconst float La = (Ul < 1.f ? 0.95f : FMath::Max(0.f, 0.95f - (Ul - 1.f) * 0.6f)) * BA;\n"
           "\t\t\tif (La > 0.01f) { LLine(nullptr, -0.05f * W, BY(452.f), Xe, BY(452.f), FLinearColor(Cl.R, Cl.G, Cl.B, La), FMath::Max(1.f, 2.f * K * Bs)); }\n"
           "\t\t}\n",
        "\t\t// ⑧ 🔴 直し 6（見本を測った）: 画面を横切る自チームの色の線 3 本 = y 189・529・589 に右の端から左へ 0.06 秒で伸び、0.04 秒保って 0.06 秒で消える（V 0.68・0.76・0.82）\n"
        "\t\t//    前 = 1 本を y 452 = 題字の板の下の線と同じ高さ = 見えなかった\n"
        "\t\tconst float Lyy[3] = { 189.f, 529.f, 589.f }, Lt0[3] = { 0.68f, 0.76f, 0.82f };\n"
        "\t\tfor (int32 j = 0; j < 3; ++j)\n"
        "\t\t{\n"
        "\t\t\tconst float Uj = (V - Lt0[j]) / 0.06f;\n"
        "\t\t\tif (Uj <= 0.f || Uj >= 2.67f) { continue; }\n"
        "\t\t\tconst float Xs = W * 1.02f - W * 1.05f * H4EaseO(FMath::Min(Uj, 1.f));\n"
        "\t\t\tconst float La = (Uj < 1.67f ? 0.95f : 0.95f * (1.f - (Uj - 1.67f))) * BA;\n"
        "\t\t\tif (La > 0.01f)\n"
        "\t\t\t{\n"
        "\t\t\t\tLLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La * 0.22f), FMath::Max(1.f, 7.f * K));\n"
        "\t\t\t\tLLine(nullptr, Xs, Lyy[j] * K, W * 1.02f, Lyy[j] * K, FLinearColor(Cl.R, Cl.G, Cl.B, La), FMath::Max(1.f, 2.5f * K));\n"
        "\t\t\t}\n"
        "\t\t}\n")
s = rep(s, "const float Fd = H4EaseIO((V - 3.00f) / 0.32f);", "const float Fd = H4EaseIO((V - 3.05f) / 0.20f);   // 🔴 直し 6: 見本 = V 3.05〜3.25")
s = rep(s, "BA = 1.f - Fd;", "BA = 1.f - FMath::Clamp((Fd - 0.75f) / 0.25f, 0.f, 1.f);   // 🔴 直し 6: 見本 = 不透明のまま縮んで下りる")
s = rep(s, "const float Kb = H4EaseO((V - 2.95f) / 0.20f);", "const float Kb = H4EaseO((V - 3.22f) / 0.12f);   // 🔴 直し 6: 見本 = 畳み終わる所で札が出る")
s = rep(s, "TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kb), 26.f * K, 0);", "TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kb), 34.f * K, 0);")
s = rep(s, "\t\t\tGH4Dim = PrevDim;\n\t\t}\n\t\t// ⑤ 題字（0.27〜0.39 秒 = 1.12 倍から）+ CORE CONQUEST",
        "\t\t\tGH4Dim = PrevDim;\n"
        "\t\t\tconst float Ltk = FMath::Max(1.f, 3.f * K * Bs);   // 🔴 直し 6: 見本 = 題字の板の上下の線 3 px\n"
        "\t\t\tLLine(nullptr, BX(474.f) + Dx, BY(306.f), BX(1446.f) + Dx, BY(306.f), FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Kp * BA), Ltk);\n"
        "\t\t\tLLine(nullptr, BX(476.f) + Dx, BY(438.f), BX(1446.f) + Dx, BY(438.f), FLinearColor(0.92f, 0.95f, 1.f, 0.95f * Kp * BA), Ltk);\n"
        "\t\t}\n\t\t// ⑤ 題字（0.27〜0.39 秒 = 1.12 倍から）+ CORE CONQUEST")
s = rep(s, "const FVector Look = P + FVector(0.f, 0.f, 40.f);", "const FVector Look = P + FVector(0.f, 0.f, XGearCCCfg::H4VicCamLookZ());   // 🔴 直し 6: 見る所の高さ（見本 = 機体の下に床の余白）")
# ---- G4 ----
s = rep(s, "const float DmgTop = Ly0 + Lh + 17.f * U * Ks + 22.f * K;", "const float DmgTop = Ly0 + Lh + 17.f * U * Ks + 48.f * K;   // 🔴 直し 6: 見本 = 品の列から約 50 px")
s = rep(s, "H4Part(TEXT(\"notif_bar\"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Sc, A * 0.35f, 1.f, true);",
        "H4Glass(TEXT(\"notif_bar\"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Bw, H4H[H4I_notif_bar] * Sc, A * 0.25f, -1.f, -1.f, true, false);   // 🔴 直し 6: 板と照りは淡く\n"
        "\t\t\tH4Lines(TEXT(\"notif_bar\"), H4I_notif_bar, X1 - Bw, Y0 - 32.f * Sc, Bw, H4H[H4I_notif_bar] * Sc, FLinearColor(1.f, 1.f, 1.f, A), -1.f, -1.f, true, false);   // 斜めの印は白いまま（見本）")
s = rep(s, "if (Tj < 0.08f) { I = Tj / 0.08f; } else if (Tj < 0.53f) { I = 1.f; } else if (Tj < 2.0f) { I = 1.f - H4EaseO((Tj - 0.53f) / 1.47f); }",
        "if (Tj < 0.05f) { I = Tj / 0.05f; } else if (Tj < 1.2f) { I = 1.f; } else if (Tj < 2.4f) { I = 1.f - H4EaseI((Tj - 1.2f) / 1.2f); }   // 🔴 直し 6: 見本 = 1.2 秒まで最も強く → 2.4 秒で消える")
s = rep(s, "if (bStill && Tj >= 2.0f) { I = 0.22f + 0.08f * FMath::Sin(Tj * 23.f); }", "if (bStill && Tj >= 2.4f) { I = 0.22f + 0.08f * FMath::Sin(Tj * 23.f); }")
s = rep(s, "const float TagA = (bStill || Tj < 2.5f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 2.0f) / 0.5f, 0.f, 1.f)) : 0.f;",
        "const float TagA = (bStill || Tj < 2.9f) ? H4EaseO(Tj / 0.12f) * (bStill ? 1.f : 1.f - FMath::Clamp((Tj - 2.4f) / 0.5f, 0.f, 1.f)) : 0.f;")
s = rep(s, "if (!bStill && Tj > 2.6f) { GJamT0 = -99.f; }", "if (!bStill && Tj > 3.0f) { GJamT0 = -99.f; }")
s = rep(s, "\t\tconst float Kb = (b == 4) ? 0.45f : 1.f;\n\t\tDx[b] = Rs.FRandRange(-22.f, 22.f) * K * I * Kb;",
        "\t\tconst float Kb = (b == 4) ? 0.65f : 1.f;   // 🔴 直し 6: 体力の板も乱れる（数は二重にしない = 読める）\n\t\tDx[b] = Rs.FRandRange(-22.f, 22.f) * K * I * Kb;")
s = rep(s, "\tconst float Os = 7.f * K * I;\n", "\tconst float Os = 10.f * K * I;   // 🔴 直し 6: 見本の色ずれは大きい\n")
s = rep(s, "\t\t\tconst float Kb = (b == 4) ? 0.45f : 1.f;\n\t\t\tFRandomStream Re(Tick * 31 + i * 7);",
        "\t\t\tconst float Kb = (b == 4) ? 0.65f : 1.f;\n\t\t\tFRandomStream Re(Tick * 31 + i * 7);")
s = rep(s, "\t\t\t\tif (P.Style == 4) { R.P0 = 1.f; C.P0 = 1.f; }\n\t\t\t\tAdd.Add(R); Add.Add(C);\n",
        "\t\t\t\tif (P.Style == 4) { R.P0 = 1.f; C.P0 = 1.f; }\n\t\t\t\tAdd.Add(R); Add.Add(C);\n")
s = rep(s, "\t\t\tif ((P.Style == 2 || P.Style == 3 || P.Style == 4) && b != 4 && I > 0.25f)\n",
        "\t\t\tif (P.Style == 5 && !P.Tex.IsNone() && b != 4 && I > 0.25f)   // 🔴 直し 6: スキルの絵にも色ずれ（見本 = 形が読めないほど）= 絵の写しを種類 2 で\n"
        "\t\t\t{\n"
        "\t\t\t\tFXGearCCHudPlate R = P, C = P;\n"
        "\t\t\t\tR.Style = 2; C.Style = 2; R.Uv = FVector4f(0.f, 0.f, 1.f, 1.f); C.Uv = R.Uv;\n"
        "\t\t\t\tR.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, 0.65f * I);\n"
        "\t\t\t\tC.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, 0.65f * I);\n"
        "\t\t\t\tAdd.Add(R); Add.Add(C);\n"
        "\t\t\t}\n"
        "\t\t\tif ((P.Style == 2 || P.Style == 3 || P.Style == 4) && b != 4 && I > 0.25f)\n")
s = rep(s, "\t\t\t\t\tfor (int32 s4 = 0; s4 < 4; ++s4)\n", "\t\t\t\t\tfor (int32 s4 = 0; s4 < 6; ++s4)   // 🔴 直し 6: 6 本に裂く\n")
s = rep(s, "\t\t\t\t\t\tconst float A0 = float(s4) / 4.f, A1 = float(s4 + 1) / 4.f;\n", "\t\t\t\t\t\tconst float A0 = float(s4) / 6.f, A1 = float(s4 + 1) / 6.f;\n")
s = rep(s, "\t\t\t\t\t\tif (Re.FRand() < 0.6f) { Sl.Pos.X += Re.FRandRange(-14.f, 14.f) * K * I; }\n", "\t\t\t\t\t\tif (Re.FRand() < 0.7f) { Sl.Pos.X += Re.FRandRange(-30.f, 30.f) * K * I; }\n")
s = rep(s, "\t\t\tconst float X = 2.f * float(i) + 1.f, A = A0 * FMath::Pow(FMath::Max(0.f, 1.f - X / 30.f), 1.4f);",
        "\t\t\tconst float X = 2.f * float(i) + 1.f, A = A0 * FMath::Pow(FMath::Max(0.f, 1.f - X / 34.f), 1.2f);   // 🔴 直し 6: 少し広く（見本）")
s = rep(s, "\t\tfor (int32 i = 0; i < 15; ++i)\n\t\t{\n\t\t\tconst float X = 2.f * float(i) + 1.f,", "\t\tfor (int32 i = 0; i < 17; ++i)\n\t\t{\n\t\t\tconst float X = 2.f * float(i) + 1.f,")
save(L, s)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static float GXGearCCH4VicCamDist = 330.f, GXGearCCH4VicCamH = 140.f, GXGearCCH4VicCamSide = 0.f;",
        "static float GXGearCCH4VicCamDist = 420.f, GXGearCCH4VicCamH = 150.f, GXGearCCH4VicCamSide = 0.f, GXGearCCH4VicCamLookZ = 10.f;   // 🔴 HUD4b 段 G 直し 6\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4VicCamLookZ(TEXT(\"xgear.CCH4VicCamLookZ\"), GXGearCCH4VicCamLookZ, TEXT(\"CC HUD4b 段 G 直し 6: 勝ちのカメラが見る所の高さ（機体からの cm・既定 10 = 機体の下に床の余白 / 前 40）\"));")
c = rep(c, "勝ちのカメラの機体の前の距離（cm・既定 330 = 見本 / 前 520）", "勝ちのカメラの機体の前の距離（cm・既定 420 = 見本 / 前 520）")
c = rep(c, "勝ちのカメラの高さ（cm・既定 140 = 見本 / 前 160）", "勝ちのカメラの高さ（cm・既定 150 = 見本 / 前 160）")
c = rep(c, "int32 H4Victory() { return GXGearCCH4Victory; }\n", "int32 H4Victory() { return GXGearCCH4Victory; }\nfloat H4VicCamLookZ() { return FMath::Clamp(GXGearCCH4VicCamLookZ, -100.f, 200.f); }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tint32 H4Victory();", "\tfloat H4VicCamLookZ();              // 🔴 HUD4b 段 G 直し 6: xgear.CCH4VicCamLookZ（勝ちのカメラが見る所の高さ cm）\n\tint32 H4Victory();")
save(Hh, h)
commit()
print("OK g fix6")
