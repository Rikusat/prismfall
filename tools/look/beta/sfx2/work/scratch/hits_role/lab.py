# -*- coding: utf-8 -*-
import sys, copy, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_a = sys.argv; sys.argv = sys.argv[:1]
import hq
sys.argv = _a
J = hq.J

def run(tag, spec, c, allv=False, quiet=False):
    s2 = copy.deepcopy(spec); s2["cands"] = {"A": c}
    print("##", tag)
    ys = []; ms = []; nb = 0
    for v in range(int(spec.get("variants", 1)) if allv else 1):
        y, m, b = hq.ev(s2, "A", v); ys.append(y); ms.append(m); nb += len(b)
    if len(ys) > 1:
        print("      " + " ".join("var %d-%d spec %.2f wave %.2f |" % (i, j, J.spec_corr(ys[i], ys[j], 44100), J.wave_corr(ys[i], ys[j])) for i in range(len(ys)) for j in range(i+1, len(ys))))
    return ys, ms, nb
