# -*- coding: utf-8 -*-
# RI1 段 1b: 撮り k1 を見ての直し（材だけ）= 杭が昼に淡いすりガラスに見えた → 面の色に自チームの色を濃く・面ごとの明暗を広く・芯の光を強く太く・濃さを上げる
#                                         弾が薄すぎた → 縁（輪郭）を明るく濃く・にじみを弱く小さく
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
    ('" float core = exp(-pow(cd / max(r0 * 0.60, 3.0), 2.0))', '" float core = exp(-pow(cd / max(r0 * 0.85, 4.0), 2.0))'),
    ('" float3 body = lerp(team * 0.40, lerp(team, ice, 0.50), saturate(ei)) * (0.66 + 0.55 * fh);"', '" float3 body = lerp(team * 0.50, lerp(team * 1.25, ice, 0.30), saturate(ei)) * (0.52 + 0.85 * fh);"'),
    ('" body = lerp(body, ice * 1.05, saturate(er * er * 0.55 * (0.30 + 0.70 * fres)));"', '" body = lerp(body, ice * 1.05, saturate(er * er * 0.42 * (0.25 + 0.75 * fres)));"'),
    ('" float3 col = body + team * (1.9 * core) + " + WHITE + " * (core * core * 0.8);"', '" float3 col = body + team * (2.8 * core) + " + WHITE + " * (core * core * 1.1);"'),
    ('" float al = max(lerp(0.50, 0.86, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97) * (1.0 - smoothstep(0.55, 1.0, x)) * step(0.0, age);"',
     '" float al = max(lerp(0.66, 0.92, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97) * (1.0 - smoothstep(0.55, 1.0, x)) * step(0.0, age);"'),
    ('" float3 col = lime * lerp(1.25, 2.0, inner) + " + WHITE + " * (0.20 * fr + 0.80 * inner * inner);"', '" float3 col = lime * lerp(1.45, 2.1, inner) + " + WHITE + " * (0.35 * fr + 0.80 * inner * inner);"'),
    ('" float al = lerp(0.07, 0.30, inner) + fr * lerp(0.62, 0.35, inner) + edge * lerp(0.16, 0.26, inner) + scan;"', '" float al = lerp(0.12, 0.38, inner) + fr * lerp(0.85, 0.45, inner) + edge * lerp(0.24, 0.30, inner) + scan;"'),
    ('pow(ndv, 2.2) * 0.24 * df, halo)', 'pow(ndv, 2.2) * 0.13 * df, halo)'),
])
patch("tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp", [
    ('FVector(Sz * 1.9f)), Lime, 1.f, 2.f, 0.85f + 0.15f * C, 0.f);', 'FVector(Sz * 1.6f)), Lime, 1.f, 2.f, 0.85f + 0.15f * C, 0.f);'),
    ('LineH(XK(Obj, 20 + k * 4 + s), A, B, 0.80f - 0.17f * float(s), (7.f - 1.3f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);', 'LineH(XK(Obj, 20 + k * 4 + s), A, B, 0.92f - 0.17f * float(s), (8.5f - 1.5f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);'),
])
