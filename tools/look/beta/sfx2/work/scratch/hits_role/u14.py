from u4 import *
from u12 import mk12
import random, json
def score(R, wc):
    bad = 0.0; hard = 0
    for i, (m, b) in enumerate(R):
        hard += len(b) + len(m["cfail"])
        bad += max(0, -12.68 - m["low_db"]) * 6 + max(0, -10.85 - m["punch_db"]) * 6 + max(0, m["rise_ms"] - 6.0) + max(0, 100 - m["t20_ms"]) / 10 + max(0, m["t20_ms"] - 240) / 10
        bad += max(0, -2.75 - m["small_drop"]) * 6 + max(0, -17.3 - m["sub_db"]) * 2 + max(0, -18.5 - m["oct_db"][6]) + max(0, -18.5 - m["oct_db"][5]) + max(0, abs(m["file_lufs"] + 16.5) - 0.3) * 3
    bad += max(0, wc - 0.77) * 20
    obj = R[0][0]["file_punch_db"] * 0.6 + max(m["file_punch_db"] for m, b in R) * 0.4
    return round(hard * 10 + bad, 3), round(obj, 3)
if __name__ == "__main__":
    random.seed(int(sys.argv[1]))
    starts = [
        {"order": 0, "ho": [2.53, 2.97], "hf": [190, 270], "rg": -4, "wet": -16, "xg": -5, "xd": 150, "tg": -9, "drive": 1.3, "hg": -3.3, "sg": -1.3, "md": 150, "mlen": 84, "mfade": 34, "harm": -15, "h2": 0.06, "clpf": 450, "cg": -10.5, "kg": -12.5},
        {"order": 0, "ho": [2.98, 3.37], "hf": [190, 270], "rg": -4, "wet": -15, "xg": -5, "xd": 150, "tg": -9, "drive": 1.6, "hg": -3.8, "sg": -1.3, "md": 150, "mlen": 84, "mfade": 34, "harm": -15, "h2": 0.06, "clpf": 450, "cg": -10.5, "kg": -13}]
    best = None
    for it in range(int(sys.argv[2])):
        if it < len(starts): p = dict(starts[it])
        else:
            p = dict(best[2])
            for _ in range(random.choice((1, 1, 2, 3))):
                k = random.choice(["ho", "hf", "rg", "wet", "xg", "tg", "hg", "sg", "md", "mlen", "cg", "drive", "kg", "harm"])
                if k == "ho": p[k] = [round(p[k][0] + random.uniform(-0.4, 0.4), 2), round(p[k][1] + random.uniform(-0.4, 0.4), 2)]
                elif k == "hf": p[k] = [p[k][0] + random.choice((-4, -2, 2, 4)), p[k][1] + random.choice((-4, -2, 2, 4))]
                elif k == "md": p[k] = random.choice((120, 150, 200, 300, 500))
                elif k == "mlen": p["mlen"], p["mfade"] = random.choice(((80, 30), (84, 34), (88, 36), (82, 36), (86, 30)))
                elif k == "drive": p[k] = random.choice((1.0, 1.3, 1.6, 2.0))
                else: p[k] = round(p[k] + random.choice((-1, -0.5, -0.3, 0.3, 0.5, 1)), 1)
        try:
            R, wc = ev3(mk12(**p))
        except Exception as e:
            print("ERR", e); continue
        sc = score(R, wc)
        if best is None or sc < best[0:2]:
            best = (sc[0], sc[1], p)
            line("it%d sc %.2f obj %.2f" % (it, sc[0], sc[1]), R, wc)
            print("   ", json.dumps(p))
