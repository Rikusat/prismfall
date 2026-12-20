# -*- coding: utf-8 -*-
# RI1 段 1b: 批評 第 2 ラウンドの S6（機体を隠さない = 3 人とも「閉じていない」）の直し
#   杭の面 = すぐ後ろ（5 m 以内）に物が在る所だけ透かす（画面の奥行きと面の奥行きの差で・縁の線は残す）= 後ろの機体は透けて読め、遠い背景の前では結晶の濃さを保つ
#   + 赤白の縞に見えた芯の白を弱める / 弾の糸を太く濃く（飛んでいる間も読める）・にじみの裾を細く（赤い床の上で橙に寄った）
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
    ('" float al = max(lerp(0.80, 0.96, saturate(fres + core * 0.6 + root * 0.6)), edge * 0.97) * (1.0 - smoothstep(0.55, 1.0, x)) * step(0.0, age);"',
     '" float nearb = saturate((Sdp - Pd - 40.0) / 500.0);"                                              # すぐ後ろに物が在る = 0 / 5 m より奥 = 1\n'
     '    " float al = max(lerp(0.80, 0.96, saturate(fres + core * 0.6 + root * 0.6)) * lerp(0.36, 1.0, nearb), edge * 0.92) * (1.0 - smoothstep(0.55, 1.0, x)) * step(0.0, age);"'),
    ('"IceSpike2": dict(code=sub(ICE_SPIKE2, SK=0.85), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Vc", "Tm"]', '"IceSpike2": dict(code=sub(ICE_SPIKE2, SK=0.85), inputs=["UV", "UV1", "UV2", "UV3", "N", "V", "Vc", "Tm", "Pd", "Sdp"]'),
    ('" float3 col = body + team * (2.4 * core) + " + WHITE + " * (core * core * 1.3);"', '" float3 col = body + team * (2.6 * core) + " + WHITE + " * (core * core * 0.45);"'),
    ('" return float4(col, saturate(core * 0.95 + glow * 0.45) * ends * Col.a);"', '" return float4(col, saturate(core * 0.98 + glow * 0.22) * ends * Col.a);"'),
])
patch("tools/ue/cpp_src/XGear/XGearCCCombatView8.cpp", [
    ('LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.15f * float(s), (12.f - 2.2f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);', 'LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.12f * float(s), (17.f - 3.f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);'),
    ('const float Drop = Sz * 34.f * float(s + 1) * (0.75f + 0.45f * Cs);', 'const float Drop = Sz * 42.f * float(s + 1) * (0.75f + 0.45f * Cs);'),
])
