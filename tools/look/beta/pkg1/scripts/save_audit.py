# -*- coding: utf-8 -*-
"""PKG1: 監査役の返り（引き渡しの文）を、会話の記録から取り出して保存する。使い方: save_audit.py <頭の字> <末尾の字> <出すファイル>"""
import io
import json
import sys

P = r"C:\Users\佐藤　陸\.claude\projects\C--Users------prismfall-prismfall\267517e0-2cb4-4a34-a600-61210131c463.jsonl"
head, tail, out = sys.argv[1], sys.argv[2], sys.argv[3]
best = ""


def walk(o):
    global best
    if isinstance(o, dict):
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)
    elif isinstance(o, str):
        i = o.find(head)
        j = o.rfind(tail)
        if i >= 0 and j > i and (j - i) > len(best):
            best = o[i:j + len(tail)]


for ln in io.open(P, encoding="utf-8", errors="replace"):
    if head not in ln:
        continue
    try:
        walk(json.loads(ln))
    except Exception:  # noqa: BLE001
        pass
lines = best.split("\n")
lines = [lines[0]] + [l[2:] if l.startswith("  ") else l for l in lines[1:]]
io.open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines).strip() + "\n")
print(len(best), len(lines))
