# -*- coding: utf-8 -*-
"""HUD4e 直し 3（撮る口 17 の画で見つけた物）
  ① 味方の HP の色: 自分の板の決まり（0.5 以下 琥珀）を持ち込んでいた → Ric の言葉どおり緑・前と同じく 0.25 以下だけ赤（基の色だけをチームの色から緑へ）
  ② 味方が 3 人以下（1 行ずつ）の時の刻み 74 = v3.3 の行の板（線の外の端 y 12〜85 = 74 画素・縁の 1 px の線で閉じた形）がちょうど接して線が 2 重に見えた
     → 刻み 78（板 74 + 間 4）。束（4 人 = 1 枚の絵）の刻みは絵のまま。撃破の札の位置も同じ刻みで"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = load("XGearCCHUDLook.cpp")
L = rep(L,
        "\t\t\t// 🔴 HUD4e（一問一答 C = 自分の板と同じ配色）: シールド = チームの色 / HP = 緑（少ない時は自分の板と同じく 0.5 以下 琥珀・0.25 以下 赤）\n",
        "\t\t\t// 🔴 HUD4e（一問一答 C = 自分の板と同じ配色）: シールド = チームの色 / HP = 緑（前と同じく 0.25 以下は赤 = 基の色だけをチームの色から緑へ）\n")
L = rep(L,
        "\t\t\tconst FLinearColor Hc = R.K > 0.5f ? FLinearColor(0.42f, 0.92f, 0.70f, 0.96f) : (R.K > 0.25f ? FLinearColor(1.f, 0.78f, 0.28f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f));\n",
        "\t\t\tconst FLinearColor Hc = R.K > 0.25f ? FLinearColor(0.42f, 0.92f, 0.70f, 0.96f) : FLinearColor(1.f, 0.38f, 0.32f, 0.96f);   // 緑 = 自分の板の HP と同じ色\n")
L = rep(L,
        "\t\t// 🔴 HUD4e: 束と同じ刻み（74 画素 = v3.3 の行の区切り y 102.9 / 176.9 / 250.9 / 324.9）で 1 行ずつ。行の受けの中心 = 束の 1 行目の受けの中心 + 74 k\n",
        "\t\t// 🔴 HUD4e: 1 行ずつ = 刻み 78（v3.3 の行の板は縁の 1 px の線で閉じた形・線の外の端 y 12〜85 = 74 画素 + 間 4。束の刻み 74 では板が接して線が 2 重に見えた）。\n"
        "\t\t//    行の受けの中心 = 束の 1 行目の受けの中心 + 78 k\n")
L = rep(L,
        "\t\t\tfloat Oy = Y0 + (H4_AL4_Sock[0][1] + 74.f * float(i) - H4_AR_Sock[0][1]) * S, Ox = X0 + (H4_AL4_Sock[0][0] - H4_AR_Sock[0][0]) * S;\n",
        "\t\t\tfloat Oy = Y0 + (H4_AL4_Sock[0][1] + 78.f * float(i) - H4_AR_Sock[0][1]) * S, Ox = X0 + (H4_AL4_Sock[0][0] - H4_AR_Sock[0][0]) * S;\n")
L = rep(L,
        "\t// 🔴 HUD4e（v3.3 = 行が 9 画素高い）: 列の下の端 = 束 = 左下のかぎの線（頂点 y 332.4）+ 前と同じ 1.1 / 1 行ずつ = 最後の行の受け + 前と同じ 40 + 行の差 9\n"
        "\tconst float ListBot = Ly0 + ((NAl == 4) ? 333.5f : (H4_AL4_Sock[0][1] + 74.f * float(FMath::Max(NAl, 1) - 1) + 49.f)) * S;\n",
        "\t// 🔴 HUD4e（v3.3 = 行が 9 画素高い）: 列の下の端 = 束 = 左下のかぎの線（頂点 y 332.4）+ 前と同じ 1.1 / 1 行ずつ = 最後の行の受け（刻み 78）+ 前と同じ 40 + 行の差 9\n"
        "\tconst float ListBot = Ly0 + ((NAl == 4) ? 333.5f : (H4_AL4_Sock[0][1] + 78.f * float(FMath::Max(NAl, 1) - 1) + 49.f)) * S;\n")
save("XGearCCHUDLook.cpp", L)
commit()
print("OK h4e fix3")
