# -*- coding: utf-8 -*-
# 網の道具 N-1: 台本 36 が分身の欄（DecoyEndTime）を規則のファイルから書いていた → 書く所を XGearCCSkills.cpp の口 1 つへ（EndDecoysOf）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
A = "for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J) { D->DecoyEndTime = 0.f; } } }"
assert s.count(A) == 3, s.count(A)
s = s.replace(A, "EndDecoysOf(J);")
save("XGearCCRules.cpp", s)

s = load("XGearCCRules.h")
s = ins_after(s, "bool DecoySpotOk(const AXGearCCPawn* Of, const FVector& Loc) const;", ["void EndDecoysOf(const AXGearCCPawn* Of);   // 台本の口: この本体の分身を次の回りで片づける（分身の欄を書くのは XGearCCSkills.cpp だけ = 網の線 N-1）"])
save("XGearCCRules.h", s)

s = load("XGearCCSkills.cpp")
s = ins_before(s, "void UXGearCCRules::TickDecoys()", [
    "void UXGearCCRules::EndDecoysOf(const AXGearCCPawn* Of)",
    "{",
    "\tfor (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == Of) { D->DecoyEndTime = 0.f; } } }",
    "}",
    "",
])
save("XGearCCSkills.cpp", s)
commit()
