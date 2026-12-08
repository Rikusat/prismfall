# -*- coding: utf-8 -*-
# 音のビルド B の直し 1: 定義より前で使っていた 2 つ（録音の枝の xgear.CCVoTest・Tick の TickVoice）= 口の定義を上へ・関数の前置きを足す
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSound.cpp")
OLD = '''static int32 GXGearCCVoTest = 0;
static FAutoConsoleVariableRef CVarXGearCCVoTest(TEXT("xgear.CCVoTest"), GXGearCCVoTest, TEXT("CC 声の響きの確かめ（録音のラン用）: 1 = 試合開始の声を 4 秒おきに 4 回（乾いた / 山びこだけ / 残響だけ / 両方）→ 撃破の声を 2 回（乾いた / 短い残響）。既定 0"));
'''
assert s.count(OLD) == 1
s = s.replace(OLD, "")
s = ins_after(s, "static int32 GXGearCCSfxEleven = 1;", OLD.rstrip("\n").split("\n") + ["class UXGearCCSfxSynth;", "namespace { void TickVoice(UWorld* W, UXGearCCSfxSynth* S); }   // 声の順番待ち（定義は下）"])
save("XGearCCSound.cpp", s)
commit()
