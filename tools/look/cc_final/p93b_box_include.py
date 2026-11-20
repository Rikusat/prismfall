# -*- coding: utf-8 -*-
"""p93 の続き: 台本 19 が船体の箱（UBoxComponent）を読む = XGearCCSkills.cpp に Components/BoxComponent.h が要る（p93 のままではビルドが通らない = C2027）"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCSkills.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "#include \"UObject/UnrealType.h\"\n"
assert s.count(a) == 1
s = s.replace(a, a + "#include \"Components/BoxComponent.h\"\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p93b")
