# -*- coding: utf-8 -*-
"""scratch: stage-1 criteria (C1-C5, C9, C10, C8) on energy-group candidates. Reads only."""
import sys, os, json, argparse
import numpy as np
ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_analyze as A
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")
NAMES = "beam_repair beam_stun scan drone scope_in barrier_on road fly_up cloak_on ray_warn recovery_field mirage".split()
ap = argparse.ArgumentParser()
ap.add_argument("--part", default=os.path.join(ROOT, "data", "audio", "specs2_parts", "energy.json"))
ap.add_argument("--mode", default="cands")   # cands / dir / stage1
ap.add_argument("--dir", default="")
ap.add_argument("--only", default="")
ap.add_argument("--c8", action="store_true")
ap.add_argument("--json", default="")
a = ap.parse_args()
S1 = {s["name"]: s for s in json.load(open(A.SPECS, encoding="utf-8"))["sounds"]}
look_d, look_m = A.load_reflook()
only = set(x for x in a.only.split(",") if x)
part = json.load(open(a.part, encoding="utf-8")) if os.path.isfile(a.part) else {"sounds": []}
P = {s["name"]: s for s in part["sounds"]}
items = []
if a.mode == "stage1":
    for n in NAMES:
        items.append((n, n, os.path.join(ROOT, "assets", "audio", "cc", "new", n + ".wav"), None))
elif a.mode == "dir":
    for n in NAMES:
        if n in P:
            items.append((n, n, os.path.join(a.dir, n + ".wav"), P[n]))
else:
    for n in NAMES:
        if n in P:
            for k in sorted(P[n]["cands"]):
                items.append((n, n + "__" + k, os.path.join(ROOT, "assets", "audio", "cc", "cand2", "%s__%s.wav" % (n, k)), P[n]))
Y, M = {}, {}
OUTJ = {"rows": {}, "c8": []}
tot = 0
for n, tag, p, ps in items:
    if only and n not in only:
        continue
    if not os.path.isfile(p):
        print("missing", p); continue
    y, fs = A.load(p)
    m = A.metrics(y, fs)
    s = dict(S1[n])
    if ps:
        s["target_lufs"] = ps["target_lufs"]
    lk = look_d["looks"].get(look_m.get(n)) if look_m.get(n) else None
    F = A.judge(n, s, m, lk)
    bad = ["%s: %s" % (c, "; ".join(v)) for c, v in F.items() if v]
    tot += len(bad)
    Y[tag] = (y, fs); M[tag] = m
    OUTJ["rows"][tag] = {"m": {k: v for k, v in m.items() if not isinstance(v, (list, dict))}, "bad": bad}
    print("%-18s %s len %4.0f att %3.0f pk %4.0f sus %2.0f%% lufs %.1f tp %.1f lo/mid/h/hi %2.0f/%2.0f/%2.0f/%2.0f cen %4.0f flat %.2f look=%s | %s" % (
        tag, s.get("lang", "none")[:3], m["audible_ms"], m["attack_ms"], m["peak_ms"], 100 * m["sustain"], m["lufs"], m["tpeak"],
        100 * m["lo"], 100 * m["mid"], 100 * m["harsh"], 100 * m["hi"], m["centroid"], m["flat"], look_m.get(n), " ／ ".join(bad) or "ok"))
print("C fails:", tot)
if a.c8:
    # C8 inside group sets (+ stage-1 wavs of other members as proxy)
    SETS = {"技": ["rush", "armor_break", "impact", "wall_push", "canopy", "anchor_field", "beam_repair", "beam_stun", "recovery_field", "scan", "drone", "ray_warn", "decoy_out", "jam_pulse", "mirage"],
            "右": ["scope_in", "barrier_on", "road", "fly_up", "cloak_on"]}
    tags = {}
    for tag in Y:
        tags.setdefault(tag.split("__")[0], []).append(tag)
    for sn, ns in SETS.items():
        ent = []
        for n in ns:
            if n in tags:
                ent += [(n, t, Y[t], M[t]["audible_ms"]) for t in tags[n]]
            else:
                p = os.path.join(ROOT, "assets", "audio", "cc", "new", n + ".wav")
                y, fs = A.load(p)
                ent.append((n, n + "(s1)", (y, fs), A.metrics(y, fs)["audible_ms"]))
        MP = {t: A.mel_profile(*yy) for _, t, yy, _ in ent}
        EV = {t: A.env600(*yy) for _, t, yy, _ in ent}
        rows = []
        for i in range(len(ent)):
            for j in range(i + 1, len(ent)):
                if ent[i][0] == ent[j][0]:
                    continue
                if ent[i][1].endswith("(s1)") and ent[j][1].endswith("(s1)"):
                    continue
                rs = float(np.corrcoef(MP[ent[i][1]], MP[ent[j][1]])[0, 1]); re_ = float(np.corrcoef(EV[ent[i][1]], EV[ent[j][1]])[0, 1])
                dr = max(ent[i][3], ent[j][3]) / max(1e-6, min(ent[i][3], ent[j][3]))
                rows.append((rs + re_, ent[i][1], ent[j][1], rs, re_, dr, rs >= 0.95 and re_ >= 0.90 and dr <= 1.25))
        rows.sort(reverse=True)
        OUTJ["c8"] += [{"set": sn, "a": r[1], "b": r[2], "r_spec": r[3], "r_env": r[4], "ratio": r[5], "close": bool(r[6])} for r in rows]
        print("C8 %s: 近すぎる組 %d" % (sn, sum(1 for r in rows if r[6])))
        for r in rows[:10]:
            print("   %s ↔ %s r_spec %.2f r_env %.2f 長さ比 %.2f %s" % (r[1], r[2], r[3], r[4], r[5], "🔴" if r[6] else ""))
        for r in rows:
            if r[6] and r not in rows[:10]:
                print("   %s ↔ %s r_spec %.2f r_env %.2f 長さ比 %.2f 🔴" % (r[1], r[2], r[3], r[4], r[5]))

if a.json:
    json.dump(OUTJ, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
