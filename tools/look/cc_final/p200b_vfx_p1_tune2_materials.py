# -*- coding: utf-8 -*-
"""p200b — p200 の材の側（content の工程 22 を v8 へ）。p200 は C++ の側を書いた後、材の側の 1 つの置き換えで止まった（当てる文字の先頭に余分な引用符）
   = C++ は当たっている・22 は v7 のまま → ここで 22 だけを直す。p200 の 22 の部分は使わない。
   py -3 -X utf8 tools/look/cc_final/p200b_vfx_p1_tune2_materials.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
# 濃い色 = チームの色の 3 乗を、最大の成分でならす（赤 = ほぼ純色・青 = 深い空色）
SATF = "float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"


def main():
    s = io.open(P, encoding="utf-8").read()

    def r2(a, b, n=1):
        nonlocal s
        if s.count(a) != n:
            raise SystemExit("anchor %d（期待 %d）: %s" % (s.count(a), n, a[:80]))
        s = s.replace(a, b)

    r2('VER = "v7"', 'VER = "v8"')
    r2(" float3 sat = Team * Team * 1.25; float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);", " " + SATF + " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);", 3)
    r2('" float m = pow(ac, 1.6) * sqrt(al); float core = pow(ac, 5.0) * al;"', '" float m = pow(ac, 1.6) * sqrt(al); float core = pow(ac, 9.0) * al;"')
    r2('P1_GC = {"StreakT": 22.0, "FlareT": 24.0, "Tracer": 22.0}', 'P1_GC = {"StreakT": 16.0, "FlareT": 20.0, "Tracer": 16.0, "TracerS": 18.0}')
    tracer_s = (
        'P1_HLSL["TracerS"] = (\n'
        '    # 弾の筋（粒）: x = 幅・y = 長さ。白い芯（幅の 3 分の 1）+ 濃い色の帯・両端は細く薄く\n'
        '    "float2 p = UV - 0.5; float v = abs(p.x) * 2.0; float w = saturate(1.0 - abs(p.y) * 2.0);"\n'
        '    " float taper = max(sqrt(w), 0.05); float core = pow(saturate(1.0 - v * 3.0 / taper), 1.5) * w;"\n'
        '    " float band = (1.0 - smoothstep(0.50, 1.0, v / taper)) * saturate(w * 5.0);"\n'
        '    " ' + SATF + ' float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.5));"\n'
        '    " return float4(col, saturate(max(core, band * 0.92)) * PC.a);")\n')
    r2('P1_GB = {"StreakT": 6.5, "FlareT": 6.5, "Tracer": 6.5}', tracer_s + 'P1_GB = {"StreakT": 6.5, "FlareT": 6.5, "Tracer": 6.5, "TracerS": 7.0}')
    r2('" float3 sat = Team * Team * 1.2;"\n                   " return sat * (4.5 + 9.0 * f) + float3(1.0, 1.0, 1.0) * (g * 14.0 + pow(f, 6.0) * 12.0);")',
       '" ' + SATF + '"\n                   " return sat * (3.2 + 6.0 * f) + float3(1.0, 1.0, 1.0) * (g * 3.0 + pow(f, 6.0) * 3.0);")')
    r2('" float3 sat = Team * Team * 1.25; return sat * 9.0 + float3(1.0, 1.0, 1.0) * (fr * 16.0);")',
       '" ' + SATF + ' return sat * 9.0 + float3(1.0, 1.0, 1.0) * (fr * 10.0);")')
    r2('for shape in ("StreakT", "FlareT", "Tracer") for team in ("A", "F")]', 'for shape in ("StreakT", "FlareT", "Tracer", "TracerS") for team in ("A", "F")]')
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ok 22 → v8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
