# -*- coding: utf-8 -*-
"""HUD4b 段 H の直し 1（最初の枚を見本と並べた）:
  ① ミニマップの縁の印の距離の字が重なった（45 秒の枚 = 「88m」と「248m」が「8248m」）= 印は 14° 離すが字は内側に置くので、その半径では間が約 22 px しかない
     → 字を見本の大きさ（約 16 px・字の下限の 0.73 倍）+ 置いた字の箱と重なったら さらに内へずらす（4 回まで）
  ② 全体の地図の上に段 G の出来事の帯が重なって「敵の出撃」を隠した（見本 = 全体の地図の間は上の得点と体力の板だけ）
     → 全体の地図の間は帯を捨てる一覧へ描く（帯の時間は進む = 見えだけ消える）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tconst float MinGap = FMath::DegreesToRadians(14.f);\n",
        "\tconst float MinGap = FMath::DegreesToRadians(14.f);\n\tTArray<FBox2f> LabBox;   // 🔴 段 H 直し 1: 置いた距離の字の箱（重なったら内へずらす）\n")
s = rep(s, "\t\t\tconst FVector2f Tp = R.P - R.Dir * (Si * 0.95f + 10.f * Kh);\n"
           "\t\t\tH4Text(Canvas, Tp.X, Tp.Y, FString::Printf(TEXT(\"%dm\"), FMath::RoundToInt(R.Dist)), FLinearColor(0.92f, 0.95f, 1.f, 0.95f), 18.f * Kh, 1);\n",
        "\t\t\tconst FString Ds = FString::Printf(TEXT(\"%dm\"), FMath::RoundToInt(R.Dist));\n"
        "\t\t\tconst float Tpx = 16.f * Kh, Tw = H3TextW(Canvas, Ds, Tpx), Th = Tpx;\n"
        "\t\t\tFVector2f Tp = R.P - R.Dir * (Si * 0.95f + 10.f * Kh);\n"
        "\t\t\tfor (int32 t = 0; t < 4; ++t)   // 🔴 段 H 直し 1: 前に置いた字と重なったら さらに内へ（見本 = 距離の字は重ならない）\n"
        "\t\t\t{\n"
        "\t\t\t\tconst FBox2f Bb(FVector2f(Tp.X - Tw * 0.5f - 2.f, Tp.Y - Th * 0.6f), FVector2f(Tp.X + Tw * 0.5f + 2.f, Tp.Y + Th * 0.6f));\n"
        "\t\t\t\tbool bHit = false;\n"
        "\t\t\t\tfor (const FBox2f& O : LabBox) { if (O.Intersect(Bb)) { bHit = true; break; } }\n"
        "\t\t\t\tif (!bHit || t == 3) { LabBox.Add(Bb); break; }\n"
        "\t\t\t\tTp -= R.Dir * (Th * 1.15f);\n"
        "\t\t\t}\n"
        "\t\t\tH4Text(Canvas, Tp.X, Tp.Y, Ds, FLinearColor(0.92f, 0.95f, 1.f, 0.95f), Tpx, 1, 0.73f);   // 🔴 段 H 直し 1: 見本 = 約 16 px（前 = 字の下限の 22 px）\n")
s = rep(s, "\t\tFTopLayer Tl(&HudListTop);\n\t\tconst FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);\n\t\tconst FLinearColor Ca = GBandCur.bOwn",
        "\t\tFXGearCCHudList Hidden;   // 🔴 段 H 直し 1: 全体の地図の間は帯を捨てる一覧へ描く（見本 = 上の得点と体力の板だけ・帯の時間は進む）\n"
        "\t\tFTopLayer Tl(XGearCCCfg::MapOpen() ? &Hidden : &HudListTop);\n\t\tconst FLinearColor Co = XGearCCCfg::Hud4TeamColor(Me->Team, Me->Team);\n\t\tconst FLinearColor Ca = GBandCur.bOwn")
save(L, s)
commit()
print("OK h2 fix1")
