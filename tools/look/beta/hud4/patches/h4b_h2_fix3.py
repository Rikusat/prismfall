# -*- coding: utf-8 -*-
"""HUD4b 段 H 直し 3: 距離の字が 2 つ横にくっついて 1 つに読めた（40 秒の枚 = 「154m182m」）→ 字の箱の左右の余白 2 → 5 px"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\t\t\t\tconst FBox2f Bb(FVector2f(Q.X - Tw * 0.5f - 2.f, Q.Y - LabH * 0.6f), FVector2f(Q.X + Tw * 0.5f + 2.f, Q.Y + LabH * 0.6f));",
        "\t\t\t\tconst FBox2f Bb(FVector2f(Q.X - Tw * 0.5f - 5.f * Kh, Q.Y - LabH * 0.6f), FVector2f(Q.X + Tw * 0.5f + 5.f * Kh, Q.Y + LabH * 0.6f));   // 🔴 直し 3: 左右の余白 5 px")
s = rep(s, "\t\t\tLabBox.Add(FBox2f(FVector2f(Tp.X - Tw * 0.5f - 2.f, Tp.Y - LabH * 0.6f), FVector2f(Tp.X + Tw * 0.5f + 2.f, Tp.Y + LabH * 0.6f)));",
        "\t\t\tLabBox.Add(FBox2f(FVector2f(Tp.X - Tw * 0.5f - 5.f * Kh, Tp.Y - LabH * 0.6f), FVector2f(Tp.X + Tw * 0.5f + 5.f * Kh, Tp.Y + LabH * 0.6f)));")
save(L, s)
commit()
print("OK h2 fix3")
