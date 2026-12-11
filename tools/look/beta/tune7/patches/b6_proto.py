# -*- coding: utf-8 -*-
# tune7 段 B の直し 3（ロールの重なり・オペレーターの飛行 = ラン proto_role3b）: 飛んでいる間は前の式で踏む（試作の式に入らない）= 牛歩も「押す力」も無い
#   → Space だけを押していると、ブーストの計器が空になった後に宙で止まった。最低限の合わせ = 試作の口が入で飛んでいる間、W も S も無く Space を押していれば前へ全開（スロットル 1）を渡す
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, T + "const bool bBoostKey = PC->IsInputKeyDown(EKeys::SpaceBar);" + tp.NL + T + "const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);",
           T + "const bool bBoostKey = PC->IsInputKeyDown(EKeys::SpaceBar);" + tp.NL
           + T + "if (bProtoMe && Move && Move->bFlying && FMath::IsNearlyZero(T) && bBoostKey && !bBr) { T = 1.f; }   // 🔴 tune7 段 B: 飛行中（前の式で踏む）= Space だけでも前へ進む（最低限の合わせ）" + tp.NL
           + T + "const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("b6 ok")
