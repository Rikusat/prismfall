# -*- coding: utf-8 -*-
# 音のビルド B の切り分け（xgear.CCVoTest 2・録音のラン用）: 残響が出口に出ない原因を、送り方 3 通りで分ける
#   段 0 乾いた / 段 1 部品からの送り（今の作り）/ 段 2 波そのものの送り（SoundSubmixSends）/ 段 3 波の出口をサブミックスにする（SoundSubmixObject）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSound.cpp")
OLD = '''		if (GXGearCCVoTest != 0)
		{'''
NEW = '''		if (GXGearCCVoTest == 2)
		{
			LoadVoice(S);
			if (GVoTestT0 < 0.0) { GVoTestT0 = Now + 2.0; GVoTestStep = 0; }
			const int32 Want = int32((Now - GVoTestT0) / 4.0);
			if (Now >= GVoTestT0 && GVoTestStep <= Want && GVoTestStep < 4 && VoHas(S, 3))
			{
				const int32 St = GVoTestStep++;
				USoundWave* Wv = S->Voice[3].Get();
				Wv->SoundSubmixSends.Reset();
				Wv->SoundSubmixObject = nullptr;
				if (St == 2) { FSoundSubmixSendInfo Si; Si.SoundSubmix = S->SubHigh.Get(); Si.SendLevel = 1.f; Wv->SoundSubmixSends.Add(Si); }
				if (St == 3) { Wv->SoundSubmixObject = S->SubHigh.Get(); }
				UAudioComponent* AC = UGameplayStatics::SpawnSound2D(W, Wv, 1.f, 1.f, 0.f, nullptr, false, true);
				if (St == 1 && AC) { AC->SetSubmixSend(S->SubHigh.Get(), 1.f); }
				UE_LOG(LogTemp, Warning, TEXT("[CC-VOICE] 響きの確かめ 段 %d: 試合開始・%s ｜ 録音の時計 %.2f 秒"), St,
				       St == 0 ? TEXT("乾いた") : (St == 1 ? TEXT("部品からの送り") : (St == 2 ? TEXT("波の送り") : TEXT("波の出口をサブミックスに"))), Now - (GVoTestT0 - 2.0));
			}
			return;
		}
		if (GXGearCCVoTest != 0)
		{'''
s = rep(s, OLD, NEW)
save("XGearCCSound.cpp", s)
commit()
