# -*- coding: utf-8 -*-
# tune4 監査 f L-3 の台帳の行の直し: heredoc で \\b が 1 つに化け、Python の \b（後退の文字）になって正規表現の語の境が消えた（陰性対照 _T39 が見逃した）= 台本のファイルで書き直す
import io
import json
import re

p = "data/cc_net_registry.json"
d = json.loads(io.open(p, encoding="utf-8").read())
pat = r"(\+\+|--)\s*[\w>.\-]*\bMisfire(N|NextT)\b|(->|\.)Misfire(N|NextT)\s*(=[^=]|[-+*/|&^]=|\+\+|--)"
n = 0
for e in d["server_only_writes"]:
    if "MisfireN" in e["name"]:
        e["pattern"] = pat
        n += 1
assert n == 1
for l, want in [("static void _T39(AXGearCCPawn* P) { ++P->MisfireN; }", True), ("static void _T40(AXGearCCPawn* P) { P->MisfireNextT = 0.f; }", True),
                ("if (P->NetSkill.MisfireSeq != P->MisfireN) { P->NetSkill.MisfireSeq = P->MisfireN; }", False), ("uint8 MisfireN = 0; float MisfireNextT = -1.f;", False)]:
    assert bool(re.search(pat, l)) == want, (l, want)
io.open(p, "w", encoding="utf-8", newline="").write(json.dumps(d, ensure_ascii=False, indent=1) + "\n")
# 化けた文字が台帳の他の所に無いか（後退の文字など 0x00〜0x1F は改行を除いて 0 のはず）
raw = io.open(p, encoding="utf-8").read()
bad = [hex(ord(c)) for c in raw if ord(c) < 0x20 and c not in "\n\r\t"]
assert not bad, bad
print("台帳の行を直した・形の確かめ 4 / 4・制御文字 0")
