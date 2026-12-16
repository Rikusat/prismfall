# -*- coding: utf-8 -*-
"""HUD4e 直し 2（build_e1 の画で見つけた物）
  ① 基金の帯（gather_strip）の中身も同じ作り = 帯の尖った端・節・線の上まで出ていた → v3.3 の 5 つの区切り（平行四辺形）の内へ（xgear.CCH4CapClip）
  ② ブーストの計器の区切りが点に見えた（帯が細く、線を上下 1 px 短くした）→ 行ごとに帯の高さいっぱいの斜めの線（枠の内で切る）
  ③ 計器: 撮る口 17 = 項目を xgear.CCShotList で渡す（時間を止めた同じ瞬間の前と後 = 世界の揺れを混ぜない）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after  # noqa: E402

L = load("XGearCCHUDLook.cpp")
L = rep(L,
        "\t\tfor (int32 i = 0; i < FundN; ++i) { H3Bar(Canvas, Hx0 + Cw * float(i) + In, Hy0 + In, Cw - In * 2.f - 6.f * Kp, (Hy1 - Hy0) - In * 2.f, 6.f * Kp, FLinearColor(CM.R, CM.G, CM.B, 0.92f)); }\n",
        "\t\tif (GXGearCCH4CapClip != 0)\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4e（制圧の棒と同じ作り = 前は帯の尖った端・節・線の上まで出た）: 中身 = v3.3 の 5 つの区切り（平行四辺形の線・頂点の表 = 上の左 x 140.3 + 63.75 k・\n"
        "\t\t\t//    上 y 22.2・下 y 49.9・幅 57・傾き 10・線 2）の内 = 線の内の縁から 1.5 px（1080p）内（斜めの辺は直角に寄せる = 横へ × 1 / cos 19.9°）\n"
        "\t\t\tconst float Tt = 1.f + 1.5f * H / 1080.f / FMath::Max(0.01f, Sg), Kc2 = 10.f / 27.7f, Sx = Tt * 1.0632f, Hh = 27.7f - 2.f * Tt;\n"
        "\t\t\tfor (int32 i = 0; i < FundN && Hh > 0.5f; ++i)\n"
        "\t\t\t{\n"
        "\t\t\t\tconst float Xb = 130.3f + 63.75f * float(i) + Tt * Kc2 + Sx;\n"
        "\t\t\t\tH3Bar(Canvas, Gx + Xb * Sg, Gy + (22.2f + Tt) * Sg, (57.f - 2.f * Sx) * Sg, Hh * Sg, Kc2 * Hh * Sg, FLinearColor(CM.R, CM.G, CM.B, 0.92f));\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t\telse { for (int32 i = 0; i < FundN; ++i) { H3Bar(Canvas, Hx0 + Cw * float(i) + In, Hy0 + In, Cw - In * 2.f - 6.f * Kp, (Hy1 - Hy0) - In * 2.f, 6.f * Kp, FLinearColor(CM.R, CM.G, CM.B, 0.92f)); } }   // 前（xgear.CCH4CapClip 0）\n")
L = rep(L,
        "\t\t\t\t\tconst float SpL = Hx.SpanL(), SpW = Hx.SpanR() - Hx.SpanL(), Hr = FMath::Max(1.f, float(R1 - R0) - 2.f), Sh = 0.5f * Hr * 7.6f / 13.f;\n",
        "\t\t\t\t\tconst float SpL = Hx.SpanL(), SpW = Hx.SpanR() - Hx.SpanL(), Hr = FMath::Max(1.f, float(R1 - R0)), Sh = 0.5f * Hr * 7.6f / 13.f, Tk = FMath::Max(1.f, 2.f * U);\n")
L = rep(L,
        "\t\t\t\t\tfor (int32 Sg = 1; Sg < 6; ++Sg) { const float Xs = SpL + SpW * float(Sg) / 6.f; LLine(Canvas, Xs + Sh, float(R0) + 1.f, Xs - Sh, float(R1) - 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae), FMath::Max(1.f, 2.f * U)); }\n",
        "\t\t\t\t\t// 区切り 5 本 = 帯の高さいっぱいの斜めの線（前と同じ傾き 7.6 / 13）を行ごとに枠の内で切って描く（🔴 直し 2: 上下 1 px 短い線は細い帯で点に見えた）\n"
        "\t\t\t\t\tfor (int32 Sg = 1; Sg < 6; ++Sg)\n"
        "\t\t\t\t\t{\n"
        "\t\t\t\t\t\tconst float Xs = SpL + SpW * float(Sg) / 6.f;\n"
        "\t\t\t\t\t\tfor (int32 y = R0; y < R1; ++y) { const float Xc = Xs + Sh * (1.f - 2.f * (float(y - R0) + 0.5f) / Hr); float L, R; Hx.Span(float(y) + 0.5f, L, R); H4RowAA(Canvas, FMath::Max(L, Xc - Tk * 0.5f), FMath::Min(R, Xc + Tk * 0.5f), y, FLinearColor(0.f, 0.f, 0.02f, 0.85f * Ae)); }\n"
        "\t\t\t\t\t}\n")
# ④ 撮る口: 見本の場面の味方の数（1 行ずつの形 = 3 人以下を撮る）
L = rep(L, "float LookH4AllyLogT = -99.f;\n",
        "float LookH4AllyLogT = -99.f;\n"
        "int32 GXGearCCHudMockAllyN = 4;\n"
        "FAutoConsoleVariableRef CVarXGearCCHudMockAllyN(TEXT(\"xgear.CCHudMockAllyN\"), GXGearCCHudMockAllyN, TEXT(\"CC HUD4e（見本の場面）: 味方の数（0〜4・既定 4 = 束 / 3 以下 = 1 行ずつの形と撃破の札の位置を撮る）\"));\n")
L = rep(L, "\t\t\t++Im;\n\t\t}\n\t}\n",
        "\t\t\t++Im;\n\t\t}\n"
        "\t\tconst int32 Nm = FMath::Clamp(GXGearCCHudMockAllyN, 0, 4);\n"
        "\t\tif (Rows.Num() > Nm) { Rows.SetNum(Nm); }   // 🔴 HUD4e: 1 行ずつの形を撮る（xgear.CCHudMockAllyN）\n"
        "\t}\n")
L = rep(L, "\tint32 NAl = 4;\n", "\tint32 NAl = FMath::Clamp(GXGearCCHudMockAllyN, 0, 4);   // 🔴 HUD4e: 見本の場面の味方の数（xgear.CCHudMockAllyN）\n")
save("XGearCCHUDLook.cpp", L)

G = load("XGearCCGameMode.cpp")
G = rep(G, "static int32 GXGearCCShotPair = 0;\n",
        "static int32 GXGearCCShotPair = 0;\n"
        "// 🔴 HUD4e（計器）: 撮る口 17 の項目 = 名前@cvar=値+cvar=値/名前@…（起動の命令で割れないよう , と ; を使わない）= 時間を止めた同じ瞬間に項目ごとに置いて撮る\n"
        "static FString GXGearCCShotList;\n"
        "static FAutoConsoleVariableRef CVarXGearCCShotList(TEXT(\"xgear.CCShotList\"), GXGearCCShotList, TEXT(\"CC HUD4e（計器）: 撮る口 17（xgear.CCShotPair 17）の項目 = 名前@cvar=値+cvar=値/名前@…（, と ; を使わない）。時間を止めた同じ瞬間に、項目ごとに cvar を置いて撮って戻す\"), ECVF_Cheat);\n")
G = rep(G,
        "\t\t\t\tItems.Add(TPair<FString, FString>(TEXT(\"pt_all2\"), FString()));\n\t\t\t}\n",
        "\t\t\t\tItems.Add(TPair<FString, FString>(TEXT(\"pt_all2\"), FString()));\n\t\t\t}\n"
        "\t\t\t// 🔴 HUD4e（計器）: 口 17 = 項目を xgear.CCShotList で渡す（名前@cvar=値+cvar=値/…）= 同じ瞬間の前と後（世界の揺れを混ぜない）\n"
        "\t\t\tif (ShotMode == 17)\n"
        "\t\t\t{\n"
        "\t\t\t\tfor (int32 Iw = 0; Iw < 3; ++Iw) { Items.Add(TPair<FString, FString>(FString::Printf(TEXT(\"sl_w%d\"), Iw), FString())); }\n"
        "\t\t\t\tTArray<FString> Li;\n"
        "\t\t\t\tGXGearCCShotList.ParseIntoArray(Li, TEXT(\"/\"), true);\n"
        "\t\t\t\tfor (const FString& It : Li)\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tFString Nm2, Kv2;\n"
        "\t\t\t\t\tif (!It.Split(TEXT(\"@\"), &Nm2, &Kv2)) { Nm2 = It; Kv2.Reset(); }\n"
        "\t\t\t\t\tItems.Add(TPair<FString, FString>(Nm2, Kv2.Replace(TEXT(\"+\"), TEXT(\";\"))));\n"
        "\t\t\t\t}\n"
        "\t\t\t}\n")
G = rep(G, "if (!Nm.IsEmpty() && GXGearCCShotPair == 16) { if (GShot16World.Get() == GetWorld())",
        "if (!Nm.IsEmpty() && (GXGearCCShotPair == 16 || GXGearCCShotPair == 17)) { if (GShot16World.Get() == GetWorld())")
save("XGearCCGameMode.cpp", G)
commit()
print("OK h4e fix2")
