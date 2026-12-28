# -*- coding: utf-8 -*-
"""役の返りのうち「渡しの道具（SubagentHandback）の中身」を、会話の記録（JSONL）からそのまま保存する。
  save_agent.py は「見出しの字を含む一番長い文」を選ぶ = 役が途中で書いた下書きを拾う事が在る（2026-12-28 に 1 回起きた）→ 渡しの道具を使った役はこちらで。
  使い方: py -3 -X utf8 save_handback.py <役の記録.jsonl> <出すファイル> <ファイルの頭に付ける 1 行>"""
import io
import json
import sys

src, dst, head = sys.argv[1], sys.argv[2], sys.argv[3]
msgs = []
for ln in io.open(src, encoding="utf-8", errors="replace"):
    try:
        d = json.loads(ln)
    except Exception:  # noqa: BLE001
        continue
    c = (d.get("message") or {}).get("content")
    for b in c if isinstance(c, list) else []:
        if b.get("type") == "tool_use" and b.get("name", "").endswith("SubagentHandback"):
            msgs.append(b["input"].get("message", ""))
if not msgs:
    print("🔴 渡しの道具の行が無い（この役は普通の返り = save_agent.py を使う）")
    sys.exit(1)
io.open(dst, "w", encoding="utf-8", newline="\n").write("> " + head + "\n\n" + msgs[-1].rstrip() + "\n")
print("✅ %s ｜ 渡し %d 回目を保存・%d 字・%d 行" % (dst, len(msgs), len(msgs[-1]), msgs[-1].count("\n") + 1))
