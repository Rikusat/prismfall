from lab import run
from q1 import *
def qA2(mg=-12, **k):
    c = qA(**k)
    c["layers"].append({"role": "top", "syn": "ring", "f": 1180, "ratios": [1.0, 1.47, 0.71], "decay_ms": 120, "len_ms": 420, "spread": 0.03, "gain_db": mg})
    return c
if __name__ == "__main__":
    run("qA2", S, qA2(lg=-2, ub=-5, wg=1, r1=-2, r2=-6, drive=0.8), False)
    run("qA2 b", S, qA2(lg=-3, ub=-6, wg=2, r1=-1, r2=-5, drive=1.5, sg=-3), False)
    run("qA2 c lim9", S, qA2(lg=-3, ub=-6, wg=2, r1=-1, r2=-5, drive=0.0, sg=-3, post={"limit_max_db": 9}), False)
