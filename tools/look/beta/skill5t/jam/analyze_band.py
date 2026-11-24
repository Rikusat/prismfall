# -*- coding: utf-8 -*-
"""advisor の指摘への確かめ（on3 + on4）:
   1) 役ごとに「距離の帯ごとの秒」へダメージを当てはめる（同じ物差しで 1 秒あたり）
   2) ジャマーを中央の割合で 3 つに分けた時のダメージ・被撃破
   3) ジャマー抜きのチーム対ジャマー入りのチームの点差（チームの数）
   py -3 -X utf8 analyze_band.py"""
import io
import json
import math
import os
import statistics as st
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
RANGE = [110.0, 90.0, 100.0, 120.0, 45.0]
RN = "ADSOJ"
TICK = 10.0


def load(n):
    rows = [json.loads(l) for l in io.open(os.path.join(HERE, "out", n + ".jsonl"), encoding="utf-8") if l.strip()]
    for m in rows:
        m["dig"] = [(t, {int(k): v for k, v in row.items()}) for (t, row) in m["dig"]]
    return rows


def omit(comp):
    c = int(comp) - 10
    return c // 5, c % 5


recs = []
margins = []
for b in ("k5t_on3", "k5t_on4"):
    for m in load(b):
        res = m["res"]
        bots = res["bots"]
        per = {i: {"b25": 0, "b45": 0, "bR": 0, "bout": 0, "n": 0, "cen": 0} for i in range(len(bots))}
        for (td, row) in m["dig"]:
            for i, bt in enumerate(bots):
                if i not in row or row[i][4]:
                    continue
                x, y, z, hp, dd = row[i]
                ds = [math.sqrt((x - row[j][0]) ** 2 + (y - row[j][1]) ** 2 + (z - row[j][2]) ** 2) for j, bj in enumerate(bots) if bj["team"] != bt["team"] and j in row and not row[j][4]]
                if not ds:
                    continue
                near = min(ds)
                p = per[i]
                p["n"] += 1
                p["cen"] += math.hypot(x, y) <= 50.0
                r = bt["role"]
                if near <= 25.0:
                    p["b25"] += 1
                elif near <= 45.0:
                    p["b45"] += 1
                elif near <= RANGE[r]:
                    p["bR"] += 1
                else:
                    p["bout"] += 1
        for i, bt in enumerate(bots):
            p = per[i]
            if p["n"] == 0:
                continue
            recs.append({"role": bt["role"], "dmg": bt["dmg"], "d": bt["d"], "k": bt["k"], "cap": bt["cap"], "alive": bt["alive"],
                         "s25": p["b25"] * TICK, "s45": p["b45"] * TICK, "sR": p["bR"] * TICK, "sout": p["bout"] * TICK, "cen": p["cen"] / p["n"], "batch": b})
        a, bb = omit(m["comp"])
        if a == 4 or bb == 4:
            # ジャマー抜きのチームの点 − ジャマー入りのチームの点
            noj = 0 if a == 4 else 1
            sc = [res["scoreA"], res["scoreB"]]
            margins.append(sc[noj] - sc[1 - noj])

print("[1] 役ごと: ダメージ = b25 × 秒(≤25 m) + b45 × 秒(25〜45 m) + bR × 秒(45 m〜自分の射程) + b0 × 秒(射程の外)（最小二乗・切片なし・bot 1 体 1 試合）")
for r in range(5):
    R = [x for x in recs if x["role"] == r]
    X = np.array([[x["s25"], x["s45"], x["sR"], x["sout"]] for x in R])
    y = np.array([x["dmg"] for x in R])
    if r == 4:
        X = X[:, [0, 1, 3]]   # ジャマーは 45 m〜射程の帯が無い
    coef, resid, rank, sv = np.linalg.lstsq(X, y, rcond=None)
    yhat = X @ coef
    r2 = 1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    # 係数の SE
    dof = max(1, len(y) - X.shape[1])
    s2 = ((y - yhat) ** 2).sum() / dof
    try:
        cov = s2 * np.linalg.inv(X.T @ X)
        se = np.sqrt(np.diag(cov))
    except np.linalg.LinAlgError:
        se = np.full(X.shape[1], float("nan"))
    ms = X.mean(axis=0)
    labs = ["≤25", "25〜45", "45〜射程", "射程の外"] if r != 4 else ["≤25", "25〜45", "射程の外"]
    print("  %s n=%d R²=%.2f ｜ " % (RN[r], len(y), r2) + " / ".join("%s: %.1f±%.1f /秒（平均 %.0f 秒）" % (l, c, s, mm) for l, c, s, mm in zip(labs, coef, se, ms)))
print("[2] ジャマーを中央の割合で 3 つに分ける（128 体）")
J = sorted([x for x in recs if x["role"] == 4], key=lambda x: x["cen"])
n = len(J)
for k in range(3):
    g = J[k * n // 3:(k + 1) * n // 3]
    print("  %d: n=%d 中央の割合 %.0f〜%.0f%%（平均 %.0f%%）・ダメージ %.0f・撃破 %.2f・被撃破 %.2f・制圧 %.0f・生存 %.0f" % (
        k + 1, len(g), 100 * g[0]["cen"], 100 * g[-1]["cen"], 100 * st.mean(x["cen"] for x in g), st.mean(x["dmg"] for x in g), st.mean(x["k"] for x in g), st.mean(x["d"] for x in g), st.mean(x["cap"] for x in g), st.mean(x["alive"] for x in g)))
# 同じ物差し（敵が 45 m の内の秒）での 1 秒あたり
print("[1b] 敵が 45 m の内に居た秒あたりのダメージ（同じ物差し・射程の外の撃ち合いのダメージも分子に入る = 遠くの役を高く見せる）")
for r in range(5):
    R = [x for x in recs if x["role"] == r]
    print("  %s %.1f" % (RN[r], sum(x["dmg"] for x in R) / max(1.0, sum(x["s25"] + x["s45"] for x in R))))
print("[3] ジャマー抜きのチームの点 − ジャマー入りのチームの点（on3 + on4・%d 試合）: 平均 %+.1f・SD %.1f・SE %.1f・正（ジャマー抜きが上）%d" % (
    len(margins), st.mean(margins), st.stdev(margins), st.stdev(margins) / math.sqrt(len(margins)), sum(1 for v in margins if v > 0)))
