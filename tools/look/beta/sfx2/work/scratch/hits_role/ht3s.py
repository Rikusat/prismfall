# -*- coding: utf-8 -*-
from ht3 import *
def score(R, wc, sc):
    hard = 0; bad = 0.0
    for m, b in R:
        hard += len(b) + len(m["cfail"])
        bad += max(0, 5.4 - m["bright_pct"]) * 2.0 + max(0, 100 - m["t20_ms"]) / 10 + max(0, m["t20_ms"] - 240) / 10
        bad += max(0, m["train_gain_lu"] - 1.4) * 8 + max(0, m["file_punch_db"] + 6.45) * 10 + max(0, -10.8 - m["punch_db"]) * 6
        bad += max(0, m["file_low_db"] + 8.95) * 10 + max(0, -12.9 - m["low_db"]) * 10 + max(0, m["file_lufs"] + 16.18) * 10 + max(0, -16.6 - m["file_lufs"]) * 5
        bad += max(0, m["rise_ms"] - 6) * 0.5 + max(0, -2.75 - m["small_drop"]) * 5 + max(0, -17.5 - m["sub_db"]) * 2 + max(0, m["sub_pct"] - 51) * 0.5 + max(0, -5.5 - m["harm_db"]) * 2
        bad += max(0, -18.5 - min(m["oct_db"][0:7])) * 1.0 + max(0, 20 - m["train_depth_db"]) + max(0, m["harsh_pct"] - 40) * 0.3 + max(0, m["am"]["tpeak"] + 1.15) * 10
    bad += max(0, wc - 0.76) * 25 + max(0, 0.93 - sc) * 30
    obj = max(abs(m["file_punch_db"] + 6.6) for m, b in R) + max(abs(m["file_low_db"] + 9.07) for m, b in R)
    return (round(hard * 10 + bad, 3), round(obj, 3))
def mutate(p):
    keys = ["sg", "hg", "dg", "pg", "cg", "kg", "xg", "lg", "wet", "harm", "sf", "so", "ho", "hf", "md", "mlen", "dp", "pp", "dd", "khpf", "xhpf", "lhpf", "xd", "ld", "t60", "L", "drive", "order", "dlpf", "rhpf"]
    for _ in range(random.choice((1, 2, 2, 3))):
        k = random.choice(keys)
        if k in ("sg", "hg", "dg", "pg", "cg", "kg", "xg", "lg", "wet", "harm"): p[k] = round(p[k] + random.choice((-1.5, -1, -0.5, -0.3, 0.3, 0.5, 1, 1.5)), 1)
        elif k == "sf": p[k] = random.choice((56, 58, 60, 62, 66))
        elif k == "so": p[k] = round(max(0, p[k] + random.uniform(-0.6, 0.6)), 2)
        elif k == "ho": p[k] = [round(max(0, x + random.uniform(-0.6, 0.6)), 2) for x in p[k]]
        elif k == "hf": p[k] = random.choice(([215], [205], [228], [240], [200, 262], [186, 250]))
        elif k == "md": p[k] = random.choice((40, 55, 70, 100, 150))
        elif k == "mlen": p["mlen"], p["mfade"] = random.choice(((64, 28), (70, 30), (76, 32), (82, 34), (90, 36)))
        elif k == "dp": p[k] = random.choice((5, 7, 8, 10))
        elif k == "pp": p[k] = random.choice((0, 3, 5))
        elif k == "dd": p[k] = random.choice((22, 30, 40))
        elif k in ("xhpf", "lhpf"): p[k] = random.choice((900, 1200, 1500, 2000))
        elif k == "khpf": p[k] = random.choice((300, 600, 1200))
        elif k in ("xd", "ld"): p[k] = random.choice((40, 60, 80, 110))
        elif k == "t60": p[k] = random.choice((160, 200, 260, 320))
        elif k == "L": p[k] = random.choice((224, 230, 236))
        elif k == "drive": p[k] = random.choice((0.6, 1.0, 1.5))
        elif k == "order": p[k] = random.choice((0, 1, 2, 3))
        elif k == "dlpf": p[k] = random.choice((450, 600, 900))
        elif k == "rhpf": p[k] = random.choice((350, 600, 1000))
    if len(p["ho"]) != len(p["hf"]): p["ho"] = [p["ho"][0]] * len(p["hf"])
    return p
if __name__ == "__main__":
    base = dict(sg=-3.0, sf=60, so=2.0, hf=[215], ho=[5.0], hg=0.0, md=70, mlen=70, mfade=30, dg=-6.0, dp=8, dd=30, dlpf=600, pg=-8.0, pp=3, cg=-10.0, kg=-8.0, khpf=600, xg=2.0, xhpf=1500, xd=60, lg=-4.0, lhpf=1200, ld=50, wet=-8.0, t60=200, rhpf=350, L=232, harm=-12.0, drive=1.0, order=0)
    st = [dict(base, sg=-1, hg=-1, xg=0, lg=-6, wet=-7, t60=260), dict(base, sg=-1.5, hf=[200, 262], ho=[5.0, 5.4], hg=-4.0, xg=0, lg=-6, wet=-7, t60=260), dict(base, sg=-2, dg=-3, wet=-6, xg=0, lg=-6, t60=320), dict(base, sg=0, hg=-2, xg=1, lg=-5, wet=-8, t60=260, xd=110)]
    search(S, mk, st, mutate, score, int(sys.argv[2]), seed=int(sys.argv[1]))
