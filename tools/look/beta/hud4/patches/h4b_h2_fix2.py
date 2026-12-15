# -*- coding: utf-8 -*-
"""HUD4b 段 H の直し 2: 縁の印が 2 つ以上 自機の後ろ（下の縁）に在ると、距離の字が内へ逃げて自機の矢印の上で重なった（20 秒の枚 = 「121m」と「73m」）。
  → 置き場の候補 6 つ（内・横の左右・さらに内・内の斜め左右）を順に試し、丸の内に収まり、縁の印の箱・自機の矢印の箱・前に置いた字と重ならない最初の所に置く
    （見本 = 距離の字は印の横か内に置かれ、重ならない）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tfor (int32 i = 1; i < Rims.Num(); ++i) { if (Rims[i].Ang - Rims[i - 1].Ang < MinGap) { Rims[i].Ang = Rims[i - 1].Ang + MinGap; } }\n",
        "\tfor (int32 i = 1; i < Rims.Num(); ++i) { if (Rims[i].Ang - Rims[i - 1].Ang < MinGap) { Rims[i].Ang = Rims[i - 1].Ang + MinGap; } }\n"
        "\tfor (const FRim& R0 : Rims)   // 🔴 段 H 直し 2: 縁の印の箱と自機の矢印の箱 = 距離の字を重ねない所\n"
        "\t{\n"
        "\t\tconst FVector2f Pp = FVector2f(Cx, Cy) + FVector2f(FMath::Cos(R0.Ang), FMath::Sin(R0.Ang)) * Rpin;\n"
        "\t\tconst float S0 = (R0.Kind == 2 ? Sk * 0.55f : Sk * 0.85f) * 0.5f;\n"
        "\t\tLabBox.Add(FBox2f(Pp - FVector2f(S0, S0), Pp + FVector2f(S0, S0)));\n"
        "\t}\n"
        "\tLabBox.Add(FBox2f(FVector2f(Cx - Sk * 0.6f, OwnY - Sk * 0.7f), FVector2f(Cx + Sk * 0.6f, OwnY + Sk * 0.7f)));\n")
a0 = s.index("\t\t\tFVector2f Tp = R.P - R.Dir * (Si * 0.95f + 10.f * Kh);\n")
a1 = s.index("\t\t\tH4Text(Canvas, Tp.X, Tp.Y, Ds, FLinearColor(0.92f, 0.95f, 1.f, 0.95f), Tpx, 1, 0.73f);")
assert 0 < a1 - a0 < 1500, a1 - a0
s = s[:a0] + (
    "\t\t\t// 🔴 段 H 直し 2: 置き場の候補 = 内・横の左右・さらに内・内の斜め左右 → 丸の内に収まり、印・自機の矢印・前に置いた字と重ならない最初の所\n"
    "\t\t\tconst FVector2f Tg(-R.Dir.Y, R.Dir.X);\n"
    "\t\t\tconst float Din = Si * 0.95f + 10.f * Kh, Sd = Si * 0.5f + Tw * 0.5f + 6.f * Kh;\n"
    "\t\t\tconst FVector2f Cand[6] = { -R.Dir * Din, Tg * Sd, -Tg * Sd, -R.Dir * (Din + LabH * 1.2f), -R.Dir * Din + Tg * (Tw * 0.6f), -R.Dir * Din - Tg * (Tw * 0.6f) };\n"
    "\t\t\tFVector2f Tp = R.P + Cand[0];\n"
    "\t\t\tfor (int32 t = 0; t < 6; ++t)\n"
    "\t\t\t{\n"
    "\t\t\t\tconst FVector2f Q = R.P + Cand[t];\n"
    "\t\t\t\tif ((Q - FVector2f(Cx, Cy)).Size() + FMath::Sqrt(Tw * Tw + LabH * LabH) * 0.5f > Rp) { continue; }\n"
    "\t\t\t\tconst FBox2f Bb(FVector2f(Q.X - Tw * 0.5f - 2.f, Q.Y - LabH * 0.6f), FVector2f(Q.X + Tw * 0.5f + 2.f, Q.Y + LabH * 0.6f));\n"
    "\t\t\t\tbool bHit = false;\n"
    "\t\t\t\tfor (const FBox2f& O : LabBox) { if (O.Intersect(Bb)) { bHit = true; break; } }\n"
    "\t\t\t\tif (!bHit) { Tp = Q; break; }\n"
    "\t\t\t}\n"
    "\t\t\tLabBox.Add(FBox2f(FVector2f(Tp.X - Tw * 0.5f - 2.f, Tp.Y - LabH * 0.6f), FVector2f(Tp.X + Tw * 0.5f + 2.f, Tp.Y + LabH * 0.6f)));\n") + s[a1:]
save(L, s)
commit()
print("OK h2 fix2")
