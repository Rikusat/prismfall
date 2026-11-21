# -*- coding: utf-8 -*-
"""p184 — コアの方向の印が照準に重なる（批評役 7 ラウンド目・3 人のうち 2 人）→ 画面の中央の近くでは上へずらす。見えだけ。
   py -3 -X utf8 tools/look/cc_final/p184_coremark_offset.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCHUD.cpp")
raw = open(P, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "\t\t\t\t\tconst float Rm = H * 0.011f;\n"
if s.count(a) != 1:
    raise SystemExit("anchor %d" % s.count(a))
b = ("\t\t\t\t\t// p184: 照準（画面の中央）に重ならない = 中央の近くでは上へずらす\n"
     "\t\t\t\t\tif (FMath::Abs(Mx - W * 0.5f) < W * 0.07f && FMath::Abs(My - H * 0.5f) < H * 0.09f) { My = H * 0.5f - H * 0.115f; }\n" + a)
s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(P, "wb").write(s.encode("utf-8"))
print("ok")
