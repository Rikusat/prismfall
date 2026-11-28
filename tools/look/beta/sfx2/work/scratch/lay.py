import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
allc = len(sys.argv) > 1
for s in D["sounds"]:
    for k in (sorted(s["cands"]) if allc else [s["pick"]]):
        c = s["cands"][k]
        rng = np.random.default_rng(17)
        parts = [R2.make_layer(L, 0, rng) for L in c["layers"]]
        n = max(o + len(y) for y, o in parts)
        tot = np.zeros(n)
        for y, o in parts:
            tot[o:o + len(y)] += y
        et = float(np.sum(tot ** 2))
        out = []
        for L, (y, o) in zip(c["layers"], parts):
            nm = L.get("src", "syn:" + L.get("syn", "?"))[:34]
            out.append("%s[%s] %.1f dB e=%.0f%%" % (L["role"], nm, L["gain_db"], 100 * float(np.sum(y ** 2)) / et))
        print("%-18s %s | %s | room %s | bus %s" % (s["name"], k, " ; ".join(out), json.dumps(c.get("room")), json.dumps(c.get("bus"))))
