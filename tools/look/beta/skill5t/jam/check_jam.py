# -*- coding: utf-8 -*-
"""parse_jam.py の出力の確かめ（写しの数・番号の対応・上限・行の数の突き合わせ）"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))


def load(n):
    return [json.loads(l) for l in io.open(os.path.join(HERE, "out", n + ".jsonl"), encoding="utf-8") if l.strip()]


for name in sys.argv[1:]:
    rows = load(name)
    bad_map = 0
    bad_team = 0
    capped = 0
    cin_vs_5t = []
    f_vs_5t = []
    kill_vs_res = []
    q_vs_use = []
    e_vs_use = []
    f_vs_use = []
    nodig = 0
    for m in rows:
        res = m["res"]
        if not res:
            print("  結果なし", m["path"])
            continue
        bots = res["bots"]
        for i, b in enumerate(bots):
            if m["gear"].get(str(i)) != b["role"]:
                bad_map += 1
        # 倒された側のチーム（A=0 / B=1）と bots の team
        for (t, v, tm, k, w) in m["kill"]:
            if v < len(bots) and bots[v]["team"] != (0 if tm == "A" else 1):
                bad_team += 1
        if m["alt_n"] >= 600:
            capped += 1
        if m["x5t"]:
            cin_vs_5t.append((len(m["cin"]), m["x5t"][0]))
            f_vs_5t.append((len(m["f"]), m["x5t"][7]))
        kill_vs_res.append((len(m["kill"]), res.get("killsA", 0) + res.get("killsB", 0)))
        qn = {}
        en = {}
        fn = {}
        for x in m["q"]:
            qn[x[1]] = qn.get(x[1], 0) + 1
        for x in m["e"]:
            en[x[1]] = en.get(x[1], 0) + 1
        for x in m["f"] + m["fold"]:
            fn[x[1]] = fn.get(x[1], 0) + 1
        for i, b in enumerate(bots):
            if b["role"] == 4:
                q_vs_use.append((qn.get(i, 0), b["useq"]))
                e_vs_use.append((en.get(i, 0), b["usee"]))
                f_vs_use.append((fn.get(i, 0), b["usef"]))
        if len(m["dig"]) < 40:
            nodig += 1
    print("== %s: %d 試合" % (name, len(rows)))
    print("  番号の対応のずれ（gear の役 ≠ bots[i] の役）: %d / チームのずれ: %d" % (bad_map, bad_team))
    print("  [CC-ALT] が上限 600 に届いた試合: %d" % capped)
    if cin_vs_5t:
        d = [a - b for a, b in cin_vs_5t]
        print("  透明 入 の行の数 − [CC-5T] の回数: 合計 %d・最小 %d・最大 %d（行 %d / 5T %d）" % (sum(d), min(d), max(d), sum(a for a, b in cin_vs_5t), sum(b for a, b in cin_vs_5t)))
        d = [a - b for a, b in f_vs_5t]
        print("  ミラージュの行 − [CC-5T]: 合計 %d・最小 %d・最大 %d" % (sum(d), min(d), max(d)))
    d = [a - b for a, b in kill_vs_res]
    print("  撃破の行 − 結果の撃破: 合計 %d・最小 %d・最大 %d" % (sum(d), min(d), max(d)))
    for lab, v in (("Q", q_vs_use), ("E", e_vs_use), ("F", f_vs_use)):
        d = [a - b for a, b in v]
        print("  ジャマー %s の行 − 結果の use: 合計 %d・最小 %d・最大 %d（行 %d・use %d・体 %d）" % (lab, sum(d), min(d), max(d), sum(a for a, b in v), sum(b for a, b in v), len(v)))
    print("  digest の行が 40 未満の試合: %d" % nodig)
