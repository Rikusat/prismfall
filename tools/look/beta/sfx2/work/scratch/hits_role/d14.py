from lab import run
from d9 import *
def A3(td=60, **k):
    c = mkA(**k)
    c["layers"][6]["decay_ms"] = td
    return c
run("A tail", S, A3(td=80, kg=-2, hd=46, rg=-8, wet=-16, tg=-5), True)
run("A tail cg-8 hd48", S, A3(td=80, kg=-2, hd=48, rg=-8, wet=-16, tg=-5, cg=-8), True)
