from lab import run
from d9 import *
from d12 import B2
def B3(pt=81, ct=17, rg=-10, rd=90, **k):
    c = B2(**k)
    c["layers"][2]["trim_ms"] = [pt, 260]
    c["layers"][3]["trim_ms"] = [ct, 200]
    c["layers"].append({"role": "top", "syn": "ring", "f": 540, "decay_ms": rd, "len_ms": 230, "spread": 0.04, "gain_db": rg})
    return c
if __name__ == "__main__":
    run("B3", S, B3(), False)
    run("B3 ct19 rg-7", S, B3(ct=19, rg=-7, pt=83), False)
