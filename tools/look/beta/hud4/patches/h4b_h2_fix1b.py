# -*- coding: utf-8 -*-
"""HUD4b 段 H 直し 1b: 直し 1 の局所の名前 Th が前の Th を隠した（C4456 = ビルドが落ちた）→ LabH"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "const float Tpx = 16.f * Kh, Tw = H3TextW(Canvas, Ds, Tpx), Th = Tpx;", "const float Tpx = 16.f * Kh, Tw = H3TextW(Canvas, Ds, Tpx), LabH = Tpx;")
s = rep(s, "const FBox2f Bb(FVector2f(Tp.X - Tw * 0.5f - 2.f, Tp.Y - Th * 0.6f), FVector2f(Tp.X + Tw * 0.5f + 2.f, Tp.Y + Th * 0.6f));",
        "const FBox2f Bb(FVector2f(Tp.X - Tw * 0.5f - 2.f, Tp.Y - LabH * 0.6f), FVector2f(Tp.X + Tw * 0.5f + 2.f, Tp.Y + LabH * 0.6f));")
s = rep(s, "\t\t\t\tTp -= R.Dir * (Th * 1.15f);\n", "\t\t\t\tTp -= R.Dir * (LabH * 1.15f);\n")
save(L, s)
commit()
print("OK h2 fix1b")
