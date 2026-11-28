import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opt import *
def auto_knobs(cand, room=True):
    K = []
    for i, L in enumerate(cand["layers"]):
        gr = L.get("_gr", [-40, 4])
        K.append((["layers", i, "gain_db"], 1.5, gr[0], gr[1]))
        if "decay_ms" in L:
            dr = L.get("_dr", [8, 400])
            K.append((["layers", i, "decay_ms"], max(3, round(L["decay_ms"] * 0.15)), dr[0], dr[1]))
    if room and cand.get("room"):
        K.append((["room", "wet_db"], 1.5, -24, -6))
        tr = cand["room"].get("_tr", [60, 400])
        K.append((["room", "t60_ms"], 20, tr[0], tr[1]))
    if cand.get("bus", {}).get("harm_db") is not None:
        K.append((["bus", "harm_db"], 1.5, -20, -3))
    if cand.get("bus") is not None:
        cand["bus"].setdefault("drive", 0)
        K.append((["bus", "drive"], [0, 0.4, 0.8]))
    return K
def bright_extra(lo, hi):
    def f(m):
        b = m["bright_pct"]
        return 0.3 * max(0.0, lo - b) ** 2 + 0.3 * max(0.0, b - hi) ** 2
    return f
if __name__ == "__main__":
    name, keys, lo, hi = sys.argv[1], sys.argv[2].split(","), float(sys.argv[3]), float(sys.argv[4])
    rounds = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    D = json.load(open(os.path.join(ROOT, "data/audio/specs2_parts/shots.json"), encoding="utf-8"))
    s = [x for x in D["sounds"] if x["name"] == name][0]
    if "--base" in sys.argv:
        import mk
        s = [x for x in mk.S if x["name"] == name][0]
    out = {}
    _tp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tuned_%s.json" % name)
    if os.path.isfile(_tp):
        _T = json.load(open(_tp, encoding="utf-8"))
        for k in keys:
            if k in _T:
                s["cands"][k] = _T[k]
    for k in keys:
        print("==", name, k)
        show(s, s["cands"][k])
        ex = bright_extra(lo, hi)
        if name.startswith("shot_spin"):
            ex = (lambda b: (lambda m: b(m) + 3.0 * max(0.0, m["sweep_oct"] + 0.2)))(bright_extra(lo, hi))
        B = s["cands"][k].get("bus") or {}
        if B.get("drive", 0) > 0.8:
            B["drive"] = 0.8
        if B.get("harm_db") is not None and B["harm_db"] > -3:
            B["harm_db"] = -3.0
        lift(s["cands"][k])
        c2, best = tune(s, s["cands"][k], auto_knobs(s["cands"][k]), ex, rounds=rounds)
        print("   層の割合（K 重み）:", " ".join("%s %.0f%%" % (L["role"], 100 * x) for L, x in zip(c2["layers"], shares(c2))))
        show(s, c2)
        run(s, c2, 0, tag=k)
        out[k] = c2
        print(json.dumps({"layers": [{kk: L[kk] for kk in ("gain_db", "decay_ms") if kk in L} for L in c2["layers"]], "room": c2.get("room"), "bus": c2.get("bus")}, ensure_ascii=False))
    tp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tuned_%s.json" % name)
    T = json.load(open(tp, encoding="utf-8")) if os.path.isfile(tp) else {}
    T.update(out)
    json.dump(T, open(tp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
