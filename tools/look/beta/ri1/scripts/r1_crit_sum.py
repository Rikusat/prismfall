# -*- coding: utf-8 -*-
"""批評役の返り（1 節の表）を鍵で効果の名に写して集計する: r1_crit_sum.py <鍵の置き場> <返り.md> <役> [<返り.md> <役> …]"""
import io
import re
import sys
sys.stdout.reconfigure(encoding="utf-8")
JP = dict(stance="構え", breach="破甲", impact="ゲートインパクト", double="制圧 2 倍", panel="加速パネル", boost="加速", wall="壁", slow="スローフィールド", over="オーバードライブ", heal="回復の弾", jam="ジャミングパルス", healf="回復フィールド")
NEW = ["stance", "breach", "impact", "double", "panel", "boost"]; OK = ["wall", "slow", "over", "heal"]; CT = ["jam", "healf"]
kd, rest = sys.argv[1], sys.argv[2:]; P = {}; W = {}
for f, r in zip(rest[::2], rest[1::2]):
    key = {}
    for ln in io.open("%s/%s.txt" % (kd, r), encoding="utf-8"):
        m = re.match(r"(\d\d) = (\w+)", ln)
        if m:
            key[m.group(1)] = m.group(2)
    t = io.open(f, encoding="utf-8").read(); P[r] = {}
    for m in re.finditer(r"^\| *(\d\d) *\|((?: *[\d.]+ *\|)+)", t, re.M):
        v = [float(x) for x in m.group(2).strip().strip("|").split("|")]; P[r][key[m.group(1)]] = v
    s2 = t[t.index("## 2"):t.index("## 3")]; s2 = s2[s2.index("\n") + 1:]; bad = s2[s2.index("素人くさい"):]; bad = bad[:re.search(r"出来[がの]", bad).start()]
    W[r] = [key[n] for n in re.findall(r"^ *\d\. \*\*(\d\d)\*\*", bad, re.M)]
rs = list(P)
print("| 効果 | 類 | " + " | ".join(rs) + " | 平均 | A 層 | B 溜め | C 緩急 | D 質感 | E 読み | F 色 | G 形 | I 馴染み |"); print("|" + "---|" * (3 + len(rs) + 8))
mean = {}
for k in NEW + OK + CT:
    rows = [P[r][k] for r in rs]; ax = [sum(x[i] for x in rows) / len(rows) for i in range(8)]; m = [sum(x[:8]) / 8 for x in rows]; mean[k] = sum(m) / len(m)
    print("| %s | %s | %s | **%.2f** | %s |" % (JP[k], "新" if k in NEW else "合格" if k in OK else "対照", " | ".join("%.2f" % x for x in m), mean[k], " | ".join("%.1f" % x for x in ax)))
a = lambda ks: sum(mean[k] for k in ks) / len(ks)
print("\n新しい 6 つの平均 %.2f ／ 合格した 4 つの平均 %.2f（差 %+.2f・線 −0.20）／ 対照（線だけの 2 つ）%.2f" % (a(NEW), a(OK), a(NEW) - a(OK), a(CT)))
for r in rs:
    lo = min(sum(P[r][k][:8]) / 8 for k in NEW); hi = max(sum(P[r][k][:8]) / 8 for k in CT); w = sum(P[r]["wall"][:8]) / 8
    print("役 %s: 対照 = 線だけの最高 %.2f < 新しい最低 %.2f %s ・ 壁 %.2f %s ｜ 素人くさい 3 つ = %s" % (r, hi, lo, "✅" if hi < lo else "🔴 外す", w, "✅" if w >= 3.5 else "🔴 外す", "・".join(JP[k] + ("（新）" if k in NEW else "") for k in W[r])))
