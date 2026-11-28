import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
name, k = sys.argv[1], sys.argv[2]
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
s = [x for x in D["sounds"] if x["name"] == name][0]
cand = s["cands"][k]
y0 = run(s, cand, 0, verbose=False)[0]
for alt in sys.argv[3].split(","):
    cand["layers"][0]["var"] = [alt]
    y, m, res = run(s, cand, 1, verbose=False)
    bad = [r[0] for r in res if not r[1]]
    print("%-52s fails %d %s | low %.1f sub %.1f punch %.1f rise %.1f t20 %.0f lowt %.0f small %.1f bright %.1f | spec %.2f wave %.2f" % (alt, len(bad), bad, m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["low_t20_ms"], m["small_drop"], m["bright_pct"], J2.spec_corr(y0, y, FS), J2.wave_corr(y0, y)))
