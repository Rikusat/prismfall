#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""luna_reach_check.py — 🔴 §2b.2「なすりつけは必ず可能か」の幾何検算（docs/57 §3）

## なぜ実装前にやるか

docs/57 の死の経路は「猶予 20s 以内に誰かへなすりつけられなければ執行」。
**なすりつけが幾何的に不可能な配置が存在するなら、それは「気づけないまま死ぬ」**であり
§2b.2 に反する。実装してから体感で確かめるのでは遅い（定数を決める前に判る話）。

## 何を計算するか

F-2 は角丸正方形のループ（`XGLoopPerimM()` = 4·2(A−Rc) + 2πRc）。
7 機が**最も散った**とき、最寄りの相手までの弧長は周長/7。
これを**いちばん遅い機体**で走ったときの所要時間と猶予を比べる。

  ① 静的最悪 … 相手が動かない（= 到達の下限保証）
  ② 逃走最悪 … 相手が全力で逃げる（= 追いつけるかは速度差で決まる）

②が成立しない配置があること自体は設計どおり（だから Clash や押しのけ、
複数の相手、閉ループという地形が用意されている）。本検算の目的は
**①が余裕をもって成立すること**と、**②が破れる条件を数字で明示すること**。

    py -3 tools/luna_reach_check.py
    py -3 tools/luna_reach_check.py --grace 20 --players 7
"""
from __future__ import annotations

import argparse
import math
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

# XGearTuning.h と同じ値（変えたら両方を直すこと）
F2_LOOP_A = 120.0
F2_LOOP_RC = 55.0
XFER_RM = 8.0          # docs/57 §2 条件A の半径
XFER_HOLD = 0.8        # 同 留まる秒数

# FHndClassSpec の VMax（XGearTuning.h）× EvoVmax
CLASSES = {
    "ASSAULT": 10.0, "RUSH": 12.5, "BULK": 8.125, "AGILE": 9.375, "PHANTOM": 10.625,
}
EVO_VMAX = (1.00, 1.06, 1.12)


def perim() -> float:
    return 4.0 * (2.0 * (F2_LOOP_A - F2_LOOP_RC)) + 2.0 * math.pi * F2_LOOP_RC


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grace", type=float, default=20.0, help="MARK_GraceSec")
    ap.add_argument("--players", type=int, default=7)
    a = ap.parse_args()

    P = perim()
    slow = min(CLASSES.values())
    fast = max(CLASSES.values())
    # 最寄りまでの弧長（最も散った配置）。半径 8m 以内に入ればよいので差し引く。
    gap = P / a.players
    need = max(0.0, gap - XFER_RM)

    print(f"[REACH] F-2 ループ周長 = {P:.1f}m（A={F2_LOOP_A} Rc={F2_LOOP_RC}）")
    print(f"[REACH] {a.players} 機が最も散ったときの最寄りまでの弧長 = {gap:.1f}m")
    print(f"[REACH] なすりつけ半径 {XFER_RM:.0f}m を引いた走行距離 = {need:.1f}m")
    print(f"[REACH] 猶予 = {a.grace:.0f}s / 留まり {XFER_HOLD:.1f}s を差し引いた走行可能時間 = "
          f"{a.grace - XFER_HOLD:.1f}s")
    print()

    print("① 静的最悪（相手が動かない = 到達の下限保証）")
    ok_all = True
    rows = []
    for name, v in sorted(CLASSES.items(), key=lambda kv: kv[1]):
        for e, k in enumerate(EVO_VMAX):
            vv = v * k
            t = need / vv + XFER_HOLD
            ok = t <= a.grace
            ok_all = ok_all and ok
            if e == 0:
                rows.append((name, vv, t, ok))
    for name, vv, t, ok in rows:
        print(f"   {name:8s} evo1 {vv:5.2f} m/s → 到達 {t:5.1f}s "
              f"{'✅' if ok else '🔴'}（猶予 {a.grace:.0f}s）")
    tw = need / (min(CLASSES.values()) * EVO_VMAX[0]) + XFER_HOLD
    print(f"   → **最悪（いちばん遅い機体）でも {tw:.1f}s**。"
          f"余裕 {a.grace - tw:.1f}s（{(a.grace - tw) / a.grace * 100:.0f}%）"
          f" {'✅ 成立' if ok_all else '🔴 不成立'}")
    print()

    print("② 逃走最悪（相手が全力で逃げる）")
    print(f"   いちばん遅い {slow:.2f} m/s が いちばん速い {fast:.2f} m/s から逃げられると"
          f" 速度差 {slow - fast:+.2f} m/s = **追いつけない**")
    print("   → これは設計どおり成立しない。だから docs/57 は次を用意している:")
    print("      ・条件B **Clash で即時**（正面から当たれば速度差は関係ない）")
    print("      ・相手は 1 人ではない（閉ループ上に 6 機。全員が同時に最速で逃げ続けはしない）")
    print("      ・非標的 bot は『完全回避ではない』（§4・狩りの都合で近づく）")
    print("      ・押しのけ（ショット/マッシュ）は**近づけない**側の手段であって、")
    print("        近づく側が詰む手段ではない")
    print()

    verdict = ok_all
    print(f"[REACH] 判定: {'✅ ①が全機体・全 evo で成立（実装してよい）' if verdict else '🔴 ①が破れる = 猶予か速度を調整すること'}")
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
