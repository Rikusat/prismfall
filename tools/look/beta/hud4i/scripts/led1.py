# -*- coding: utf-8 -*-
"""HUD4i: 台帳 C-394 に、名指しできた原因を書き足す（行の後ろに 1 行）。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/docs/59_Candidate_Ledger.md"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")
i = s.index("### C-394 ")
j = s.index("### C-395 ")
add = ("- → **原因を名指しした（HUD4i 2026-12-18・`tools/look/beta/hud4i/REPORT_hud4i.md` §1）**: 動いていたのは「コアの印を囲む輪」ではなく、"
       "**試合開始の合図（区切りの帯）の広がる輪 2 本**（`XGearCCHUDLook.cpp` の `DrawLookTop`・`LArc` = 36 本の短い線 = 継ぎ目が目盛りに見えた）。"
       "半径は合図の歳（世界の時刻）で決まり、撮る口 17 が時間を止める瞬間の歳がランごとに 0〜1 フレーム分ずれる（輪は 10 ms で 0.83 px 広がる）。"
       "開発の版 4 本で、枚の半径から逆算した歳とログの間隔が 1.5 ms 以内で合った。昼の基準 = 1.0175 秒・製品の版 m6 = 1.0077 秒。意図した動き = 撮る時に合図の歳をそろえて止める。\n\n")
assert add[:20] not in s
body = s[i:j].rstrip("\n") + "\n" + add
s = s[:i] + body + s[j:]
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
