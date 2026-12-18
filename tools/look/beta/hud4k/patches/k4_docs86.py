# -*- coding: utf-8 -*-
"""HUD4k: docs/86 §8 の「許可表の Cheat の印の口」の数と名前を、足した 2 つ（xgear.CCShotJitter・xgear.CCShotJitterDF）に合わせる。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/docs/86_CC_Network_Design.md"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")
a = "表の Cheat の印の口は 6 個（`xgear.Shell`"
assert s.count(a) == 1
s = s.replace(a, "表の Cheat の印の口は 8 個（`xgear.Shell`")
b = "その間は中央上の知らせと終盤までの時計も出ない・3 以上は合図が出ない = 撮りのランだけで置く〕・`CCHudMock`）。"
assert s.count(b) == 1
s = s.replace(b, "その間は中央上の知らせと終盤までの時計も出ない・3 以上は合図が出ない = 撮りのランだけで置く〕・"
              "`CCShotJitter` と `CCShotJitterDF`〔HUD4k 2026-12-19: 撮る口 17 が撮るコマの「ずらしの番号」（輪郭の処理 TSR の 17 通り・距離場の陰の 4 通り）をそろえる = 決めた番号のコマが来るまで待ってから撮る。"
              "読むのは撮る口 17 の中だけ・手元の描く側の番号を読むだけで、試合の状態・網の口・配る値には触らない。既定 −1 = 読まない〕・`CCHudMock`）。")
io.open(P, "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)
print("ok")
