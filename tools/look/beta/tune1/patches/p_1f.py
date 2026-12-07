# -*- coding: utf-8 -*-
# 段 1 の閉じ: 既定の xgear.CCTune = 127（全部入 = bot が新しい仕組みを使うビット 64 も）+ 計器の行に飛行の証人
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCCfg.cpp")
s = sub_line(s, "static int32 GXGearCCTune = 63;", "static int32 GXGearCCTune = 63;", "static int32 GXGearCCTune = 127;")
s = sub_line(s, "static int32 GXGearCCTune = 127;", "段 1e: 4 低空飛行と着地", "段 1e: 4 低空飛行と着地 / 64 bot が使う（段 1 の閉じ = 全部入）")
save("XGearCCCfg.cpp", s)

s = load("XGearCCSkills.cpp")
s = ins_after(s, "[CC-TUNE] %s: 分身 自律で撃った %lld 粒・的を持った %d 回", [
    "{",
    TAB + "// 飛行の証人（全機の和）: 飛び始めた・降りた・自動の着地をやめた・引っ掛かりから戻した・輪の帯で止めた刻み",
    TAB + "int32 Fs = 0, Fl = 0, Fg = 0, Fu = 0, Fr = 0;",
    TAB + "for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Move) { Fs += It->Move->FlyStarts; Fl += It->Move->FlyLands; Fg += It->Move->FlyAutoGiveUps; Fu += It->Move->FlyUnstucks; Fr += It->Move->FlyRingStops; } }",
    TAB + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-TUNE] %s: 飛行 飛び始めた %d・降りた %d・自動の着地をやめた %d・引っ掛かりから戻した %d・輪の帯で止めた刻み %d\"), Why, Fs, Fl, Fg, Fu, Fr);",
    "}",
])
save("XGearCCSkills.cpp", s)
commit()
