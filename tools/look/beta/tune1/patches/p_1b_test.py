# -*- coding: utf-8 -*-
# 段 1b の台本 30（加速パネル）: 置く・自分も加速・味方が踏む・敵は加速しない・4 枚目で 1 枚目が消える・コアの内部は置けない・倒れても残る・最高速で柵
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
T30 = r'''	if (GXGearCCRuleTest == 30 && InPlay())
	{
		// 台本 30（docs/78 §5z-15・加速パネル）。S = サポートの bot・Al = 同じチームの別の機体（アサルトが居ればアサルト）・Fo = 相手のチームの機体
		AXGearCCPawn* S = nullptr; AXGearCCPawn* Al = nullptr; AXGearCCPawn* Fo = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 2 && P->Move) { S = P; break; } } }
		if (S)
		{
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P != S && P->Team == S->Team && P->Move && (!Al || P->RoleIdx == 0)) { Al = P; } } }
			for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != S->Team && P->Move) { Fo = P; break; } } }
		}
		if (!S || !Al || !Fo)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 30: サポートの bot・味方・相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		auto NPan = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && int32(Fd.Team) == S->Team) { ++N; } } return N; };
		auto PanAt = [&](const FVector2D& Mp) { for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7 && FVector2D::Distance(UXGearCCBoard::WorldToMap(FVector(Fd.Pos)), Mp) < 2.f) { return true; } } return false; };
		static float PressAt = -1.f; static int32 Rej0 = 0; static float VMax = 0.f, RMax = 0.f; static bool bFell = false;
		S->Move->bSkillQ = (PressAt >= 0.f && T >= PressAt && T < PressAt + 0.15f);
		auto Step = [&](int32 N, float At) { return TestStep == N && T >= At; };
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		const FVector2D P0(0.f, -150.f);
		if (Step(0, 3.f))
		{
			++TestStep;
			S->PlaceAt(P0, 90.f); S->SetDrive(0.f, 0.f, true);
			Al->PlaceAt(FVector2D(30.f, -150.f), 90.f); Al->SetDrive(0.f, 0.f, true);
			Fo->PlaceAt(FVector2D(-30.f, -150.f), 90.f); Fo->SetDrive(0.f, 0.f, true);
			S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.5f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30: 置いた（サポート %s 盤面 0, −150・味方 %s〔役 %d〕・相手 %s）・ビット %d"), T, *S->GetName(), *Al->GetName(), Al->RoleIdx, *Fo->GetName(), RTune);
		}
		else if (Step(1, 4.3f))
		{
			++TestStep;
			const bool b = NPan() == 1 && PanAt(P0) && Now() < S->Sk.PanelUntil && FMath::IsNearlyEqual(S->Move->SpeedK, Tune::PanelK, 0.011f) && Now() < S->Sk.PanelReadyAt;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ① 置く + 自分も加速: パネル %d 枚・その場に在る %d・サポートの速さの倍率 %.2f・加速の残り %.1f 秒・再使用まで %.0f 秒 %s"), T,
			       NPan(), PanAt(P0) ? 1 : 0, S->Move->SpeedK, S->Sk.PanelUntil - Now(), S->Sk.PanelReadyAt - Now(), Ok(b));
			S->SetDrive(1.f, 0.f, false);
		}
		else if (Step(2, 6.0f))
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ① の続き: サポートの速さ %.1f m/s（巡航 15.0 × 1.5 = 22.5 が頭打ち）%s"), T, S->Move->FwdSpeedMps, Ok(S->Move->FwdSpeedMps > 15.0f * 1.25f));
			S->SetDrive(0.f, 0.f, true);
		}
		else if (Step(3, 8.5f)) { ++TestStep; S->PlaceAt(FVector2D(60.f, -150.f), 90.f); Al->PlaceAt(P0, 90.f); }
		else if (Step(4, 9.1f))
		{
			++TestStep;
			const bool b = Now() < Al->Sk.PanelUntil && FMath::IsNearlyEqual(Al->Move->SpeedK, Tune::PanelK, 0.011f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ② 味方が踏む: 加速の残り %.1f 秒・速さの倍率 %.2f %s"), T, Al->Sk.PanelUntil - Now(), Al->Move->SpeedK, Ok(b));
			Al->PlaceAt(FVector2D(30.f, -150.f), 90.f); Fo->PlaceAt(P0, 90.f);
		}
		else if (Step(5, 9.9f))
		{
			++TestStep;
			const bool b = Fo->Sk.PanelUntil <= 0.f && FMath::IsNearlyEqual(Fo->Move->SpeedK, 1.f, 0.011f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ③ 敵が踏む: 加速の終わり %.1f（0 = 何も起きない）・速さの倍率 %.2f %s"), T, Fo->Sk.PanelUntil, Fo->Move->SpeedK, Ok(b));
			Fo->PlaceAt(FVector2D(-30.f, -150.f), 90.f);
		}
		else if (TestStep >= 6 && TestStep <= 8 && T >= 10.5f + 1.0f * float(TestStep - 6))
		{
			// 2〜4 枚目（再使用を 0 にして置く）
			const float Y = -140.f + 10.f * float(TestStep - 6);
			S->PlaceAt(FVector2D(0.f, Y), 90.f); S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.3f;
			++TestStep;
		}
		else if (Step(9, 14.0f))
		{
			++TestStep;
			const bool b = NPan() == 3 && !PanAt(P0) && PanAt(FVector2D(0.f, -140.f)) && PanAt(FVector2D(0.f, -130.f)) && PanAt(FVector2D(0.f, -120.f));
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ④ 4 枚目で 1 枚目が消える: パネル %d 枚・1 枚目（0, −150）が在る %d・2〜4 枚目が在る %d %d %d・消えた計器 %d %s"), T,
			       NPan(), PanAt(P0) ? 1 : 0, PanAt(FVector2D(0.f, -140.f)) ? 1 : 0, PanAt(FVector2D(0.f, -130.f)) ? 1 : 0, PanAt(FVector2D(0.f, -120.f)) ? 1 : 0, TunePanelDrops, Ok(b));
			S->PlaceAtLevel(FVector2D(0.f, -12.f), 90.f, -5.9f); S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.4f; Rej0 = TunePanelRejects;
		}
		else if (Step(10, 15.2f))
		{
			++TestStep;
			const bool b = NPan() == 3 && TunePanelRejects == Rej0 + 1 && !PanAt(FVector2D(0.f, -12.f));
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑤ コアの内部には置けない: サポートの盤面 %.1f, %.1f（中心から %.1f m）・パネル %d 枚・置けなかった +%d %s"), T, S->MapXY().X, S->MapXY().Y, float(S->MapXY().Size()), NPan(), TunePanelRejects - Rej0, Ok(b));
			// ⑥ 最高速で縁の柵へ: 東の広場（108, 0）から外環（r 211〜218）へ向かう道にパネルを置き、アサルト（か味方）がブーストで踏む
			S->PlaceAt(FVector2D(165.f, 0.f), 0.f); S->Sk.PanelReadyAt = 0.f; PressAt = T + 0.4f;
		}
		else if (Step(11, 16.4f))
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑥ の用意: 盤面 165, 0 にパネル %d（チーム %d 枚）→ 味方（役 %d）が 148, 0 から東へブースト"), T, PanAt(FVector2D(165.f, 0.f)) ? 1 : 0, NPan(), Al->RoleIdx);
			S->PlaceAt(FVector2D(60.f, -150.f), 90.f);
			Al->PlaceAt(FVector2D(148.f, 0.f), 0.f);
			VMax = 0.f; RMax = 0.f; bFell = false;
		}
		else if (TestStep == 12)
		{
			Al->SetDrive(1.f, 0.f, false, true);
			VMax = FMath::Max(VMax, Al->Move->FwdSpeedMps);
			RMax = FMath::Max(RMax, float(Al->MapXY().Size()));
			if (Al->Move->bDropping || Al->bDead) { bFell = true; }
			if (T >= 23.0f)
			{
				++TestStep;
				Al->SetDrive(0.f, 0.f, true);
				const bool b = !bFell && RMax < 222.f && VMax > 30.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑥ 最高速で縁の柵へ: いちばん速かった %.1f m/s・中心からいちばん遠かった %.1f m（外環の外の縁 218.5 m）・落ちた / 倒れた %d・今の盤面 %.1f, %.1f %s"), T, VMax, RMax, bFell ? 1 : 0, Al->MapXY().X, Al->MapXY().Y, Ok(b));
				Kill(S, nullptr, TEXT("台本 30"));
			}
		}
		else if (Step(13, 24.0f))
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 30 ⑦ サポートが倒れても残る: サポートが倒れている %d・パネル %d 枚 %s ｜ 計器: 置いた %d・置けなかった %d・消えた %d・踏まれた %d"), T, S->bDead ? 1 : 0, NPan(), Ok(S->bDead && NPan() == 3),
			       TunePanelsMade, TunePanelRejects, TunePanelDrops, TunePanelSteps);
		}
		return true;
	}
'''
s = rep(s, "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()", T30 + "	return false;" + NL + "}" + NL + NL + "void UXGearCCRules::TickTest()")
save("XGearCCRules.cpp", s)
commit()
