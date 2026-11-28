from lab import run
from d9 import *
def B2(ag=-7, lg=-4, pd=44, tg=-9, wet=-13, t60=230, at=27, ld=30, sg=-6):
    cB = mkB(pd=pd, tg=tg, wet=wet, ag=ag, lg=lg, sg=sg)
    cB["layers"][0]["trim_ms"] = [at, 240]
    cB["layers"][1]["decay_ms"] = ld
    cB["layers"][4].update(decay_ms=20)
    cB["room"]["t60_ms"] = t60
    return cB
run("B2", S, B2(), False)
run("B2 at30 lg-2", S, B2(at=30, lg=-2, ld=14), False)
run("B2 at30 lg0 ag-9", S, B2(at=30, lg=0, ld=10, ag=-9, tg=-7, wet=-11), False)
