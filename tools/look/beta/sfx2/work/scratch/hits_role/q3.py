from lab import run
from q2 import *
def qA3(f2=4400, whpf=3000, **k):
    c = qA2(**k)
    c["layers"][1]["hpf"] = whpf
    for L in c["layers"]:
        if L.get("syn") == "ring" and L["f"] == 3550: L["f"] = f2
    return c
if __name__ == "__main__":
    run("qA3", S, qA3(lg=-1.5, ub=-4.5, wg=0, r1=-3, r2=-5, drive=0.8), False)
    run("qA3 b", S, qA3(lg=-1.5, ub=-4.0, wg=0, r1=-4, r2=-4, drive=0.8, f2=4700), False)
