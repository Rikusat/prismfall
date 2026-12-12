# -*- coding: utf-8 -*-
# tune9 段 1: ビルド t9_1a の C4456（DrawH3Self の中で St が前の St を隠す）= 仮のブーストの計器の中の名前を Stb へ
import os
import re
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCHUDLook.cpp")
a = s.index("// 案 2 = スキルの列の上の棒")
b = s.index("void AXGearCCHUD::DrawH3Respawn(")
blk = s[a:b]
n0 = len(re.findall(r"\bSt\b", blk))
blk2 = re.sub(r"\bSt\b", "Stb", blk)
assert n0 >= 10, n0
s = s[:a] + blk2 + s[b:]
tp.save("XGearCCHUDLook.cpp", s)
tp.commit()
print("St → Stb:", n0)
