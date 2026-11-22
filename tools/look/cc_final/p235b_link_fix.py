# -*- coding: utf-8 -*-
"""p235b — p235 のリンクの直し: ExpK・ExpKLast が名前の無い名前空間の中に在った（外から呼べない）→ 中の名前を変えて、XGearCCVfx の口を足す"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCVfx.cpp"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)
rep("\tfloat ExpK(UWorld* W)\n\t{\n\t\tstatic double LastT = -10.0;", "\tfloat ExpKImpl(UWorld* W)\n\t{\n\t\tstatic double LastT = -10.0;")
rep("\tfloat ExpKLast() { return GExpKCached; }\n\n", "\n")
rep("ExpK(W));   // p235\n", "ExpKImpl(W));   // p235\n")
rep("namespace XGearCCVfx\n{\nbool On(const UWorld* W)\n", "namespace XGearCCVfx\n{\nfloat ExpK(UWorld* W) { return ExpKImpl(W); }   // p235: 効果の明るさの倍率（盤面の露出の偏りから）\nfloat ExpKLast() { return GExpKCached; }\n\nbool On(const UWorld* W)\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p235b ok")
