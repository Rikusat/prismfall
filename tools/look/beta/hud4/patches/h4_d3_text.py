# -*- coding: utf-8 -*-
"""HUD4 段 D の直し 1（撮った枚 shot_Dm1 で見つけた）: 字の下限（docs/92 §3 = 画面の高さ × 0.0205 = 1080 で 22 px）で、小さく描くつもりの字が大きくなった。
   1. 操作のキーの枠（左ボタン長押し・1~8・右クリック・Z・C）と準備完了の Space = 字がはみ出した → 字を先に描いて幅を測り、枠をその幅に（板は字より先に描かれる = 一覧の順）
   2. ステッカーの下の名前・ポインターの名前の札 = 名札と同じ扱い（p228 = 名札の字は細い書体・小さく = 下限の外）= 字を直に置く（12 px 細い / 14 px）・札の幅はその大きさで測る
   3. チームの行と札のロゴ = 見本はひし形の枠の中に印 → 枠の線を足した（行 = 半径 22 / 札 = 半径 36・自分の札 = 自チームの色）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
# 0. 小さい字（下限の外）と ひし形の枠の手
s = rep(s, "\tTArray<FBox2D> HitB;\n\tTArray<int32> HitA;\n\tauto Hit = [&](float X, float Y, float Wd, float Hd, int32 Act) { HitB.Add(FBox2D(FVector2D(PX(X), PY(Y)), FVector2D(PX(X + Wd), PY(Y + Hd)))); HitA.Add(Act); };\n",
        "\tTArray<FBox2D> HitB;\n\tTArray<int32> HitA;\n\tauto Hit = [&](float X, float Y, float Wd, float Hd, int32 Act) { HitB.Add(FBox2D(FVector2D(PX(X), PY(Y)), FVector2D(PX(X + Wd), PY(Y + Hd)))); HitA.Add(Act); };\n"
        "\t// 名札と同じ扱いの小さい字（p228 = 名札の字は下限の外）: 画面の画素で置く（Cy = 字の真ん中・Face 1 = 細い書体）\n"
        "\tauto SmallText = [&](float Xs, float Cys, const FString& S, const FLinearColor& C, float Px, int32 Align, int32 Face)\n"
        "\t{\n"
        "\t\tFXGearCCHudText T; T.Pos = FVector2f(Xs, Cys - Px * 0.63f); T.S = S; T.Px = Px; T.Col = A(C, 1.f); T.Align = Align; T.Face = Face;\n"
        "\t\tGL->Texts.Add(T);\n"
        "\t\treturn float(UXGearCCHudWidget::MeasurePx(S, Px, Face, 0.f).X);\n"
        "\t};\n"
        "\tauto Diamond = [&](float Cx, float Cy, float R, const FLinearColor& C, float Th)   // ひし形の枠（1080 の座標）\n"
        "\t{\n"
        "\t\tLine(Cx, Cy - R, Cx + R, Cy, C, Th); Line(Cx + R, Cy, Cx, Cy + R, C, Th); Line(Cx, Cy + R, Cx - R, Cy, C, Th); Line(Cx - R, Cy, Cx, Cy - R, C, Th);\n"
        "\t};\n")
# 3. ロゴのひし形の枠
s = rep(s, "\t\tif (M.Role >= 0) { H4Img(H4LogoTeamNm(M.Role, bBlue), PX(67.f), PY(Y + 28.f), 44.f * K, Ka); }",
        "\t\tif (M.Role >= 0) { Diamond(67.f, Y + 28.f, 21.f, M.bMe ? CMl : FLinearColor(1.f, 1.f, 1.f, 0.55f), 1.3f); H4Img(H4LogoTeamNm(M.Role, bBlue), PX(67.f), PY(Y + 28.f), 36.f * K, Ka); }")
s = rep(s, "\t\t\tH4Img(H4LogoTeamNm(r, bBlue), PX(1534.f), PY(Y + 59.f), 72.f * K, Ka, false, bTaken ? 0.55f : 1.f);",
        "\t\t\tDiamond(1534.f, Y + 59.f, 36.f, bMineR ? CMl : FLinearColor(1.f, 1.f, 1.f, bTaken ? 0.30f : 0.60f), bMineR ? 1.8f : 1.3f);\n"
        "\t\t\tH4Img(H4LogoTeamNm(r, bBlue), PX(1534.f), PY(Y + 59.f), 56.f * K, Ka, false, bTaken ? 0.55f : 1.f);")
# 1. 操作のキーの枠 = 字の幅に合わせる
s = rep(s, "\t\t\tPlate(40.f, Cy - 12.f, Kw[j], 24.f, 3.f, FLinearColor(0.04f, 0.055f, 0.086f, 0.60f), FLinearColor(1.f, 1.f, 1.f, 0.55f), 1.f);\n"
           "\t\t\tH4Text(Canvas, PX(40.f + Kw[j] * 0.5f), PY(Cy + 0.5f), Kc[j], A(FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 1.f), 13.f * K, 1);\n"
           "\t\t\tLay(Hn[j], 40.f + Kw[j] + 12.f, Cy - Hw[j][1] * 0.5f, Hw[j][0], Hw[j][1], FLinearColor(0.84f, 0.87f, 0.92f, 1.f));\n",
        "\t\t\tconst float Tw = SmallText(PX(40.f) + 7.f * K, PY(Cy + 0.5f), Kc[j], FLinearColor(0.92f, 0.94f, 0.97f, 1.f), 14.f * K, 0, 0) / K;   // キーの字 = 14 px（枠の中・Kw は前の見積り）\n"
        "\t\t\tconst float Bw = FMath::Max(24.f, Tw + 14.f);\n"
        "\t\t\t(void)Kw;\n"
        "\t\t\tPlate(40.f, Cy - 12.f, Bw, 24.f, 3.f, FLinearColor(0.04f, 0.055f, 0.086f, 0.60f), FLinearColor(1.f, 1.f, 1.f, 0.55f), 1.f);\n"
        "\t\t\tLay(Hn[j], 40.f + Bw + 12.f, Cy - Hw[j][1] * 0.5f, Hw[j][0], Hw[j][1], FLinearColor(0.84f, 0.87f, 0.92f, 1.f));\n")
# 1. Space のキーの枠
s = rep(s, "\t\tPlate(1505.f, 907.f, 64.f, 30.f, 4.f, FLinearColor(0.04f, 0.055f, 0.086f, 0.55f), FLinearColor(1.f, 1.f, 1.f, 0.70f), 1.2f);\n"
           "\t\tH4Text(Canvas, PX(1537.f), PY(922.5f), TEXT(\"Space\"), A(FLinearColor(0.94f, 0.96f, 0.98f, 1.f), 1.f), 13.f * K, 1);\n",
        "\t\t{\n"
        "\t\t\tconst float Tw = SmallText(PX(1505.f) + 8.f * K, PY(922.5f), TEXT(\"Space\"), FLinearColor(0.94f, 0.96f, 0.98f, 1.f), 15.f * K, 0, 0) / K;\n"
        "\t\t\tPlate(1505.f, 907.f, FMath::Max(64.f, Tw + 16.f), 30.f, 4.f, FLinearColor(0.04f, 0.055f, 0.086f, 0.55f), FLinearColor(1.f, 1.f, 1.f, 0.70f), 1.2f);\n"
        "\t\t}\n")
# 2. ステッカーの下の名前（細い・12 px）
s = rep(s, "\t\tH4Text(Canvas, P.X, P.Y + R + 9.f * K, Sk.Name, A(FLinearColor(0.84f, 0.87f, 0.92f, 1.f), 1.f), 11.f * K, 1);",
        "\t\tSmallText(P.X, P.Y + R + 9.f * K, Sk.Name, FLinearColor(0.84f, 0.87f, 0.92f, 1.f), 12.f * K, 1, 1);")
# 2. ポインターの名前の札（14 px・札の幅はその大きさで）
s = rep(s, "\t\tconst float Tw = UXGearCCHudWidget::MeasurePx(Pt.Name, 14.f * K, 0, 0.f).X;",
        "\t\tconst float Tw = float(UXGearCCHudWidget::MeasurePx(Pt.Name, 14.f * K, 0, 0.f).X);")
s = rep(s, "\t\t{ FBigNum Bn; H4Text(Canvas, Tx + 23.f * K, Ty, Pt.Name, A(FLinearColor(0.95f, 0.96f, 0.98f, 1.f), 1.f), 14.f * K, 0); }",
        "\t\tSmallText(Tx + 23.f * K, Ty, Pt.Name, FLinearColor(0.95f, 0.96f, 0.98f, 1.f), 14.f * K, 0, 0);")
save(L, s)
commit()
print("OK d3 text")
