import sys, os, json, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
s = [x for x in D["sounds"] if x["name"] == "shot_spin_assault"][0]
c0 = s["cands"]["A"]
print(json.dumps(c0, ensure_ascii=False))
for f0, f1, dg in ((82, 185, 0), (86, 196, 0), (90, 205, 0), (90, 205, -1.0), (95, 215, 0)):
    c = copy.deepcopy(c0)
    c["layers"][1]["f0"], c["layers"][1]["f1"] = f0, f1
    c["layers"][1]["gain_db"] += dg
    print(f0, f1, dg, ["%.0f%%" % (100 * x) for x in shares(c)])
    run(s, c, 0)
