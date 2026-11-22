# -*- coding: utf-8 -*-
"""p211 - docs/93 P1 round 4 tweak after the first check frame (C:/xgear_tools/vfx/r3_crops/r4a_check.jpg):
   shards = lit faces clipped to pure white (white sticks with a red edge) -> pale tint less white and later on the ramp
   tracer = head end looked cut flat -> longer pointed head; tails reached behind the muzzle in the first frames -> shorter
   py -3 -X utf8 tools/look/cc_final/p211_vfx_p1_round4b.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (
    ('VER = "v15"', 'VER = "v16"'),
    ('" float3 pale = lerp(sat, float3(1.0, 1.0, 1.0), 0.70) * 7.5;"', '" float3 pale = lerp(sat, float3(1.0, 1.0, 1.0), 0.42) * 5.2;"'),
    ('" float3 col = lerp(lerp(deep, mid, smoothstep(0.12, 0.50, f)), pale, smoothstep(0.52, 0.88, f));"', '" float3 col = lerp(lerp(deep, mid, smoothstep(0.15, 0.55, f)), pale, smoothstep(0.66, 0.97, f));"'),
    ('" return lerp(col, float3(1.0, 1.0, 1.0) * 11.0, saturate(g * 1.4));")', '" return lerp(col, float3(1.0, 1.0, 1.0) * 9.0, saturate(g * 1.2));")'),
    ('" float tip = smoothstep(0.0, 0.07, y); float hw = max(tip * lerp(1.0, 0.05, pow(y, 0.6)), 0.02); float vv = v / hw;"',
     '" float tip = smoothstep(0.0, 0.20, y); float hw = max(tip * lerp(1.0, 0.05, pow(saturate((y - 0.14) / 0.86), 0.6)), 0.02); float vv = v / hw;"'),
):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfxBuild.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in (("TracerSprite(17000.f, 1.04f, 26.f, 520.f)", "TracerSprite(17000.f, 1.04f, 26.f, 460.f)"),
             ("TracerSprite(11000.f, 1.31f, 42.f, 620.f)", "TracerSprite(11000.f, 1.31f, 42.f, 460.f)"),
             ("TracerSprite(19000.f, 0.84f, 16.f, 1300.f)", "TracerSprite(19000.f, 0.84f, 16.f, 900.f)")):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
