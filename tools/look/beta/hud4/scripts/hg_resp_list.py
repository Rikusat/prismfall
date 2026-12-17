# -*- coding: utf-8 -*-
"""HUD4g: リスポーンの画面の撮る口 17 の項目を作る。引数 = 下げの値の並び（カンマ区切り・"" = 口を置かない = build_f5 の前の枚）
   時刻 = 残り 6.0 / 5.0 / 4.9 / 4.75 / 0.74 / 0.00 / 出撃の後の縮み（残り 0 から 0.33 秒）→ xgear.CCResp4MockAt = 10 − 残り（縮みは 10.33）。
   🔴 縮みの時刻は最後（出撃の帯が実時間で動き続けて後の枚を汚す）。時刻ごとに待ちの項目 2 つ（数の替わりの 0.16 秒の膨らみを捨てる）"""
import sys
MOM = [("r600", 4.0), ("r500", 5.0), ("r490", 5.1), ("r475", 5.25), ("r074", 9.26), ("r000", 10.0), ("rsh", 10.33)]
dys = sys.argv[1].split(",") if len(sys.argv) > 1 and sys.argv[1] else [""]
it = []
for nm, t in MOM:
    at = "xgear.CCResp4MockAt=%g" % t
    it += ["w1%s@%s" % (nm, at), "w2%s@%s" % (nm, at)]
    for d in dys:
        it.append(("%s_d%s@%s+xgear.CCResp4RingDY=%s" % (nm, d, at, d)) if d != "" else ("%s_b@%s" % (nm, at)))
pre = "xgear.CCRole 0, xgear.CCBots 0, xgear.CCBotPlayer 0, xgear.CCIdleFwd 0, xgear.CCFxSet 0, xgear.CCSkyT 330, xgear.CCHudMock 3, xgear.CCResp4MockRun 1, xgear.CCResp4MockAt 8.85, xgear.CCResp4BlinkAt 1, xgear.CCH4KillMock 1"
print("%s, xgear.CCShotList %s, xgear.CCShotPair 17" % (pre, "/".join(it)))
