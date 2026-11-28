import sys, os, json, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
s = [x for x in D["sounds"] if x["name"] == "shot_operator"][0]
c0 = json.load(open(os.path.join(HERE, "tuned_shot_operator.json"), encoding="utf-8"))["A"]
print([(L.get("src", L.get("syn"))[:12], L["gain_db"], L.get("decay_ms"), L.get("hold_ms")) for L in c0["layers"]], c0["room"], c0["bus"])
def show(c, tag):
    tot, ms = evalc(s, c, None, (0, 1, 2))
    print("==", tag, "cost %.1f" % tot, " ".join("%.0f%%" % (100 * x) for x in shares(c)))
    for v, (m, M) in enumerate(ms):
        weak = sorted(M.items(), key=lambda kv: kv[1])[:3]
        print("   v%d low %.1f(file %.1f) sub %.1f punch %.1f rise %.1f t20 %.0f lowt %.0f pure %.2f bright %.1f harm %.1f small %.1f sub%% %.0f sw %.2f | %s" % (v, m["low_db"], m["low_db"] + m["file_lufs"] + 20, m["sub_db"], m["punch_db"], m["rise_ms"], m["t20_ms"], m["low_t20_ms"], m["pure"], m["bright_pct"], m["harm_db"], m["small_drop"], m["sub_pct"], m["sweep_oct"], " ".join("%s %.1f" % kv for kv in weak)))
show(c0, "now")
best = None
for (cg, hold, cdec, sg, sdec, kg, ag, adec, rg, harm) in [(-9.5, 20, 80, -14.8, 58, -26, -14, 90, -22, -7), (-9.5, 15, 75, -14.5, 58, -26, -14.5, 100, -21, -7), (-10, 15, 80, -14.5, 60, -25, -14, 100, -21, -6), (-9.5, 15, 70, -14.2, 60, -27, -14, 105, -20, -6), (-9.0, 15, 70, -14.2, 62, -27, -14, 105, -20, -6)]:
    c = copy.deepcopy(c0); L = c["layers"]
    L[0]["gain_db"], L[0]["hold_ms"], L[0]["decay_ms"] = cg, hold, cdec
    L[1]["gain_db"], L[1]["decay_ms"], L[2]["gain_db"], L[2]["decay_ms"], L[3]["gain_db"], L[3]["decay_ms"], L[4]["gain_db"] = sg, sdec, kg, sdec, ag, adec, rg
    c["bus"]["harm_db"] = harm
    show(c, str((cg, hold, cdec, sg, sdec, kg, ag, adec, rg, harm)))
    t = evalc(s, c, None, (0, 1, 2))[0]
    if best is None or t < best[0]:
        best = (t, c)
T = json.load(open(os.path.join(HERE, "tuned_shot_operator.json"), encoding="utf-8"))
T["A"] = best[1]
json.dump(T, open(os.path.join(HERE, "tuned_shot_operator.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved best", best[0])
