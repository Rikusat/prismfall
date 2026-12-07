# -*- coding: utf-8 -*-
# 台本 34（試しだけ・規則は変えない）: 味方の体力の棒を画で確かめる。人の機体の前に味方 2 機（HP 40%・90%）を止めて置き、
#   試合の 12 秒に xgear.CCHudAllyHP を 0 へ・18 秒に 1 へ戻す = 同じランの中の 入 → 切 → 入（枚は SHOTS の秒で撮る）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
OLD = '''Ok(!M->bFlying && M->FlyStarts == Starts0));
		}
		return true;
	}
	return false;
}
'''
NEW = '''Ok(!M->bFlying && M->FlyStarts == Starts0));
		}
		return true;
	}
	if (GXGearCCRuleTest == 34 && InPlay())
	{
		// 台本 34（docs/78 §5z-15・味方の体力の棒の画）: Hu = 人の機体・A1 / A2 = 同じチームの bot（前 10 m と 18 m・HP 40% と 90%）
		AXGearCCPawn* Hu = nullptr; AXGearCCPawn* A1 = nullptr; AXGearCCPawn* A2 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move) { Hu = P; break; } } }
		if (Hu) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team == Hu->Team && P->Move) { if (!A1) { A1 = P; } else if (!A2) { A2 = P; } } } } }
		if (!Hu || !A1 || !A2)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 34: 人の機体と味方 2 機がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCHudAllyHP"));
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); A1->PlaceAt(FVector2D(118.f, -2.5f), 0.f); A2->PlaceAt(FVector2D(126.f, 3.f), 0.f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 34: 置いた（人 = 役 %d・盤面 108, 0・味方 %s〔役 %d・HP 40%%〕10 m 先・%s〔役 %d・HP 90%%〕18 m 先）・xgear.CCHudAllyHP %d"), T, Hu->RoleIdx, *A1->GetName(), A1->RoleIdx, *A2->GetName(), A2->RoleIdx, Cv ? Cv->GetInt() : -1);
		}
		if (TestStep >= 1)
		{
			Hu->SetDrive(0.f, 0.f, true); A1->SetDrive(0.f, 0.f, true); A2->SetDrive(0.f, 0.f, true);
			A1->HP = A1->MaxHP * 0.4f; A2->HP = A2->MaxHP * 0.9f;
		}
		if (TestStep == 1 && T >= 12.f) { ++TestStep; if (Cv) { Cv->Set(0); } UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 34: xgear.CCHudAllyHP → 0（棒を出さない）"), T); }
		if (TestStep == 2 && T >= 18.f) { ++TestStep; if (Cv) { Cv->Set(1); } UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 34: xgear.CCHudAllyHP → 1（サポートにだけ）"), T); }
		return true;
	}
	return false;
}
'''
s = rep(s, OLD, NEW)
save("XGearCCRules.cpp", s)
commit()
