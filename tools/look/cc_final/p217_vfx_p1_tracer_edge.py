# -*- coding: utf-8 -*-
"""p217 - after the white-crystal check frame of p216: with the dark rim removed the tracers went pale on white.
   Edge = colour drifts darker toward the outside while the alpha melts (no hard line, still reads on white). 22 only.
   py -3 -X utf8 tools/look/cc_final/p217_vfx_p1_tracer_edge.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (
    ('VER = "v21"', 'VER = "v22"'),
    ('    " float band = (1.0 - smoothstep(0.28, 1.0, vv)) * along;"\n', '    " float band = (1.0 - smoothstep(0.50, 1.0, vv)) * along; float rim = smoothstep(0.25, 0.85, vv);"\n'),
    ('" float3 s2 = sat * sat; float3 col = lerp(s2 * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"', '" float3 s2 = sat * sat; float3 col = lerp(lerp(s2 * GB, s2 * 0.45, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"'),
):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
