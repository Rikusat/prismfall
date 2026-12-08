# -*- coding: utf-8 -*-
# 音のビルド B の直し 3（切り分けの録音 vo_t3 = サブミックスへ音は届く・効果が出していない）:
#   原因 = 効果の実体が作られる時（USoundEffectPreset::Init）にプリセットの Settings（UPROPERTY・既定のまま = Gain 0.0 = 残りの響きが出ない）が控えへ写される
#          = 先に呼んだ SetSettings の値が消えていた → Settings そのものにも入れる
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSound.cpp")
s = rep(s, "\t\t\tP->SetSettings(St);", "\t\t\tP->Settings = St;   // 🔴 実体が作られる時にこの欄が控えへ写される（SetSettings だけでは既定に戻る = 録音 vo_t3）\n\t\t\tP->SetSettings(St);")
save("XGearCCSound.cpp", s)
commit()
