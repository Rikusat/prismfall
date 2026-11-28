from lab import run
from d9 import *
import copy
def A2(**k):
    c = mkA(**k)
    return c
cA = mkA(kg=-2, hd=46, rg=-10, wet=-16, tg=-5)
run("A kg-2 hd46", S, cA, True)
cB = mkB(pd=42, tg=-11, wet=-15)
cB["layers"][0]["trim_ms"] = [27, 240]
cB["layers"][4].update(decay_ms=20, gain_db=-6)
run("B", S, cB, False)
cC = mkC(eg=-2, tg=-6, kg=-10, wet=-14, harm=-3, bd=30)
run("C", S, cC, False)
