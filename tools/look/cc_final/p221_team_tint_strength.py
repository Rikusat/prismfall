# -*- coding: utf-8 -*-
"""p221 - p219 check frame: the tint film was applied but invisible (film colour 3.0 x 0.55 = 1.65 is dark at this exposure, opacity 0.10 - 0.20).
   Brighter film colour (Glow 7) and more opacity (others 0.34 / own 0.22). Bit 4 of xgear.CCFxP1 only.
   py -3 -X utf8 tools/look/cc_final/p221_team_tint_strength.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
q = os.path.join(REPO, "tools", "ue", "24_build_cc_team_rim.py")
t = io.open(q, encoding="utf-8").read()
for a, b in (('VER = "v2"', 'VER = "v3"'), ('("Glow", 3.0), ("Wash", 0.20), ("RimOp", 0.85)]', '("Glow", 7.0), ("Wash", 0.34), ("RimOp", 1.0)]')):
    assert t.count(a) == 1, a
    t = t.replace(a, b)
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCPawn.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in (('SetScalarParameterValue(TEXT("Wash"), bMine ? 0.10f : 0.20f);', 'SetScalarParameterValue(TEXT("Wash"), bMine ? 0.22f : 0.34f);'),
             ('SetScalarParameterValue(TEXT("RimOp"), bMine ? 0.70f : 0.85f);', 'SetScalarParameterValue(TEXT("RimOp"), bMine ? 0.90f : 1.00f);')):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
