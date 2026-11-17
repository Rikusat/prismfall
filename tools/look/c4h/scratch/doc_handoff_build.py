# -*- coding: utf-8 -*-
# C-4H の閉じ: HANDOFF のゲートの行へ「どのビルドで測ったか」の 1 行
import os
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
p = os.path.join(REPO, "HANDOFF.md")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "走らせる前に表の穴 2 つを直した（C-298）。\n"
assert s.count(a) == 1, s.count(a)
s = s.replace(a, "走らせる前に表の穴 2 つを直した（C-298）。追加の陰性対照 18 / 18・旋回半径は軌跡の円でも v/ω と 0.3% 以内。\n"
                 "> 🔴 **どのビルドで測ったか = REPORT_C4H §2.0**: 盤面 B の組 1・3 と組 2 ブースト有りの行列・縁・コアの内部は build10〜12（動きのコードは build11 から最終と同じ・build10 の 3 本は縁の直しの前）。"
                 "組 0 の縁は C-2P の数。取り直すなら 4 ジョブ・約 15 分（REPORT §7）= Ric の判断。\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok")
