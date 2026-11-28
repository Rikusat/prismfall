from u4 import *
from u7 import mk7
def mk11(clpf=1200, h2=0.15, **k):
    c = mk7(h2=h2, **k)
    c["layers"][1]["lpf"] = clpf
    return c
if __name__ == "__main__":
    for md in (200, 400):
        for harm, h2 in ((-9, 0.15), (-15, 0.06)):
            for clpf in (1200, 450):
                for rg, wet in ((-5, -13), (-6, -14)):
                    c = mk11(ho=(2.98, 3.37), hf=(190, 270), rg=rg, wet=wet, xg=-7, xd=150, tg=-8, drive=1.6, hg=-3, sg=-2, md=md, mlen=84, mfade=34, harm=harm, h2=h2, clpf=clpf)
                    R, wc = ev3(c)
                    line("md%d harm%d clpf%d rg%d" % (md, harm, clpf, rg), R, wc)
                    print("      gap %s  harm %s b20 %s" % ("/".join("%.2f" % (m["punch_db"] - m["low_db"]) for m, b in R), "/".join("%.1f" % m["harm_db"] for m, b in R), "/".join("%d" % m["bands20"] for m, b in R)))
