from lab import run
import hq, copy
from k5 import *
if __name__ == "__main__":
    for ho in ((1.0, 3.2, 1.0), (1.0, 3.2, 2.9), (1.0, 2.2, 5.2), (1.0, 4.0, 7.0), (2.0, 0.5, 4.5)):
        for kg in (-8, -14):
            c = tA5(harm=-9, drive=1.0, cg=-7, tg=-5, ho=ho, kg=kg)
            s2 = copy.deepcopy(S); s2["cands"] = {"A": c}
            y, m, b = hq.ev(s2, "A", 0, show=False)
            print(ho, kg, "low %.1f sub %.1f pun %.1f rise %.1f F low %.1f pun %.1f fails %d %s" % (m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["file_low_db"], m["file_punch_db"], len(b), [x[0] for x in b]))
