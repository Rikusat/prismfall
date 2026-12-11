# -*- coding: utf-8 -*-
# tune8 段 B: 試作の地上の式の間、今のブーストの計器を回復させる（地上の試作は計器を使わないが、オペレーターの飛行中は今の式 = 計器を使う）。
#   測った（ラン proto_ho_r3）: 飛行中に Space で 1.00 → 0.13 まで減り、着地した後の試作の間 0.13 のまま = 次の飛行でブーストがほとんど使えない。
#   直し = 試作の式で踏む刻みは、今の式の「離している時」と同じ回復（待ち BoostRegenDelay の後、BoostRegenSec 秒で満）+ 空にした後のロックを外す。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
s = tp.load("XGearCCMovement.cpp")
a = T + "const FProtoCfg& P = Proto;" + NL + T + "++ProtoSteps;"
assert s.count(a) == 1, s.count(a)
b = (a + NL
     + T + "// 🔴 tune8: 今のブーストの計器（飛行中だけ使う）を、地上の試作の間に回復させる = 今の式の「離している時」と同じ。空にした後のロックも外す" + NL
     + T + "bBoostLock = false;" + NL
     + T + "BoostIdleT += Dt;" + NL
     + T + "if (BoostIdleT >= BoostRegenDelay) { BoostMeter = FMath::Min(1.f, BoostMeter + Dt / FMath::Max(BoostRegenSec, 0.05f)); }")
s = s.replace(a, b)
tp.save("XGearCCMovement.cpp", s)
tp.commit()
print("b2 ok")
