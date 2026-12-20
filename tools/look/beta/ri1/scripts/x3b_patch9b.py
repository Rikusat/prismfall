# -*- coding: utf-8 -*-
# RI1 段 1b: 撮り k6 を見ての直し（C++ だけ）= 糸が長すぎた（床まで 約 6 m 垂れた = 節ごとの長さを掛け合わせていた）→ 傘の 約 1.3 倍の長さへ
#            床の光 = 赤い床の上で薄い黄緑が橙に見えた → 面の光を弱く小さくし、細い黄緑の輪を足す（濃い線は床の色に負けない）
import io
P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:70], s.count(a))
    s = s.replace(a, b)
rep("const float Drop = Sz * (34.f + 40.f * float(s)) * float(s + 1) * (0.75f + 0.45f * Cs);", "const float Drop = Sz * 34.f * float(s + 1) * (0.75f + 0.45f * Cs);")
rep("FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.75f * FMath::Exp(-Hgt / 330.f), 0.f);",
    "FVector(Rf * 0.8f, Rf * 0.8f, Rf * 0.016f)), Lime, 1.f, 3.f, 0.42f * FMath::Exp(-Hgt / 330.f), 0.f);\n"
    "\t\t\tX2Draw(XK(Obj, 7), TEXT(\"RingThin\"), TEXT(\"HoloFlat_N\"), FTransform(FRotator::ZeroRotator, FVector(Pos.X, Pos.Y, FloorZ + 8.f), FVector(Rf * (0.45f + 0.12f * C))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.75f * FMath::Exp(-Hgt / 330.f)), 0.f, 0.f, 1.2f, 0.f);")
rep("FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.85f * (1.f - Xg) * In, 0.f);", "FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.50f * (1.f - Xg) * In, 0.f);")
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
