#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_orb_balance.py — 🔴 bot の索敵半径ごとの回収比（v122）。

由来 = v122（ディレクター裁定）。`BotOrbSeekRM = 90m` は**人間の知覚**
（実ライトの届く 18m 前後 + 画面内）と釣り合っていない。
**特別扱いをせず**（= 案 D の「自機優先」を採らず）索敵を狭めて釣り合わせる。

🔴 判定基準（裁定どおり）:
  **自機が 0 でないこと、かつ bot も 0 でないこと。**
  どちらかが 0 になる値は採らない。

🔴 ただし**適正値は機械では決まらない**:
  無人ランの自機は **bot と同じ脳**で走るので、
  「**見えている山へ意図して向かう**」という人間の行動が再現されない。
  機械で言えるのは「**比が動くこと**」までで、最終判定は Ric 実走（B17）。

使い方:
  py -3 tools/xgear_orb_balance.py <log...>
"""
import io
import os
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MAIN = re.compile(
    # 🔴 実ログは `粒 **129 個**` = **個が太字の内側**。`**129** 個` と書いて一致しなかった
    #   （v122 で実際に踏んだ。「捨てた理由を出す」設計にしておいたので気づけた）
    r"\[ORB-CENSUS\] 粒 \*\*(\d+) 個\*\*（消滅/回収）｜ 自機が回収 \*\*(\d+)\*\* / "
    r"bot が回収 \*\*(\d+)\*\* ｜ 自機に \*\*4m 以内まで来た (\d+)\*\* / "
    r"\*\*12m 以内 (\d+)\*\* / 24m 以内 (\d+)")
COND = re.compile(r"\[ORB-CENSUS\] 条件: 吸着半径 \*\*([\d\.]+)m\*\* / bot の索敵半径 \*\*(\d+)m\*\*")
BREAK = re.compile(r"\[ORB-CENSUS\] 内訳: 回収 \*\*(\d+)\*\* / \*\*寿命切れ（取りこぼし）(\d+)\*\*")
# 🔴 同じ型の誤りを 2 回踏んだ（v122）: **太字の内側に単位が入っている**。
#   実ログ = `→ 残り **0.00pt**（bot）` なのに `\*\*[\d\.\-]+\*\*` と書いて一致しなかった。
#   （粒の `**129 個**` も同様）→ **単位まで含めて書く**。
FIRE = re.compile(r"\*\*段(\d+) 発射\*\*（(.+?) / コスト ([\d\.]+)pt.*?）"
                  r"→ 残り \*\*[\d\.\-]+pt\*\*（(.+?)）")

rows = []
skipped = []
for p in sys.argv[1:]:
    try:
        T = io.open(p, encoding="utf-8", errors="replace").read()
    except OSError:
        continue
    m, c, b = MAIN.search(T), COND.search(T), BREAK.search(T)
    if not m:
        skipped.append((os.path.basename(p), "[ORB-CENSUS] が無い"))
        continue
    if not c:
        # 🔴 「条件」行は v122 で足した。無いログは**どの半径で測ったか判らない**ので使わない。
        #   黙って捨てると「本数が足りている」と誤解するので、**捨てた理由を出す**。
        skipped.append((os.path.basename(p), "条件行が無い（v121 以前のビルド）= 半径不明"))
        continue
    fires = FIRE.findall(T)
    rows.append({
        "file": os.path.basename(p),
        "seek": int(c.group(2)), "pickup": float(c.group(1)),
        "total": int(m.group(1)), "self": int(m.group(2)), "bot": int(m.group(3)),
        "near4": int(m.group(4)), "near12": int(m.group(5)), "near24": int(m.group(6)),
        "expired": int(b.group(2)) if b else -1,
        "ks_bot": sum(1 for f in fires if "bot" in f[3]),
        "ks_self": sum(1 for f in fires if "bot" not in f[3]),
    })

if skipped:
    print("  ⚠ **使わなかったログ %d 本**（理由つき = 黙って捨てない）:" % len(skipped))
    for fn, why in skipped:
        print("     %-24s %s" % (fn, why))
if not rows:
    print("🔴 使えるログが 0 本（上の理由を見ること）")
    sys.exit(2)

by = defaultdict(list)
for r in rows:
    by[r["seek"]].append(r)

print("=" * 108)
print("[ORB-BAL] bot の索敵半径ごとの回収比（v122）")
print("=" * 108)
print("  %-7s %-3s %7s %8s %8s %9s %10s %9s" %
      ("索敵m", "n", "粒", "自機", "bot", "自機率", "寿命切れ", "bot KS発射"))
best = []
for s in sorted(by, reverse=True):
    g = by[s]
    n = len(g)
    tot = sum(x["total"] for x in g) / n
    sf = sum(x["self"] for x in g) / n
    bt = sum(x["bot"] for x in g) / n
    ex = sum(x["expired"] for x in g) / n
    ks = sum(x["ks_bot"] for x in g) / n
    rate = sf / max(1e-9, sf + bt)
    # 🔴 裁定の基準: 自機 0 も bot 0 も採らない
    ok = (sf > 0) and (bt > 0)
    print("  %-7d %-3d %7.1f %8.1f %8.1f %8.1f%% %10.1f %9.1f  %s"
          % (s, n, tot, sf, bt, 100.0 * rate, ex, ks,
             "✅ 採用可" if ok else ("🔴 自機 0" if sf <= 0 else "🔴 bot 0")))
    if ok:
        best.append((s, rate, ks, ex))

print("-" * 108)
print("  🔴 **判定基準 = 自機 0 でない かつ bot 0 でない**（裁定）")
if best:
    print("  **採用可の候補**: " + " / ".join("%dm（自機率 %.1f%% / bot KS %.1f 回）"
                                             % (s, 100 * r, k) for s, r, k, _ in best))
else:
    print("  🔴 **採用可の値が無い** — 振り幅を変えて測り直すこと")
print("  ⚪ **適正値は機械では決まらない**（無人ランの自機は bot と同じ脳で走る）。")
print("     機械が言えるのは『比が動くこと』まで。最終判定は Ric 実走（B17）。")
print("  **分母 = ラン %d 本 / 水準 %d**" % (len(rows), len(by)))
print("=" * 108)
