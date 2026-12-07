# -*- coding: utf-8 -*-
# 台本 35〜38（試しだけ・規則は変えない）= docs/78 §5z-17 の直しの確かめ
#   35 アサルトの E: 色が付くのは誰か（画 + 旗の行）/ 36 分身: 輪の横で Q（生まれる場所）・巡回・的へ寄る / 37 加速パネル v2 / 38 衛星攻撃 v2
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCRules.cpp")
OLD = '''xgear.CCHudAllyHP → 1（サポートにだけ）"), T); }
		return true;
	}
	return false;
}
'''
NEW = '''xgear.CCHudAllyHP → 1（サポートにだけ）"), T); }
		return true;
	}
	if (GXGearCCRuleTest == 35 && InPlay())
	{
		// 台本 35（docs/78 §5z-17・アサルトの E で色が付くのは誰か）: Hu = 人の機体。人がアサルト = 本人の画面 / それ以外 = 3 人目の画面（味方のアサルトの bot が使う）。Fo = 相手 1 機（止まったまま）
		AXGearCCPawn* Hu = nullptr; AXGearCCPawn* As = nullptr; AXGearCCPawn* Fo = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move) { Hu = P; break; } } }
		if (Hu && Hu->RoleIdx == 0) { As = Hu; }
		if (Hu) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Move) { if (!As && P->Team == Hu->Team && P->RoleIdx == 0) { As = P; } else if (!Fo && P->Team != Hu->Team) { Fo = P; } } } } }
		if (!Hu || !As || !Fo)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 35: 人の機体・アサルト・相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		As->Move->bSkillE = (T >= 8.0f && T < 8.15f);
		As->Move->bSkillQ = false; As->Move->bSkillF = false; As->Move->bSkillAlt = false;
		As->Move->bFire = (T >= 10.0f && T < 12.0f);
		As->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
		if (Hu != As) { Hu->SetDrive(0.f, 0.f, true); }
		Fo->HP = FMath::Max(Fo->HP, 600.f);
		auto Row = [&](const TCHAR* What)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 35 %s: 使った本人 %s の旗 %d（16 = 構え）・構えの残り %.1f 秒 ｜ 当てられた相手 %s の旗 %d（8 = 破甲）・破甲の残り %.1f 秒・HP %.0f"), T, What,
			       *As->GetName(), int32(As->StatusBits), FMath::Max(As->Sk.BreakBuffUntil - Now(), 0.f), *Fo->GetName(), int32(Fo->StatusBits), FMath::Max(Fo->Sk.ArmorBreakUntil - Now(), 0.f), Fo->HP);
		};
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			As->PlaceAt(FVector2D(108.f, 0.f), 0.f); Fo->PlaceAt(FVector2D(122.f, 0.f), 180.f);
			if (Hu != As) { Hu->PlaceAt(FVector2D(115.f, -13.f), 90.f); }
			As->Sk.BreakReadyAt = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 35: 置いた（アサルト %s%s 盤面 108, 0・相手 %s〔役 %d〕14 m 先）・ビット %d ｜ 8.0 秒 = E・10〜12 秒 = 撃つ"), T, *As->GetName(), (Hu == As) ? TEXT("〔人〕") : TEXT("〔bot・人は横から見る〕"), *Fo->GetName(), Fo->RoleIdx, RTune);
		}
		else if (TestStep == 1 && T >= 6.0f) { ++TestStep; Row(TEXT("① 何もしていない")); }
		else if (TestStep == 2 && T >= 9.0f) { ++TestStep; Row(TEXT("② E を押した後・撃つ前")); }
		else if (TestStep == 3 && T >= 11.0f) { ++TestStep; Row(TEXT("③ 撃っている最中")); }
		else if (TestStep == 4 && T >= 13.0f) { ++TestStep; Row(TEXT("④ 撃ち終わり")); }
		else if (TestStep == 5 && T >= 17.5f) { ++TestStep; Row(TEXT("⑤ 全部 切れた後")); }
		return true;
	}
	if (GXGearCCRuleTest == 36 && InPlay())
	{
		// 台本 36（docs/78 §5z-17・分身）: ① 結晶の輪の入口の端で Q × 4 か所 = 分身が輪の上に乗らないか / ② 本体が止まったまま Q = 分身が自分で進むか / ③ 見えている敵へ寄って撃つか
		AXGearCCPawn* J = nullptr; AXGearCCPawn* E1 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 4 && P->Move) { J = P; break; } } }
		if (J) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != J->Team && P->Move) { E1 = P; break; } } } }
		if (!J || !E1)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 36: ジャマーの bot と相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, Hp0 = 0.f, D0 = 0.f; static int32 NBadZ = 0, NSeen = 0, Mv0 = 0, Fl0 = 0; static int64 Auto0 = 0; static FVector2D Born[2]; static double Pm0 = 0.0;
		J->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		J->Move->bSkillE = false; J->Move->bSkillF = false; J->Move->bSkillAlt = false; J->Move->bFire = false;
		J->SetDrive(0.f, 0.f, true); E1->SetDrive(0.f, 0.f, true);
		E1->HP = FMath::Max(E1->HP, 600.f);
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		const FVector2D Spots[4] = { FVector2D(35.65f, 5.01f), FVector2D(35.65f, -5.01f), FVector2D(33.6f, 5.3f), FVector2D(37.7f, 4.6f) };   // 東の入口（0°）の端 = 中心から 36 m・±8° ほか
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			E1->PlaceAt(FVector2D(-150.f, 0.f), 0.f);   // 遠く（見えない）
			NBadZ = 0; NSeen = 0; Mv0 = TuneDecoySpotMoves; Fl0 = TuneDecoySpotFails;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36: ジャマー %s・相手 %s〔役 %d〕・ビット %d・切り分け %d"), T, *J->GetName(), *E1->GetName(), E1->RoleIdx, RTune, XGearCCCfg::TuneB());
		}
		else if (TestStep >= 1 && TestStep <= 8)
		{
			// 1・3・5・7 = 置いて Q / 2・4・6・8 = 1.2 秒後に分身の高さを読む（分身は 6 秒で消える = 次の場所の前に片づく…待たずに読む = 生まれた直後の高さ）
			const int32 k = (TestStep - 1) / 2;
			const float At = 3.5f + 3.0f * float(k);
			if ((TestStep % 2) == 1 && T >= At)
			{
				++TestStep;
				for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J) { D->DecoyEndTime = 0.f; } } }   // 前の場所の分身を片づける
				J->PlaceAt(Spots[k], (Spots[k].Y >= 0.f) ? 180.f : 180.f);
				J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.6f;
			}
			else if ((TestStep % 2) == 0 && T >= At + 1.8f)
			{
				++TestStep;
				const FVector Jl = J->GetActorLocation();
				for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
				{
					AXGearCCPawn* D = Dw.Get();
					if (!D || D->DecoyOf.Get() != J) { continue; }
					const FVector Dl = D->GetActorLocation();
					const FVector2D Dm = D->MapXY();
					const float Dz = float(Dl.Z - Jl.Z) / 100.f;
					++NSeen; if (FMath::Abs(Dz) > 1.0f) { ++NBadZ; }
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ① 場所 %d（本体 盤面 %.1f, %.1f）: 分身 %s 盤面 %.1f, %.1f（中心から %.1f m）・本体との高さの差 %+.1f m %s"), T, k, Spots[k].X, Spots[k].Y, *D->GetName(), Dm.X, Dm.Y, Dm.Size(), Dz, Ok(FMath::Abs(Dz) <= 1.0f));
				}
			}
		}
		else if (TestStep == 9)
		{
			++TestStep;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ① まとめ: 分身 %d 体のうち 本体より 1 m 以上 高い・低い = %d ｜ 生まれる場所を変えた +%d・見つからず +%d %s"), T, NSeen, NBadZ, TuneDecoySpotMoves - Mv0, TuneDecoySpotFails - Fl0, Ok(NSeen >= 8 && NBadZ == 0));
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J) { D->DecoyEndTime = 0.f; } } }
		}
		else if (TestStep == 10 && T >= 16.5f)
		{
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 0.6f; Pm0 = TunePatrolM;
		}
		else if (TestStep == 11 && T >= 17.5f)
		{
			++TestStep;
			int32 n = 0;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J && n < 2) { Born[n++] = D->MapXY(); } } }
		}
		else if (TestStep == 12 && T >= 21.5f)
		{
			++TestStep;
			int32 n = 0; float MinMove = 1e9f; FString Rows;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
			{
				AXGearCCPawn* D = Dw.Get();
				if (!D || D->DecoyOf.Get() != J || n >= 2) { continue; }
				const FVector2D Mv = D->MapXY() - Born[n];
				const float Dir = FMath::RadiansToDegrees(FMath::Atan2(float(Mv.Y), float(Mv.X)));
				MinMove = FMath::Min(MinMove, float(Mv.Size()));
				Rows += FString::Printf(TEXT(" %s 4 秒で %.1f m（盤面の向き %+.0f°・速さ %.1f m/s）"), *D->GetName(), Mv.Size(), Dir, D->Move->FwdSpeedMps);
				++n;
			}
			const bool bPat = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 2) != 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ② 本体は止まったまま（速さ %.1f m/s・盤面の向き 0°）: 分身 %d 体 =%s ｜ 巡回で進んだ +%.0f m %s"), T, J->Move->FwdSpeedMps, n, *Rows, TunePatrolM - Pm0,
			       Ok(n == 2 && (bPat ? MinMove >= 12.f : MinMove < 3.f)));
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J) { D->DecoyEndTime = 0.f; } } }
		}
		else if (TestStep == 13 && T >= 23.0f)
		{
			++TestStep;
			J->PlaceAt(FVector2D(125.f, 0.f), 0.f); E1->PlaceAt(FVector2D(160.f, 6.f), 180.f);
			J->Sk.CloneReadyAt = 0.f; PressQ = T + 1.2f;   // 1 秒待つ = 相手が「見えている敵」の器に入る
			Hp0 = E1->HP; Auto0 = TuneCloneAutoShots; D0 = 35.f;
		}
		else if (TestStep == 14 && T >= 29.5f)
		{
			++TestStep;
			float MinD = 1e9f; int32 n = 0;
			for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (AXGearCCPawn* D = Dw.Get()) { if (D->DecoyOf.Get() == J) { MinD = FMath::Min(MinD, float((D->MapXY() - E1->MapXY()).Size())); ++n; } } }
			const bool bPat = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 2) != 0;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 36 ③ 見えている敵（35 m 先）: 分身 %d 体・いちばん近い分身から敵まで %.1f m（始め 約 35 m）・自律で撃った +%lld 粒・敵が受けた %.0f %s"), T, n, MinD, TuneCloneAutoShots - Auto0, Hp0 - E1->HP,
			       Ok(n >= 1 && (bPat ? (MinD < 28.f && TuneCloneAutoShots > Auto0) : true)));
		}
		return true;
	}
	if (GXGearCCRuleTest == 37 && InPlay())
	{
		// 台本 37（docs/78 §5z-17・加速パネル v2）: S = サポートの bot・Al = 味方・Fo = 相手。① コアの内部で Q（走りながら）② 速さ ③ 味方が踏む ④ 相手が踏む ⑤ 落とし口の上 = 規則が退けて取り消す
		AXGearCCPawn* S = nullptr; AXGearCCPawn* Al = nullptr; AXGearCCPawn* Fo = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 2 && P->Move) { S = P; break; } } }
		if (S) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P != S && P->Move) { if (!Al && P->Team == S->Team && P->RoleIdx != 3) { Al = P; } else if (!Fo && P->Team != S->Team && P->RoleIdx != 3) { Fo = P; } } } } }
		if (!S || !Al || !Fo)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 37: サポートの bot・味方・相手がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressQ = -1.f, VMax = 0.f, VBase = 0.f; static int32 St0 = 0, En0 = 0, Can0 = 0, Rej0 = 0, Made0 = 0; static FVector2D P0;
		S->Move->bSkillQ = (PressQ >= 0.f && T >= PressQ && T < PressQ + 0.15f);
		S->Move->bSkillE = false; S->Move->bSkillF = false; S->Move->bSkillAlt = false; S->Move->bFire = false;
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto NPan = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7) { ++N; } } return N; };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			S->PlaceAt(FVector2D(26.f, 0.f), 180.f); Al->PlaceAt(FVector2D(60.f, 30.f), 0.f); Fo->PlaceAt(FVector2D(60.f, -30.f), 0.f);
			S->Move->PanCdT = 0.f; PressQ = T + 1.5f; St0 = S->Move->PanStarts; Made0 = TunePanelsMade; VBase = S->Move->VMaxMps; VMax = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37: 置いた（サポート %s 盤面 26, 0 = コアの内部・西向き・走りながら Q）・ビット %d・倍率の表 %.2f・最高速の表 %.1f m/s"), T, *S->GetName(), RTune, S->Move->PanKIn, VBase);
		}
		else if (TestStep == 1)
		{
			S->SetDrive(1.f, 0.f, false);
			if (T >= 4.9f)
			{
				++TestStep;
				P0 = FVector2D(S->Move->PanOwnX / 100.f, -S->Move->PanOwnY / 100.f);
				bool bAt = false; float Kf = 0.f;
				for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 7) { const FVector2D Mp = UXGearCCBoard::WorldToMap(FVector(Fd.Pos)); if ((Mp - P0).Size() < 0.05f) { bAt = true; Kf = float(Fd.AllyPct) / 100.f; } } }
				const bool b = S->Move->PanStarts == St0 + 1 && TunePanelsMade == Made0 + 1 && NPan() == 1 && bAt && S->Move->PanT > 0.f && (S->StatusBits & 32) != 0 && S->Move->PanCdT > 100.f && P0.Size() < 31.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ① コアの内部で Q: 運動が受けた +%d・置いた +%d・パネル %d 枚（押した刻みの位置 盤面 %.1f, %.1f = 中心から %.1f m に在る %d・倍率 %.2f）・加速の残り %.2f 秒・旗 %d（32 = 加速中）・再使用の残り %.1f 秒 %s"), T,
				       S->Move->PanStarts - St0, TunePanelsMade - Made0, NPan(), P0.X, P0.Y, P0.Size(), bAt ? 1 : 0, Kf, S->Move->PanT, int32(S->StatusBits), S->Move->PanCdT, Ok(b));
			}
		}
		else if (TestStep == 2)
		{
			S->SetDrive(1.f, 0.f, false);
			VMax = FMath::Max(VMax, S->Move->FwdSpeedMps);
			if (T >= 7.3f)
			{
				++TestStep;
				const bool b = VMax >= VBase * (S->Move->PanKIn - 0.25f) && S->Move->PanT <= 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ② 速さ: 加速の間の最高 %.1f m/s（表の最高速 %.1f × %.2f = %.1f）・今 %.1f m/s・加速の残り %.2f 秒（明けている）%s"), T, VMax, VBase, S->Move->PanKIn, VBase * S->Move->PanKIn, S->Move->FwdSpeedMps, S->Move->PanT, Ok(b));
				S->PlaceAt(FVector2D(60.f, 60.f), 0.f);
				// ③ 味方が踏む: パネル（P0・西向き）の 14 m 東から西へ走る
				Al->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = Al->Move->PanEnters;
			}
		}
		else if (TestStep == 3)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(1.f, 0.f, false);
			if (T >= 10.0f)
			{
				++TestStep;
				const bool b = Al->Move->PanEnters == En0 + 1;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ③ 味方 %s〔役 %d〕が踏む: 加速が始まった +%d・加速の残り %.2f 秒・速さ %.1f m/s（表 %.1f）%s"), T, *Al->GetName(), Al->RoleIdx, Al->Move->PanEnters - En0, Al->Move->PanT, Al->Move->FwdSpeedMps, Al->Move->VMaxMps, Ok(b));
				Al->PlaceAt(FVector2D(60.f, 30.f), 0.f);
				Fo->PlaceAt(P0 + FVector2D(14.f, 0.f), 180.f); En0 = Fo->Move->PanEnters;
			}
		}
		else if (TestStep == 4)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(1.f, 0.f, false);
			if (T >= 12.7f)
			{
				++TestStep;
				const bool b = Fo->Move->PanEnters == En0 && Fo->Move->PanT <= 0.f && (Fo->StatusBits & 32) == 0;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ④ 相手 %s が踏む: 加速が始まった +%d・加速の残り %.2f 秒・旗 %d %s"), T, *Fo->GetName(), Fo->Move->PanEnters - En0, Fo->Move->PanT, int32(Fo->StatusBits), Ok(b));
				Fo->PlaceAt(FVector2D(60.f, -30.f), 0.f);
				// ⑤ 落とし口の上で Q = 運動は受ける → 規則が退ける → 取り消し
				FVector2D Hc(0.f, 0.f); float Zt = 0.f, Zf = 0.f, Sz = 0.f;
				if (XGearCCExt::NumHatches() > 0 && XGearCCExt::GetHatch(0, Hc, Zt, Zf, Sz)) { S->PlaceAtLevel(Hc, 0.f, Zt); }
				S->Move->PanCdT = 0.f; PressQ = T + 0.8f; St0 = S->Move->PanStarts; Can0 = TunePanelCancels; Rej0 = TunePanelRejects; Made0 = TunePanelsMade;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑤ 落とし口 %s（盤面 %.1f, %.1f）の上へ置いた"), T, *XGearCCExt::HatchName(0), Hc.X, Hc.Y);
			}
		}
		else if (TestStep == 5)
		{
			S->SetDrive(0.f, 0.f, true); Al->SetDrive(0.f, 0.f, true); Fo->SetDrive(0.f, 0.f, true);
			if (T >= 14.5f)
			{
				++TestStep;
				const bool b = S->Move->PanStarts == St0 + 1 && TunePanelRejects == Rej0 + 1 && TunePanelCancels == Can0 + 1 && TunePanelsMade == Made0 && S->Move->PanT <= 0.f && S->Move->PanCdT <= 0.f;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 37 ⑤ 落とし口の上で Q: 運動が受けた +%d・規則が退けた +%d・取り消した +%d・置いた +%d・加速の残り %.2f・再使用の残り %.1f（0 = 返した）%s"), T,
				       S->Move->PanStarts - St0, TunePanelRejects - Rej0, TunePanelCancels - Can0, TunePanelsMade - Made0, S->Move->PanT, S->Move->PanCdT, Ok(b));
			}
		}
		return true;
	}
	if (GXGearCCRuleTest == 38 && InPlay())
	{
		// 台本 38（docs/78 §5z-17・衛星攻撃 v2）: O = オペレーターの bot・F1 = 相手（止まったまま）・F2 = 相手（東へ走り続ける）。予告の広がり・着弾までの秒・受けた量
		AXGearCCPawn* O = nullptr; AXGearCCPawn* F1 = nullptr; AXGearCCPawn* F2 = nullptr;
		for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->RoleIdx == 3 && P->Move) { O = P; break; } } }
		if (O) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (!P->IsPlayerControlled() && P->Team != O->Team && P->Move) { if (!F1) { F1 = P; } else if (!F2) { F2 = P; } } } } }
		if (!O || !F1 || !F2)
		{
			if (TestSlot != -7) { TestSlot = -7; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 38: オペレーターの bot と相手 2 機がそろわない = 何も測っていない")); }
			return true;
		}
		const float T = GS->Elapsed();
		static float PressAt = -1.f, Hp1 = 0.f, Hp2 = 0.f, CastT = -1.f, FirstHitT = -1.f, FirstRingT = -1.f; static int32 St0 = 0, Hit0 = 0, Ld0 = 0, Sc0 = 0, MaxLive = 0; static FVector2D Bmin, Bmax; static float RSeen = 0.f;
		O->Move->bSkillF = (PressAt >= 0.f && T >= PressAt && T < PressAt + 0.15f);
		O->Move->bSkillQ = false; O->Move->bSkillE = false; O->Move->bSkillAlt = false;
		O->SetDrive(0.f, 0.f, true); F1->SetDrive(0.f, 0.f, true);
		F1->HP = FMath::Max(F1->HP, 300.f); F2->HP = FMath::Max(F2->HP, 300.f);
		auto Ok = [](bool b) { return b ? TEXT("✅") : TEXT("🔴"); };
		auto N4 = [&]() { int32 N = 0; for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 4) { ++N; } } return N; };
		if (TestStep == 0 && T >= 3.f)
		{
			++TestStep;
			O->PlaceAt(FVector2D(95.f, 0.f), 0.f); F1->PlaceAt(FVector2D(125.f, 0.f), 0.f); F2->PlaceAt(FVector2D(112.f, 0.f), 0.f);
			F2->SetDrive(0.f, 0.f, true);
			O->Sk.Ult = 100.f;
			MarkFor(O->Team, F1, 14.f, true); MarkFor(O->Team, F2, 14.f, true);
			F1->HP = F1->MaxHP; F2->HP = F2->MaxHP; Hp1 = F1->HP; Hp2 = F2->HP; St0 = TuneBarrageStrikes; Hit0 = TuneBarrageHits; Ld0 = TuneBarrageLead; Sc0 = TuneBarrageScatter;
			PressAt = T + 1.5f; CastT = -1.f; FirstHitT = -1.f; FirstRingT = -1.f; MaxLive = 0; RSeen = 0.f;
			Bmin = FVector2D(1e9f, 1e9f); Bmax = FVector2D(-1e9f, -1e9f);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 38: 置いた（オペレーター %s・相手 %s〔止まる・HP %.0f〕・%s〔4.5 秒から東へ走る・HP %.0f〕）・ビット %d・切り分け %d"), T, *O->GetName(), *F1->GetName(), Hp1, *F2->GetName(), Hp2, RTune, XGearCCCfg::TuneB());
		}
		else if (TestStep == 1)
		{
			if (T >= 4.0f) { F2->SetDrive(1.f, 0.f, false); } else { F2->SetDrive(0.f, 0.f, true); }
			if (CastT < 0.f && TuneBarrageCasts > 0) { CastT = T; }
			if (FirstHitT < 0.f && TuneBarrageHits > Hit0) { FirstHitT = T; }
			int32 Live = 0;
			for (const FXGearCCField& Fd : GS->Fields)
			{
				if (Fd.Kind != 4) { continue; }
				++Live;
				if (FirstRingT < 0.f) { FirstRingT = T; }
				const FVector2D Mp = UXGearCCBoard::WorldToMap(FVector(Fd.Pos));
				Bmin = FVector2D(FMath::Min(Bmin.X, Mp.X), FMath::Min(Bmin.Y, Mp.Y)); Bmax = FVector2D(FMath::Max(Bmax.X, Mp.X), FMath::Max(Bmax.Y, Mp.Y));
				RSeen = Fd.R;
			}
			MaxLive = FMath::Max(MaxLive, Live);
			if (T >= 13.0f)
			{
				++TestStep;
				F2->SetDrive(0.f, 0.f, true);
				const int32 Ns = TuneBarrageStrikes - St0;
				const bool bV2 = (RTune & 128) != 0 && (XGearCCCfg::TuneB() & 1) != 0;
				const float Wait = FirstHitT - FirstRingT;
				const bool b = TuneBarrageCasts == 1 && N4() == 0 && (bV2 ? (Ns == Tune::Barrage2N && Wait > 1.85f && Wait < 2.25f && (Hp1 - F1->HP) >= Tune::BarrageDamage * 2.f - 1.f && (Bmax - Bmin).GetMax() >= 20.f && TuneBarrageScatter > Sc0)
				                                                          : (Ns == Tune::BarrageN && Wait > 1.15f && Wait < 1.55f));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 38 印を付けて F: 予告 %d 発（今の位置 %d・先回り %d・散らした %d）・輪の半径 %.1f m・同時に出ていた輪の最大 %d・輪の中心の広がり 東西 %.1f m × 南北 %.1f m ｜ 最初の輪 → 最初の着弾 %.2f 秒 ｜ 当たった +%d・続けざまで外した %d ｜ 止まっていた相手が受けた %.0f・走っていた相手が受けた %.0f（速さ %.1f m/s）・残っている予告 %d %s"), T,
				       Ns, Ns - (TuneBarrageLead - Ld0) - (TuneBarrageScatter - Sc0), TuneBarrageLead - Ld0, TuneBarrageScatter - Sc0, RSeen, MaxLive, Bmax.X - Bmin.X, Bmax.Y - Bmin.Y, Wait, TuneBarrageHits - Hit0, TuneBarrageGapSkips, Hp1 - F1->HP, Hp2 - F2->HP, F2->Move->FwdSpeedMps, N4(), Ok(b));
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
