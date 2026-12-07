# -*- coding: utf-8 -*-
# 台本 35: 人がアサルトの時は相手を 9 m 先へ（追いカメラの中心の線が床に当たる手前 = 14 m 先では弾が相手の下を通った）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *
s = load("XGearCCRules.cpp")
s = sub_line(s, "As->PlaceAt(FVector2D(108.f, 0.f), 0.f); Fo->PlaceAt(FVector2D(122.f, 0.f), 180.f);", "Fo->PlaceAt(FVector2D(122.f, 0.f), 180.f);", "Fo->PlaceAt(FVector2D((Hu == As) ? 117.f : 122.f, 0.f), 180.f);")
save("XGearCCRules.cpp", s)
commit()
