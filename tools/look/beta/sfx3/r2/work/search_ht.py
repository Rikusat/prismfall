# -*- coding: utf-8 -*-
"""当てられた（hit_taken）の余りの探し: H12 小（≥ −2.5）・W1 low（≥ −13）・W2 punch（≥ −11）・H7 (a) の谷（≥ 14）と並べた − 1 発（≤ +3）・W8 6 発/秒の谷（≥ 14）。
版 0 だけ・ファイルは変えない。"""
import copy
import itertools
import json
import os
import sys

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_render3 as R3  # noqa: E402
import xgear_sfx_weight as W  # noqa: E402
import xgear_sfx_judge3 as J3  # noqa: E402

S = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json"), encoding="utf-8"))
rows = {r["name"]: r for r in S["sounds"]}
FS = R3.FS
spec = rows["hit_taken"]
base = spec["cands"][spec["pick"]]


def run(c):
    y, info, acct = R3.finish3(spec, c, 0)
    z = J3.norm(y, FS)
    m = W.measure(z, FS, "hit_taken")
    dep, glu = J3.train_pairs([(y, (0.0, 0.0), [0.0] + [-3.0] * 63)], FS, 12.5)
    d6, g6 = J3.train_pairs([(y, (0.0, 0.0), [0.0])], FS, 6.0)
    return m, dep, glu, d6, g6, info


res = []
for harm, mids, plate, slam, blen in itertools.product([-11.5], [-5.0, -3.5, -2.0, -0.5], [-3.0, -4.5, -6.0], [2.0, 0.5], [280, 240]):
    c = copy.deepcopy(base)
    c["bus"]["harm_db"] = harm
    c["bus"]["len_ms"] = blen
    for L in c["layers"]:
        if L.get("syn") == "sub" and L.get("f0") in (190, 228, 266):
            L["gain_db"] = mids
        if L.get("syn") == "sub" and L.get("f0") == 58:
            L["gain_db"] = plate
        if L.get("src") == "room-door-slam":
            L["gain_db"] = slam
    m, dep, glu, d6, g6, info = run(c)
    mg = {"H12小": m["small_drop"] + 2.5, "W1low": m["low_db"] + 13.0, "W2punch": m["punch_db"] + 11.0, "H7谷": (dep - 14.0) / 4, "H7並べ": 3.0 - glu, "W8谷6": (d6 - 14.0) / 10}
    res.append((min(mg.values()), (harm, mids, plate, slam, blen), m, dep, glu, d6, mg))
res.sort(key=lambda r: -r[0])
cur = [r for r in res if r[1] == (-11.5, -5.0, -3.0, 2.0, 280)]
for r in res[:8] + cur:
    m = r[2]
    print("min %.2f | harm %s mids %s sub58 %s slam %s len %s | small %.2f low %.2f punch %.2f t20 %d low_t20 %d tail %.1f | H7 谷 %.1f 並べ %+.1f | 6/s 谷 %.1f | %s" % (
        r[0], *r[1], m["small_drop"], m["low_db"], m["punch_db"], m["t20_ms"], m["low_t20_ms"], m["tail_pct"], r[3], r[4], r[5], " ".join("%s %.2f" % kv for kv in r[6].items())))
