# -*- coding: utf-8 -*-
# 台本 28: 走査で止まる点が 0 の時（= 直した後）は、直す前に止まった出発点（盤面 −100, 0 と −99.4, −0.4 = t1_28b.log）から同じ姿で置く = 「同じ所で止まらずに降りる」を見る
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
OLD = '''			if (Bad28.Num() >= 2)
			{
				const FVector2D St = (TestStep == 3) ? Bad28[1] : (Bad28[1] + FVector2D(0.6f, -0.4f));   // 2 回目は出発点を少しずらす
'''
NEW = '''			{
				// 🔴 直した後は走査で止まる点が 0 = 直す前に止まった出発点（t1_28b.log）から同じ姿で置く
				const FVector2D Base28 = (Bad28.Num() >= 2) ? Bad28[1] : FVector2D(-100.f, 0.f);
				const FVector2D St = (TestStep == 3) ? Base28 : (Base28 + FVector2D(0.6f, -0.4f));   // 2 回目は出発点を少しずらす
'''
s = rep(s, OLD, NEW)
OLD2 = '''			}
			else { UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 28 再現 %d: 走査で止まる点が 0 = 置かない"), T, (TestStep == 3) ? 1 : 2); }
'''
s = rep(s, OLD2, "			}" + NL)
save("XGearCCRules.cpp", s)
commit()
