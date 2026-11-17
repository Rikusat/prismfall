# -*- coding: utf-8 -*-
"""C-4H 段 4: 可動橋の見えの監査 = 批評役 4 体の結果の集計（tools/look/lb0/crit_score.py の写し）。
札 → P / Q / R へ戻す・基準ごとの点・影響度の和・同点の規則（criteria.md）・陰性 / 陽性の対照・見た順の癖。
  py -3 -X utf8 crit_score.py <crit_assign_<回>.json> [<出力 json>]"""
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ORDER = list("PMJOUWVK")
JA = {"P": "仮組みに見えない", "M": "材と石の言語", "J": "動く部品のつながり", "O": "来歴の読み", "U": "立った姿", "W": "倒れた姿", "V": "倒れる途中",
      "K": "大きさと据わり"}
NB = len(ORDER)
NEG_MEAN, NEG_TOT = 1.0, 4      # criteria.md の「対照の判定」
assign = json.load(io.open(sys.argv[1], encoding="utf-8"))
rows = []
for cid, a in assign.items():
    r = json.load(io.open(a["out"], encoding="utf-8"))
    for pos, key in ((1, "first"), (2, "second")):
        tag, kind = a[key]["tag"], a[key]["kind"]
        st = r["sets"][tag]
        rows.append({"critic": cid, "kind": kind, "pos": pos, "scores": {k: int(st["scores"][k]) for k in ORDER}, "findings": st["findings"],
                     "overall": st.get("overall", ""), "guess": r.get("relation_guess", "")})
out = {"rows": rows}
print("■ 点（批評役 × 組・0〜10）")
print("| 批評役（見た順）| 組 | " + " | ".join(ORDER) + " | 計 /%d |" % (10 * NB))
for r in rows:
    print("| %s（%d 番目）| %s | %s | %d |" % (r["critic"], r["pos"], r["kind"], " | ".join(str(r["scores"][k]) for k in ORDER), sum(r["scores"].values())))


def stats(kind):
    S = [r for r in rows if r["kind"] == kind]
    st = {}
    for k in ORDER:
        sc = [r["scores"][k] for r in S]
        st[k] = {"mean": sum(sc) / len(sc), "min": min(sc), "max": max(sc),
                 "impact": sum(f["impact"] for r in S for f in r["findings"] if f["criterion"] == k),
                 "frames": sum(len(f["frames"]) for r in S for f in r["findings"] if f["criterion"] == k),
                 "n_find": sum(1 for r in S for f in r["findings"] if f["criterion"] == k)}
    return S, st


for kind, title in (("P", "組み込み後（P・南東）"), ("R", "組み込み前（R・南東・仮の形）")):
    S, st = stats(kind)
    rank = sorted(ORDER, key=lambda k: (-st[k]["impact"], -(10 - st[k]["mean"]), -st[k]["frames"], ORDER.index(k)))
    print("\n■ %s = 基準ごとの平均・幅・影響度の和 → 直す順（同点の規則）" % title)
    print("| 順 | 基準 | 平均 | 最小〜最大 | 影響度の和（%d 体）| 発見の数 | 框の数の和 |" % len(S))
    for i, k in enumerate(rank):
        s = st[k]
        print("| %d | %s %s | %.2f | %d〜%d | %d | %d | %d |" % (i + 1, k, JA[k], s["mean"], s["min"], s["max"], s["impact"], s["n_find"], s["frames"]))
    print("計の平均 %.2f / %d（%s）" % (sum(st[k]["mean"] for k in ORDER), 10 * NB, "・".join(str(sum(r["scores"].values())) for r in S)))
    out["stat_" + kind], out["rank_" + kind] = st, rank


def pair(cid, k1, k2):
    a = [r for r in rows if r["critic"] == cid and r["kind"] == k1][0]
    b = [r for r in rows if r["critic"] == cid and r["kind"] == k2][0]
    return a, b, {k: b["scores"][k] - a["scores"][k] for k in ORDER}


print("\n■ 陰性対照（P と Q = 同じ造りの鏡映の対）")
neg = 0
for cid in ("C1", "C2"):
    a, b, d = pair(cid, "P", "Q")
    ab = sum(abs(v) for v in d.values())
    neg += ab
    ok = ab / NB <= NEG_MEAN and abs(sum(d.values())) <= NEG_TOT
    print("  %s: Q − P = %s ｜ 差の絶対値の平均 %.2f（≤ %.1f）・合計の差 %+d（|差| ≤ %d）→ %s ｜ P は %d 番目に見た" % (
        cid, " ".join("%s%+d" % (k, v) for k, v in d.items() if v) or "全基準 0", ab / NB, NEG_MEAN, sum(d.values()), NEG_TOT, "✅" if ok else "🔴", a["pos"]))
    print("     関係の見立て: %s" % a["guess"])
print("\n■ 陽性対照（P と R = 組み込み前の仮の形）")
pos = 0
for cid in ("C3", "C4"):
    a, b, d = pair(cid, "R", "P")
    ab = sum(abs(v) for v in d.values())
    pos += ab
    print("  %s: P − R = %s ｜ 差の絶対値の和 %d・合計の差 %+d ｜ P は %d 番目に見た" % (
        cid, " ".join("%s%+d" % (k, v) for k, v in d.items() if v) or "全基準 0", ab, sum(d.values()), b["pos"]))
    print("     関係の見立て: %s" % a["guess"])
print("  差の絶対値の和: 陽性 %d ／ 陰性 %d → %s（陽性 > 2 × 陰性）" % (pos, neg, "✅" if pos > 2 * neg else "🔴"))
print("\n■ 見た順の癖（後に見た組 − 先に見た組 の合計）")
for cid in assign:
    a = [r for r in rows if r["critic"] == cid and r["pos"] == 1][0]
    b = [r for r in rows if r["critic"] == cid and r["pos"] == 2][0]
    print("  %s: 先 %s %d → 後 %s %d（%+d）" % (cid, a["kind"], sum(a["scores"].values()), b["kind"], sum(b["scores"].values()),
                                          sum(b["scores"].values()) - sum(a["scores"].values())))
print("\n■ 発見事項（組 P・直す順）")
for k in out["rank_P"]:
    print("【%s %s】" % (k, JA[k]))
    for r in [r for r in rows if r["kind"] == "P"]:
        for f in r["findings"]:
            if f["criterion"] == k:
                print("  - %s（影響 %d・%s）: %s ｜ 水準: %s" % (r["critic"], f["impact"], ",".join(f["frames"]), f["seen"], f["ref"]))
if len(sys.argv) > 2:
    json.dump(out, io.open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
