# -*- coding: utf-8 -*-
"""ディフェンダーの余りの探し（H9・W10 3 つ・W1・H1・H13）。オペレーターは触らない。版 0 だけ。"""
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


def shape(spec, cand):
    y, info, acct = R3.finish3(spec, cand, 0)
    z = J3.norm(y, FS)
    m = W.measure(z, FS, spec["name"])
    m["low_hold"] = J3.low_hold_ms(z, FS)
    m["lc"] = J3.low_centroid(z, FS)
    m["rec_low"] = sum(a["low_e_pct"] for a in acct if a["kind"] == "rec")
    return m


op = shape(rows["shot_operator"], rows["shot_operator"]["cands"][rows["shot_operator"]["pick"]])
print("operator: sub %.2f low %.2f lc %.1f" % (op["sub_db"], op["low_db"], op["lc"]))
spec = rows["shot_defender"]
base = spec["cands"][spec["pick"]]
res = []
for armor, ssub, door, dshelf in itertools.product([-12, -11, -10], [-14, -13.5, -13], [-11, -10.5], [None, [90, 0.6]]):
    c = copy.deepcopy(base)
    for L in c["layers"]:
        if L.get("src") == "armor-plate-dropped-on-a-padded-mat":
            L["gain_db"] = armor
        if L.get("syn") == "sub" and L.get("f0") == 50:
            L["gain_db"] = ssub
        if L.get("src") == "room-door-slam":
            L["gain_db"] = door
    c["bus"].pop("low_shelf", None)
    if dshelf:
        c["bus"]["low_shelf"] = dshelf
    m = shape(spec, c)
    mg = {"H9": m["sub_db"] - op["sub_db"] - 1.0, "harm": m["harm_db"] + 7.0, "small": m["small_drop"] + 3.0, "sub%": (55.0 - m["sub_pct"]) / 3.0,
          "W1low": m["low_db"] + 13.0, "H1": (m["low_t20_ms"] - 200) / 100.0, "H13": (op["lc"] / max(m["lc"], 1) - 1.08) * 5}
    res.append((min(mg.values()), armor, ssub, door, dshelf, m, mg))
res.sort(key=lambda r: -r[0])
for r in res[:8] + [x for x in res if x[1] == -12 and x[2] == -14 and x[3] == -11 and x[4] is None]:
    m, mg = r[5], r[6]
    print("min %.2f | armor %s sub %s door %s shelf %s | sub %.2f sub%% %.1f harm %.2f small %.2f low %.2f low_t20 %d lc %.0f rec_low %.0f | %s" % (
        r[0], r[1], r[2], r[3], r[4], m["sub_db"], m["sub_pct"], m["harm_db"], m["small_drop"], m["low_db"], m["low_t20_ms"], m["lc"], m["rec_low"],
        " ".join("%s %.2f" % kv for kv in mg.items())))
