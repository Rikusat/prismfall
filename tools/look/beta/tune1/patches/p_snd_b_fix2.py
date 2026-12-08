# -*- coding: utf-8 -*-
# 音のビルド B の直し 2（録音で見つけた = vo_t1: 山びこは出る・残響は 2 つとも出口に出ない）:
#   原因 = FSubmixEffectReverbSettings::Gain の既定が 0.0（= 残響の出力 0。UReverbEffect の既定は 0.32）→ 0.32 を入れる
#   併せて: サブミックスと効果の外側の物を「一時の包み」にする（エンジンが登録の時に AddToRoot する = レベルの中の物だと、マップの切り替えで世界を掴んだままになる）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSound.cpp")
s = rep(s, "USubmixEffectReverbPreset* P = NewObject<USubmixEffectReverbPreset>(S);", "USubmixEffectReverbPreset* P = NewObject<USubmixEffectReverbPreset>(GetTransientPackage());")
s = rep(s, "St.WetLevel = 1.f;\n\t\t\tSt.DryLevel = 0.f;", "St.Gain = 0.32f;   // 🔴 既定は 0.0 = 残響の出力が 0（録音 vo_t1 で出口に出なかった）。UReverbEffect の既定と同じ 0.32\n\t\t\tSt.WetLevel = 1.f;\n\t\t\tSt.DryLevel = 0.f;")
s = rep(s, "USoundSubmix* Sm = NewObject<USoundSubmix>(S, Nm);", "USoundSubmix* Sm = NewObject<USoundSubmix>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), USoundSubmix::StaticClass(), Nm));   // 🔴 レベルの中の物にしない（登録で AddToRoot される）")
save("XGearCCSound.cpp", s)
commit()
