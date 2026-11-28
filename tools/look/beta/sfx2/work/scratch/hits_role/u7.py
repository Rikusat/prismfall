from u4 import *
from u6 import mk
def mk7(so=0.0, **k):
    c = mk(**k)
    for L in c["layers"]:
        if L.get("syn") == "sub" and L["f0"] < 100: L["off_ms"] = so
    return c
if __name__ == "__main__":
    for sub_first in (False, True):
        for drive in (1.0, 1.6):
            for hg, sg in ((-3, -2), (-2.5, -2.5)):
                c = mk7(ho=(3.0, 3.4), rg=-5, wet=-13, xg=-5, tg=-7, sub_first=sub_first, drive=drive, hg=hg, sg=sg)
                R, wc = ev3(c)
                line("subfirst%d drive%.1f hg%.1f sg%.1f" % (sub_first, drive, hg, sg), R, wc)
