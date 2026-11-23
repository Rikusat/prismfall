# -*- coding: utf-8 -*-
"""p253d — 取り返しの間の色（紫）の既定を決めた: (0.62, 0.28, 1.00) → (0.36, 0.03, 1.00)。
   枚で比べた 3 つ（框 fg2・場面 3・C:/xgear_tools/board/wv1・wv1q・wv1r）:
     (0.62, 0.28, 1.00) = 薄い藤色（彩度 0.15・道具の名前付けで「白」）/ (0.50, 0.04, 1.00) = 赤紫（赤の側の桃色に近い）/ (0.36, 0.03, 1.00) = 青寄りの紫（青とも桃色とも違う）
   値 = xgear.LBParam GlowMidR / GlowMidG / GlowMidB で試せる（🔴 框のリグは「A に戻す」で LBParam を消す = B の命令に書く）。
   py -3 -X utf8 tools/look/cc_final/p253d_mid_purple.py"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearTuning.h")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for a, b in (("constexpr float GlowMidR         = 0.62f;", "constexpr float GlowMidR         = 0.36f;"),
             ("constexpr float GlowMidG         = 0.28f;", "constexpr float GlowMidG         = 0.03f;")):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p253d ok")
