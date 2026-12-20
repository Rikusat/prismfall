# -*- coding: utf-8 -*-
"""RI1 段 1c（2 回目）の C++: 回復の弾 v3 の殻を緯線の印つきの網（JellyCap3A / JellyCap3B）へ・にじみと床の光を材 Jelly3 の明るい段へ。2 回当てると落ちる。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
a = 'X2LoadMesh(TEXT("JellyCapB"))'
assert s.count(a) == 1
s = s.replace(a, 'X2LoadMesh(TEXT("JellyCap3A")) && X2LoadMesh(TEXT("JellyCap3B"))')
i = s.index("bool AXGearCCCombatView::DrawX3Heal3(")
j = s.index("\nvoid AXGearCCCombatView::", i)
f = s[i:j]
for a, b, n in (('Shell(XK(Obj, 1), TEXT("JellyCap"),', 'Shell(XK(Obj, 1), TEXT("JellyCap3A"),', 1),
                ('Shell(XK(Obj, 2), TEXT("JellyCapB"),', 'Shell(XK(Obj, 2), TEXT("JellyCap3B"),', 1),
                ('{ TEXT("JellyCap"), TEXT("JellyCapB"), TEXT("PolyCore") }', '{ TEXT("JellyCap3A"), TEXT("JellyCap3B"), TEXT("PolyCore") }', 1),
                ('TEXT("JellyCap"), TEXT("Jelly2_N")', 'TEXT("JellyCap"), TEXT("Jelly3_N")', 4)):
    assert f.count(a) == n, (a, f.count(a))
    f = f.replace(a, b)
s = s[:i] + f + s[j:]
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
