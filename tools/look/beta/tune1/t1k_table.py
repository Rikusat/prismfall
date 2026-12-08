# -*- coding: utf-8 -*-
"""機体とスキルの調整・段 4 の釣り合いの表（docs/78 §5z-17）。
   束 = 役を 1 つ抜いた編成どうし（tools/look/cc_final/s5/<名前>.jsonl）。前 = xgear.CCTune 0 / 後 = 既定。同じ種・同じ編成の組だけを数える。
   役ごと: bot 1 機 1 試合の与ダメージ・撃破・被撃破 / その役が居るチームの勝ち・点差（自分 − 相手）/ その役を抜いたチームの勝ち。
   + [CC-TUNE] の和（重散弾の距離の帯・パネル・衛星攻撃・分身・飛行）と [CC-BOT-TUNE]。
   py -3 -X utf8 tools/look/beta/tune1/t1k_table.py <前の束> <後の束> [--md]"""
import ast, json, re, statistics as st, sys
sys.stdout.reconfigure(encoding="utf-8")
R = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]

def load(n):
    out = {}
    for l in open("tools/look/cc_final/s5/%s.jsonl" % n, encoding="utf-8"):
        if not l.strip(): continue
        r = json.loads(l)
        if r.get("fail"): continue
        out[(int(r["seed_arg"]), int(r["comp_arg"]))] = r
    return out

def omit(comp):
    c = int(comp) - 10
    return c // 5, c % 5

def stats(rows):
    per = {i: {"dmg": [], "k": [], "d": [], "heal": []} for i in range(5)}
    has = {i: [0, 0, []] for i in range(5)}     # 居るチーム: 勝ち・回数・点差
    om = {i: [0, 0] for i in range(5)}          # 抜いたチーム: 勝ち・回数
    draws = 0
    for r in rows:
        a, b = omit(r["comp_arg"])
        w = int(r["winner"]) if str(r["winner"]).lstrip("-").isdigit() else -1
        sc = (float(r["scoreA"]), float(r["scoreB"]))
        if w not in (0, 1): draws += 1
        for side, o in ((0, a), (1, b)):
            om[o][1] += 1; om[o][0] += 1 if w == side else 0
            for ro in range(5):
                if ro == o: continue
                has[ro][1] += 1; has[ro][0] += 1 if w == side else 0; has[ro][2].append(sc[side] - sc[1 - side])
        bots = r["bots"] if isinstance(r["bots"], list) else ast.literal_eval(r["bots"])
        for bt in bots:
            p = per[int(bt["role"])]
            p["dmg"].append(bt["dmg"]); p["k"].append(bt["k"]); p["d"].append(bt["d"]); p["heal"].append(bt.get("heal", 0))
    return per, has, om, draws

NUM = re.compile(r"-?\d+(?:\.\d+)?")
def tune_sum(rows):
    """[CC-TUNE] の行ごとに、数を位置で足す（行の頭の文で鍵を作る）"""
    acc = {}
    for r in rows:
        for l in r.get("tune", []):
            body = l.split(": ", 1)[1] if ": " in l else l
            key = re.split(r"[ 　｜=（]", body.strip(), 1)[0][:14] + "|" + NUM.sub("#", body)[:60]
            v = [float(x) for x in NUM.findall(body)]
            a = acc.setdefault(key, [body, [0.0] * len(v), 0])
            if len(a[1]) == len(v):
                a[1] = [x + y for x, y in zip(a[1], v)]; a[2] += 1
    return acc

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    A, B = load(args[0]), load(args[1])
    keys = sorted(set(A) & set(B))
    print("束: 前 %s %d 試合・後 %s %d 試合・同じ種と編成の組 %d（組だけを数える）" % (args[0], len(A), args[1], len(B), len(keys)))
    ra, rb = [A[k] for k in keys], [B[k] for k in keys]
    pa, ha, oa, da = stats(ra); pb, hb, ob, db = stats(rb)
    print("引き分け・時間切れで勝ち無し: 前 %d・後 %d" % (da, db))
    print("| 役 | 与ダメージ 前 | 後 | 後 ÷ 前 | 撃破 前 | 後 | 被撃破 前 | 後 | 居るチームの勝ち 前 | 後 | 点差 前 | 後 | 抜いたチームの勝ち 前 | 後 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for i in range(5):
        m = lambda p, k: st.mean(p[i][k]) if p[i][k] else float("nan")
        print("| %s | %.0f | %.0f | %.2f | %.1f | %.1f | %.1f | %.1f | %d / %d | %d / %d | %+.0f | %+.0f | %d / %d | %d / %d |" % (
            R[i], m(pa, "dmg"), m(pb, "dmg"), m(pb, "dmg") / m(pa, "dmg"), m(pa, "k"), m(pb, "k"), m(pa, "d"), m(pb, "d"),
            ha[i][0], ha[i][1], hb[i][0], hb[i][1], st.mean(ha[i][2]), st.mean(hb[i][2]), oa[i][0], oa[i][1], ob[i][0], ob[i][1]))
    print("サポートの回復（bot 1 機 1 試合）: 前 %.0f・後 %.0f" % (st.mean(pa[2]["heal"]), st.mean(pb[2]["heal"])))
    # 組ごとの差（同じ種・同じ編成）= 役ごとの与ダメージの差の中央値と、後 > 前 の組の数
    print("組ごと（同じ種・同じ編成）の、役ごとの与ダメージの平均の 後 − 前: " + " / ".join(
        "%s 中央 %+.0f（後 > 前 = %d / %d）" % (R[i][:3], st.median(d), sum(1 for x in d if x > 0), len(d))
        for i in range(5)
        for d in [[st.mean([b["dmg"] for b in y["bots"] if int(b["role"]) == i]) - st.mean([b["dmg"] for b in x["bots"] if int(b["role"]) == i])
                   for x, y in zip(ra, rb) if any(int(b["role"]) == i for b in x["bots"]) and any(int(b["role"]) == i for b in y["bots"])]] if d))
    for nm, rows in ((args[0], ra), (args[1], rb)):
        acc = tune_sum(rows)
        print("== [CC-TUNE] の和: %s（行のある試合 = %s）" % (nm, sorted(set(v[2] for v in acc.values()))))
        for k, (body, v, n) in acc.items():
            it = iter(v)
            print("  (%d 試合) " % n + NUM.sub(lambda m: ("%.0f" % next(it)), body)[:520])
        bt = [r.get("bot_tune", "") for r in rows if r.get("bot_tune")]
        if bt:
            v = [[float(x) for x in NUM.findall(l.split(": ", 1)[1])] for l in bt]
            print("  [CC-BOT-TUNE] %d 試合の和: 輪から出ようとした回り %.0f（機の延べ %.0f）・パネルへ寄った回り %.0f（機の延べ %.0f）" % (len(v), sum(x[0] for x in v), sum(x[1] for x in v), sum(x[2] for x in v), sum(x[3] for x in v)))

main()
