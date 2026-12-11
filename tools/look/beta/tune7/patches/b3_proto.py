# -*- coding: utf-8 -*-
# tune7 段 B: 記録の行を、口が切の時も出せるように（xgear.CCProtoLog 2 = 今の操作の速さを同じ台本・同じ行で測る）。
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "if (bOn && GXGearCCProtoLog != 0)", "if ((bOn && GXGearCCProtoLog != 0) || (GXGearCCProtoLog == 2 && Move && IsLocallyControlled() && IsPlayerControlled() && !Move->bBotIn))")
s = tp.rep(s, 'TEXT("CC 試作: 1 = 0.5 秒ごとに速さと状態の行 [CC-PROTO] を出す（既定）/ 0 = 出さない")', 'TEXT("CC 試作: 1 = 0.5 秒ごとに速さと状態の行 [CC-PROTO] を出す（既定・口が入の間だけ）/ 2 = 口が切でも出す（今の操作の速さを同じ行で測る）/ 0 = 出さない")')
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("b3 ok")
