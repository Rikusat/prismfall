from lab import run
from d9 import *
for L, gt, wet in ((240, 14, -16), (236, 12, -15)):
    cA = mkA(kg=-2, hd=46, rg=-10, wet=wet, tg=-5, L=L)
    cA["bus"]["gate_tail_ms"] = gt
    run("A L%d gate%d wet%d" % (L, gt, wet), S, cA, True)
