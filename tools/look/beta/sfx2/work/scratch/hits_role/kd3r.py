# -*- coding: utf-8 -*-
from kd3s import *
def score2(m, b, e, w2):
    s = score(m, b, e, w2)
    extra = max(0, 3.6 - m["bright_pct"]) * 6 + max(0, m["am"]["tpeak"] + 1.3) * 10 + max(0, m["am"]["audible_ms"] - 612) * 0.3 + max(0, -11.75 - m["low_db"]) * 10
    return (round(s[0] + extra, 3), s[1])
if __name__ == "__main__":
    random.seed(int(sys.argv[1]))
    base = {"kg": 4.5, "kf": [200, 280], "klen": 24, "kfade": 12, "jg": 2.0, "xg": -2.5, "ng": -5.5, "t0": 105, "ig": -11.5, "lf": [196, 276], "lg": -3.0, "md": 120, "mlen": 76, "mfade": 36, "la": 6.0, "sg": 2, "sd": 70, "wg": -15.0, "gg": -3.0, "wet": -9.5, "t60": 400, "L": 615, "harm": -5.5, "drive": 1.2}
    starts = [dict(base), dict(base, jg=4.0, gg=-1.0), dict(base, xg=0.0, gg=0.0), dict(base, jg=3.0, xg=-1.0, gg=-1.0, L=600)]
    best = None
    for it in range(int(sys.argv[2])):
        p = copy.deepcopy(starts[it]) if it < len(starts) else mutate(copy.deepcopy(best[1]))
        try:
            m, b, e, w2, y = ev(p)
        except Exception as ex:
            print("ERR", repr(ex)[:200]); continue
        s = score2(m, b, e, w2)
        if best is None or s < best[0]:
            best = (s, p)
            show("it%d sc %.2f" % (it, s[0]), m, b, e, w2)
            print("   ", json.dumps(p))
            print("    flow:", " ".join("%.0f" % v for v in e["flow"][:44]), "| aud %.0f lim %s" % (m["am"]["audible_ms"], ""))
