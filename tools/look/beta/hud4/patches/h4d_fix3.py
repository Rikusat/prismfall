# -*- coding: utf-8 -*-
"""HUD4d の直し 3（軽さ・見えは変わらない）: 2 倍の版の使い分けの毎フレームの文字の操作をやめる。
  測り（2560 × 1440・見本の場面・同じランの A-B-A）: 2 倍の版あり − なし = ゲームスレッド +0.08 ms（frame +0.02・GPU +0.005）
  = 板ごとに毎フレーム ①名前を文字にして「H4_ / H4S_ で始まるか」を見た ②<名>_x2 の名前を組み立てた ③記録の名前の文字（Printf）を毎フレーム作った
  → 名前 → 2 倍の版の名前（無い = NAME_None）を初めての時だけ作って覚える・記録の名前は記録を出すフレームだけ集める"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "\tfloat GH4X2Max = 0.f;\n", "\tfloat GH4X2Max = 0.f;\n\tbool GH4X2Collect = false;   // 🔴 直し 3: 記録を出すフレームだけ名前を集める\n\tdouble GH4X2LogT = -99.0;\n")
w = rep(w, "\tUTexture2D* H4X2Tex(const FName& N)   // 無い物を警告しないで探す（2 倍の版が無い部品は普通）",
        "\tUTexture2D* H4X2Tex(const FName& N);\n"
        "\tFName H4X2NameOf(const FName& N)   // 🔴 直し 3: 2 倍の版の名前（無い = NAME_None）= 初めての名前の時だけ文字を操作して探し、覚える\n"
        "\t{\n"
        "\t\tif (N.IsNone()) { return NAME_None; }\n"
        "\t\tstatic TMap<FName, FName> GX2Name;\n"
        "\t\tif (const FName* F = GX2Name.Find(N)) { return *F; }\n"
        "\t\tFName R = NAME_None;\n"
        "\t\tif (H4X2Able(N)) { const FName N2(*(N.ToString() + TEXT(\"_x2\"))); if (H4X2Tex(N2)) { R = N2; } }\n"
        "\t\tGX2Name.Add(N, R);\n"
        "\t\treturn R;\n"
        "\t}\n"
        "\tUTexture2D* H4X2Tex(const FName& N)   // 無い物を警告しないで探す（2 倍の版が無い部品は普通）")
w = rep(w, "\t\tconst bool b1 = H4X2Able(In.Tex), b2 = H4X2Able(In.Tex2);\n\t\tif (!b1 && !b2) { return In; }\n\t\tUTexture2D* T1 = UXGearCCHudWidget::PartTex(b1 ? In.Tex : In.Tex2);\n",
        "\t\tconst FName X1 = H4X2NameOf(In.Tex), X2n = H4X2NameOf(In.Tex2);\n"
        "\t\tif (X1.IsNone() && X2n.IsNone()) { return In; }   // 2 倍の版の無い板（CC の部品・HUD3 など）= 素通り\n"
        "\t\tconst bool b1 = !X1.IsNone();\n"
        "\t\tUTexture2D* T1 = UXGearCCHudWidget::PartTex(b1 ? In.Tex : In.Tex2);\n")
w = rep(w, "\t\tTmp = In;\n\t\tbool bAny = false;\n"
           "\t\tif (b1) { const FName N2(*(In.Tex.ToString() + TEXT(\"_x2\"))); if (H4X2Tex(N2)) { Tmp.Tex = N2; bAny = true; } }\n"
           "\t\tif (b2) { const FName N2(*(In.Tex2.ToString() + TEXT(\"_x2\"))); if (H4X2Tex(N2)) { Tmp.Tex2 = N2; bAny = true; } }\n"
           "\t\tif (!bAny) { ++GH4X2N[1]; return In; }\n"
           "\t\t++GH4X2N[0];\n"
           "\t\tif (GH4X2Names.Num() < 48) { GH4X2Names.Add(FString::Printf(TEXT(\"%s×%.2f\"), *(b1 ? In.Tex : In.Tex2).ToString(), Sc)); }\n",
        "\t\tTmp = In;\n"
        "\t\tif (b1) { Tmp.Tex = X1; }\n"
        "\t\tif (!X2n.IsNone()) { Tmp.Tex2 = X2n; }\n"
        "\t\t++GH4X2N[0];\n"
        "\t\tif (GH4X2Collect && GH4X2Names.Num() < 48) { GH4X2Names.Add(FString::Printf(TEXT(\"%s×%.2f\"), *(b1 ? In.Tex : In.Tex2).ToString(), Sc)); }\n")
w = rep(w, "\t\tstatic double GX2LogT = -99.0;\n\t\tconst double Nw = FPlatformTime::Seconds();\n\t\tif (Nw - GX2LogT >= 10.0 && (GH4X2N[0] + GH4X2N[1]) > 0)\n\t\t{\n\t\t\tGX2LogT = Nw;\n",
        "\t\tconst double Nw = FPlatformTime::Seconds();\n\t\tif (GH4X2Collect && (GH4X2N[0] + GH4X2N[1]) > 0)\n\t\t{\n\t\t\tGH4X2LogT = Nw;\n")
w = rep(w, "\t\tGH4X2N[0] = GH4X2N[1] = 0; GH4X2Names.Reset(); GH4X2Max = 0.f;\n",
        "\t\tGH4X2N[0] = GH4X2N[1] = 0; GH4X2Names.Reset(); GH4X2Max = 0.f;\n"
        "\t\tGH4X2Collect = (Nw - GH4X2LogT >= 10.0);   // 🔴 直し 3: 次のフレームが記録を出すフレームなら名前を集める\n")
save(W, w)
commit()
print("OK h4d fix3")
