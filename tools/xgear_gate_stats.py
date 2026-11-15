# -*- coding: utf-8 -*-
"""v163 §2: ゲートごとの **n と 成功率** を出す（docs/56 §5.38）。

  🔴 1 ランの ✅ は確率的な故障を通す。
     v162 実測 = **41% 落ちるゲートが、その 1 ランでは ✅** だった。
  🔴 ゲートは 2 種類ある。行ごとにどちらかを明記する:
       決定論的 … 同じ入力なら必ず同じ結果（設定値の一致・静的走査）→ n=1 でよい
       間欠的   … 操作・発火・タイミングが絡む（確認部屋のボタン等）→ n を大きく取る
  🔴 **分母と網羅率**も出す。同じ版が ✅8/未測定0 にも ✅5/未測定3 にもなるのは、
     ランのコマンドで**測れる行が変わる**ため。分母を書かない表は比べられない。

入力: 反復ランで集めた `runN|<gate_table の 1 行>` 形式のファイル
使い方:
  py -3 tools/xgear_gate_stats.py <runs.txt>
"""
from __future__ import annotations

import io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# 🔴 v164: 種別は **gate_table の KINDS を単一真実源**にする。
#   初版は同じ分類を 2 本持ち、ツリーが「決定論的（表）/ 間欠的（統計）」と食い違った。
#   同じ事実を 2 箇所に書くと必ず片方が古くなる（docs/56 §3-M）。
_KIND_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "xgear_gate_table.py")
_TITLE2KIND = {}
try:
    _src = io.open(_KIND_SRC, encoding="utf-8", errors="replace").read()
    _kinds = dict(re.findall(r"'(\w+)':\s*'(決定論的|間欠的|致命的)'", _src))
    for _m in re.finditer(r"dict\(key='(\w+)',\s*title='([^']+)'", _src):
        if _m.group(1) in _kinds:
            _TITLE2KIND[_m.group(2).lstrip("🔴 ")] = _kinds[_m.group(1)]
except OSError:
    pass
# 🔴 L-C 段 C: 本試合の最低 fps のゲート（別のコマンドのラン = tools/xgear_match_fps.py）の行の種別も、その道具から読む（ここに書き写さない）
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import xgear_match_fps as _MF
    _TITLE2KIND.update(_MF.GATE_KINDS)
except Exception:  # noqa: BLE001
    pass
# 最低 n は種別から導く（決定論的 1 / 間欠的 20 / 致命的 20）
_NEED = {"決定論的": 1, "間欠的": 20, "致命的": 20}


def classify(name):
    for title, kind in _TITLE2KIND.items():
        if title and (title in name or name in title):
            return (kind, _NEED[kind])
    return ("🔴 未分類", 20)


def main():
    if len(sys.argv) < 2 or not os.path.exists(sys.argv[1]):
        print("🔴 入力ファイルが要る: py -3 tools/xgear_gate_stats.py <runs.txt>")
        return 2
    raw = io.open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()

    # 🔴 分母は**生成器自身の集計行**から採る。
    #   行の取りこぼし（反復ランの grep が 未測定 行を拾えていなかった）があっても、
    #   分母だけは縮まない = 「網羅率 100%」と嘘をつかない。
    denom, unmeasured = None, None
    for line in raw:
        m = re.search(r"分母 = (\d+) ゲート.*未測定\s*(\d+)", line)
        if m:
            denom, unmeasured = int(m.group(1)), int(m.group(2))
    runs, tally = set(), {}
    for line in raw:
        # 🔴 v179: `run3|` も `3|` も受ける。
        #   生成器（xgear_gate_runs.py）は `3|` を書き、本ツールは `run3|` を期待していた
        #   = **1 行も読めず「表を出さない」**で終わった。片方だけ直すと次にまたズレるので、
        #   読む側を広げたうえで書く側も `run3|` に揃えた（両方直す）。
        m = re.match(r"(?:run)?(\d+)\|\s*(.+)", line)
        if not m:
            continue
        run, body = "run" + m.group(1), m.group(2)
        # 判定の記号で行を分類（表の整形に依存しないよう記号で拾う）
        if "🔴 未測定" in body:
            verdict = "未測定"
        elif "❌" in body:
            verdict = "NG"
        elif "✅" in body:
            verdict = "OK"
        else:
            continue
        # 🔴 行頭の 🔴（「🔴 起動する（筆頭）」）で名前が空になり、未測定行が
        #   丸ごと落ちていた（= 分母が縮んで網羅率 100% と嘘をつく）。先に剥がす。
        name = re.split(r"\s{2,}|✅|❌", body.lstrip("🔴 "))[0].strip().rstrip("🔴").strip()
        # 生成器自身の見出し・集計行はゲートではない
        if (not name or name.startswith("**") or "分母" in name
                or name.startswith("[") or "ゲート表" in name):
            continue
        runs.add(run)
        t = tally.setdefault(name, {"OK": 0, "NG": 0, "未測定": 0})
        t[verdict] += 1

    if not tally:
        print("🔴 1 行も読めていない = 表を出さない（空振りの合格にしない）")
        return 1

    N = len(runs)
    print("=" * 100)
    print(f"[GATE-STATS] ゲートごとの n と成功率（反復ラン **{N} 本**）")
    print("=" * 100)
    print(f"  {'ゲート':<22}{'性質':<10}{'最低n':>6}{'実n':>5}{'成功率':>9}  判定")
    print("-" * 100)
    measured = 0
    shortfall, flaky = [], []
    for name, t in tally.items():
        kind, need = classify(name)
        n = t["OK"] + t["NG"]
        if n == 0:
            print(f"  {name:<22}{kind:<10}{need:>6}{0:>5}{'—':>9}  🔴 未測定（この経路では走らない）")
            continue
        measured += 1
        rate = 100.0 * t["OK"] / n
        bad = []
        if n < need:
            bad.append(f"🔴 n 不足({n}<{need})")
            shortfall.append(name)
        if rate < 100.0:
            bad.append(f"🔴 **{t['NG']}/{n} 落ちる**")
            flaky.append(name)
        print(f"  {name:<22}{kind:<10}{need:>6}{n:>5}{rate:>8.1f}%  "
              + ("  ".join(bad) if bad else "✅"))
    total = denom if denom else len(tally)
    print("-" * 100)
    print(f"  🔴 **分母 = {total} ゲート**（生成器の集計行から）／ 測れた **{measured}** ／ "
          f"網羅率 **{100.0 * measured / total:.0f}%**")
    if unmeasured:
        print(f"  🔴 **未測定 {unmeasured} 件** — この経路（practice+lookdev）では走らない行がある。"
              f"ランのコマンドを書かずに ✅ の数だけ比べない。")
    if shortfall:
        print(f"  🔴 標本が足りない: {', '.join(shortfall)}")
    if flaky:
        print(f"  🔴 間欠的に落ちる: {', '.join(flaky)}")
        return 1
    if measured < total:
        print("  🔴 未測定が残る = 合格ではない（走らせるか、落とす理由を書くこと）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
