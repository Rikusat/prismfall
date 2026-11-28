import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
for s in D["sounds"]:
    for k in sorted(s["cands"]):
        c = s["cands"][k]
        sh = shares(c)
        flag = any(x < (MIN_CORE if L.get("role") == "core" else MIN_SH) for L, x in zip(c["layers"], sh))
        print("%-18s %s%s %s %s" % (s["name"], k, "*" if k == s["pick"] else " ", "🔴" if flag else "  ", " ".join("%s %.0f%%" % (L["role"], 100 * x) for L, x in zip(c["layers"], sh))))
