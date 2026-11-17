# -*- coding: utf-8 -*-
# 🔴 2026-11-17 の電源断（20:41）の後の確かめに使った読むだけの道具（C-4H 段 3）。時刻・パスはこの回の物 = 次に使うときに直す。手順 = HANDOFF の段 3 の現在地 / 台帳 C-317
"""前のセッション（563bd7d6）の X 群の依頼以降の動きを JST で並べる（読むだけ）。"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
F = r"C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\563bd7d6-de5a-47b2-bbe2-540a9655bac0.jsonl"
START = sys.argv[1] if len(sys.argv) > 1 else "2026-11-17T08:40:13"
END = sys.argv[2] if len(sys.argv) > 2 else "9999"
WIDTH = int(sys.argv[3]) if len(sys.argv) > 3 else 900
REPO = "C:\\Users\\佐藤　陸\\prismfall\\prismfall\\"


def jst(ts):
    return "%02d:%s" % ((int(ts[11:13]) + 9) % 24, ts[14:19])


for raw in open(F, encoding="utf-8", errors="replace"):
    try:
        o = json.loads(raw)
    except Exception:  # noqa: BLE001
        continue
    ts = o.get("timestamp") or ""
    if not (START <= ts < END) or o.get("type") != "assistant":
        continue
    for c in (o.get("message") or {}).get("content") or []:
        if not isinstance(c, dict):
            continue
        h = jst(ts)
        if c.get("type") == "text" and c.get("text", "").strip():
            print(h, "TEXT", c["text"].strip().replace("\n", " / ")[:WIDTH])
        elif c.get("type") == "tool_use":
            i = c.get("input", {})
            n = c["name"]
            if n in ("Write", "Edit"):
                print(h, n, i.get("file_path", "").replace(REPO, ""))
            elif n in ("Bash", "PowerShell"):
                print(h, n, (i.get("description") or "")[:150] + ("  [BG]" if i.get("run_in_background") else ""))
            elif n == "Agent":
                print(h, "Agent", (i.get("description") or "")[:150])
            elif n not in ("Read", "Grep", "Glob"):
                print(h, n, json.dumps(i, ensure_ascii=False)[:150])
