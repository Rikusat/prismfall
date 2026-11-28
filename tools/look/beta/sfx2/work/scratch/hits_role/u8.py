from u4 import *
from u7 import mk7
if __name__ == "__main__":
    for md in (200, 1000):
        for xg, xd, tg in ((-5, 110, -7), (-7, 150, -8)):
            for mlen, mfade in ((84, 34), (80, 30)):
                c = mk7(ho=(3.0, 3.4), rg=-5, wet=-13, xg=xg, xd=xd, tg=tg, drive=1.6, hg=-3, sg=-2, md=md, mlen=mlen, mfade=mfade)
                R, wc = ev3(c)
                line("md%d xg%d tg%d mlen%d" % (md, xg, tg, mlen), R, wc)
