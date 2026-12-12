# -*- coding: utf-8 -*-
# tune8 3 回目: 組 6〜8 では補助 8（続けて跳ね返るほど、跳ね返る当たりの下限を上げる）を既定で外す（補助 = 15 → 7）。
#   測った（ラン proto_f_w_r0 ほか・補助 15）: 最初の当たりは 27 件とも跳ね返るが、押し続けた 2 回目以降の当たり 33 件のうち 13 件が跳ね返らず、4 件は 9.6 → 0.2 m/s のように止まった
#   = Ric の「止まる 0 件」に合わない（上限 16 でピタッと止まった件と同じ仕組み）。補助 7 で同じ台本 = 当たり 31 件・面へ 4 m/s より速いのに跳ね返らなかった 0 件・止まった 0 件。
#   補助 8 は tune7 の強い押す力（押し付けたまま 1 秒ごとに跳ね続けた）への手当て = 3 回目は押す力が弱い（一定 2.4 m/s² + 周期）ので要らない。戻す = xgear.CCProtoAssist 15
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCPawn.cpp")
a = "18.f, 6.f, 15, 2, 1.f, 0.f,"
assert s.count(a) == 3, s.count(a)
s = s.replace(a, "18.f, 6.f, 7, 2, 1.f, 0.f,")
a = "//   🔴 tune8 3 回目: 組 6〜8 = 組 4 の浮きと滑りのまま"
assert s.count(a) == 1
s = s.replace(a, "//   🔴 tune8 3 回目: 組 6〜8 は補助 = 7（補助 8「続けて跳ね返るほど下限を上げる」を外した = 押し続けた 2 回目以降の当たりで止まらない）" + tp.NL + tp.TAB + a)
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("r7 ok")
