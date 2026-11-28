from lab import run
from k1 import *
def tA2(xg=-9, xsrc=CRACK, **k):
    c = tA(**k)
    c["layers"].append({"role": "top", "src": xsrc, "trim_ms": [0, 200], "hpf": 900, "decay_ms": 45, "gain_db": xg})
    return c
if __name__ == "__main__":
    run("tA2", S, tA2(drive=1.2, kg=-8, sg=-1, tg=-8), True)
    run("tA2 b", S, tA2(drive=1.2, kg=-8, sg=0, tg=-6, xg=-6, hg=-4), True)
