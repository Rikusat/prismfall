# -*- coding: utf-8 -*-
"""p236b — 弾の尾の絵: 頭の端の行に不透明な画素が 2 つ残った（頭の先の細りを不透明度に掛けていなかった）→ 頭の先 3% で 0 から立ち上げる"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCVfxBuild.cpp"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "\t\t\t\tconst float A = FMath::Clamp(Band * Streak * Fall * 1.25f, 0.f, 1.f);\n"
assert s.count(a) == 1
s = s.replace(a, "\t\t\t\tconst float A = FMath::Clamp(Band * Streak * Fall * 1.25f, 0.f, 1.f) * XgSs(0.f, 0.03f, L);   // p236b: 頭の先は 0 から立ち上げる（縁に画素を残さない）\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p236b ok")
