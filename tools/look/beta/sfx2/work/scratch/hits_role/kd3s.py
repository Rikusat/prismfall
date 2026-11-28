# -*- coding: utf-8 -*-
from kd3 import *
def mutate(p):
    keys = ["kg", "jg", "xg", "ng", "ig", "lg", "sg", "wg", "gg", "wet", "harm", "kf", "klen", "t0", "lf", "md", "mlen", "la", "sd", "t60", "drive", "L"]
    for _ in range(random.choice((1, 2, 2, 3))):
        k = random.choice(keys)
        if k in ("kg", "jg", "xg", "ng", "ig", "lg", "sg", "wg", "gg", "wet", "harm"): p[k] = round(p[k] + random.choice((-2, -1, -0.5, 0.5, 1, 2)), 1)
        elif k == "kf": p[k] = random.choice(([185, 250], [170, 255], [200, 280], [150, 230], [190], [160, 215, 270]))
        elif k == "klen": p["klen"], p["kfade"] = random.choice(((18, 9), (24, 12), (30, 14), (36, 16)))
        elif k == "t0": p[k] = random.choice((100, 105, 110, 115))
        elif k == "lf": p[k] = random.choice(([176, 222, 268], [190, 270], [184, 262], [196, 276], [172, 258]))
        elif k == "md": p[k] = random.choice((60, 90, 120, 200))
        elif k == "mlen": p["mlen"], p["mfade"] = random.choice(((76, 36), (86, 40), (96, 44), (110, 50)))
        elif k == "la": p[k] = random.choice((3.0, 6.0, 10.0))
        elif k == "sd": p[k] = random.choice((50, 70, 90, 120))
        elif k == "t60": p[k] = random.choice((400, 500, 600))
        elif k == "drive": p[k] = random.choice((0.6, 1.2, 1.8, 2.4))
        elif k == "L": p[k] = random.choice((590, 600, 615))
    return p
if __name__ == "__main__":
    random.seed(int(sys.argv[1]))
    base = dict(kg=3.0, kf=[185, 250], klen=24, kfade=12, jg=0.0, xg=-4.0, ng=-6.0, t0=105, ig=-8.0, lf=[190, 270], lg=-2.0, md=120, mlen=86, mfade=40, la=6.0, sg=1.0, sd=70, wg=-12.0, gg=-4.0, wet=-12.0, t60=500, L=600, harm=-4.0, drive=1.2)
    starts = [dict(base), dict(base, lf=[176, 222, 268], lg=-4), dict(base, kg=5, sg=2, drive=1.8), dict(base, kf=[170, 255], klen=30, kfade=14, sg=2, ig=-10)]
    best = None
    for it in range(int(sys.argv[2])):
        p = copy.deepcopy(starts[it]) if it < len(starts) else mutate(copy.deepcopy(best[1]))
        try:
            m, b, e, w2, y = ev(p)
        except Exception as ex:
            print("ERR", repr(ex)[:200]); continue
        s = score(m, b, e, w2)
        if best is None or s < best[0]:
            best = (s, p)
            show("it%d sc %.2f" % (it, s[0]), m, b, e, w2)
            print("   ", json.dumps(p))
