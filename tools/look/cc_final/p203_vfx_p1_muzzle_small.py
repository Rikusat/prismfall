# -*- coding: utf-8 -*-
"""p203 - docs/93 P1 round 1 fix 4 (frames r1_rb): own muzzle flare bloomed into big white stars at screen centre and hid the target (criteria V7).
   Muzzle2 flare sizes / 2.5, flare core weaker (11 -> 7), kill streak lengths shorter (the template stretches fast sprites x3.3 = they were 3.6-7.6 m long).
   py -3 -X utf8 tools/look/cc_final/p203_vfx_p1_muzzle_small.py"""
import io
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfxBuild.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:80]))
    s = s.replace(a, b)


for nm, old, new in (("Pulse", "190.f, 0.09f", "76.f, 0.08f"), ("Heavy", "460.f, 0.14f", "180.f, 0.12f"), ("Needle", "120.f, 0.07f", "50.f, 0.07f"),
                     ("Dart", "160.f, 0.10f", "64.f, 0.09f"), ("Arc", "300.f, 0.10f", "120.f, 0.09f")):
    pad = " " * (6 - len(nm))
    rep('Add(TEXT("Muzzle2_%s"),%s { FlashT(%s)' % (nm, pad if nm != "Needle" else "", old), 'Add(TEXT("Muzzle2_%s"),%s { FlashT(%s)' % (nm, pad if nm != "Needle" else "", new))
rep("SparksT(26, 0.32f, 0.75f, 1400.f, 3800.f, 170.f, 26.f, 110.f, 52.f, 230.f, -500.f)", "SparksT(26, 0.32f, 0.75f, 1400.f, 3800.f, 170.f, 26.f, 60.f, 52.f, 120.f, -500.f)")
rep("SparksT(8, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 30.f, 300.f, 56.f, 600.f, 0.f) });", "SparksT(8, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 30.f, 120.f, 56.f, 260.f, 0.f) });")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
q = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
t = io.open(q, encoding="utf-8").read()
assert t.count('VER = "v9"') == 1 and t.count('"FlareT": 11.0') == 1
t = t.replace('VER = "v9"', 'VER = "v10"').replace('"FlareT": 11.0', '"FlareT": 7.0')
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
