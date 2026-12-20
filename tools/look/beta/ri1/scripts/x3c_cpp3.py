# -*- coding: utf-8 -*-
"""RI1 段 1c（3 回目）の C++: 回復の弾 v3 の にじみ を柔らかい円盤（カメラへ向く・中心が濃い）へ・糸を細く薄く・垂れを増やす。2 回当てると落ちる。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp"
raw = io.open(P, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in raw else "\n"
s = raw.replace("\r\n", "\n")
i = s.index("bool AXGearCCCombatView::DrawX3Heal3(")
j = s.index("\nvoid AXGearCCCombatView::", i)
f = s[i:j]
pairs = [
    ('X2Draw(XK(Obj, 5), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(Q0, Pos - Dir * (Sz * 30.f), FVector(Sz * 1.9f)), Lime, 1.f, 2.f, 1.5f + 0.5f * C0, 0.f);',
     'X2Draw(XK(Obj, 5), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FRotationMatrix::MakeFromZ((CamP - Pos).GetSafeNormal()).ToQuat(), Pos + Dir * (Sz * 45.f), FVector(Sz * 2.4f, Sz * 2.4f, Sz * 0.03f)), Lime, 1.f, 3.f, 0.50f + 0.35f * C0, 0.f);   // カメラへ向く円盤（中心が濃く、縁へ消える）= 角ばった塊に見えない'),
    ('X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FQuat::Identity, To - Up * 130.f, FVector(1.45f + 0.25f * XEo(Xg))), Lime, 1.f, 2.f, 1.4f * (1.f - Xg) * (1.f - Xg) * In, 0.f);',
     'X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly3_N"), FTransform(FRotationMatrix::MakeFromZ((CamP - To).GetSafeNormal()).ToQuat(), To, FVector(2.6f + 0.5f * XEo(Xg), 2.6f + 0.5f * XEo(Xg), 0.04f)), Lime, 1.f, 3.f, 0.95f * (1.f - Xg) * (1.f - Xg) * In, 0.f);'),
    ('const float Droop = Sz * 5.f * FMath::Pow(float(s + 1), 1.4f);', 'const float Droop = Sz * 14.f * FMath::Pow(float(s + 1), 1.3f);'),
    ('LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.12f * float(s), (17.f - 3.f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);',
     'LineH(XK(Obj, 20 + k * 4 + s), A, B, 0.62f - 0.10f * float(s), (8.f - 1.5f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);'),
]
for a, b in pairs:
    assert f.count(a) == 1, (a[:60], f.count(a))
    f = f.replace(a, b)
s = s[:i] + f + s[j:]
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
print("ok")
