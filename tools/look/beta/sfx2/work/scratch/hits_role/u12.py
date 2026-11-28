from u4 import *
from u11 import mk11
def mk12(order=0, **k):
    c = mk11(**k)
    L = c["layers"]   # 0 tick,1 lows,2 m190,3 m270,4 sub58,5 plate,6 ring,7 crack
    if order == 1: L = [L[0], L[1], L[5], L[2], L[3], L[4], L[6], L[7]]
    if order == 2: L = [L[0], L[1], L[7], L[5], L[2], L[3], L[4], L[6]]
    if order == 3: L = [L[0], L[1], L[4], L[3], L[2], L[5], L[6], L[7]]
    if order == 4: L = [L[0], L[1], L[6], L[2], L[4], L[3], L[5], L[7]]
    c["layers"] = L
    return c
if __name__ == "__main__":
    for order in (0, 1, 2, 3, 4):
        for hg, sg in ((-2.5, -1.5), (-2.0, -1.0)):
            c = mk12(order=order, ho=(2.98, 3.37), hf=(190, 270), rg=-5, wet=-13, xg=-7, xd=150, tg=-8, drive=1.6, hg=hg, sg=sg, md=200, mlen=84, mfade=34, harm=-15, h2=0.06, clpf=450)
            R, wc = ev3(c)
            line("order%d hg%.1f" % (order, hg), R, wc)
            print("      gap %s b20 %s oct8k %s" % ("/".join("%.2f" % (m["punch_db"] - m["low_db"]) for m, b in R), "/".join("%d" % m["bands20"] for m, b in R), "/".join("%.0f|%.0f|%.0f" % (m["oct_db"][5], m["oct_db"][6], m["oct_db"][7]) for m, b in R)))
