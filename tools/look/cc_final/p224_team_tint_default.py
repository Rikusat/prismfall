# -*- coding: utf-8 -*-
"""p224 - team tint (bit 4) defaults = candidate tE of C:/xgear_tools/vfx/chk/t7_check.jpg
   (thin edge: wash 0.06 / own 0.0, glow 5, rim power 5, rim opacity 0.8 = the gear's own look stays, the silhouette edges carry the team colour).
   py -3 -X utf8 tools/look/cc_final/p224_team_tint_default.py"""
import io
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCPawn.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "static float GXGearCCTintWash = 0.10f, GXGearCCTintWashMine = 0.04f, GXGearCCTintGlow = 5.0f, GXGearCCTintRimPow = 2.6f, GXGearCCTintRimOp = 1.0f;"
b = "static float GXGearCCTintWash = 0.06f, GXGearCCTintWashMine = 0.0f, GXGearCCTintGlow = 5.0f, GXGearCCTintRimPow = 5.0f, GXGearCCTintRimOp = 0.8f;   // p224: t7 の候補 tE"
assert s.count(a) == 1
s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
q = os.path.join(REPO, "tools", "look", "beta", "vfx", "run_vfx.py")
t = io.open(q, encoding="utf-8").read()
a = 'look_cmd.update({"p7": tint(0.10, 0.04, 5.0, 2.6, 1.0),'
assert t.count(a) == 1
t = t.replace(a, 'look_cmd.update({"p7": tint(0.06, 0.0, 5.0, 5.0, 0.8),')
io.open(q, "w", encoding="utf-8", newline="\n").write(t)
print("ok")
