# -*- coding: utf-8 -*-
# RI1 段 1: 撮り f1 を見ての小さな直し = ① ロックの角の印の中心を機体の見えの高さへ（印が味方の上へずれていた）② 終わりの板 = 縮む量を減らし、薄れを早く（赤い床の六角の網が残って見えた）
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
    ('" float sc = (0.22 + 0.78 * k) * (1.0 - 0.5 * F.eo(ek, 0.0));"', '" float sc = (0.22 + 0.78 * k) * (1.0 - 0.32 * F.eo(ek, 0.0));"'),
    ('" float alm = k * (1.0 - ek * ek * ek) * inside;"', '" float alm = k * (1.0 - ek) * (1.0 - ek) * inside;"'),
])
patch("tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp", [
    ('			const FVector Cn = To + Rt * (Sx * Hx) + Uv * (Sy * Hy);', '			const FVector Cn = To - FVector(0.f, 0.f, 75.f) + Rt * (Sx * Hx) + Uv * (Sy * Hy);   // 印の中心 = 機体の見えの高さ（撮り f1 = 印が上へずれていた）'),
])
