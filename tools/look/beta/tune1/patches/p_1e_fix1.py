# -*- coding: utf-8 -*-
# 1e の直し 1（台本 28 の後の走査が名指し）: 飛行の床の高さを「真ん中の標本」で返していた = 坂の道では船体の高い側が先に床へ着き、着地の高さへ届かずに降下が止まった
#   （自動の着地の点 551 のうち 41 が道〔CCK_CLS_ROAD〕で止まる）。→ 前の読み（SampleFloor）と同じ「足元でいちばん高い床」を返す
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCMovement.cpp")
s = sub_line(s, "OutZ = (ZC > -1e8f) ? ZC : ZMax;", "OutZ = (ZC > -1e8f) ? ZC : ZMax;", "OutZ = ZMax;   // 足元でいちばん高い走れる面 = 船体の高さ（坂で高い側が刺さらない = 地上の床の読みと同じ）")
save("XGearCCMovement.cpp", s)
commit()
