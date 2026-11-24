# -*- coding: utf-8 -*-
"""§5t の総当たりの表（役を 1 つ抜いた編成どうし・tools/look/cc_final/s5/<名前>.jsonl）。
   役を抜いたチームの勝ち = k / n（n = その役を抜いたチームが出た試合の数）と、bot ごとの平均（撃破・ダメージ・回復・制圧）。
   🔴 1 役 16 回 = 1 勝 6 ポイント・95% で ±25。読めるのは「8 / 16 から遠い物」だけ（STATE [B5T-3]）。
   py -3 -X utf8 k3_table.py <名前> [<名前> …]"""
import ast
import json
import statistics as st
import sys

sys.stdout.reconfigure(encoding="utf-8")
R = "ADSOJ"
NAME = {"A": "アサルト", "D": "ディフェンダー", "S": "サポート", "O": "オペレーター", "J": "ジャマー"}


def load(n):
    return [json.loads(l) for l in open("tools/look/cc_final/s5/%s.jsonl" % n, encoding="utf-8") if l.strip()]


def omit(comp):
    c = int(comp) - 10
    return c // 5, c % 5


for name in sys.argv[1:]:
    rows = [r for r in load(name) if not r.get("fail")]
    w = {i: [0, 0] for i in range(5)}
    per = {i: {"k": [], "dmg": [], "heal": [], "cap": []} for i in range(5)}
    for r in rows:
        a, b = omit(r["comp_arg"])
        win = str(r["winner"])
        for side, ro in ((0, a), (1, b)):
            w[ro][1] += 1
            w[ro][0] += 1 if win in (str(side), "AB"[side]) else 0
        bots = r["bots"] if isinstance(r["bots"], list) else ast.literal_eval(r["bots"])
        for bt in bots:
            p = per[int(bt["role"])]
            p["k"].append(bt["k"]); p["dmg"].append(bt["dmg"]); p["heal"].append(bt.get("heal", 0)); p["cap"].append(bt.get("cap", 0))
    print("== %s（%d 試合）" % (name, len(rows)))
    print("  役を抜いたチームの勝ち: " + " / ".join("%s %d/%d" % (NAME[R[i]], w[i][0], w[i][1]) for i in range(5)))
    print("  bot ごとの平均（撃破・ダメージ・回復・制圧）: " + " / ".join(
        "%s %.1f・%.0f・%.0f・%.0f" % (R[i], st.mean(per[i]["k"]), st.mean(per[i]["dmg"]), st.mean(per[i]["heal"]), st.mean(per[i]["cap"])) for i in range(5) if per[i]["k"]))
