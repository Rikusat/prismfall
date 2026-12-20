# -*- coding: utf-8 -*-
# RI1 段 1b: 撮り k2 を見ての直し（材だけ）= 杭がまだ淡い（赤 = 薄い桃色の石英）→ 面の色を自チームの色そのものの明暗に（氷の白は 表の反射の照りと縁と根元だけ）・白飛びの掛けを下げる
#            当たりの印の中心を機体へ寄せる（当たった後の光の塊が機体の上に浮いていた）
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
    ('" float3 body = lerp(team * 0.50, lerp(team * 1.25, ice, 0.30), saturate(ei)) * (0.52 + 0.85 * fh);"', '" float3 body = team * lerp(0.26, 1.10, smoothstep(0.30, 1.05, ei)) * (0.55 + 0.80 * fh);"'),
    ('" body = lerp(body, ice * 1.05, saturate(er * er * 0.42 * (0.25 + 0.75 * fres)));"', '" body = lerp(body, ice * 1.05, saturate(pow(saturate(er - 0.55), 1.5) * 0.9 * (0.20 + 0.80 * fres)));"'),
    ('" float al = max(lerp(0.66, 0.92, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97)', '" float al = max(lerp(0.72, 0.94, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97)'),
    ('code=sub(ICE_SPIKE2, SK=1.25)', 'code=sub(ICE_SPIKE2, SK=1.12)'),
])
patch("tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp", [
    ('FTransform(FQuat::Identity, To - Up * 80.f, FVector(1.55f + 0.25f * XEo(Xg))), Lime, 1.f, 2.f, (1.f - Xg) * (1.f - Xg) * In, 0.f);', 'FTransform(FQuat::Identity, To - Up * 130.f, FVector(1.45f + 0.25f * XEo(Xg))), Lime, 1.f, 2.f, (1.f - Xg) * (1.f - Xg) * In, 0.f);'),
    ('FTransform(Q0, P3 - Up * (70.f * XEo(Un)), FVector(S * 1.25f, S * 1.25f, S * 0.62f)), Lime, 1.f, 0.f, 1.f - Un, XEi(Un));', 'FTransform(Q0, P3 - Up * (120.f * XEo(Un)), FVector(S * 1.25f, S * 1.25f, S * 0.62f)), Lime, 1.f, 0.f, 1.f - Un, XEi(Un));'),
])
