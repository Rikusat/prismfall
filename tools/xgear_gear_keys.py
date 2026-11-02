# -*- coding: utf-8 -*-
"""v182: 「どれが機体の glb か」を決める**唯一の口**。

  🔴 v111 / v115 / v119 / v182 と **4 度**同じ事故を起こしている:
     `startswith("GM_")` のような前方一致で機体を選ぶと、
     命名の違う新しい家族（LEVIATHAN* / INFINITY*_SLP / DISASTAR*_SLP）が
     **一言も言わずに対象外**になる。
     対象外の機体は自分の発光マスクを持たず、**親材の既定（他機のマスク）を着る**。
     「光らない」なら気づくが「**他機のマスクで光る**」は目視では気づけない。
     → Ric 実走 v182「infinity / disastar が leviathan と同じ光」がまさにこれ。

  🔴 本モジュールが唯一の判定器。前方一致は**ここにしか書かない**。
  🔴 さらに **登録簿（data/evo_models.txt）に載っているキーは無条件で機体**とする。
     家族が増えても登録簿に 1 行足すだけで全ツールが追従する（名前で分岐しない）。
  🔴 対象外にしたものは**必ず名前で列挙する**（silent skip の禁止 / docs/13 §12）。
"""
from __future__ import annotations

import io as _io
import os
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = _io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC = os.path.join(REPO, "assets", "ai_processed")
REG = os.path.join(REPO, "data", "evo_models.txt")

# 旧来の機体命名（これ自体は残す。登録簿に載らない旧 9 機を拾うため）
LEGACY_PREFIXES = ("GM_", "GEAR_")


def registry_keys():
    """登録簿が指す全キー（採用行 + 候補行）。C++ の ApplyEvoModel と同じ導出。"""
    out = set()
    if not os.path.exists(REG):
        return out
    for line in _io.open(REG, encoding="utf-8", errors="replace"):
        s = line.strip()
        cand = s.startswith("#") and "|" in s
        if cand:
            s = s[1:].strip()
        elif not s or s.startswith("#"):
            continue
        f = s.split("|")
        if len(f) < 3 or not f[2].strip().endswith(".glb"):
            continue
        out.add(os.path.splitext(f[2].strip())[0].upper().replace("-", "_"))
    return out


def gear_keys(verbose=True):
    """ai_processed の中から**機体の glb** を選ぶ。戻り = (採用キー, 除外した名前)。"""
    reg = registry_keys()
    all_glb = sorted(f for f in os.listdir(PROC) if f.endswith("_ai.glb"))
    keys, skipped = [], []
    for f in all_glb:
        k = f.replace("_ai.glb", "")
        if k.startswith(LEGACY_PREFIXES) or k in reg:
            keys.append(k)
        else:
            skipped.append(k)
    if verbose:
        print("[GEARKEYS] 機体 **%d 件**（旧命名 %d / 登録簿 %d）"
              % (len(keys),
                 sum(1 for k in keys if k.startswith(LEGACY_PREFIXES)),
                 sum(1 for k in keys if k in reg and not k.startswith(LEGACY_PREFIXES))))
        print("[GEARKEYS] 🔴 機体として扱わなかったもの **%d 件**（黙って飛ばさない）:"
              % len(skipped))
        for s in skipped:
            print("             - %s" % s)
    return keys, skipped
