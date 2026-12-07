# -*- coding: utf-8 -*-
# p_fix_b の続き: 規則のファイルに落とし口の表の include（台本 33 ④）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
s = ins_after(s, '#include "XGearCCBoard.h"', ['#include "XGearCCExt.h"     // 台本 33 ④: 落とし口の表'])
save("XGearCCRules.cpp", s)
commit()
