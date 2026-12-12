# -*- coding: utf-8 -*-
# tune9 段 1: 台帳の server_only_writes の MoveKind の行の正規表現を直す（heredoc で逆斜線が化けた = \b が後退の字になった）
import io
import json
import os

P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "data", "cc_net_registry.json"))
d = json.loads(io.open(P, encoding="utf-8").read())
n = 0
for e in d["server_only_writes"]:
    if "MoveKind" in e.get("pattern", "") or "MoveKind" in e.get("name", ""):
        e["pattern"] = r"\bG\w*->MoveKind\s*(=[^=]|\+=|-=|\+\+|--)"
        n += 1
assert n == 1, n
bad = [k for k, e in enumerate(d["server_only_writes"]) if any(ord(c) < 0x20 for c in e.get("pattern", ""))]
assert not bad, bad
io.open(P, "w", encoding="utf-8", newline="\n").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
print("fixed", n)
