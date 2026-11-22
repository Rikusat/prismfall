# -*- coding: utf-8 -*-
"""p212 - docs/93 P1 round 4 tweak after the white-crystal check frame (C:/xgear_tools/vfx/chk/r4_ra_check.jpg):
   lit shard faces were near white = they sank into the white crystal wall -> keep the team hue on lit faces (coral, not white)
   tracer band looked pale on white -> darker, more saturated band (22 only = no C++ change)
   py -3 -X utf8 tools/look/cc_final/p212_vfx_p1_round4c.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (
    ('VER = "v16"', 'VER = "v17"'),
    ('" float3 pale = lerp(sat, float3(1.0, 1.0, 1.0), 0.42) * 5.2;"', '" float3 pale = lerp(sat, float3(1.0, 1.0, 1.0), 0.20) * 4.6;"'),
    ('" return lerp(col, float3(1.0, 1.0, 1.0) * 9.0, saturate(g * 1.2));")', '" return lerp(col, float3(1.0, 1.0, 1.0) * 8.0, saturate(g * 1.0));")'),
    ('"TracerS": 3.2}', '"TracerS": 2.4}'),
):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
