# -*- coding: utf-8 -*-
"""p209 - docs/93 P1 round 3 tweak (frames r3a_rb): crystal shards still read as flat primary colour.
   Less self-glow (1.10 -> 0.28) and a darker base (0.62 -> 0.50) = the sun / sky shading shows on the facets. Kill up-streaks a little thinner. Arc pellets shorter.
   py -3 -X utf8 tools/look/cc_final/p209_vfx_p1_shard_light.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (('VER = "v13"', 'VER = "v14"'), ("    base = scaled(0.62, 100)\n    emis = scaled(1.10, 300)\n", "    base = scaled(0.50, 100)\n    emis = scaled(0.28, 300)\n")):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfxBuild.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in (("SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 60.f, 140.f, 100.f, 300.f, 0.f) });", "SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f) });"),
             ("TracerSprite(22000.f, 0.33f, 20.f, 320.f)", "TracerSprite(22000.f, 0.33f, 20.f, 240.f)")):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
