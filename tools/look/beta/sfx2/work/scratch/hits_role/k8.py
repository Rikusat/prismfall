from lab import run
import hq, copy
from k5 import *
def mk(ha, xg, xd, hg=-3, sg=1, cg=-7, **k):
    c = tA5(harm=-9, drive=1.0, cg=cg, tg=-5, ho=(1.0, 2.2, 5.2), ha=ha, xg=xg, hg=hg, sg=sg, **k)
    c["layers"][-1]["decay_ms"] = xd
    return c
if __name__ == "__main__":
    for ha in (1.0, 4.0, 6.0):
        for xg, xd in ((1, 45), (-3, 90)):
            c = mk(ha, xg, xd)
            s2 = copy.deepcopy(S); s2["cands"] = {"A": c}
            y, m, b = hq.ev(s2, "A", 0, show=False)
            print(ha, xg, xd, "low %.1f sub %.1f pun %.1f rise %.1f o2k %.0f o4k %.0f F low %.1f pun %.1f fails %d %s" % (m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["oct_db"][5], m["oct_db"][6], m["file_low_db"], m["file_punch_db"], len(b), [x[0] for x in b]))
