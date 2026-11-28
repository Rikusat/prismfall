import sys, os, json, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
HERE = os.path.dirname(os.path.abspath(__file__))
name, k = sys.argv[1], sys.argv[2]
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
s = [x for x in D["sounds"] if x["name"] == name][0]
tp = os.path.join(HERE, "tuned_%s.json" % name)
T = json.load(open(tp, encoding="utf-8")); c0 = T[k]
nv = 3 if int(s.get("variants", 1)) >= 3 else 1
print([(L.get("src", L.get("syn"))[:10], L["gain_db"], L.get("decay_ms")) for L in c0["layers"]], c0.get("room"), c0.get("bus"))
def show(c, tag):
    tot, ms = evalc(s, c, None, tuple(range(nv)))
    print("==", tag, "cost %.1f" % tot, " ".join("%.0f%%" % (100 * x) for x in shares(c)))
    for v, (m, M) in enumerate(ms):
        weak = sorted(M.items(), key=lambda kv: kv[1])[:3]
        print("   v%d low %.1f(file %.1f) sub %.1f punch %.1f rise %.1f t20 %.0f lowt %.0f pure %.2f bright %.1f harm %.1f small %.1f sub%% %.0f sw %.2f flat %.3f tail %.1f | %s" % (v, m["low_db"], m["low_db"] + m["file_lufs"] + 20, m["sub_db"], m.get("punch_db", 0), m.get("rise_ms", 0), m["t20_ms"], m["low_t20_ms"], m["pure"], m["bright_pct"], m["harm_db"], m["small_drop"], m["sub_pct"], m["sweep_oct"], m["flat"], m["tail_pct"], " ".join("%s %.1f" % kv for kv in weak)))
    return tot
best = (show(c0, "now"), c0)
# 引数: "層:鍵=値,層:鍵=値;…"（層 = 番号・room・bus）
for spec_ in sys.argv[3].split(";"):
    c = copy.deepcopy(c0)
    for it in spec_.split(","):
        tgt, kv = it.split(":"); kk, vv = kv.split("=")
        o = c["layers"][int(tgt)] if tgt.isdigit() else c[tgt]
        if vv.startswith("+") or (vv.startswith("-") and kk == "gain_db" and vv.endswith("d")):
            pass
        if vv.endswith("d"):
            o[kk] = round(o[kk] + float(vv[:-1]), 2)
        else:
            o[kk] = json.loads(vv)
    t = show(c, spec_)
    if t < best[0]:
        best = (t, c)
if "--save" in sys.argv:
    T[k] = best[1]
    json.dump(T, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("saved", best[0])
