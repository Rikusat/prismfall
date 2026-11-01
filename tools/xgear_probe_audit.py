# -*- coding: utf-8 -*-
"""v163 §1: 観測量の棚卸し — **寿命 と 観測の遅延** を並べる（docs/56 §5.39）。

  問い = ゲートの観測量は、観測する時刻まで**生き残っているか**。

  🔴 減衰する量（残り CD・残り持続・実体の存否）は、**寿命 ≤ 観測の遅延**になると
     0 を読みうる。「効果は出たのに出ていないと報告する」= 偽陰性のゲート。
     v162 実測: ブレードは 22 ラン中 9 回（41%）これで落ちていた。

  🔴 **式はソースから読む**（手で書き写さない）。
     初版は表に式を手書きしていたが、それでは C++ を元に戻しても表は ✅ のまま =
     陰性対照が効かない（器が自分の前提を検査していない / docs/56 §3-D）。
     → `PracticeEffectProbe` の `case N: return 〜;` を実際に拾う。
     寿命の定数は別の場所に在るので、記号 → 定数名 の対応だけを持つ。

使い方:
  py -3 tools/xgear_probe_audit.py          # 0 = 全行が生き残る / 1 = 違反あり
"""
from __future__ import annotations

import io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ue", "cpp_src", "XGear")

LIFETIME = {
    "SentryT":           "SENTRY_DurSec",
    "GunT":              "GUN_DurSec",
    "AXGearFoxhound":    "FOX_LifeSec",
    "AXGearPhoenix":     "PHX_DurSec",
    "AXGearChain":       "CHAIN_LifeSec",
    "AXGearCrownbearer": "CrownDurSec",
    "AXGearLunaMater":   "MarkGraceSec",
    "AXGearMashProj":    "@MASH_WALL",     # 導出値（飛距離 / 弾速）
    "BladeMeleeCd":      "BLADE_MeleeCdSec",
}
NAMEJA = {
    "0": "ブレード", "1": "マッシュ", "2": "セントリーガン", "3": "4WayGun",
    "4": "フォックスハウンド", "5": "不死鳥", "6": "鎖", "7": "TEST_SLOT",
    "e0": "亜空間", "e1": "冠持ち", "e2": "ルナ・マータ",
}


def read(name):
    p = os.path.join(SRC, name)
    return io.open(p, encoding="utf-8", errors="replace").read() if os.path.exists(p) else ""


def const_of(tuning, name):
    if not name:
        return None
    m = re.search(r"\bconstexpr\s+float\s+" + re.escape(name) + r"\s*=\s*([0-9.]+)f?\s*;", tuning)
    return float(m.group(1)) if m else None


def parse_cases(pawn):
    """PracticeEffectProbe の case を**ソースから**読む。"""
    s = pawn.find("int32 AXGearPawn::PracticeEffectProbe")
    if s < 0:
        return []
    nxt = re.search(r"\n(?:int32|void|float|bool|FString) AXGearPawn::", pawn[s + 40:])
    body = pawn[s: s + 40 + nxt.start()] if nxt else pawn[s:]
    split = body.find("const int32 EIdx = Kind - NKindP;")
    if split > 0:
        d = body.find("default: return 0;", split)
        extra = body[split:d] if d > 0 else body[split:]
        main_ = body[:split] + (body[d:] if d > 0 else "")
    else:
        extra, main_ = "", body
    rows = []
    for tag, seg in (("e", extra), ("", main_)):
        for m in re.finditer(r"case\s+(\d+):", seg):
            tail = seg[m.end(): m.end() + 420]
            r = re.search(r"return\s+([^;]+);", tail)
            if r:
                rows.append((tag + m.group(1), " ".join(r.group(1).split())))
    # 🔴 extra と main の切り出しが重なると同じ case を 2 度拾う（TEST_SLOT で実際に出た）。
    #   件数が水増しされると「全 N 行 ✅」の N が嘘になるので、キーで一意化する。
    seen, uniq = set(), []
    for k, e in rows:
        if k in seen:
            continue
        seen.add(k)
        uniq.append((k, e))
    return uniq


def main():
    tuning, pawn = read("XGearTuning.h"), read("XGearPawn.cpp")
    if not tuning or not pawn:
        print("🔴 ソースが読めない")
        return 2
    m = re.search(r"PracPendDue\.Add\(.*?\+\s*([0-9.]+)f?\s*\);", pawn)
    if not m:
        print("🔴 観測の遅延が見つからない（PracPendDue.Add）= 表を出さない")
        return 1
    delay = float(m.group(1))
    wr, wm = const_of(tuning, "WallRangeM"), const_of(tuning, "WallMps")
    mash = (wr / wm) if (wr and wm) else None

    rows = parse_cases(pawn)
    if not rows:
        print("🔴 case を 1 行も読めていない = 表を出さない（空振りの合格にしない）")
        return 1

    print("=" * 98)
    print("[PROBE-AUDIT] 観測量の棚卸し — **寿命 vs 観測の遅延**（🔴 式はソースから読む）")
    print(f"  観測の遅延 = **{delay:.2f}s**（即時に拾えなかったとき積む再判定）")
    print("=" * 98)
    print(f"  {'種目':<20}{'種別':<13}{'寿命':>9}  {'判定':<27}観測量（ソースの式）")
    print("-" * 98)
    bad = []
    for key, expr in rows:
        label = f"{key:<3}{NAMEJA.get(key, key)}"
        if "KsEffectTally" in expr or "OpenedCount" in expr:
            kind, life, lifes = "発動回数", float("inf"), "∞"
        elif expr.strip() == "0":
            kind, life, lifes = "—", float("inf"), "—"
        else:
            sym = next((s for s in LIFETIME if s in expr), None)
            cname = LIFETIME.get(sym)
            v = mash if cname == "@MASH_WALL" else const_of(tuning, cname)
            kind = "実体の存否" if "CountOf" in expr else "減衰タイマー"
            life = v if v is not None else float("nan")
            lifes = f"{v:.2f}s" if v is not None else "🔴 不明"
        if lifes == "—":
            verdict = "— 除外（仕様で 0）"
        elif life == float("inf"):
            verdict = "✅ 単調増加（いつ見ても残る）"
        elif life != life:
            verdict = "🔴 寿命が解決できない"
            bad.append(label)
        elif life <= delay:
            verdict = "🔴 **寿命 ≤ 遅延**（偽陰性）"
            bad.append(label)
        else:
            verdict = "✅ 寿命 > 遅延"
        print(f"  {label:<20}{kind:<13}{lifes:>9}  {verdict:<27}{expr[:36]}")
    print("-" * 98)
    if bad:
        print(f"  🔴 **寿命 ≤ 遅延 が {len(bad)} 件**: {', '.join(bad)}")
        print("     処方は 2 つ — (a) 回数を数える / (b) 観測を事象に合わせる")
        return 1
    print(f"  ✅ 全 {len(rows)} 行が「観測の時刻まで生き残る」（寿命 ≤ 遅延 は 0 件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
