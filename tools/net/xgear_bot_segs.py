#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bot_segs.py — ロールごとの区間の集計（完成フェーズ 段 7・Ric 2026-11-21）。

  束の jsonl の "segs"（サーバーの [CC-BOT-SEG] の行 = 機体 × 乗っていたロール × 区間）を読むだけ。
  試合の途中でロールを乗り換えた機体の撃破・スキルの数を、乗っていたロールへ付ける（結果の行は最後のロールにまとめて付く）。
  出す物: ロールごとの 乗っていた分・1 分あたりの撃破 / アシスト / 被撃破 / ダメージ / 回復 / 制圧の秒 / Q・E・F の回数。
  確かめ（--check）: 機体ごとに、区間の合計 = 結果の行の数（撃破・アシスト・被撃破・ダメージ）であること。
  使い方:
    py -3 -X utf8 tools/net/xgear_bot_segs.py <束の名前> [--check]
"""
import argparse
import io
import json
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
S5 = os.path.abspath(os.path.join(HERE, "..", "look", "cc_final", "s5"))
RN = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="+")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    rc = 0
    for name in a.names:
        rows = [json.loads(l) for l in io.open(os.path.join(S5, name + ".jsonl"), encoding="utf-8") if l.strip()]
        games = [r for r in rows if "segs" in r and "bots" in r]
        acc = {}
        n_seg = n_swapped = 0
        bad = []
        n_checked = 0
        for g in games:
            per_bot = {}
            for s in g["segs"]:
                n_seg += 1
                d = acc.setdefault(s["role"], {"min": 0.0, "k": 0, "a": 0, "d": 0, "dmg": 0.0, "heal": 0.0, "cap": 0.0, "q": 0, "e": 0, "f": 0, "n": 0})
                d["min"] += max(0.0, s["t1"] - s["t0"]) / 60.0
                for k, kk in (("k", "k"), ("a", "a"), ("d", "d"), ("dmg", "dmg"), ("heal", "heal"), ("cap", "cap"), ("q", "useq"), ("e", "usee"), ("f", "usef")):
                    d[k] += s[kk]
                d["n"] += 1
                pb = per_bot.setdefault(s["name"], {"k": 0, "a": 0, "d": 0, "dmg": 0.0, "heal": 0.0, "cap": 0.0, "e": 0, "f": 0, "n": 0})
                pb["k"] += s["k"]; pb["a"] += s["a"]; pb["d"] += s["d"]; pb["dmg"] += s["dmg"]; pb["n"] += 1
                pb["heal"] += s["heal"]; pb["cap"] += s["cap"]; pb["e"] += s["usee"]; pb["f"] += s["usef"]
            n_swapped += sum(1 for v in per_bot.values() if v["n"] > 1)
            if a.check:
                for b in g["bots"]:
                    pb = per_bot.get(b["name"])
                    n_checked += 1
                    # 比べる欄 = 撃破・アシスト・被撃破・ダメージ・回復・制圧の秒・E・F（E・F は結果の行が 8 ビットで回る = 256 の余りで比べる）。
                    # 🔴 除く欄 = Q: 結果の行は最後のロールの読み（アサルト = ダッシュ / ほか = Q の回数）で 1 つの数にする = 乗り換えた機体では区間の合計と合わない（区間の方が正しい・監査 段 7 b L-3）
                    nseg = pb["n"] if pb else 0
                    if (not pb or pb["k"] != b["k"] or pb["a"] != b["a"] or pb["d"] != b["d"] or abs(pb["dmg"] - b["dmg"]) > 8.0
                            or abs(pb["heal"] - b["heal"]) > 8.0 or abs(pb["cap"] - b["cap"]) > 8.0 or (pb["e"] % 256) != b["usee"] or (pb["f"] % 256) != b["usef"]):
                        bad.append("種 %s 編成 %s %s: 区間の合計 %s 対 結果の行 k %s a %s d %s dmg %s" % (g.get("seed_arg"), g.get("comp_arg"), b["name"], pb, b["k"], b["a"], b["d"], b["dmg"]))
        print("== %s: 区間の行の在る試合 %d / %d・区間 %d・乗り換えた機体（区間 2 つ以上）%d" % (name, len(games), len(rows), n_seg, n_swapped))
        for r in sorted(acc):
            d = acc[r]
            m = max(d["min"], 1e-6)
            print("  %-8s 区間 %3d・乗っていた %6.1f 分 ｜ 1 分あたり: 撃破 %.2f・アシスト %.2f・被撃破 %.2f・ダメージ %5.0f・回復 %5.0f・制圧 %4.1f 秒・Q %.2f・E %.2f・F %.2f" % (
                RN[r] if 0 <= r < 5 else str(r), d["n"], d["min"], d["k"] / m, d["a"] / m, d["d"] / m, d["dmg"] / m, d["heal"] / m, d["cap"] / m, d["q"] / m, d["e"] / m, d["f"] / m))
        if a.check:
            print("  確かめ: 機体 %d のうち、区間の合計が結果の行と違う %d（比べた欄 = 撃破・アシスト・被撃破・ダメージ・回復・制圧の秒・E・F。数の丸めは ±8 まで。除いた欄 = Q）" % (n_checked, len(bad)))
            for b in bad[:8]:
                print("    🔴 " + b)
            if bad or n_checked == 0:
                rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
