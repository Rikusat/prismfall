# -*- coding: utf-8 -*-
"""HUD4b 段 F の直し 3（批評役 1 回目 = critic/F_round1.md）:
  F3 印: 線に白い芯が無く色が鈍い（青 = 鋼色・赤 = くすんだ桃）・中の小さなひし形が灰がかる・真ん中の印の上の先が得点板の V の先に接する
      → 色の線（2.2 画素）の上に白い芯（0.9 画素）・光の 2 重を少し強く・中のひし形を白へ 60 % 寄せる・印の中心を 8 U 下へ（V の先との間 = 941p で約 8 画素・制圧の棒の上の端とは離れたまま）
  F2 値段: 買えない品の値段の灰（0.42, 0.46, 0.54）が明るい空の上で読みにくい（0.75 倍で小さくなった分）→ 灰を明るく（0.62, 0.66, 0.74）= 白（買える）とは見分けられる"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
A = ("\t\tconst float Yc = 78.f * U;\n\t\tauto Mark = [&](float Xc, float Sz, int8 OwnS, int8 Cap, float Pg, bool bContest)\n\t\t{\n"
     "\t\t\tconst bool bB = OwnS >= 0 && XGearCCCfg::TeamIsBlue(OwnS, Mine);\n\t\t\tconst int32 Ix = OwnS < 0 ? H4I_coremark_neutral")
B = ("\t\tconst float Yc = (XGearCCCfg::Hud4MarkV() != 0 ? 86.f : 78.f) * U;   // 🔴 HUD4b 段 F 直し 3: 細い印は 8 U 下（真ん中の印の上の先が得点板の V の先に接していた）\n"
     "\t\tauto Mark = [&](float Xc, float Sz, int8 OwnS, int8 Cap, float Pg, bool bContest)\n\t\t{\n"
     "\t\t\tconst bool bB = OwnS >= 0 && XGearCCCfg::TeamIsBlue(OwnS, Mine);\n\t\t\tconst int32 Ix = OwnS < 0 ? H4I_coremark_neutral")
s = rep(s, A, B)
s = rep(s, "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.14f), 7.5f * Kh);    // 淡い光（外の太い薄い線 2 重）= 見本の光に寄せた（直し 2）\n"
           "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.32f), 3.8f * Kh);\n"
           "\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.12f), Lw2 = Lift(Lc, 0.55f);   // 直し 2: 線 = 白へ 12 %（前 30 % = 淡い）・中心 = 白へ 55 %（見本の明るい中心）\n"
           "\t\t\t\tDia(R, FLinearColor(Ll.R, Ll.G, Ll.B, 1.f), 1.8f * Kh);      // 細い線\n"
           "\t\t\t\tFill(R * 0.40f, FLinearColor(Lw2.R, Lw2.G, Lw2.B, 0.95f));    // 中心の小さな塗り\n",
        "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.18f), 8.f * Kh);     // 淡い光（外の太い薄い線 2 重）= 見本の光に寄せた（直し 2・3）\n"
        "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.40f), 4.2f * Kh);\n"
        "\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.08f), Lw2 = Lift(Lc, 0.60f);   // 直し 3: 線 = 色を濃く（白へ 8 %）・中心 = 白へ 60 %（見本の明るい中心）\n"
        "\t\t\t\tDia(R, FLinearColor(Ll.R, Ll.G, Ll.B, 1.f), 2.2f * Kh);      // 色の線\n"
        "\t\t\t\tDia(R, FLinearColor(0.96f, 0.98f, 1.f, 0.90f), 0.9f * Kh);   // 白い芯（直し 3 = 見本の締まった線）\n"
        "\t\t\t\tFill(R * 0.40f, FLinearColor(Lw2.R, Lw2.G, Lw2.B, 1.f));      // 中心の小さな塗り\n")
s = rep(s, "(bCan && !bBought) ? FLinearColor::White : FLinearColor(0.42f, 0.46f, 0.54f, 1.f), 17.f * U * Ks, 1, Ks);",
        "(bCan && !bBought) ? FLinearColor::White : FLinearColor(0.62f, 0.66f, 0.74f, 1.f), 17.f * U * Ks, 1, Ks);   // 🔴 HUD4b 段 F 直し 3: 買えない灰を明るく（明るい空の上で読めない）")
save(L, s)
commit()
print("OK f fix3")
