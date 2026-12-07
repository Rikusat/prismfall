# -*- coding: utf-8 -*-
# 台本 38: 走る相手を 7 m 南の筋へ（同じ筋だと止まっている相手にぶつかって押していた = 「止まっていた」が動き、「走っていた」が止まる）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *
s = load("XGearCCRules.cpp")
s = sub_line(s, "O->PlaceAt(FVector2D(95.f, 0.f), 0.f); F1->PlaceAt(FVector2D(125.f, 0.f), 0.f); F2->PlaceAt(FVector2D(112.f, 0.f), 0.f);", "F2->PlaceAt(FVector2D(112.f, 0.f), 0.f);", "F2->PlaceAt(FVector2D(112.f, -7.f), 0.f);", nth=1)
save("XGearCCRules.cpp", s)
commit()
