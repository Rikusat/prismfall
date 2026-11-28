from lab import run
from s1 import *
def sA2(vst=1.2, **k):
    c = sA(**k)
    c["layers"][1].pop("var"); c["layers"][1]["var_st"] = vst
    return c
if __name__ == "__main__":
    run("sA2", S, sA2(bg=-5, rp=-9, gg=-6, kg=-11, rd=55, wet=-12), True)
    run("sA2 b", S, sA2(bg=-4, rp=-9, gg=-5, kg=-10, rd=70, wet=-10, bd=30, sg=-10), True)
