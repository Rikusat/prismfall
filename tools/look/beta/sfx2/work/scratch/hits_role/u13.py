from u4 import *
from u12 import mk12
import random, json
def score(R, wc):
    bad = 0.0; hard = 0
    for i, (m, b) in enumerate(R):
        hard += len(b) + len(m["cfail"])
        bad += max(0, -12.70 - m["low_db"]) * 4 + max(0, -10.90 - m["punch_db"]) * 4 + max(0, m["rise_ms"] - 6.5) + max(0, 100 - m["t20_ms"]) / 10 + max(0, m["t20_ms"] - 240) / 10
        bad += max(0, -2.85 - m["small_drop"]) * 4 + max(0, -17.5 - m["sub_db"]) * 2 + max(0, -18.5 - m["oct_db"][6]) + max(0, -18.5 - m["oct_db"][5])
    bad += max(0, wc - 0.77) * 20
    v0 = R[0][0]
    return hard * 10 + bad, v0["file_punch_db"]
if __name__ == "__main__":
    random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
    base = dict(order=0, ho=(2.98, 3.37), hf=(190, 270), rg=-5, wet=-13, xg=-5, xd=150, tg=-8, drive=1.6, hg=-2.3, sg=-1.3, md=200, mlen=84, mfade=34, harm=-15, h2=0.06, clpf=450, cg=-10, kg=-14)
    best = None
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    for it in range(N):
        p = dict(base)
        if it > 0:
            src = dict(best[2]) if (best and random.random() < 0.6) else dict(base)
            p = src
            for _ in range(random.choice((1, 2, 3))):
                k = random.choice(["order", "ho", "hf", "rg", "wet", "xg", "tg", "hg", "sg", "md", "mlen", "cg", "drive", "kg"])
                if k == "order": p[k] = random.choice((0, 1, 2, 3, 4))
                elif k == "ho": p[k] = (round(random.uniform(2.2, 3.8), 2), round(random.uniform(2.4, 4.2), 2))
                elif k == "hf": p[k] = (random.choice((186, 190, 194, 198)), random.choice((262, 266, 270, 274)))
                elif k == "md": p[k] = random.choice((150, 200, 300))
                elif k == "mlen": p["mlen"], p["mfade"] = random.choice(((80, 30), (84, 34), (88, 36)))
                elif k == "drive": p[k] = random.choice((1.3, 1.6, 2.0))
                else: p[k] = round(p[k] + random.choice((-1, -0.5, 0.5, 1)), 1)
        try:
            R, wc = ev3(mk12(**p))
        except Exception as e:
            print("ERR", e); continue
        sc = score(R, wc)
        if best is None or sc < best[0:2]:
            best = (sc[0], sc[1], p)
            line("it%d sc %.2f" % (it, sc[0]), R, wc)
            print("   ", json.dumps(p))
