# -*- coding: utf-8 -*-
"""p206 - docs/93 P1 round 2 tweak (frames r2a_ra = in front of the white crystals): kill streaks and ally tracers were pale.
   Tracer band darker (4.0 -> 2.6 = reads as blue / red against white), pulse a little wider, streak taper less extreme and band 4 -> 5, own heavy muzzle flare smaller.
   py -3 -X utf8 tools/look/cc_final/p206_vfx_p1_white_contrast.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (('VER = "v11"', 'VER = "v12"'),
             ('P1_GB = {"StreakT": 4.0, "FlareT": 4.0, "Tracer": 6.5, "TracerS": 4.0}', 'P1_GB = {"StreakT": 5.0, "FlareT": 5.0, "Tracer": 6.5, "TracerS": 2.6}'),
             ('float taper = max(al, 0.04);', 'float taper = max(sqrt(al), 0.10);')):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfxBuild.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in (('Add(TEXT("Muzzle2_Heavy"),  { FlashT(180.f, 0.12f)', 'Add(TEXT("Muzzle2_Heavy"),  { FlashT(130.f, 0.12f)'),
             ('TracerSprite(17000.f, 1.04f, 28.f, 480.f)', 'TracerSprite(17000.f, 1.04f, 32.f, 480.f)')):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
