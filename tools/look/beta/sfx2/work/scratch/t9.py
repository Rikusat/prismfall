import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
for name in sys.argv[1].split(","):
    s = [x for x in D["sounds"] if x["name"] == name][0]
    k = s["pick"]
    T = json.load(open(os.path.join(HERE, "tuned_%s.json" % name), encoding="utf-8"))
    c = T[k]
    nv = 3 if int(s.get("variants", 1)) >= 3 else 1
    tot, ms = evalc(s, c, None, tuple(range(nv)))
    print("==", name, k, "cost %.2f" % tot, "層:", " ".join("%s %.0f%%" % (L["role"], 100 * x) for L, x in zip(c["layers"], shares(c))))
    for v, (m, M) in enumerate(ms):
        weak = sorted(M.items(), key=lambda kv: kv[1])[:4]
        print("   v%d low %.1f(file %.1f) sub %.1f punch %.1f t20 %.0f lowt %.0f pure %.2f flat %.3f tail%% %.1f bright %.1f harm %.1f small %.1f welch_hi %s | 弱い %s" % (
            v, m["low_db"], m["low_db"] + m["file_lufs"] + 20, m["sub_db"], m.get("punch_db", 0), m["t20_ms"], m["low_t20_ms"], m["pure"], m["flat"], m["tail_pct"], m["bright_pct"], m["harm_db"], m["small_drop"], ("%.1f" % m["welch_hi"]) if "welch_hi" in m else "—",
            " ".join("%s %.1f" % kv for kv in weak)))
