# -*- coding: utf-8 -*-
# 台本 35: 人の機体の射撃は台本から書かない（試しの口 xgear.CCFeelRigFire 1 = 実の入力の道で撃つ）。bot のアサルトだけ台本が撃たせる
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *
s = load("XGearCCRules.cpp")
s = sub_line(s, "As->Move->bFire = (T >= 10.0f && T < 12.0f);", "As->Move->bFire = (T >= 10.0f && T < 12.0f);", "if (As != Hu) { As->Move->bFire = (T >= 10.0f && T < 12.0f); }   // 人 = xgear.CCFeelRigFire 1（撃ち続ける）")
save("XGearCCRules.cpp", s)
commit()
