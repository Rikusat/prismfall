# -*- coding: utf-8 -*-
# 右クリックの追記の直し: 前の飛行のループを止める口が効いたら、その場で止める（0.4 秒の時定数で消えると、口を替えた瞬間に旧と新が重なる = 確かめ O の口 2 の区間の頭に −29 dB の尾）。1 回だけ当てる台本
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import load, save, commit, sub_line
n = "XGearCCSound.cpp"
s = load(n)
s = sub_line(s, "if (XGearCCSound::RoleSilenceLoop(int32(EId::FlyLoop))) { GLoopWant[int32(EId::FlyLoop)] = 0.f; }",
             "if (XGearCCSound::RoleSilenceLoop(int32(EId::FlyLoop))) { GLoopWant[int32(EId::FlyLoop)] = 0.f; }",
             "if (XGearCCSound::RoleSilenceLoop(int32(EId::FlyLoop))) { GLoopWant[int32(EId::FlyLoop)] = 0.f; GLoopCur[int32(EId::FlyLoop)] = 0.f; if (UAudioComponent* Cf = S->Loops.IsValidIndex(int32(EId::FlyLoop)) ? S->Loops[int32(EId::FlyLoop)].Get() : nullptr) { if (Cf->IsPlaying()) { Cf->Stop(); } } }   /* その場で止める（消える尾で旧と新を重ねない）*/")
save(n, s)
commit()
