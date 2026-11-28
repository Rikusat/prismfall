# -*- coding: utf-8 -*-
"""W7（インパクトの頭 ≥ 当てられた + 2）と当てられたの H12・W2・W5 の余りの探し。版 0 だけ。段 = 形 + 目標 + 20（真の最大の削りは別に出す）。"""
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


def stage(spec, cand):
    y, info, acct = R3.finish3(spec, cand, 0)
    m = W.measure(y, FS, spec["name"])          # 段（ファイルのまま）
    z = J3.norm(y, FS)
    s = W.measure(z, FS, spec["name"])          # 形
    return m, s


ht, im = rows["hit_taken"], rows["impact"]
res = []
for drive, core_g in itertools.product([-16.25, -16.6], [(1.8, -15.5), (2.4, -15.5), (3.0, -15.5), (2.4, -16.0)]):
    c1 = copy.deepcopy(ht["cands"][ht["pick"]])
    sp1 = dict(ht, target_lufs=drive)
    c2 = copy.deepcopy(im["cands"][im["pick"]])
    c2["bus"]["drive"] = core_g[0]
    sp2 = dict(im, target_lufs=core_g[1])
    m1, s1 = stage(sp1, c1)
    m2, s2 = stage(sp2, c2)
    mg = {"W7punch": m2["punch_db"] - m1["punch_db"] - 2.0, "W7low": m2["low_db"] - m1["low_db"] - 2.0, "ht_small": s1["small_drop"] + 2.5,
          "ht_W2": s1["punch_db"] + 11.0, "ht_W5": m1["low_db"] - (-14.6 + 3), "im_small": s2["small_drop"] + 2.5, "H6": -4.7 - m1["punch_db"]}
    res.append((min(mg.values()), drive, core_g, m1, s1, m2, s2, mg))
res.sort(key=lambda r: -r[0])
for r in res:
    print("min %.2f | ht target %s impact (drive, target) %s | ht 段 punch %.2f low %.2f 形 punch %.2f small %.2f rise %.1f | im 段 punch %.2f low %.2f small %.2f | %s" % (
        r[0], r[1], r[2], r[3]["punch_db"], r[3]["low_db"], r[4]["punch_db"], r[4]["small_drop"], r[4]["rise_ms"], r[5]["punch_db"], r[5]["low_db"], r[6]["small_drop"],
        " ".join("%s %.2f" % kv for kv in r[7].items())))
