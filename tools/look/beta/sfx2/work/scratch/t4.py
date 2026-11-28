import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
name, keys = sys.argv[1], sys.argv[2].split(",")
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
s = [x for x in D["sounds"] if x["name"] == name][0]
T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tuned_%s.json" % name), encoding="utf-8")) if len(sys.argv) > 3 else {}
for k in keys:
    print("==", k)
    variants(s, T.get(k, s["cands"][k]))
