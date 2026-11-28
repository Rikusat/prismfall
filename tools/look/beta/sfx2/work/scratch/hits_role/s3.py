from lab import run
from s2 import *
def sA3(ng=-10, nd=65, nb=(350, 1600), **k):
    c = sA2(**k)
    c["layers"].insert(3, {"role": "body", "syn": "noise", "band": list(nb), "decay_ms": nd, "len_ms": 220, "attack_ms": 1.0, "gain_db": ng})
    return c
if __name__ == "__main__":
    run("sA3", S, sA3(bg=-4, rp=-9, gg=-6, kg=-11, rd=55, wet=-12, bd=28, sg=-9, rg=1), True)
    run("sA3 ng-7", S, sA3(ng=-7, bg=-4, rp=-9, gg=-6, kg=-11, rd=55, wet=-12, bd=28, sg=-9, rg=1), True)
