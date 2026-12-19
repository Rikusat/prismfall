# -*- coding: utf-8 -*-
# RI1 段 1: 撮り f3 を見ての直し（行き過ぎを戻す）= 糸とロックの角が細すぎて見えなくなった → 中間の太さへ・塗りの帯と輪は濃いまま出し入れする（薄い黄緑は赤い床の上で橙に見える = 濃さでなく速い出入りで）・芯の明るさを下げる・凍結の 1 波の白い輪を薄く
import io
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)
rep("FLinearColor(Lime.R, Lime.G, Lime.B, Al), Len, Taper, 1.5f, 0.f);", "FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, Taper, 1.0f, 0.f);")
rep("Lg = 62.f * Kd, Wd = ((LockAge >= 0.25f) ? 6.5f + 5.f * Flash : 5.5f) * Kd;", "Lg = 72.f * Kd, Wd = ((LockAge >= 0.25f) ? 9.f + 6.f * Flash : 8.f) * Kd;")
rep("Line(XK(Obj, 20 + k * 3 + s), A, B, 0.85f - 0.25f * float(s), (5.5f - 1.2f * float(s)) * Sz, (s == 2) ? 1.f : 0.f);", "Line(XK(Obj, 20 + k * 3 + s), A, B, 0.90f - 0.22f * float(s), (9.f - 2.f * float(s)) * Sz, (s == 2) ? 1.f : 0.f);")
rep("FLinearColor(Lime.R, Lime.G, Lime.B, (1.f - Xe) * 0.9f), 0.f, 0.f, 1.5f, 0.f);", "FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, (1.f - Xe) * 3.f) * 0.95f), 0.f, 0.f, 1.0f, 0.f);")
rep("FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Sin(Xr * PI) * 0.9f), 0.f, 0.f, 1.5f, 0.f);", "FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, FMath::Sin(Xr * PI) * 3.f) * 0.95f), 0.f, 0.f, 1.0f, 0.f);")
rep("FVector(0.5f + 8.f * XEo(X))), FLinearColor(1.f, 1.f, 1.f, 1.f), 12.f, 0.f, 1.f - X, 0.f);", "FVector(0.5f + 8.f * XEo(X))), FLinearColor(1.f, 1.f, 1.f, 1.f), 12.f, 0.f, 0.35f * (1.f - X), 0.f);")
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
