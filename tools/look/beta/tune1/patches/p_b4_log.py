# -*- coding: utf-8 -*-
# 段 4 の計器（数えるだけ）: bot が予告の輪から出た回り・パネルへ寄った回りを、試合の終わりに 1 行
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCBots.cpp")
s = ins_before(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-EYE] 敵の HP の読み（自分が当てた直後 2 秒）", [
    "{",
    "\t// 🔴 docs/78 §5z-17 段 4 の計器: bot が新しい仕組みを使った回り（頭の記憶の和・数えるだけ）",
    "\tint64 Dg = 0, Ps = 0; int32 NDg = 0, NPs = 0;",
    "\tfor (const FBot& B : Bots) { Dg += B.Mem.DodgeN; Ps += B.Mem.PanelStepN; NDg += (B.Mem.DodgeN > 0) ? 1 : 0; NPs += (B.Mem.PanelStepN > 0) ? 1 : 0; }",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-TUNE] 試合の終わり: 敵の予告の輪から出ようとした回り %lld（%d 機）・味方の加速パネルへ寄った回り %lld（%d 機）\"), Dg, NDg, Ps, NPs);",
    "}",
])
save("XGearCCBots.cpp", s)
commit()
