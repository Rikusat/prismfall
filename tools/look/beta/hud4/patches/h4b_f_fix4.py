# -*- coding: utf-8 -*-
"""HUD4b 段 F の直し 4（批評役 2 回目 = critic/F_round2.md の X6）:
  印の角（上と下）で 2 本の線の端が 1 点に閉じず割れて見える = 4 本の別々の線で描いていた → 1 本の閉じた折れ線（始まりを辺の真ん中に置く = 角は全部つなぎ目）
  外の淡い光が見本より狭い → 光の 2 重を太く（8 → 11・4.2 → 5.4 画素）
  中の小さなひし形の色 = 青は鮮やかな水色（白へ 25 %）・赤と中立は白（白へ 85 %）= 見本"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\t\t\tauto Dia = [&](float Rd, const FLinearColor& Dc, float Th)\n"
           "\t\t\t\t{\n"
           "\t\t\t\t\tLLine(nullptr, Xc, Yc - Rd, Xc + Rd, Yc, Dc, Th); LLine(nullptr, Xc + Rd, Yc, Xc, Yc + Rd, Dc, Th);\n"
           "\t\t\t\t\tLLine(nullptr, Xc, Yc + Rd, Xc - Rd, Yc, Dc, Th); LLine(nullptr, Xc - Rd, Yc, Xc, Yc - Rd, Dc, Th);\n"
           "\t\t\t\t};\n",
        "\t\t\t\tauto Dia = [&](float Rd, const FLinearColor& Dc, float Th)   // 🔴 直し 4: 1 本の閉じた折れ線（始まり = 右上の辺の真ん中 = 角は全部つなぎ目）\n"
        "\t\t\t\t{\n"
        "\t\t\t\t\tif (!GL || Dc.A <= 0.005f) { return; }\n"
        "\t\t\t\t\tFXGearCCHudPoly Pl; Pl.Col = Dc; Pl.Th = Th;\n"
        "\t\t\t\t\tconst FVector2f Mid(Xc + Rd * 0.5f, Yc - Rd * 0.5f);\n"
        "\t\t\t\t\tPl.Pts = { Mid, FVector2f(Xc + Rd, Yc), FVector2f(Xc, Yc + Rd), FVector2f(Xc - Rd, Yc), FVector2f(Xc, Yc - Rd), Mid };\n"
        "\t\t\t\t\tGL->Polys.Add(MoveTemp(Pl));\n"
        "\t\t\t\t};\n")
s = rep(s, "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.18f), 8.f * Kh);     // 淡い光（外の太い薄い線 2 重）= 見本の光に寄せた（直し 2・3）\n"
           "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.40f), 4.2f * Kh);\n"
           "\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.08f), Lw2 = Lift(Lc, 0.60f);   // 直し 3: 線 = 色を濃く（白へ 8 %）・中心 = 白へ 60 %（見本の明るい中心）\n",
        "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.16f), 11.f * Kh);    // 淡い光（外の太い薄い線 2 重）= 見本の光に寄せた（直し 2・3・4 = 広く）\n"
        "\t\t\t\tDia(R, FLinearColor(Lc.R, Lc.G, Lc.B, 0.36f), 5.4f * Kh);\n"
        "\t\t\t\tconst bool bBlueM = OwnS >= 0 && bB;\n"
        "\t\t\t\tconst FLinearColor Ll = Lift(Lc, 0.08f), Lw2 = Lift(Lc, bBlueM ? 0.25f : 0.85f);   // 直し 3・4: 線 = 色を濃く・中 = 青は鮮やかな水色 / 赤と中立は白（見本）\n")
save(L, s)
commit()
print("OK f fix4")
