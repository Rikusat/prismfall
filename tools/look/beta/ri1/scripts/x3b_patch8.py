# -*- coding: utf-8 -*-
# RI1 段 1b: 1 拍の並び P1 を見ての直し = 昼の明るい背景で、糸がほぼ見えず、傘の縁が白っぽく沈んだ（明るい黄緑 + 白は明るい背景に溶ける）
#   → 暗い縁は使わないまま、色を「濃い黄緑」にして濃さを上げる（明るさでなく彩度で背景から分ける）・糸を太く
import io
R = "C:/Users/佐藤　陸/prismfall/prismfall/"
def patch(p, pairs):
    raw = io.open(R + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:60], s.count(a))
        s = s.replace(a, b)
    io.open(R + p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p, len(pairs))
patch("tools/vfx/x2_shaders.py", [
    ('" float3 col = lime * lerp(1.45, 2.1, inner) + " + WHITE + " * (0.35 * fr + 0.80 * inner * inner);"', '" float3 col = lime * lerp(1.05, 1.9, inner) + " + WHITE + " * (0.10 * fr + 0.70 * inner * inner);"'),
    ('" float al = lerp(0.12, 0.38, inner) + fr * lerp(0.85, 0.45, inner) + edge * lerp(0.24, 0.30, inner) + scan;"', '" float al = lerp(0.14, 0.40, inner) + fr * lerp(0.90, 0.45, inner) + edge * lerp(0.30, 0.30, inner) + scan;"'),
    ('" float3 col = Col.rgb * (1.1 + 0.9 * core * max(P2, 0.1)) + " + WHITE + " * (core * core * 0.45);"', '" float3 col = Col.rgb * (0.85 + 0.45 * core * max(P2, 0.1)) + " + WHITE + " * (core * core * 0.10);"'),
    ('" return float4(col, saturate(core * 0.85 + glow * 0.30) * ends * Col.a);"', '" return float4(col, saturate(core * 0.95 + glow * 0.45) * ends * Col.a);"'),
])
patch("tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp", [
    ('LineH(XK(Obj, 20 + k * 4 + s), A, B, 0.92f - 0.17f * float(s), (8.5f - 1.5f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);', 'LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.15f * float(s), (12.f - 2.2f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);'),
])
