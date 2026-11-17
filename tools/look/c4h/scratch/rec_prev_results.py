# -*- coding: utf-8 -*-
# 🔴 2026-11-17 の電源断（20:41）の後の確かめに使った読むだけの道具（C-4H 段 3）。時刻・パスはこの回の物 = 次に使うときに直す。手順 = HANDOFF の段 3 の現在地 / 台帳 C-317
"""前のセッションの指定した tool_use（説明文の部分一致）の結果を出す（読むだけ）。"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
F = r"C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\563bd7d6-de5a-47b2-bbe2-540a9655bac0.jsonl"
keys = sys.argv[1:-1]
width = int(sys.argv[-1])
want = {}
for raw in open(F, encoding="utf-8", errors="replace"):
    try:
        o = json.loads(raw)
    except Exception:  # noqa: BLE001
        continue
    m = o.get("message") or {}
    for c in m.get("content") or [] if isinstance(m, dict) else []:
        if not isinstance(c, dict):
            continue
        if c.get("type") == "tool_use":
            d = (c.get("input") or {}).get("description") or ""
            if any(k in d for k in keys):
                want[c["id"]] = (o.get("timestamp"), d, (c.get("input") or {}).get("command", "")[:600])
        elif c.get("type") == "tool_result" and c.get("tool_use_id") in want:
            ts, d, cmd = want.pop(c["tool_use_id"])
            cc = c.get("content")
            if isinstance(cc, list):
                cc = "\n".join(x.get("text", "") for x in cc if isinstance(x, dict))
            print("=" * 8, ts, d)
            print("CMD:", cmd.replace("\n", " ⏎ "))
            s = str(cc)
            print(s[:width] + ("\n…(+%d)" % (len(s) - width) if len(s) > width else ""))
for k, (ts, d, cmd) in want.items():
    print("=" * 8, ts, d, "→ 結果なし（停電で返っていない）")
