#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_livelog.py — 🔴「いま書かれているログ」を決める唯一の関数（docs/13 §14 の構造対策）

## なぜ要るか（実際に踏んだ事故）

UE は `XGear5.log` が**他プロセスに掴まれている**と、黙って `XGear5_2.log` へ逃げる。
このとき検証ツールが `XGear5.log` を決め打ちで読んでいると、**古いランの結果を
今のランの結果として読む**。ログは存在し、行も豊富にあるので、
「読むファイルを間違えた」ことに気づく手がかりが無い。

v55 で実際にこれをやった:
  - 終了不能になった UE（ゾンビ）が `XGear5.log` を掴み続けた
  - 新しいランは `XGear5_2.log` に書かれた
  - 決め打ちで `XGear5.log` を読み、**36 分前のランの数字**を見て
    「BuildTag が v54 のまま」「粒が 1 個浮いている」と誤った結論を 2 つ出した
CLAUDE.md の警告そのもの:
  「**『0 件』を結論にする前に、同じログに他のタグが在るかを確認する。**」
  ここではさらに一段手前 —— **そもそも読むファイルが正しいか**を機械で決める。

## 規則
- `Saved/Logs/XGear5*.log` のうち **最終更新が最も新しいもの**を「生きているログ」とする
- `*-backup-*` は除外（UE 自身が退避した過去ラン）
- 明示的にパスが渡されたらそれを優先（版間比較で固定ログを読む用途があるため）
- 🔴 選んだ理由を**必ず印字**する（silent に別ファイルへ切り替わらない = 事故の再発防止）
"""
from __future__ import annotations

import glob
import os
import sys

LOG_DIR = r"C:\UE\XGear5\Saved\Logs"


def live_log(explicit: str | None = None, quiet: bool = False) -> str:
    """いま書かれているログのパスを返す。"""
    if explicit:
        if not quiet:
            print(f"[LOG] 明示指定: {explicit}", flush=True)
        return explicit
    cands = [
        p for p in glob.glob(os.path.join(LOG_DIR, "XGear5*.log"))
        if "-backup-" not in os.path.basename(p)
    ]
    if not cands:
        # 🔴 黙って既定へ落ちない。無いなら無いと言う（欠落を SKIP にしない = docs/13 §16）
        raise FileNotFoundError(f"🔴 {LOG_DIR} に XGear5*.log が無い")
    cands.sort(key=os.path.getmtime, reverse=True)
    best = cands[0]
    if not quiet:
        others = [os.path.basename(p) for p in cands[1:]]
        note = f"（他に {', '.join(others)} があるが古い）" if others else ""
        print(f"[LOG] 生きているログ = {os.path.basename(best)}{note}", flush=True)
    return best


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(live_log(sys.argv[1] if len(sys.argv) > 1 else None))
