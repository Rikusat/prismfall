# -*- coding: utf-8 -*-
"""位置取りの切り分け（10 秒ごとの標本）: 中央（盤面の中心から 50 m の内）に居る割合と、そこでの敵との距離。
   + on2（透明 0 回）と on3 の同じ種・編成の対（被撃破・勝ち）。py -3 -X utf8 analyze_pos.py"""
import io
import json
import math
import os
import statistics as st
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
RANGE = [110.0, 90.0, 100.0, 120.0, 45.0]
RN = "ADSOJ"


def load(n):
    rows = [json.loads(l) for l in io.open(os.path.join(HERE, "out", n + ".jsonl"), encoding="utf-8") if l.strip()]
    for m in rows:
        m["dig"] = [(t, {int(k): v for k, v in row.items()}) for (t, row) in m["dig"]]
    return rows


def omit(comp):
    c = int(comp) - 10
    return c // 5, c % 5


for b in ("k5t_b272", "k5t_on2", "k5t_on3", "k5t_on4"):
    rows = load(b)
    acc = {r: {"n": 0, "cen": 0, "cen_in": 0, "out_in": 0, "cen_45": 0, "out_45": 0, "cen_near": [], "out_near": []} for r in range(5)}
    for m in rows:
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
                cen = math.hypot(x, y) <= 50.0
                a["cen"] += cen
                key = "cen" if cen else "out"
                a[key + "_in"] += near <= RANGE[r]
                a[key + "_45"] += near <= 45.0
                a[key + "_near"].append(near)
    print("==", b)
    for r in range(5):
        a = acc[r]
        n = a["n"]
        nc = a["cen"]
        no = n - nc
        mc = sorted(a["cen_near"])[len(a["cen_near"]) // 2] if a["cen_near"] else float("nan")
        mo = sorted(a["out_near"])[len(a["out_near"]) // 2] if a["out_near"] else float("nan")
        print("  %s 中央 50 m の内に居た %.0f%% ｜ 中央: 射程の内に敵 %.0f%%・45 m の内 %.0f%%・近い敵 中央 %.0f m ｜ 外: 射程の内 %.0f%%・45 m の内 %.0f%%・近い敵 中央 %.0f m" % (
            RN[r], 100.0 * nc / n, 100.0 * a["cen_in"] / max(1, nc), 100.0 * a["cen_45"] / max(1, nc), mc, 100.0 * a["out_in"] / max(1, no), 100.0 * a["out_45"] / max(1, no), mo))

# on2（透明 0）と on3 の対: 被撃破・撃破・ダメージ・ジャマー抜きの勝ち
on2 = {(m["seed"], m["comp"]): m for m in load("k5t_on2")}
on3 = {(m["seed"], m["comp"]): m for m in load("k5t_on3")}
ks = sorted(set(on2) & set(on3))
dd, dk, dD = [], [], []
w2 = [0, 0]
w3 = [0, 0]
for k in ks:
    for src, dst in ((on2, None), (on3, None)):
        pass
    j2 = {bt["team"]: bt for bt in on2[k]["res"]["bots"] if bt["role"] == 4}
    j3 = {bt["team"]: bt for bt in on3[k]["res"]["bots"] if bt["role"] == 4}
    for t in set(j2) & set(j3):
        dd.append(j3[t]["dmg"] - j2[t]["dmg"])
        dk.append(j3[t]["k"] - j2[t]["k"])
        dD.append(j3[t]["d"] - j2[t]["d"])
    a, bb = omit(k[1])
    for side, ro in ((0, a), (1, bb)):
        if ro == 4:
            w2[1] += 1
            w3[1] += 1
            w2[0] += 1 if str(on2[k]["res"]["winner"]) == str(side) else 0
            w3[0] += 1 if str(on3[k]["res"]["winner"]) == str(side) else 0
se = lambda v: st.stdev(v) / math.sqrt(len(v))
print("== on2 → on3 の対（同じ種・編成 %d 試合・ジャマー %d 体）" % (len(ks), len(dd)))
print("  ダメージの差 %+.0f（SE %.0f）・撃破の差 %+.2f（SE %.2f）・被撃破の差 %+.2f（SE %.2f）" % (st.mean(dd), se(dd), st.mean(dk), se(dk), st.mean(dD), se(dD)))
print("  ジャマー抜きのチームの勝ち: on2 %d / %d・on3 %d / %d（同じ 26 試合）" % (w2[0], w2[1], w3[0], w3[1]))
