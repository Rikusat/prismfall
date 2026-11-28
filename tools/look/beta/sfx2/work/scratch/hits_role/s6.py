from lab import run, J
import hq, copy
from s4 import *
from d9 import mkA, S as SD
def sB2(jd=85, cgd=110, **k):
    c = sB(**k)
    c["layers"][0]["decay_ms"] = jd
    c["layers"][4]["decay_ms"] = cgd
    return c
if __name__ == "__main__":
    cA = mkA(kg=-2, hd=46, rg=-10, wet=-16, tg=-5)
    sd = copy.deepcopy(SD); sd["cands"] = {"A": cA}
    yd = [hq.ev(sd, "A", v, show=False)[0] for v in range(3)]
    cands = {"A": sA3(ng=-7, bg=-4, rp=-9, gg=-6, kg=-11, rd=55, wet=-12, bd=28, sg=-9, rg=1), "B": sB2(cg=-10, wet=-10), "C": sC()}
    for k, c in cands.items():
        ys, ms, nb = run("surface " + k, S, c, True)
        print("   spec_corr vs hit_dealt v0:", " ".join("%.2f" % J.spec_corr(y, yd[0], 44100) for y in ys), " | hit_dealt 版どうし: %.2f" % J.spec_corr(yd[0], yd[1], 44100))
