# -*- coding: utf-8 -*-
# 台本 40〜52（段 2 の見えを撮る場面・規則は変えない）: Hu = 人の機体（見る人・使う人）。場面 = 番号 − 40。どれも 3 秒に置き、5.0 秒に技を出す
#   0 回復フィールド（味方と相手）/ 1 防弾ドーム（外から）/ 2 防弾ドーム（中から）/ 3 アサルトの E と Q（横から）/ 4 スキャン（本人 = 人がオペレーター）/
#   5 衛星攻撃を受ける側 / 6 衛星攻撃（味方の物）/ 7 加速パネル / 8 巡回する分身（味方）/ 9 巡回する分身（相手）/ 10 低空への切り替え / 11 重散弾（横から）/ 12 重散弾（本人 = 人がディフェンダー + xgear.CCFeelRigFire 1）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
OLD = '''				       Ns, Ns - (TuneBarrageLead - Ld0) - (TuneBarrageScatter - Sc0), TuneBarrageLead - Ld0, TuneBarrageScatter - Sc0, RSeen, MaxLive, Bmax.X - Bmin.X, Bmax.Y - Bmin.Y, Wait, TuneBarrageHits - Hit0, TuneBarrageGapSkips, Acc1, NHit1, Acc2, NHit2, F2->Move->FwdSpeedMps, N4(), Ok(b));
			}
		}
		return true;
	}
	return false;
}
'''
NEW = '''				       Ns, Ns - (TuneBarrageLead - Ld0) - (TuneBarrageScatter - Sc0), TuneBarrageLead - Ld0, TuneBarrageScatter - Sc0, RSeen, MaxLive, Bmax.X - Bmin.X, Bmax.Y - Bmin.Y, Wait, TuneBarrageHits - Hit0, TuneBarrageGapSkips, Acc1, NHit1, Acc2, NHit2, F2->Move->FwdSpeedMps, N4(), Ok(b));
			}
		}
		return true;
	}
	if (GXGearCCRuleTest >= 40 && GXGearCCRuleTest <= 52 && InPlay())
	{
		// 台本 40〜52（docs/78 §5z-15・§5z-17 段 2 の見えを撮る場面）
		AXGearCCPawn* Hu = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move) { Hu = P; break; } } }
		if (!Hu)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 %d: 人の機体が居ない = 何も撮っていない"), GXGearCCRuleTest); }
			return true;
		}
		static TArray<TWeakObjectPtr<AXGearCCPawn>> Used;
		auto Bot = [&](int32 Role, bool bAllyOfHu) -> AXGearCCPawn*
		{
			for (const FHome& Hm : Homes)
			{
				AXGearCCPawn* P = Hm.P.Get();
				if (!P || P->IsPlayerControlled() || !P->Move || P->bIsDecoy || (Role >= 0 && P->RoleIdx != Role) || ((P->Team == Hu->Team) != bAllyOfHu) || Used.Contains(P)) { continue; }
				Used.Add(P);
				return P;
			}
			return nullptr;
		};
		const float T = GS->Elapsed();
		const int32 Sc = GXGearCCRuleTest - 40;
		auto Press = [&](AXGearCCPawn* P, int32 Key, float At) { if (!P || !P->Move) { return; } const bool b = T >= At && T < At + 0.15f; if (Key == 0) { P->Move->bSkillQ = b; } else if (Key == 1) { P->Move->bSkillE = b; } else if (Key == 2) { P->Move->bSkillF = b; } else { P->Move->bSkillAlt = b; } };
		auto Hold = [&](AXGearCCPawn* P) { if (P) { P->SetDrive(0.f, 0.f, true); P->HP = FMath::Max(P->HP, P->MaxHP * 0.6f); } };
		static AXGearCCPawn* B[4] = { nullptr, nullptr, nullptr, nullptr };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			Used.Reset();
			for (int32 i = 0; i < 4; ++i) { B[i] = nullptr; }
			// 使わない bot は遠くへ（画に入らない・撃って来ない）
			switch (Sc)
			{
			case 0: B[0] = Bot(2, true); B[1] = Bot(2, false); Hu->PlaceAt(FVector2D(98.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(114.f, 9.f), 0.f); B[0]->Sk.Ult = 100.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(128.f, -9.f), 180.f); B[1]->Sk.Ult = 100.f; } break;
			case 1: case 2: B[0] = Bot(1, false); if (B[0]) { B[0]->PlaceAt(FVector2D(116.f, 0.f), 180.f); B[0]->Sk.CanopyReadyAt = 0.f; } Hu->PlaceAt((Sc == 1) ? FVector2D(98.f, 0.f) : FVector2D(111.f, 2.f), 0.f); break;
			case 3: B[0] = Bot(0, true); if (!B[0]) { B[0] = Bot(0, false); } B[1] = B[0] ? Bot(-1, B[0]->Team != Hu->Team) : nullptr; if (B[0]) { B[0]->PlaceAt(FVector2D(106.f, 0.f), 0.f); B[0]->Sk.BreakReadyAt = 0.f; B[0]->Move->DashCdT = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(120.f, 0.f), 180.f); } Hu->PlaceAt(FVector2D(113.f, -13.f), 90.f); break;
			case 4: B[0] = Bot(-1, false); B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(100.f, 0.f), 0.f); Hu->Sk.ScanReadyAt = 0.f; if (B[0]) { B[0]->PlaceAt(FVector2D(122.f, 3.f), 180.f); } if (B[1]) { B[1]->PlaceAt(FVector2D(138.f, -4.f), 180.f); } break;
			case 5: B[0] = Bot(3, false); B[1] = Bot(-1, true); Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(117.f, 5.f), 0.f); } if (B[0]) { B[0]->PlaceAt(FVector2D(150.f, 0.f), 180.f); B[0]->Sk.Ult = 100.f; MarkFor(B[0]->Team, Hu, 14.f, true); if (B[1]) { MarkFor(B[0]->Team, B[1], 14.f, true); } } break;
			case 6: B[0] = Bot(3, true); B[1] = Bot(-1, false); B[2] = Bot(-1, false); Hu->PlaceAt(FVector2D(98.f, 0.f), 0.f); if (B[0]) { B[0]->PlaceAt(FVector2D(92.f, 6.f), 0.f); B[0]->Sk.Ult = 100.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(122.f, 0.f), 180.f); if (B[0]) { MarkFor(B[0]->Team, B[1], 14.f, true); } } if (B[2]) { B[2]->PlaceAt(FVector2D(116.f, 6.f), 180.f); if (B[0]) { MarkFor(B[0]->Team, B[2], 14.f, true); } } break;
			case 7: B[0] = Bot(2, true); B[1] = Bot(-1, true); B[2] = Bot(2, false); Hu->PlaceAt(FVector2D(112.f, -12.f), 90.f); if (B[0]) { B[0]->PlaceAt(FVector2D(104.f, 0.f), 0.f); B[0]->Move->PanCdT = 0.f; } if (B[1]) { B[1]->PlaceAt(FVector2D(92.f, 0.f), 0.f); } if (B[2]) { B[2]->PlaceAt(FVector2D(122.f, 6.f), 180.f); B[2]->Move->PanCdT = 0.f; } break;
			case 8: case 9: B[0] = Bot(4, Sc == 8); Hu->PlaceAt(FVector2D(98.f, -7.f), 15.f); if (B[0]) { B[0]->PlaceAt(FVector2D(106.f, 0.f), 0.f); B[0]->Sk.CloneReadyAt = 0.f; } break;
			case 10: B[0] = Bot(3, true); Hu->PlaceAt(FVector2D(92.f, -14.f), 90.f); if (B[0]) { B[0]->PlaceAt(FVector2D(112.f, 0.f), 180.f); } break;
			case 11: B[0] = Bot(1, true); B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(113.f, -12.f), 90.f); if (B[0]) { B[0]->PlaceAt(FVector2D(107.f, 0.f), 0.f); } if (B[1]) { B[1]->PlaceAt(FVector2D(119.f, 0.f), 180.f); } break;
			case 12: B[1] = Bot(-1, false); Hu->PlaceAt(FVector2D(108.f, 0.f), 0.f); if (B[1]) { B[1]->PlaceAt(FVector2D(117.f, 0.f), 180.f); } break;
			default: break;
			}
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && !Used.Contains(P)) { P->PlaceAt(FVector2D(-150.f + 6.f * float(Used.Num() % 5), (P->Team == Hu->Team) ? 40.f : -40.f), 0.f); Used.Add(P); } } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 %d（場面 %d）: 置いた（人 = 役 %d・使う機体 %s〔役 %d〕%s %s %s）・ビット %d ｜ 5.0 秒に技"), T, GXGearCCRuleTest, Sc, Hu->RoleIdx,
			       B[0] ? *B[0]->GetName() : TEXT("-"), B[0] ? B[0]->RoleIdx : -1, B[1] ? *B[1]->GetName() : TEXT("-"), B[2] ? *B[2]->GetName() : TEXT("-"), B[3] ? *B[3]->GetName() : TEXT("-"), RTune);
		}
		if (TestStep >= 1)
		{
			// 遠くへ置いた bot と、場面の機体を止める（場面ごとに動かす物は下で上書き）
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move && !P->bIsDecoy) { Hold(P); P->Move->bSkillQ = false; P->Move->bSkillE = false; P->Move->bSkillF = false; P->Move->bSkillAlt = false; P->Move->bFire = false; } } }
			Hu->HP = FMath::Max(Hu->HP, Hu->MaxHP * 0.6f);
			if (Sc != 4 && Sc != 12) { Hu->SetDrive(0.f, 0.f, true); }
			switch (Sc)
			{
			case 0: Press(B[0], 2, 5.0f); Press(B[1], 2, 5.0f); break;
			case 1: case 2: Press(B[0], 1, 5.0f); break;
			case 3: Press(B[0], 1, 5.0f); if (B[0]) { B[0]->Move->bFire = (T >= 7.0f && T < 9.0f); } Press(B[0], 0, 12.0f); break;
			case 4: Press(Hu, 0, 5.0f); break;
			case 5: case 6: Press(B[0], 2, 5.0f); break;
			case 7: if (B[0] && T >= 4.6f && T < 6.2f) { B[0]->SetDrive(1.f, 0.f, false); } Press(B[0], 0, 5.0f); Press(B[2], 0, 5.0f); if (B[1] && T >= 6.4f && T < 9.5f) { B[1]->SetDrive(1.f, 0.f, false); } break;
			case 8: case 9: Press(B[0], 0, 5.0f); break;
			case 10: if (B[0]) { Press(B[0], 3, 4.0f); if (T >= 5.0f && T < 11.0f) { B[0]->SetDrive(1.f, 0.f, false); } } break;
			case 11: if (B[0]) { B[0]->Move->bFire = (T >= 5.0f && T < 8.0f); } break;
			default: break;
			}
		}
		return true;
	}
	return false;
}
'''
s = rep(s, OLD, NEW)
save("XGearCCRules.cpp", s)
commit()
