# -*- coding: utf-8 -*-
"""L-B 段 1・2 の批評の集計（段 0 の crit_score と同じ規則）。組: Z = L-B の前 / S1 = 段 1 だけ / S2 = 段 1 + 2。
   C1 = (Z, S2)・C2 = (S2, Z)・C3 = (S1, S2)・C4 = (S2, S1)。順を逆にした対の平均 = 見た順の癖を打ち消した差。
   使い方: py -3 crit_score2.py <assign.json の名前（lb2 の中）> [短い発見の一覧 = --find]"""
import io, json, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
S = os.path.dirname(os.path.abspath(__file__))
ORDER = list("MALRSEPDNGCHK")
JA = {"M": "材の情報量", "A": "大気の層", "L": "光の段階と減衰", "R": "岩・石の形の密度", "S": "影の質", "E": "発光の芯と減衰", "P": "仮組みに見える物が無い",
      "D": "密度の向き", "N": "反復が目立たない", "G": "接地と浮遊", "C": "結晶", "H": "意匠の読み", "K": "大きさの手掛かり"}
assign = json.load(io.open(os.path.join(S, sys.argv[1]), encoding="utf-8"))
rows = []
for cid, a in assign.items():
    if not os.path.exists(a["out"]):
        print("🔴 結果が無い:", cid)
        continue
    r = json.load(io.open(a["out"], encoding="utf-8"))
    for pos, key in ((1, "first"), (2, "second")):
        tag, kind = a[key]["tag"], a[key]["kind"]
        st = r["sets"][tag]
        rows.append({"critic": cid, "kind": kind, "pos": pos, "scores": st["scores"], "findings": st["findings"], "overall": st.get("overall", ""), "guess": r.get("relation_guess", "")})
print("| 批評役（見た順）| 組 | " + " | ".join(ORDER) + " | 計 /130 |")
for r in rows:
    print("| %s（%d 番目）| %s | %s | %d |" % (r["critic"], r["pos"], r["kind"], " | ".join(str(r["scores"][k]) for k in ORDER), sum(r["scores"][k] for k in ORDER)))


def mean_kind(kind, crit=None):
    rs = [r for r in rows if r["kind"] == kind and (crit is None or r["critic"] in crit)]
    return {k: sum(r["scores"][k] for r in rs) / max(1, len(rs)) for k in ORDER}, len(rs)


print("\n■ 順を逆にした対の平均（基準ごと）")
for name, crit, ka, kb in (("L-B の前 → 段 1 + 2", ("C1", "C2"), "Z", "S2"), ("段 1 だけ → 段 1 + 2", ("C3", "C4"), "S1", "S2")):
    a, na = mean_kind(ka, crit)
    b, nb = mean_kind(kb, crit)
    if not na or not nb:
        continue
    print("  %s（%d 体）: %s %.1f → %s %.1f（%+.1f）｜ %s" % (name, na, ka, sum(a.values()), kb, sum(b.values()), sum(b.values()) - sum(a.values()),
                                                   " ".join("%s %.1f→%.1f" % (k, a[k], b[k]) for k in ORDER)))
s2, n2 = mean_kind("S2")
print("\n■ 段 1 + 2（組 S2・%d 体）の平均 %.2f / 130 ｜ 段 0 の時点 38.25" % (n2, sum(s2.values())))
print("\n■ 見た順の癖（後 − 先）")
for cid in assign:
    rs = sorted([r for r in rows if r["critic"] == cid], key=lambda r: r["pos"])
    if len(rs) == 2:
        print("  %s: 先 %s %d → 後 %s %d（%+d）｜ %s" % (cid, rs[0]["kind"], sum(rs[0]["scores"].values()), rs[1]["kind"], sum(rs[1]["scores"].values()),
                                                  sum(rs[1]["scores"].values()) - sum(rs[0]["scores"].values()), rs[0]["guess"][:120]))
P = [r for r in rows if r["kind"] == "S2"]
stat = {}
for k in ORDER:
    sc = [r["scores"][k] for r in P]
    imp = sum(f["impact"] for r in P for f in r["findings"] if f["criterion"] == k)
    nfr = sum(len(f["frames"]) for r in P for f in r["findings"] if f["criterion"] == k)
    stat[k] = {"mean": sum(sc) / max(1, len(sc)), "impact": imp, "frames": nfr}
rank = sorted(ORDER, key=lambda k: (-stat[k]["impact"], -(10 - stat[k]["mean"]), -stat[k]["frames"], ORDER.index(k)))
print("\n■ 直す順（組 S2・同点の規則）: " + " → ".join("%s（影響 %d・平均 %.1f）" % (k, stat[k]["impact"], stat[k]["mean"]) for k in rank))
if "--find" in sys.argv:
    print("\n■ 発見事項（組 S2・影響 ≥ 3）")
    for k in rank:
        for r in P:
            for f in r["findings"]:
                if f["criterion"] == k and f["impact"] >= 3:
                    print("  - [%s %d %s %s] %s" % (k, f["impact"], r["critic"], ",".join(f["frames"]), f["seen"][:230]))
json.dump({"rows": rows, "stat": stat, "rank": rank}, io.open(os.path.join(S, sys.argv[1].replace("_assign.json", "_score.json")), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
