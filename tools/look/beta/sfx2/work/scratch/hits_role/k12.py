from lab import run
from k11 import *
def tC2(**k):
    c = tC(**k)
    c["layers"][1]["src"] = CONC; c["layers"][1]["var"] = ["indoor-concussion-blast", "compact-blast"]
    return c
if __name__ == "__main__":
    run("tB2", S, tB(sg=-9, cg=-9, harm=-5, dp=8, xg=2), False)
    run("tC2", S, tC2(bg=-5, sg=-10, eg=0, kg=-2, harm=-4), False)
