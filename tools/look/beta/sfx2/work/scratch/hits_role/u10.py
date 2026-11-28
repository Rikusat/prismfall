from u4 import *
from u7 import mk7
if __name__ == "__main__":
    for hf in ((188, 288), (182, 278), (190, 270), (176, 276)):
        for md in (200, 1000):
            # 山をそろえる: sub の山 4.3 ms に各モードの最初の山（1/(4f)）を合わせる
            ho = tuple(round(4.3 - 250.0 / f, 2) for f in hf)
            c = mk7(ho=ho, hf=hf, rg=-5, wet=-13, xg=-7, xd=150, tg=-8, drive=1.6, hg=-3, sg=-2, md=md, mlen=84, mfade=34)
            R, wc = ev3(c)
            line("hf%s md%d ho%s" % (hf, md, ho), R, wc)
            print("      gap %s" % "/".join("%.2f" % (m["punch_db"] - m["low_db"]) for m, b in R))
