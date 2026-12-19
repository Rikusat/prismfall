# -*- coding: utf-8 -*-
# RI1 段 1: 夜の撮り e2 を見ての直し = 当たった時にほどける傘が味方の機体を覆っていた（2.6 倍・濃いまま）→ 広がりを 1.9 倍まで・濃さを時間で落とす
import io
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
a = "FVector(Sz * (1.f + 1.6f * XEo(Un)))), Lime, 1.f, 0.f, 1.f, XEi(Un));"
b = "FVector(Sz * (1.f + 0.9f * XEo(Un)))), Lime, 1.f, 0.f, 0.75f * (1.f - Un), XEi(Un));   // 味方の機体を覆わない（撮り e2）"
assert s.count(a) == 1
s = s.replace(a, b)
a = "FVector(Sz * 0.36f * (1.f + 2.2f * XEo(Un)))), Lime, 1.f, 1.f, 1.f, Un);"
b = "FVector(Sz * 0.36f * (1.f + 2.2f * XEo(Un)))), Lime, 1.f, 1.f, 1.f - Un, Un);"
assert s.count(a) == 1
s = s.replace(a, b)
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
