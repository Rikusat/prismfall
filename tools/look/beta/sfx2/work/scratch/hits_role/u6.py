from u4 import *
def mk(rg=-3, rd=200, wet=-15, kg=-14, tg=-7, xg=-5, xd=110, ho=(1.0, 1.0), hf=(190, 270), hg=-3, sg=-2, mlen=84, mfade=34, md=200, sub_first=False, drive=1.0, cg=-10, **k):
    c = tP(md=md, mlen=mlen, mfade=mfade, hf=hf, ho=ho, hg=hg, sg=sg, kg=kg, tg=tg, rg=rg, wet=wet, xg=xg, xd=xd, drive=drive, cg=cg, so=ho[0], **k)
    for L in c["layers"]:
        if L.get("syn") == "ring": L["decay_ms"] = rd
    if sub_first:
        i = next(i for i, L in enumerate(c["layers"]) if L.get("syn") == "sub" and L["f0"] < 100)
        c["layers"].insert(2, c["layers"].pop(i))
    return c
if __name__ == "__main__":
    for sub_first in (False, True):
        for rg, wet in ((-3, -15), (-5, -13)):
            for xg, tg in ((-5, -7), (-3, -5)):
                c = mk(rg=rg, wet=wet, xg=xg, tg=tg, sub_first=sub_first)
                R, wc = ev3(c)
                line("subfirst%d rg%d wet%d xg%d tg%d" % (sub_first, rg, wet, xg, tg), R, wc)
