from lab import run
import hq, copy
from k5 import *
def mk2(g2=-2, o2=(16, 22), a2=6.0, hd=38, hg=-3, sg=1, so=1.0, sa=2.0, **k):
    c = tA5(harm=-9, drive=1.0, cg=-7, tg=-5, hf=(196, 268), ho=(1.0, 2.2), hd=hd, hg=hg, sg=sg, **k)
    for f, o in zip((232, 214), o2):
        c["layers"].insert(4, {"role": "body", "syn": "sub", "f0": f, "decay_ms": hd, "len_ms": 230, "h2": 0.15, "attack_ms": a2, "off_ms": o, "gain_db": hg + g2})
    for L in c["layers"]:
        if L.get("syn") == "sub" and L["f0"] < 100:
            L["off_ms"] = so; L["attack_ms"] = sa
    return c
if __name__ == "__main__":
    for g2, o2, a2, hd, so, sa in ((-2, (16, 22), 6, 38, 1, 2), (0, (16, 22), 6, 38, 1, 2), (0, (14, 26), 8, 34, 1, 2), (0, (14, 26), 8, 34, 10, 8), (1, (12, 24), 8, 34, 10, 8)):
        c = mk2(g2, o2, a2, hd, so=so, sa=sa)
        s2 = copy.deepcopy(S); s2["cands"] = {"A": c}
        y, m, b = hq.ev(s2, "A", 0, show=False)
        print(g2, o2, a2, hd, so, sa, "low %.1f sub %.1f pun %.1f rise %.1f t20 %.0f F low %.1f pun %.1f gap %.1f fails %d %s" % (m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["file_low_db"], m["file_punch_db"], m["punch_db"] - m["low_db"], len(b), [x[0] for x in b]))
