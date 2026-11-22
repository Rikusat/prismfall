# -*- coding: utf-8 -*-
"""p237b — p237 のコンパイルの直し: UStaticMeshSocket の定義（Engine/StaticMeshSocket.h）"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCCombatView.cpp"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = '#include "XGearCCTuning.h"\n'
assert s.count(a) == 1
s = s.replace(a, a + '#include "Engine/StaticMeshSocket.h"   // p237: 部品の機体の原点\n')
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p237b ok")
