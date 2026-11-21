#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_sidecmp.py — 2 つの束を、種と編成の対で、南北の点で並べる（完成フェーズ 段 7・側の偏りの名指し）。

  束の jsonl（tools/look/cc_final/s5/<名前>.jsonl）を読むだけ。
  南の点 = 南の出撃点のチームの点。出撃の側を入れ替えた束（exec に xgear.CCSideSwap 1）は、チーム B が南。
  出す物: 対ごとの 南 対 北 の点・南北の勝ちが同じか・点が文字まで同じか（鏡で一致）。
  使い方:
    py -3 -X utf8 tools/net/xgear_bot_sidecmp.py <基準の束> <比べる束>
  🔴 陰性対照: 別の種どうしを比べれば「同じ」は出ない（--shift 1 = 比べる束の種を 1 つずらして対にする）。
"""
import argparse
import io
import json
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
S5 = os.path.abspath(os.path.join(HERE, "..", "look", "cc_final", "s5"))


def load(name):
    out = {}
    for l in io.open(os.path.join(S5, name + ".jsonl"), encoding="utf-8"):
        l = l.strip()
        if not l:
            continue
        r = json.loads(l)
        if "winner" not in r:
            continue
        swap = "CCSideSwap 1" in r.get("exec", "")
        s, n = (r["scoreB"], r["scoreA"]) if swap else (r["scoreA"], r["scoreB"])
        out[(r["seed_arg"], r["comp_arg"])] = {"south": s, "north": n, "swap": swap, "why": r.get("why", ""), "t": r.get("t", 0)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("other")
    ap.add_argument("--shift", type=int, default=0, help="陰性対照: 比べる束の種をずらして対にする")
    a = ap.parse_args()
    A, B = load(a.base), load(a.other)
    seeds = sorted(set(k[0] for k in B))
    n = same_win = same_pts = 0
    d_south = []
    print("%s 対 %s（種のずらし %d）: 南 対 北 の点" % (a.base, a.other, a.shift))
    for (s, c) in sorted(A):
        s2 = s
        if a.shift:
            s2 = seeds[(seeds.index(s) + a.shift) % len(seeds)] if s in seeds else None
        if (s2, c) not in B:
            continue
        x, y = A[(s, c)], B[(s2, c)]
        n += 1
        wx = "南" if x["south"] > x["north"] else ("北" if x["north"] > x["south"] else "同点")
        wy = "南" if y["south"] > y["north"] else ("北" if y["north"] > y["south"] else "同点")
        sw = (wx == wy)
        sp = (x["south"] == y["south"] and x["north"] == y["north"] and abs(x["t"] - y["t"]) < 0.005)
        same_win += sw
        same_pts += sp
        d_south.append(((x["south"] - x["north"]) + (y["south"] - y["north"])) / 2.0)
        print("  種 %2d 編成 %2d: %6.1f 対 %6.1f（%s）｜ %6.1f 対 %6.1f（%s）｜ 勝ちの側 %s・点と長さ %s" % (
            s, c, x["south"], x["north"], wx, y["south"], y["north"], wy, "同じ" if sw else "入れ替わった", "同じ" if sp else "違う"))
    if n:
        mean = sum(d_south) / n
        print("対 %d: 勝ちの側が同じ %d・入れ替わった %d ｜ 点と長さが同じ %d ｜ 対の平均の点差（南 − 北）の平均 %+.1f・南が上の対 %d / %d" % (
            n, same_win, n - same_win, same_pts, mean, sum(1 for v in d_south if v > 0), n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
