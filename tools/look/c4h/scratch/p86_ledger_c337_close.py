# -*- coding: utf-8 -*-
"""C-4H 段 7: 台帳 C-337 を閉じる（Ric 2026-11-18 の答え = 框ごとの和で測る → 道具の直し p81 → 1 回だけ登録）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "docs", "59_Candidate_Ledger.md")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
anchor = "証拠 = `tools/look/c4h/c4h7/`。\n\n### C-338"
assert s.count(anchor) == 1, s.count(anchor)
s = s.replace(anchor, "証拠 = `tools/look/c4h/c4h7/`。\n"
    "  - 🔴 **閉じた（Ric 2026-11-18 の答え = ①「框ごとの和で測る」）**: 見えの決まりの主色の行 = 「主色（8 框の中央値）≥ 0.50 かつ **框ごとの（主色 + 暖色）の中央値** ≥ 0.90」"
    "（`tools/xgear_cc_freeze.py`・p81・前の数え方 = 中央値の和は参考として同じ行に出す）。build 49 の既定の見え（アサルト ×0.84 + E 系 + 4 対 4）で撮って照合 = ① ✅・② 2 枚が前の基準と違う（11-16 からの見えの変化）・③ ✅ 0.501 / 0.937（前の数え方 0.895）"
    "→ **1 回だけ登録** → 登録の後の照合 ✅（53 件・24 枚 差 0.0%・4 行）・陰性対照（--tamper）❌。🔴 白飛びの芯 1.46%（線 1.5%）= 明るい物（サブ拠点の結晶の樹）を足すときに見張る。"
    "証拠 = `tools/look/c4h/c4h7/freeze_check_default_b49.txt`・`freeze_register_b49.txt`・`freeze_check_after_register_b49.txt`。\n\n### C-338")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p86")
