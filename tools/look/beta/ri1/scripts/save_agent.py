# -*- coding: utf-8 -*-
"""RI1: 調べ役（読むだけの役）の返りを、会話の記録（JSONL）からそのままファイルへ保存する（親が写し直さない = 写しの欠けを作らない）。
  使い方: py -3 -X utf8 save_agent.py <役の記録.output> <頭の見出しの字> <出すファイル> <ファイルの頭に付ける 1 行>"""
import io
import json
import sys

src, key, dst, head = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
best = ""


def walk(o):
    global best
    if isinstance(o, str):
        if key in o and len(o) > len(best):
            best = o
    elif isinstance(o, dict):
        for v in o.values():
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)


for ln in io.open(src, encoding="utf-8", errors="replace"):
    ln = ln.strip()
    if not ln:
        continue
    try:
        walk(json.loads(ln))
    except Exception:  # noqa: BLE001
        pass
if not best:
    print("🔴 見出しの字が見つからない:", key)
    sys.exit(1)
i = best.index(key)
j = best.rfind("\n", 0, i) + 1
body = best[j:]
for end in ("\n</agent-message>", "\n</system-reminder"):
    k = body.find(end)
    if k >= 0:
        body = body[:k]
lines = body.split("\n")
if sum(1 for x in lines if x.startswith("  ") or not x.strip()) >= len(lines) * 0.95:   # 包みが全部の行に付けた字下げ 2 つを外す
    body = "\n".join(x[2:] if x.startswith("  ") else x for x in lines)
io.open(dst, "w", encoding="utf-8", newline="\n").write("> " + head + "\n\n" + body.rstrip() + "\n")
print("✅ %s ｜ %d 字・%d 行" % (dst, len(body), body.count("\n") + 1))
