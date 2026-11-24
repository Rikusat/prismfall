# -*- coding: utf-8 -*-
"""中央の外の内訳（盤面の中心からの距離の帯）と、ジャマーが中央の外で 60 m・90 m の内に敵を持つ割合（射程を伸ばした場合の目安）。
   on3 + on4。py -3 -X utf8 analyze_pos2.py"""
import io
import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
RN = "ADSOJ"


def load(n):
    rows = [json.loads(l) for l in io.open(os.path.join(HERE, "out", n + ".jsonl"), encoding="utf-8") if l.strip()]
    for m in rows:
        m["dig"] = [(t, {int(k): v for k, v in row.items()}) for (t, row) in m["dig"]]
    return rows


bands = [(0, 50), (50, 90), (90, 140), (140, 1e9)]
acc = {r: {"n": 0, "band": [0] * len(bands), "o60": 0, "o90": 0, "on": 0, "c60": 0, "cn": 0} for r in range(5)}
for b in ("k5t_on3", "k5t_on4"):
    for m in load(b):
        bots = m["res"]["bots"]
        for (td, row) in m["dig"]:
            for i, bt in enumerate(bots):
                if i not in row or row[i][4]:
                    continue
                x, y, z, hp, dd = row[i]
                ds = [math.sqrt((x - row[j][0]) ** 2 + (y - row[j][1]) ** 2 + (z - row[j][2]) ** 2) for j, bj in enumerate(bots) if bj["team"] != bt["team"] and j in row and not row[j][4]]
                if not ds:
                    continue
                near = min(ds)
                r = bt["role"]
                a = acc[r]
                a["n"] += 1
                rc = math.hypot(x, y)
                for k, (lo, hi) in enumerate(bands):
                    if lo <= rc < hi:
                        a["band"][k] += 1
                if rc > 50:
                    a["on"] += 1
                    a["o60"] += near <= 60
                    a["o90"] += near <= 90
                else:
                    a["cn"] += 1
                    a["c60"] += near <= 60
print("on3 + on4（10 秒ごとの標本・生きている機体）: 盤面の中心からの距離の帯 0〜50 / 50〜90 / 90〜140 / 140 m〜（出撃点は 184 m）")
for r in range(5):
    a = acc[r]
    n = a["n"]
    print("  %s 標本 %d: 帯 %s ｜ 中央の外で 60 m の内に敵 %.0f%%・90 m の内 %.0f%% ｜ 中央で 60 m の内 %.0f%%" % (
        RN[r], n, " / ".join("%.0f%%" % (100.0 * v / n) for v in a["band"]), 100.0 * a["o60"] / max(1, a["on"]), 100.0 * a["o90"] / max(1, a["on"]), 100.0 * a["c60"] / max(1, a["cn"])))
