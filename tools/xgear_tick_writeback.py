#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_tick_writeback.py — 🔴 v156: **毎 tick の書き戻し**を機械で見つける。

なぜ要るか（同じ型が 2 回出た）
------------------------------
| 版 | 書き戻していた場所 | 打ち消されていたもの |
|---|---|---|
| v62-16 | `AXGearMob::Tick()` の `SetActorHiddenInGame` | `DieMob()` が立てた「隠し」 |
| 🔴 v156 | `TickKingRift()` の `EmissiveMul = 9.f` | 生成時に入れた `26`（先端の発光） |

どちらも **「別の場所が決めた値」を Tick が毎フレーム上書きしていた**。
🔴 記憶で防ぐのをやめ、**機構で一覧にする**（docs/56 §1i）。

何を出すか
----------
Tick 系の関数の中で、**外から決まる値**へ代入している箇所を列挙する。
🔴 **直さない。一覧だけ**（正当なものも多いので、判断は人間がする）。

  py -3 tools/xgear_tick_writeback.py            # 一覧
  py -3 tools/xgear_tick_writeback.py --check    # 除外登録にないものがあれば ❌

除外登録 = `data/tick_writeback_ok.json`（理由つき。理由の無い除外は書けない）
"""
import argparse
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
SRC = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear")
OKFILE = os.path.join(ROOT, "data", "tick_writeback_ok.json")

# 🔴 「別の場所が決めた値」= 設定値・可視・状態。ここに当たる代入を拾う。
TARGETS = [
    (r'SetScalarParameterValue\(\s*TEXT\("(\w+)"\)\s*,\s*([-\d.]+)f?\s*[\*\)]', "材のパラメータ"),
    (r'SetVectorParameterValue\(\s*TEXT\("(\w+)"\)', "材のパラメータ"),
    (r'SetActorHiddenInGame\(\s*(true|false)\s*\)', "可視フラグ"),
    (r'SetVisibility\(\s*(true|false)\s*\)', "可視フラグ"),
    (r'SetIntensity\(\s*([-\d.]+)f?\s*\)', "ライト強度"),
    (r'SetAttenuationRadius\(', "ライト半径"),
]

# Tick 系とみなす関数名
TICKY = re.compile(r'\bvoid\s+\w+::(\w*Tick\w*)\s*\(')


def fn_at(lines, idx):
    """その行が属する関数名（直前の `::名前(` を遡って探す）。"""
    # 🔴 v156: 遡り幅は **400 行では足りない**（TickKingRift は 400 行超）。
    #   陰性対照で「戻したのに検出されない」が出て気づいた = 検査自身の穴だった。
    for i in range(idx, max(-1, idx - 1500), -1):
        m = re.search(r'\bvoid\s+(\w+)::(\w+)\s*\(', lines[i])
        if m:
            return m.group(1) + "::" + m.group(2)
    return "(不明)"


def scan():
    hits = []
    for fn in sorted(os.listdir(SRC)):
        if not fn.endswith(".cpp"):
            continue
        lines = io.open(os.path.join(SRC, fn), encoding="utf-8").read().splitlines()
        # Tick 系の関数の行範囲を求める
        ticky = []
        for i, l in enumerate(lines):
            if TICKY.search(l):
                ticky.append(i)
        if not ticky:
            continue
        for i, l in enumerate(lines):
            owner = fn_at(lines, i)
            if "Tick" not in owner:
                continue
            s = l.strip()
            if s.startswith("//"):
                continue
            for pat, kind in TARGETS:
                m = re.search(pat, s)
                if m:
                    # 🔴 リテラル（定数の写し）が入っているものを優先的に疑う
                    lit = bool(re.search(r'\b\d+\.\d+f\b|\btrue\b|\bfalse\b', s))
                    hits.append({
                        "file": fn, "line": i + 1, "fn": owner, "kind": kind,
                        "literal": lit, "code": s[:110],
                    })
                    break
    return hits


def key(h):
    return "%s:%d" % (h["file"], h["line"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()

    hits = scan()
    ok = {}
    if os.path.exists(OKFILE):
        ok = json.loads(io.open(OKFILE, encoding="utf-8").read()).get("ok", {})

    W = 100
    print("=" * W)
    print("[TICK-WB] 🔴 Tick 内で「別の場所が決めた値」へ代入している箇所（直さない・一覧のみ）")
    print("          由来 = v62-16（可視フラグ）/ v156（EmissiveMul）の 2 回。記憶でなく機構で見る。")
    print("=" * W)
    unlisted = []
    for h in hits:
        k = key(h)
        mark = "⚪ 既知" if k in ok else ("🔴 **要確認**" if h["literal"] else "⚠ 未登録")
        print("  %-28s %-34s %-10s %s" % (k, h["fn"][:34], h["kind"], mark))
        print("      %s" % h["code"])
        if k in ok:
            print("      ⚪ 理由: %s" % ok[k])
        else:
            unlisted.append(h)
    print("-" * W)
    print("  **分母 = %d 件**（Tick 内の代入）｜ 既知 %d / 未登録 **%d**"
          % (len(hits), len(hits) - len(unlisted), len(unlisted)))
    if unlisted:
        print("  🔴 未登録のうち**リテラル代入**は、別の場所が決めた値を打ち消している可能性がある。")
        print("     正当なら data/tick_writeback_ok.json へ**理由つきで**登録すること。")
    print("[TICK-WB] %s" % ("🔴 未登録あり" if (a.check and unlisted) else "✅ 一覧のみ（判断は人間）"))
    return 1 if (a.check and unlisted) else 0


if __name__ == "__main__":
    sys.exit(main())
