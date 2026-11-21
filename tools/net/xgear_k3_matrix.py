#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_k3_matrix.py — 「ロールを 1 つ抜いた編成」どうしの総当たりの集計（完成フェーズ 段 7・docs/90 K3）。

  入力 = tools/net/xgear_bot_batch.py の jsonl（xgear.CCBotComp = 10 + 抜く役 A × 5 + 抜く役 B・役 0 A / 1 D / 2 S / 3 O / 4 J）。
  出す数:
    - 役 X を抜いたチームの勝ち数 / 試合数（X ごと）= 50% から動いているか。勝ちが少ない = その役が要る（抜くと弱い）。
    - 抜く役の組（X 抜き 対 Y 抜き）ごとの勝ち・点。
    - 側（A / B）の勝ち数（側の偏りが混ざっていないか）。
  🔴 bot で測った偏り（bot のスキルの使い方に依る）。人の強さの証拠ではない。
  使い方: py -3 -X utf8 tools/net/xgear_k3_matrix.py tools/look/cc_final/s5/k3_omit.jsonl [--line 0.5]
"""
import io
import json
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

R = ["A", "D", "S", "O", "J"]
RN = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    rows = [json.loads(l) for l in io.open(sys.argv[1], encoding="utf-8") if l.strip()]
    rows = [r for r in rows if int(r.get("comp", 0)) >= 10 and not r.get("fail")]
    if not rows:
        print("🔴 総当たりの行が無い（編成 ≥ 10）")
        return 1
    win = [0] * 5
    n = [0] * 5
    pts = [0.0] * 5
    side = [0, 0]
    pair = {}
    for r in rows:
        c = int(r["comp"]) - 10
        oa, ob = c // 5, c % 5
        w = int(r.get("winner", -1))
        sa, sb = float(r.get("scoreA", 0)), float(r.get("scoreB", 0))
        n[oa] += 1
        n[ob] += 1
        pts[oa] += sa
        pts[ob] += sb
        if w == 0:
            win[oa] += 1
            side[0] += 1
        elif w == 1:
            win[ob] += 1
            side[1] += 1
        k = (min(oa, ob), max(oa, ob))
        d = pair.setdefault(k, [0, 0, 0])   # 小さい方を抜いた側の勝ち・大きい方を抜いた側の勝ち・試合
        d[2] += 1
        if w >= 0:
            lo_won = (w == 0 and oa == k[0]) or (w == 1 and ob == k[0])
            d[0 if lo_won else 1] += 1
    print("試合 %d ｜ 側の勝ち A %d / B %d" % (len(rows), side[0], side[1]))
    print("役を抜いたチームの勝ち（少ない = その役が要る）:")
    moved = 0
    for i in range(5):
        if n[i] == 0:
            continue
        rate = win[i] / float(n[i])
        mv = abs(rate - 0.5) >= 0.10
        moved += 1 if mv else 0
        print("  %s 抜き ｜ 勝ち %d / %d = %d%%・平均の点 %.0f ｜ %s" % (RN[i], win[i], n[i], round(rate * 100), pts[i] / n[i], "50% から 10 ポイント以上 動いた" if mv else "50% の近く（動いていない）"))
    print("組ごと（左を抜いた側の勝ち — 右を抜いた側の勝ち / 試合）:")
    for k in sorted(pair):
        d = pair[k]
        print("  %s 抜き 対 %s 抜き ｜ %d — %d / %d" % (R[k[0]], R[k[1]], d[0], d[1], d[2]))
    print("[K3-MATRIX] 50%% から動いた役 %d / 5" % moved)
    return 0


if __name__ == "__main__":
    sys.exit(main())
