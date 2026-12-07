# -*- coding: utf-8 -*-
# 台本 35: 人がアサルトでない時 = どちらのチームでもよいのでアサルトの bot を使う役にし、相手 = そのアサルトの相手のチームの bot
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *
s = load("XGearCCRules.cpp")
OLD = "if (Hu) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move) { if (!As && P->Team == Hu->Team && P->RoleIdx == 0) { As = P; } else if (!Fo && P->Team != Hu->Team) { Fo = P; } } } } }"
NEW = ("if (Hu && !As) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && P->RoleIdx == 0) { As = P; break; } } } }\n"
       "\t\tif (As) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && P != As && P->Team != As->Team) { Fo = P; break; } } } }")
s = rep(s, OLD, NEW)
save("XGearCCRules.cpp", s)
commit()
