#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_step_check.py — 🔴 v62-8 §4: 「ブースト中に止まる段差高さ」の実測表

Ric 指示: 「実走で止まる段差高さを実測 → 乗り越え or 減速通過へ（原因が capsule/step height /
速度依存かを同定してから根治）」。本ツールは [STEP-STOP] ログを段高の帯ごとに集計して表にする。

[STEP-STOP] の定義（= 「止まった」を速度で定義する）:
  接触の瞬間の水平速度 entry を控え、0.25s 後の残速度 now を測る。
  now < entry × 0.55 または now < 4.0 m/s なら 🔴 止まった。

docs/56 の 4 問への回答:
  (1) 他の駆動源 … 標本は「ブースト中の接触」だけ。ブーストしていない接触は入らない
                   （Ric の症状がブースト限定なので、分母を症状に合わせる）。
  (2) 在る vs 効く … 「接触した」ではなく「その後走れたか」を測る = 体感そのもの。
  (3) 種別の合算  … 段高の帯 × 措置（正面必登/乗越え/カロム/反発/投影）で**分けて**出す。
                   合算すると「平均は速い」で個別の急停止が隠れる。
  (4) 0 件のとき  … 標本 0 の帯は ✅ にせず「標本なし」と出す。全体が 0 件なら 🔴（検査不成立）。

使い方:
  py -3 tools/xgear_step_check.py                        # 既定のログを読む
  py -3 tools/xgear_step_check.py --log <path>
  py -3 tools/xgear_step_check.py --log A.log --log-b B.log   # A/B（BoostStepFix 0 vs 1）
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections import defaultdict

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

DEFAULT_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"
BANDS = [(0.00, 0.15), (0.15, 0.35), (0.35, 0.60), (0.60, 1.10), (1.10, 2.50), (2.50, 99.0)]

LINE = re.compile(
    r"\[STEP-STOP\]\s+(?P<who>\S+)\s+(?P<what>\S+)\s+段高\s+(?P<rise>-?[\d.]+)m\s+"
    r"進入角\s+(?P<deg>-?[\d.]+)°\s+措置=(?P<act>\S+)\s+｜\s+進入\s+(?P<in>[\d.]+)\s+→\s+"
    r"[\d.]+s後\s+(?P<out>[\d.]+)\s+m/s"
)


def parse(path):
    rows = []
    if not os.path.isfile(path):
        print(f"[STEP] 🔴 ログが無い: {path}")
        return rows
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for ln in f:
            m = LINE.search(ln)
            if not m:
                continue
            rows.append({
                "who": m.group("who"), "what": m.group("what"),
                "rise": float(m.group("rise")), "deg": float(m.group("deg")),
                "act": m.group("act"), "in": float(m.group("in")), "out": float(m.group("out")),
                "stopped": "🔴" in ln,
            })
    return rows


def band_of(rise):
    for lo, hi in BANDS:
        if lo <= rise < hi:
            return (lo, hi)
    return BANDS[-1]


def report(rows, label):
    print(f"\n===== [STEP-STOP] 集計: {label}（標本 {len(rows)} 件）=====")
    if not rows:
        print("🔴 標本 0 件 = 検査不成立（ブースト中の接触が一度も起きていない）。"
              "空振りを ✅ にしないこと（docs/56 類型D）")
        return False
    by_band = defaultdict(list)
    for r in rows:
        by_band[band_of(r["rise"])].append(r)
    print("段高帯[m]        | 標本 | 止まった | 停止率 | 残速度比 中央 | 主な措置")
    print("-----------------+------+----------+--------+---------------+------------------")
    worst = 0.0
    for lo, hi in BANDS:
        rs = by_band.get((lo, hi), [])
        if not rs:
            print(f"{lo:>5.2f}〜{hi:<5.2f}      |    0 |        - |      - |             - | 標本なし")
            continue
        n_stop = sum(1 for r in rs if r["stopped"])
        ratios = sorted((r["out"] / r["in"]) if r["in"] > 0.1 else 0.0 for r in rs)
        med = ratios[len(ratios) // 2]
        acts = defaultdict(int)
        for r in rs:
            acts[r["act"]] += 1
        top = ", ".join(f"{k}×{v}" for k, v in sorted(acts.items(), key=lambda kv: -kv[1])[:3])
        rate = n_stop / len(rs)
        worst = max(worst, rate)
        print(f"{lo:>5.2f}〜{hi:<5.2f}      | {len(rs):>4} | {n_stop:>8} | {rate:>5.0%} "
              f"| {med:>13.2f} | {top}")
    # 措置別（合算しない = docs/56 類型C）
    print("\n措置別         | 標本 | 止まった | 停止率")
    print("---------------+------+----------+-------")
    by_act = defaultdict(list)
    for r in rows:
        by_act[r["act"]].append(r)
    for a, rs in sorted(by_act.items(), key=lambda kv: -len(kv[1])):
        n_stop = sum(1 for r in rs if r["stopped"])
        print(f"{a:<14} | {len(rs):>4} | {n_stop:>8} | {n_stop / len(rs):>5.0%}")
    # 止まった個別（正体を名指し = 推測で直さないため）
    stops = [r for r in rows if r["stopped"]]
    if stops:
        print(f"\n止まった接触の正体（上位 10 / 全 {len(stops)} 件）:")
        for r in sorted(stops, key=lambda r: -r["in"])[:10]:
            print(f"  🔴 {r['what']} 段高{r['rise']:.2f}m 角{r['deg']:.0f}° "
                  f"{r['act']} {r['in']:.1f}→{r['out']:.1f} m/s")
    print(f"\n最悪の帯の停止率 = {worst:.0%}")
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=DEFAULT_LOG)
    ap.add_argument("--log-b", default="")
    a = ap.parse_args()
    ok = report(parse(a.log), os.path.basename(a.log))
    if a.log_b:
        ok &= report(parse(a.log_b), os.path.basename(a.log_b) + "（A/B 対照）")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
