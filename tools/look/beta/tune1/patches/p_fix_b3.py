# -*- coding: utf-8 -*-
# 監査 2 破-2 の続き（台本 32 ⑤ が名指し = 点火している分身 0 / 2）: 生まれた時の入力にブーストの鍵が入っていない = 最初の刻みで点火が切れ、残量が点火の線の下なので点け直せない
#   → 生まれた時の入力に、本体で効いている点火を入れる（ビット 16 の間だけ = 切の時は前のまま）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSkills.cpp")
s = sub_line(s, "D->SetDrive(1.f, Steer, false);", "D->SetDrive(1.f, Steer, false);",
             "D->SetDrive(1.f, Steer, false, (RTune & 16) != 0 && Of->Move->bBoosting);   // 🔴 監査 2 破-2: 生まれた時から本体の点火を写す（最初の刻みで切れると、残量が線の下の時に点け直せない）")
save("XGearCCSkills.cpp", s)
commit()
