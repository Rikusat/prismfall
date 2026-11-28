# -*- coding: utf-8 -*-
from hd3 import *
def score(R, wc, sc):
    hard = 0; bad = 0.0
    for m, b in R:
        hard += len(b) + len(m["cfail"])
        bad += max(0, 10.4 - m["bright_pct"]) * 1.0 + max(0, 110 - m["t20_ms"]) / 10 + max(0, m["t20_ms"] - 160) / 10 + max(0, m["low_t20_ms"] - 60) / 10
        bad += max(0, m["train_gain_lu"] - 1.9) * 6 + max(0, -18.1 - m["file_low_db"]) * 6 + max(0, -10.5 - m["punch_db"]) * 4 + max(0, m["rise_ms"] - 6) * 0.5
        bad += max(0, -2.7 - m["small_drop"]) * 5 + max(0, -21 - m["sub_db"]) * 2 + max(0, m["sub_pct"] - 52) * 0.3 + max(0, m["pure"] - 0.37) * 10 + max(0, m["sweep_oct"] - 0.25) * 4
        bad += max(0, abs(m["file_lufs"] + 23.5) - 0.7) * 5 + max(0, -15.7 - m["low_db"]) * 5 + max(0, m["harsh_pct"] - 40) * 0.3 + max(0, m["high_pct"] - 12) * 0.5 + max(0, -5.5 - m["harm_db"]) * 2
        bad += max(0, -18.5 - min(m["oct_db"][1:7])) * 1.0 + max(0, 20 - m["train_depth_db"])
    bad += max(0, wc - 0.76) * 25 + max(0, 0.93 - sc) * 30
    obj = -min(m["file_low_db"] for m, b in R)
    return (round(hard * 10 + bad, 3), round(obj, 3))
def mutate(p):
    keys = ["hg", "sg", "kg", "cg", "ag", "tg", "rg", "wet", "md", "mlen", "ho", "hf", "sf", "ahpf", "thpf", "td", "ad", "rd", "rf", "t60", "L", "drive", "harm", "order", "tsrc", "so", "cd", "khpf", "rhpf"]
    for _ in range(random.choice((1, 2, 2, 3))):
        k = random.choice(keys)
        if k in ("hg", "sg", "kg", "cg", "ag", "tg", "rg", "wet", "harm"): p[k] = round(p[k] + random.choice((-1.5, -1, -0.5, 0.5, 1, 1.5)), 1)
        elif k == "md": p[k] = random.choice((35, 45, 60, 80, 120, 200))
        elif k == "mlen": p["mlen"], p["mfade"] = random.choice(((56, 28), (62, 30), (66, 30), (60, 34), (70, 32)))
        elif k == "ho": p[k] = [round(max(0, x + random.uniform(-0.6, 0.6)), 2) for x in p[k]]
        elif k == "so": p[k] = round(max(0, p[k] + random.uniform(-0.6, 0.6)), 2)
        elif k == "hf": p[k] = random.choice(([190, 266], [186, 270], [196, 262], [200, 274], [190, 228, 266], [184, 232, 276]))
        elif k == "sf": p[k] = random.choice((62, 66, 72, 78))
        elif k in ("ahpf", "thpf"): p[k] = random.choice((800, 1200, 1600, 2000, 2500))
        elif k in ("td", "ad", "rd"): p[k] = random.choice((45, 60, 75, 90, 110, 130))
        elif k == "rf": p[k] = random.choice((1700, 2100, 2300, 2700, 3100))
        elif k == "t60": p[k] = random.choice((200, 260, 320, 400))
        elif k == "L": p[k] = random.choice((180, 186, 190, 194))
        elif k == "drive": p[k] = random.choice((0.0, 0.6, 1.0, 1.5))
        elif k == "order": p[k] = random.choice((0, 1, 2, 3))
        elif k == "tsrc": p[k] = random.choice((HATCH, LATCH, CRACK, PANEL))
        elif k == "cd": p[k] = random.choice((8, 12, 18))
        elif k == "khpf": p[k] = random.choice((350, 800, 1500, 2200))
        elif k == "rhpf": p[k] = random.choice((500, 1000, 1500, 2200))
    if len(p["ho"]) != len(p["hf"]): p["ho"] = [p["ho"][0]] * len(p["hf"])
    return p
if __name__ == "__main__":
    base = dict(hf=[190, 266], ho=[1.5, 1.5], hg=-3.0, sg=-1.5, sf=72, so=0.0, md=60, mlen=62, mfade=30, kg=-2, cg=-10, cd=12, ag=0, ahpf=2000, ad=90, tg=-3, thpf=2000, td=90, tsrc=HATCH, rg=-9, rf=2300, rd=110, wet=-9, t60=320, L=190, harm=-18, drive=0.6, order=0, khpf=1500, rhpf=1500)
    st = [dict(base), dict(base, rd=130, rg=-7, wet=-11), dict(base, hf=[190, 228, 266], ho=[1.5, 1.5, 1.5], hg=-4.5, tsrc=CRACK), dict(base, t60=400, wet=-7, rd=90), dict(base, sg=0, md=45)]
    search(S, mk, st, mutate, score, int(sys.argv[2]), seed=int(sys.argv[1]))
