# -*- coding: utf-8 -*-
"""L-B 段 0c: 批評役 4 体の結果を集計する（組の札 → P / Q / R へ戻す・基準ごとの点・影響度の和・同点の規則・対照の判定）。"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
S = os.path.dirname(os.path.abspath(__file__))
ORDER = list("MALRSEPDNGCHK")
JA = {"M": "材の情報量", "A": "大気の層", "L": "光の段階と減衰", "R": "岩・石の形の密度", "S": "影の質", "E": "発光の芯と減衰", "P": "仮組みに見える物が無い",
      "D": "密度の向き", "N": "反復が目立たない", "G": "接地と浮遊", "C": "結晶", "H": "意匠の読み", "K": "大きさの手掛かり"}
assign = json.load(io.open(os.path.join(S, "crit_assign.json"), encoding="utf-8"))
rows = []     # (critic, kind, order(1/2), scores, findings)
for cid, a in assign.items():
    r = json.load(io.open(a["out"], encoding="utf-8"))
    for pos, key in ((1, "first"), (2, "second")):
        tag, kind = a[key]["tag"], a[key]["kind"]
        st = r["sets"][tag]
        rows.append({"critic": cid, "kind": kind, "pos": pos, "scores": st["scores"], "findings": st["findings"], "overall": st.get("overall", ""),
                     "guess": r.get("relation_guess", "")})
out = {"rows": rows}
print("■ 点（批評役 × 組・0〜10）")
print("| 批評役（見た順）| 組 | " + " | ".join(ORDER) + " | 計 /130 |")
for r in rows:
    print("| %s（%d 番目）| %s | %s | %d |" % (r["critic"], r["pos"], r["kind"], " | ".join(str(r["scores"][k]) for k in ORDER), sum(r["scores"][k] for k in ORDER)))
P = [r for r in rows if r["kind"] == "P"]
print("\n■ 今の盤面 B（組 P・批評役 4 体）= 基準ごとの平均・幅・影響度の和・挙がった框の数 → 直す順（同点の規則）")
stat = {}
for k in ORDER:
    sc = [r["scores"][k] for r in P]
    imp = sum(f["impact"] for r in P for f in r["findings"] if f["criterion"] == k)
    nfr = sum(len(f["frames"]) for r in P for f in r["findings"] if f["criterion"] == k)
    nf = sum(1 for r in P for f in r["findings"] if f["criterion"] == k)
    stat[k] = {"mean": sum(sc) / len(sc), "min": min(sc), "max": max(sc), "impact": imp, "frames": nfr, "n_find": nf}
rank = sorted(ORDER, key=lambda k: (-stat[k]["impact"], -(10 - stat[k]["mean"]), -stat[k]["frames"], ORDER.index(k)))
print("| 順 | 基準 | 平均 | 最小〜最大 | 影響度の和（4 体）| 発見の数 | 框の数の和 |")
for i, k in enumerate(rank):
    s = stat[k]
    print("| %d | %s %s | %.2f | %d〜%d | %d | %d | %d |" % (i + 1, k, JA[k], s["mean"], s["min"], s["max"], s["impact"], s["n_find"], s["frames"]))
print("計の平均 %.2f / 130（%s）" % (sum(stat[k]["mean"] for k in ORDER), "・".join(str(sum(r["scores"][k] for k in ORDER)) for r in P)))
out["stat"], out["rank"] = stat, rank


def pair(cid, k1, k2):
    a = [r for r in rows if r["critic"] == cid and r["kind"] == k1][0]
    b = [r for r in rows if r["critic"] == cid and r["kind"] == k2][0]
    d = {k: b["scores"][k] - a["scores"][k] for k in ORDER}
    return a, b, d


print("\n■ 陰性対照（P と Q = 同じ造りの鏡映の対）")
tot_abs = 0
for cid in ("C1", "C2"):
    a, b, d = pair(cid, "P", "Q")
    ab = sum(abs(v) for v in d.values())
    tot_abs += ab
    print("  %s: Q − P = %s ｜ 差の絶対値の平均 %.2f（≤ 1.0）・合計の差 %+d（|差| ≤ 6）→ %s ｜ 見た順 P %d 番目" % (
        cid, " ".join("%s%+d" % (k, v) for k, v in d.items() if v) or "全基準 0", ab / 13.0, sum(d.values()),
        "✅" if ab / 13.0 <= 1.0 and abs(sum(d.values())) <= 6 else "🔴", a["pos"]))
    print("     関係の見立て: %s" % a["guess"])
neg = tot_abs
print("\n■ 陽性対照（P と R = L-A の前の見え）")
pos_abs = 0
for cid in ("C3", "C4"):
    a, b, d = pair(cid, "P", "R")
    ab = sum(abs(v) for v in d.values())
    pos_abs += ab
    print("  %s: R − P = %s ｜ 差の絶対値の和 %d・合計の差 %+d ｜ 見た順 P %d 番目" % (cid, " ".join("%s%+d" % (k, v) for k, v in d.items() if v) or "全基準 0", ab, sum(d.values()), a["pos"]))
    print("     関係の見立て: %s" % a["guess"])
print("  差の絶対値の和: 陽性 %d ／ 陰性 %d → %s（陽性 > 2 × 陰性）" % (pos_abs, neg, "✅" if pos_abs > 2 * neg else "🔴"))
print("\n■ 見た順の癖（後に見た組 − 先に見た組 の合計）")
for cid in assign:
    a = [r for r in rows if r["critic"] == cid and r["pos"] == 1][0]
    b = [r for r in rows if r["critic"] == cid and r["pos"] == 2][0]
    print("  %s: 先 %s %d → 後 %s %d（%+d）" % (cid, a["kind"], sum(a["scores"].values()), b["kind"], sum(b["scores"].values()), sum(b["scores"].values()) - sum(a["scores"].values())))
print("\n■ 発見事項（組 P・基準ごと・批評役ごと）")
for k in rank:
    print("【%s %s】" % (k, JA[k]))
    for r in P:
        for f in r["findings"]:
            if f["criterion"] == k:
                print("  - %s（影響 %d・%s）: %s ｜ 参照: %s" % (r["critic"], f["impact"], ",".join(f["frames"]), f["seen"], f["ref"]))
json.dump(out, io.open(os.path.join(S, "crit_score.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
