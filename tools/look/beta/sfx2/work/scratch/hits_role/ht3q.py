# -*- coding: utf-8 -*-
from ht3r import *
def score3(R, wc, sc):
    s = score2(R, wc, sc)
    return (round(s[0] + (10 if wc > 0.775 else 0), 3), s[1])
HF3 = ([186, 222, 258], [190, 228, 266], [180, 216, 252], [196, 232, 268], [184, 226, 262], [176, 214, 256])
def mutate3(p):
    if random.random() < 0.3:
        k = random.choice(["vst", "order", "hf", "so", "ho"])
        if k == "vst": p["vst"] = random.choice((1.0, 1.5, 2.0))
        elif k == "order": p["order"] = random.choice((0, 1, 2, 3))
        elif k == "hf": p["hf"] = list(random.choice(HF3))
        elif k == "so": p["so"] = round(random.uniform(1.0, 3.0), 2)
        elif k == "ho": p["ho"] = [round(p["so"] + random.uniform(0.5, 2.5), 2) for _ in p["hf"]]
        if len(p["ho"]) != len(p["hf"]): p["ho"] = [p["ho"][0]] * len(p["hf"])
        return p
    q = mutate(p)
    if len(q["hf"]) != 3: q["hf"] = list(random.choice(HF3)); q["ho"] = [q["ho"][0]] * 3
    return q
if __name__ == "__main__":
    b = {"sg": 0, "sf": 58, "so": 1.83, "hf": [186, 222, 258], "ho": [3.3, 3.3, 3.3], "hg": -5.5, "md": 55, "mlen": 64, "mfade": 28, "dg": -5.7, "dp": 8, "dd": 22, "dlpf": 600, "pg": -7.5, "pp": 3, "cg": -11.8, "kg": -7.2, "khpf": 600, "xg": 1, "xhpf": 900, "xd": 80, "lg": -5, "lhpf": 2000, "ld": 110, "wet": -8, "t60": 320, "rhpf": 350, "L": 236, "harm": -11.5, "drive": 1.0, "order": 0, "vst": 1.5}
    st = [dict(b), dict(b, order=1), dict(b, order=2), dict(b, hf=[190, 228, 266], hg=-5.0), dict(b, hg=-4.5, sg=-1), dict(b, hf=[180, 216, 252], order=3)]
    search(S, mk, st, mutate3, score3, int(sys.argv[2]), seed=int(sys.argv[1]))
