# -*- coding: utf-8 -*-
"""HUD4 段 A の直し 8（批評役 2 回目・見本 3 枚 = roughG・store_icons_v5・rmode がそろって示す所）:
   1. 制圧の棒の % の字 = 白（チームの色でない）
   2. 制圧の棒の中身 = 下の辺が広い台形（端の傾き = 高さの 0.9）・玉の側へ明るくなる色の流れ・白い丸い玉（Slate の角の丸い箱 = 縁が滑らか）+ 淡い光
   3. 棒の下の節つきの短い線 2 本（部品 node_line_short・節 = 内の端）
   4. 斜めの棒（味方の列・自分のパネル・ストアの基金）の端の段差 = HUD4 の間は 1 画素の帯（前 = 2 画素以上の帯で段が見えた）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
NUM = "\tFString H4Num(int32 V) { return V >= 1000 ? FString::Printf(TEXT(\"%d,%03d\"), V / 1000, V % 1000) : FString::Printf(TEXT(\"%d\"), V); }\n"
s = rep(s, NUM, NUM +
        "\t// 🔴 批評役 2 回目: 台形の中身（kL・kR = 左右の端を傾ける量 1 = 下の辺が外へ Sl・−1 = 平行四辺形の右の端 / 0 = 縦）。整数の画素の 1 画素の帯（重ねない = 半透明でも縞にならない）\n"
        "\tvoid H4Trap(UCanvas* C, float X, float Y, float Wd, float Hd, float Sl, float kL, float kR, const FLinearColor& Col)\n"
        "\t{\n"
        "\t\tif (Wd <= 0.5f || Hd <= 0.5f || Col.A <= 0.01f) { return; }\n"
        "\t\tconst float Y0 = FMath::RoundToFloat(Y), Y1 = FMath::Max(Y0 + 1.f, FMath::RoundToFloat(Y + Hd));\n"
        "\t\tconst int32 N = FMath::Clamp(int32(Y1 - Y0), 1, 96);\n"
        "\t\tfor (int32 i = 0; i < N; ++i)\n"
        "\t\t{\n"
        "\t\t\tconst float Tm = (float(i) + 0.5f) / float(N), D = Sl * (1.f - Tm);\n"
        "\t\t\tconst float X0 = X + D * kL, X1 = X + Wd - D * kR;\n"
        "\t\t\tif (X1 - X0 > 0.25f) { LTile(C, X0, Y0 + float(i), X1 - X0, 1.f, Col); }\n"
        "\t\t}\n"
        "\t}\n"
        "\t// 丸い点（Slate の角の丸い箱・ぼかし無し = 縁が滑らか）: 制圧の棒の玉と光\n"
        "\tvoid H4Dot(float Cx, float Cy, float R, const FLinearColor& Col)\n"
        "\t{\n"
        "\t\tif (!GL || R <= 0.5f || Col.A <= 0.01f) { return; }\n"
        "\t\tFXGearCCHudPlate P; P.Pos = FVector2f(Cx - R, Cy - R); P.Size = FVector2f(R * 2.f, R * 2.f); P.Style = 6; P.Ghost = 1.f; P.Chamfer = R; P.Tint = Col;\n"
        "\t\tGL->Plates.Add(P);\n"
        "\t}\n")
s = rep(s, "\t\tif (Wd <= 0.5f || Hd <= 0.5f) { return; }\n\t\tconst int32 N = FMath::Clamp(FMath::CeilToInt(Hd / 2.f), 2, 10);\n",
        "\t\tif (Wd <= 0.5f || Hd <= 0.5f) { return; }\n"
        "\t\tif (GH4Live) { H4Trap(C, X, Y, Wd, Hd, Sl, 1.f, -1.f, Col); return; }   // 🔴 HUD4（批評役 2 回目 = 端の段差）: 1 画素の帯の平行四辺形\n"
        "\t\tconst int32 N = FMath::Clamp(FMath::CeilToInt(Hd / 2.f), 2, 10);\n")
OLD = ("\t\tconst float In = 2.5f * U, Fy = FyC - 6.f * U + In, Fh = 12.f * U - In * 2.f, Fx1 = Fx + In, Fw1 = Fw - In * 2.f;\n"
       "\t\tH3Bar(Canvas, Fx1, Fy, Fw1, Fh, 0.f, FLinearColor(0.f, 0.f, 0.02f, 0.40f));\n"
       "\t\tH3Bar(Canvas, Fx1, Fy, Fw1 * Km, Fh, 0.f, FLinearColor(CM.R, CM.G, CM.B, 0.96f));\n"
       "\t\tH3Bar(Canvas, Fx1 + Fw1 * (1.f - Kt), Fy, Fw1 * Kt, Fh, 0.f, FLinearColor(CT.R, CT.G, CT.B, 0.96f));\n"
       "\t\tif (Km > 0.005f && Km < 0.995f) { H3Disc(Canvas, Fx1 + Fw1 * Km, FyC, 6.f * U, FLinearColor(1.f, 1.f, 1.f, 0.95f)); }   // 境 = 白い玉（見本）\n")
NEW = ("\t\t// 🔴 批評役 2 回目（見本 3 枚とも同じ）: 中身 = 下の辺が広い台形・玉の側へ明るくなる色の流れ・白い丸い玉 + 淡い光・棒の下に節つきの短い線 2 本\n"
       "\t\tconst float In = 1.5f * U, Fy = FyC - 6.f * U + In, Fh = 12.f * U - In * 2.f, Fx1 = Fx + In, Fw1 = Fw - In * 2.f, Sl = Fh * 0.9f;\n"
       "\t\tH4Trap(Canvas, Fx1, Fy, Fw1, Fh, Sl, 1.f, 1.f, FLinearColor(0.f, 0.f, 0.02f, 0.40f));\n"
       "\t\tconst float Xk = Fx1 + Fw1 * Km, Xe = Fx1 + Fw1 * (1.f - Kt);   // 玉 = 自チームの中身の右の端 / 相手の中身の左の端\n"
       "\t\tif (Km > 0.002f) { H4Trap(Canvas, Fx1, Fy, Fw1 * Km, Fh, Sl, 1.f, Km >= 0.998f ? 1.f : 0.f, FLinearColor(CM.R, CM.G, CM.B, 0.96f)); }\n"
       "\t\tif (Kt > 0.002f) { H4Trap(Canvas, Xe, Fy, Fw1 * Kt, Fh, Sl, Kt >= 0.998f ? 1.f : 0.f, 1.f, FLinearColor(CT.R, CT.G, CT.B, 0.96f)); }\n"
       "\t\t{\n"
       "\t\t\t// 色の流れ = 玉の側の 8 本の縦の帯（白を 0 → 0.38）。端の傾きの所には掛けない\n"
       "\t\t\tconst int32 Ng = 8;\n"
       "\t\t\tconst float Gm = FMath::Min(Fw1 * 0.30f, Fw1 * Km - Sl), Gt = FMath::Min(Fw1 * 0.30f, Fw1 * Kt - Sl);\n"
       "\t\t\tfor (int32 j = 0; j < Ng; ++j)\n"
       "\t\t\t{\n"
       "\t\t\t\tconst float A = 0.38f * FMath::Pow((float(j) + 1.f) / float(Ng), 1.5f);   // j = 0 が玉から遠い\n"
       "\t\t\t\tif (Gm > 2.f) { LTile(Canvas, Xk - Gm + Gm * float(j) / float(Ng), Fy, Gm / float(Ng), Fh, FLinearColor(1.f, 1.f, 1.f, A)); }\n"
       "\t\t\t\tif (Gt > 2.f) { LTile(Canvas, Xe + Gt - Gt * float(j + 1) / float(Ng), Fy, Gt / float(Ng), Fh, FLinearColor(1.f, 1.f, 1.f, A)); }\n"
       "\t\t\t}\n"
       "\t\t}\n"
       "\t\tif (Km > 0.005f && Km < 0.995f)   // 境 = 白い丸い玉（見本 = 直径 ≈ 18 画素 / 941）+ 淡い光 2 重\n"
       "\t\t{\n"
       "\t\t\tH4Dot(Xk, FyC, 14.f * U, FLinearColor(1.f, 1.f, 1.f, 0.08f));\n"
       "\t\t\tH4Dot(Xk, FyC, 10.5f * U, FLinearColor(1.f, 1.f, 1.f, 0.18f));\n"
       "\t\t\tH4Dot(Xk, FyC, 8.f * U, FLinearColor(1.f, 1.f, 1.f, 0.97f));\n"
       "\t\t}\n"
       "\t\t{\n"
       "\t\t\t// 棒の下の節つきの短い線 2 本（見本 = 棒 448 画素の時 左 −20〜+86・右 −81.5〜+21・棒の真ん中の 21 画素下・節 = 内の端）。部品 node_line_short（節 = 左の端）= 左は鏡\n"
       "\t\t\tconst float K = Fw1 / 448.f, Ly = FyC + 21.f * K, Sn = 106.f * K / 135.f;   // 線の長さ = 絵の線（x 12〜147）を 106 画素へ\n"
       "\t\t\tconst float Wn = H4W[H4I_node_line_short] * Sn, Hn = H4H[H4I_node_line_short] * Sn;\n"
       "\t\t\tconst FLinearColor Tn(1.f, 1.f, 1.f, 0.85f);\n"
       "\t\t\tH4Lines(TEXT(\"node_line_short\"), H4I_node_line_short, Fx1 - 20.f * K - 16.f * Sn, Ly - 17.5f * Sn, Wn, Hn, Tn, -1.f, -1.f, true, false);\n"
       "\t\t\tH4Lines(TEXT(\"node_line_short\"), H4I_node_line_short, Fx1 + Fw1 - 81.5f * K - 12.f * Sn, Ly - 17.5f * Sn, Wn, Hn, Tn, -1.f, -1.f, false, false);\n"
       "\t\t}\n")
s = rep(s, OLD, NEW)
s = rep(s, "H4Text(Canvas, Fx - 16.f * U, FyC, FString::Printf(TEXT(\"%d%%\"), FMath::RoundToInt(Km * 100.f)), Lift(CM, 0.35f), 22.f * U, 2);",
        "H4Text(Canvas, Fx - 16.f * U, FyC, FString::Printf(TEXT(\"%d%%\"), FMath::RoundToInt(Km * 100.f)), FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 22.f * U, 2);   // 🔴 批評役 2 回目: 白（見本 3 枚とも）")
s = rep(s, "H4Text(Canvas, Fx + Fw + 16.f * U, FyC, FString::Printf(TEXT(\"%d%%\"), FMath::RoundToInt(Kt * 100.f)), Lift(CT, 0.35f), 22.f * U, 0);",
        "H4Text(Canvas, Fx + Fw + 16.f * U, FyC, FString::Printf(TEXT(\"%d%%\"), FMath::RoundToInt(Kt * 100.f)), FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 22.f * U, 0);")
save(L, s)
commit()
print("OK critic2 fixes")
