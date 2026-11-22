# -*- coding: utf-8 -*-
"""p216 - after p215 check frame: lit and mid shard faces both clipped to the same pure team colour (flat again).
   Lit faces a step lighter (not white), mid a step darker = three readable tones. 22 only.
   py -3 -X utf8 tools/look/cc_final/p216_vfx_p1_shard_tone.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (
    ('VER = "v20"', 'VER = "v21"'),
    ('" float3 pale = sat * 3.8 + float3(0.14, 0.14, 0.14);"', '" float3 pale = sat * 3.6 + float3(0.50, 0.50, 0.50);"'),
    ('" float3 mid = sat * 2.4;"', '" float3 mid = sat * 1.7;"'),
):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
