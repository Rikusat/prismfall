from lab import run
from k2 import *
def tA4(lvar=(CANNON, REVOLVER), **k):
    c = tA2(**k)
    c["layers"][1]["var"] = list(lvar)
    return c
if __name__ == "__main__":
    run("tA4 d1.0", S, tA4(drive=1.0, kg=-8, sg=-1, tg=-4, xg=-2, hg=-2, harm=-7, cg=-5), True)
    run("tA4 d0.6 hd44", S, tA4(drive=0.6, kg=-8, sg=0, tg=-4, xg=-2, hg=-1, harm=-7, cg=-6, hd=44, sd=32), True)
