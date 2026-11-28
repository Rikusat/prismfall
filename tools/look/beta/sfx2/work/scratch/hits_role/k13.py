from lab import run
from k12 import *
def tC3(et=12, **k):
    c = tC2(**k)
    c["layers"][0]["trim_ms"] = [et, 280]
    return c
if __name__ == "__main__":
    run("tB3", S, tB(sg=-6, cg=-5, harm=-5, dp=8, xg=-5, drive=2.0, ag=-6), False)
    run("tC3", S, tC3(bg=-3, sg=-9, eg=0, kg=-2, harm=-4), False)
    run("tC3 et16", S, tC3(et=16, bg=-3, sg=-9, eg=0, kg=-2, harm=-4), False)
