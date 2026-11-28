from u4 import *
if __name__ == "__main__":
    for drive in (1.0, 2.0, 3.0):
        for hf, ho, hg in (((190, 270), (2.0, 2.0), -3), ((190, 232, 274), (2.0, 2.0, 2.0), -4.5)):
            for rg, wet in ((-5, -17), (-7, -12)):
                c = tP(md=200, mlen=84, mfade=34, hf=hf, ho=ho, hg=hg, kg=-10, tg=-5, rg=rg, wet=wet, xg=-3, drive=drive)
                for L in c["layers"]:
                    if L.get("syn") == "ring": L["decay_ms"] = 150
                R, wc = ev3(c)
                line("drive%.0f hf%d rg%d wet%d" % (drive, len(hf), rg, wet), R, wc)
