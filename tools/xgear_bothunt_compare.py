#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bothunt_compare.py — v62-11 の A/B 比較表（[BOT-HUNT] / docs/59 C-16・C-19・C-20）

🔴 何を比べる道具か:
   根治（v62-11）と陰性対照（`xgear.BotFix11 0` = v62-10 挙動）を、**同じ定義で**並べる。
   v62-10 のログも同じ列で読めるので、「版をまたいだ before/after」も同じ表に載る。

🔴 この道具が意図的に**しない**こと:
   ・「狩っている機数」だけで良し悪しを言うこと。
     v62-10 は **HUNT で走り回る道中に機会ネット（枝の外・22m）が当たる**ので、
     瞬間値は高く出る。**一方で 1 機が数百秒ロックアウトされていた**（無狩り最長）。
     → **瞬間値と持続値の両方**を出し、片方だけで判定しない（docs/56 類型C の時間版）。
   ・窓を後から広げて数字を良く見せること（docs/56 §1e）。

使い方:
   py -3 tools/xgear_bothunt_compare.py <log...> [--label a=b ...]
"""
from __future__ import annotations

import argparse
import io
import os
import re
import sys
from collections import Counter

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_bothunt_check import load  # noqa: E402  同じパーサを使う（別実装にしない）

BAND = (240.0, 300.0)   # 🔴 判定帯 = PE 在庫が健在なのに v62-10 が 0.0% だった帯
                        #   300 以降は王の刻（PE 退去 = 設計どおり）なので判定に使わない


def clamp_rows(d):
    """試合後（SessionTime 飽和後）を落とす。check 側と同じ手続き（窓を揃える）。"""
    rows = d["rows"]
    if not rows:
        return []
    tcap = max(float(r["t"]) for r in rows)
    first = min((float(r["wt"]) for r in rows if float(r["t"]) >= tcap - 1e-6), default=None)
    if first is not None:
        rows = [r for r in rows if float(r["wt"]) <= first + 1.5]
    return rows


def band_stats(rows, lo, hi):
    sub = [r for r in rows if lo <= float(r["t"]) < hi]
    if not sub:
        return None
    ran = sum(1 for r in sub if not (r["sel"].startswith("未実行") or r["sel"].startswith("除外")))
    hunt = sum(1 for r in sub if r["hunt"] != "0")
    st = Counter(r["st"] for r in sub)
    return dict(n=len(sub), sel=100.0 * ran / len(sub), hunt=100.0 * hunt / len(sub),
                collect=st["COLLECT"], huntst=st["HUNT"], flee=st["FLEE"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    a = ap.parse_args()

    print("=" * 118)
    print(f"■ v62-11 A/B 比較   判定帯 = t={BAND[0]:.0f}〜{BAND[1]:.0f}s"
          f"（PE 在庫が健在なのに v62-10 が選定実行率 0.0% だった帯）")
    print("  🔴 300s 以降は王の刻 = PE 退去（設計どおり）なので判定に使わない")
    print("=" * 118)
    hdr = (f"{'ラン':<12}{'BotFix11':>9}{'選定%':>8}{'狩%':>7}"
           f"{'COL/HUN/FLE (帯内 bot-秒)':>28}{'無狩り最長':>11}{'PE捕獲':>8}{'狩っている%':>11}")
    print(hdr)
    print("-" * 118)
    for p in a.logs:
        d = load(p)
        rows = clamp_rows(d)
        if not rows:
            print(f"{os.path.basename(p):<12} 🔴 [BOT-HUNT] 行なし")
            continue
        b = band_stats(rows, *BAND)
        tot = d["total"]
        # 🔴 設定は**ログ自身が名乗る**（ファイル名や引数から推測しない = docs/56 類型A）。
        #   v62-10 のログにはこの欄が無いので「—」= 「その版には cvar が存在しない」と出す。
        fix = (tot.get("fix") if tot else None) or "—"
        name = os.path.basename(p).replace(".log", "")
        if not b:
            print(f"{name:<12}{fix:>9}  （判定帯に標本なし）")
            continue
        streak = float(tot["streak"]) if tot else -1
        hp = float(tot["nhp"]) if tot else -1
        print(f"{name:<12}{fix:>9}{b['sel']:>8.1f}{b['hunt']:>7.1f}"
              f"{b['collect']:>10d}/{b['huntst']:<4d}/{b['flee']:<4d}      "
              f"{streak:>9.0f}s{d['pe_score_events']:>8d}{100.0 - hp:>10.0f}%")
    print("-" * 118)
    print("  列の読み: 選定% = 獲物選定コードが実行された bot-秒の割合（C-16 の直接指標）")
    print("            狩%   = 「狩っている」定義（PE 目標 / 直近 3s の網 / 生存ドローン）を満たす bot-秒")
    print("            FLE   = 帯内の FLEE bot-秒。**取り込み後は 0 が正**（v21 M-3 の演出）")
    print("            無狩り最長 = 試合全体を通じて 1 機が連続で狩らなかった最長秒（持続の指標）")
    print("  🔴 判定は「選定% が 0 から戻ったか」と「無狩り最長が短くなったか」の**両方**で見る。")
    print("     狩% だけで見ない — v62-10 は HUNT で走る道中に機会ネット（枝の外）が当たるので")
    print("     瞬間値は高く出るが、同時に 1 機が数百秒ロックアウトされていた。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
