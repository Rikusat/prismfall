from lab import run
from z1 import *
def zA3(xg=-2, **k):
    c = zA(**k)
    c["layers"].insert(1, {"role": "core", "src": CRACK, "trim_ms": [0, 300], "lpf": 6000, "gain_db": xg})
    return c
if __name__ == "__main__":
    for dr, jg in ((2.0, 3), (3.5, 3), (3.5, 5)):
        run("zA3 drive %.1f jg %d" % (dr, jg), S, zA3(drive=dr, jg=jg, gg=-2, lf=(176, 222, 268), lg=-2, sg=-4, wg=-12, harm=-4, ig=-3), False)
