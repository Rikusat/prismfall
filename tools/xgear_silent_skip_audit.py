# -*- coding: utf-8 -*-
"""v172 §3: **黙って飛ばす経路**の棚卸し（docs/56 §5.40 / docs/13 §12）。

  🔴 silent skip は「**やった**」と「**やらなかった**」を区別できなくする。
     conform が接頭辞に合わない 35 件を一言も言わずに対象外にしていたのが実例
     （v171 で是正）。同じ型が他に無いかを**全数で数える**。

  探す形（3 つ）:
    ① `continue` / `return` の直前に**条件だけ**があり、ログが無い（静かな離脱）
    ② `startswith(` / `endswith(` で対象を絞っている（名前での選別 = 漏れが静か）
    ③ `if os.path.exists(...)` で分岐し、無い側に何も言わない

  🔴 **列挙だけ。直さない**（本版の指示）。
     ここに出たものが全部欠陥とは限らない（正当な早期 return もある）。
     目的は「**どこが静かか**」の一覧を作ること。

使い方:
  py -3 tools/xgear_silent_skip_audit.py
"""
from __future__ import annotations

import io
import os
import re
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.abspath(__file__))
LOGGY = ("print(", "UE_LOG", "log_", "warn", "🔴", "raise", "SystemExit")


def main() -> int:
    hits = {"名前で選別": [], "静かな離脱": [], "存在で分岐": []}
    nfile = 0
    for base, _d, files in os.walk(ROOT):
        if any(x in base for x in (".git", "__pycache__", "cpp_src")):
            continue
        for fn in sorted(files):
            if not fn.endswith(".py") or fn.startswith("xgear_silent_skip"):
                continue
            nfile += 1
            path = os.path.join(base, fn)
            rel = os.path.relpath(path, ROOT)
            lines = io.open(path, encoding="utf-8", errors="replace").read().splitlines()
            for i, ln in enumerate(lines):
                s = ln.strip()
                win = " ".join(lines[max(0, i - 2): i + 3])
                quiet = not any(k in win for k in LOGGY)
                # ② 名前での**資産の**選別（= 取りこぼしが静かに起きる所）
                #   🔴 初版は startswith/endswith を全部拾い 76 件出したが、
                #      大半は引数解析や文字列操作で**資産を飛ばしていない**。
                #      探しているのは「ファイル一覧を名前で絞る」形だけ。
                if (re.search(r"\.(startswith|endswith)\(", s)
                        and re.search(r"listdir|glob|walk|iterdir|for\s+f|for\s+fn", win)
                        and "--" not in s):
                    hits["名前で選別"].append((rel, i + 1, s[:90], quiet))
                # ① 静かな離脱（条件つき continue / return）
                elif re.match(r"^(if|elif).+:\s*(continue|return)\b", s) and quiet:
                    hits["静かな離脱"].append((rel, i + 1, s[:90], True))
                # ③ 存在で分岐
                elif "os.path.exists(" in s and s.startswith(("if ", "elif ")) and quiet:
                    hits["存在で分岐"].append((rel, i + 1, s[:90], True))

    print("=" * 96)
    print("[SILENT-SKIP] 黙って飛ばす経路の棚卸し（🔴 列挙のみ・直さない）")
    print(f"  走査 {nfile} ファイル（tools/*.py / cpp_src は対象外）")
    print("=" * 96)
    total = 0
    for kind, rows in hits.items():
        quiet_rows = [r for r in rows if r[3]]
        total += len(quiet_rows)
        print(f"\n■ {kind}: **{len(quiet_rows)} 件**（うち近傍にログが無いもの）")
        for rel, ln, src, _q in quiet_rows[:12]:
            print(f"   {rel}:{ln}")
            print(f"      {src}")
        if len(quiet_rows) > 12:
            print(f"   … 他 {len(quiet_rows) - 12} 件")
    print("-" * 96)
    print(f"  🔴 **計 {total} 件**。全部が欠陥ではない（正当な早期 return もある）。")
    print("     目的は「どこが静かか」の一覧。直すのは別版。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
