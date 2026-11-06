# -*- coding: utf-8 -*-
"""C-2N 批評の集計（REPORT_C2N §2 の規則をそのまま当てはめる・後から規則を足さない）。
   py -3 -X utf8 c2n_rank.py
   入力 = results/N1_1..3.json・NC_1..3.json（批評役の JSON をそのまま保存した物）"""
import io
import json
import os

S = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(S, "results")
ITEMS = ["1a", "1b", "1c", "1d", "1e", "1f", "1g", "2a", "2b", "2c", "2d", "2e", "3a", "3b", "3c", "3d", "3e", "4a", "4b", "4c"]
GROUP_ORDER = {"2": 0, "1": 1, "3": 2, "4": 3}     # ② 走行中の画面 → ① 参照 → ③ ゲーム性 → ④ 作れるか


def ld(n):
    p = os.path.join(R, n)
    return json.load(io.open(p, encoding="utf-8")) if os.path.exists(p) else None


N1 = [ld("N1_%d.json" % i) for i in (1, 2, 3)]
NC = [ld("NC_%d.json" % i) for i in (1, 2, 3)]
N1 = [x for x in N1 if x]
NC = [x for x in NC if x]


def mean(xs):
    return sum(xs) / len(xs) if xs else float("nan")


out = []
out.append("■ 点（平均・3 体）: 項目 ｜ 新しい設計案 N1 ｜ 陰性対照（盤面 A の設計）｜ 差（N1 − 陰性対照）")
for it in ITEMS:
    a = [c["scores"].get(it) for c in N1 if c["scores"].get(it) is not None]
    b = [c["scores"].get(it) for c in NC if c["scores"].get(it) is not None]
    out.append("  %s ｜ %s → %.2f ｜ %s → %.2f ｜ %+.2f" % (it, a, mean(a), b, mean(b), mean(a) - mean(b)))
for g, lab in (("1", "① 参照の再現"), ("2", "② 走行中の画面"), ("3", "③ ゲーム性"), ("4", "④ 作れるか")):
    its = [i for i in ITEMS if i[0] == g]
    a = mean([mean([c["scores"][i] for c in N1 if i in c["scores"]]) for i in its])
    b = mean([mean([c["scores"][i] for c in NC if i in c["scores"]]) for i in its])
    out.append("  %s の平均 ｜ N1 %.2f ｜ 陰性対照 %.2f ｜ %+.2f%s" % (lab, a, b, a - b,
               ("" if g not in ("1", "2") else ("（期待どおり N1 が高い）" if a > b else "（🔴 期待に反する = 批評役が違いを見分けられていない）"))))

# 順位（N1 の発見だけ）
agg = {}
for ci, c in enumerate(N1):
    for f in c.get("findings", []):
        it = f["criterion"]
        a = agg.setdefault(it, {"sum": 0, "fives": set(), "frames": 0, "items": []})
        a["sum"] += int(f["impact"])
        if int(f["impact"]) == 5:
            a["fives"].add(ci)
        a["frames"] += len(f.get("frames", []))
        a["items"].append((ci + 1, f))
rows = []
for it, a in agg.items():
    sc = [c["scores"][it] for c in N1 if it in c["scores"]]
    deficit = 10.0 - mean(sc)
    rows.append((it, a["sum"], len(a["fives"]), GROUP_ORDER[it[0]], deficit, a["frames"], a))
rows.sort(key=lambda r: (-r[1], -r[2], r[3], -r[4], -r[5], ITEMS.index(r[0])))
out.append("")
out.append("■ 発見の順位（N1・影響度の和 → 5 を付けた批評役の数 → 群の優先 ②①③④ → 点の不足 → 框・資料の数 → 記号の順）")
for k, (it, s_, n5, go, dfc, nfr, a) in enumerate(rows, 1):
    out.append("  %2d. %s ｜ 和 %d ｜ 5 の数 %d ｜ 群 %s ｜ 不足 %.2f ｜ 框 %d" % (k, it, s_, n5, it[0], dfc, nfr))
    for ci, f in a["items"]:
        out.append("       批評役 %d・i%d・%s ｜ %s" % (ci, int(f["impact"]), ",".join(f.get("frames", [])), f["what"]))
# 同点の印（規則のどの段で決まったか）
out.append("")
for k in range(len(rows) - 1):
    a, b = rows[k], rows[k + 1]
    if a[1] == b[1]:
        step = "①（5 の数）" if a[2] != b[2] else "②（群）" if a[3] != b[3] else "③（点の不足）" if abs(a[4] - b[4]) > 1e-9 else "④（框の数）" if a[5] != b[5] else "⑤（記号の順）"
        out.append("  同点: %s と %s（和 %d）→ %s で決まった" % (a[0], b[0], a[1], step))
txt = "\n".join(out)
io.open(os.path.join(S, "rank_round1.txt"), "w", encoding="utf-8").write(txt)
# 順位の一覧（敵対的レビューに渡す形）
flat = []
for it, s_, n5, go, dfc, nfr, a in rows:
    for ci, f in a["items"]:
        flat.append({"criterion": it, "impact_sum": s_, "what": f["what"], "evidence": f.get("evidence", ""), "critic": ci, "impact": f["impact"]})
io.open(os.path.join(S, "findings_ranked.json"), "w", encoding="utf-8").write(json.dumps(flat, ensure_ascii=False, indent=1))
print(txt)
