# -*- coding: utf-8 -*-
"""台本 27 = docs/78 §5z-4 ③ の陽性対照と陰性対照（透明 → E → 解ける / ミラージュの透明は解けない / 離して押し直すと入る）。"""
import io
import sys

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCRules.cpp"
s = io.open(P, encoding="utf-8", newline="").read()
anchor = "\tif (GXGearCCRuleTest == 11 && InPlay())\n"
if s.count(anchor) != 1:
    print("NG anchor", s.count(anchor))
    sys.exit(1)
nl = "\r\n" if "\r\n" in s else "\n"
blk = r'''	if (GXGearCCRuleTest == 27 && InPlay())
	{
		// 台本 27（docs/78 §5z-4 ③ = 姿を消したジャマーが E を使うと透明が解ける）: B のジャマー（J）・A の人でない 1 機（E1 = J から 11.7 m = パルスの内）。コアの内部
		//   4〜7.9 = J が右クリックを押し続ける（透明）/ 6 = J が E（パルス）→ 透明が解ける・E1 は封印 / 7.8 まで押したまま = 入らない（離して押し直すまで）
		//   8.4〜10 = 押し直す → 透明が入る（待ちの 3 秒は付かない）/ 12 = J が F（ミラージュの透明 6 秒）/ 13 = E → ミラージュの透明は解けない
		//   14〜16 = 右クリックも重ねる / 15 = E → 右クリックの透明は解けるが、全員に見える欄はミラージュの間 立ったまま / 18 = ミラージュが切れる → 欄が下りる
		TArray<AXGearCCPawn*> A, B;
		AXGearCCPawn* Human = nullptr;
		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }
		AXGearCCPawn* J = nullptr; AXGearCCPawn* E1 = nullptr;
		for (AXGearCCPawn* P : B) { if (P->RoleIdx == 4 && !J) { J = P; } }
		for (AXGearCCPawn* P : A) { if (!E1) { E1 = P; } }
		if (!J || !E1 || !J->Move)
		{
			if (TestSlot != -27) { TestSlot = -27; UE_LOG(LogTemp, Error, TEXT("[CC-SKILL] 🔴 台本 27: B のジャマーか A の機体が居ない = 何も測っていない")); }
			return;
		}
		const float T = GS->Elapsed();
		float ZF = 0.f;
		const bool bLevel = J->InteriorFloorZM(ZF);
		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };
		auto Mark = [&](const TCHAR* What)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 27 段 %d: %s ｜ 規則のビット %d・J の全員に見える透明の欄 %d・右クリックの透明 %d・ミラージュの透明 %d・E で解けた %d・撃って解けた %d・被弾で解けた %d・封印した %d・E1 の状態 %d・J の EN %.0f・E の再使用まで %.1f・J と E1 の距離 %.1f m"),
			       T, TestStep, What, R5t, int32(J->AltBits & 1), J->Sk.bCloakOn ? 1 : 0, (Now() < J->Sk.MirageCloakUntil) ? 1 : 0, CloakPulseBreaks, CloakFireBreaks, CloakHitBreaks, Silenced, int32(E1->StatusBits),
			       J->Sk.EN, FMath::Max(0.f, J->Sk.PulseReadyAt - Now()), float(FVector::Dist2D(J->GetActorLocation(), E1->GetActorLocation())) / 100.f);
			++TestStep;
		};
		auto PutAll = [&]() { Put(J, 14.f, 0.f, 180.f); Put(E1, 4.f, 6.f, 0.f); if (Human) { Put(Human, 26.f, -8.f, 180.f); } for (AXGearCCPawn* P : A) { if (P != E1) { Put(P, -30.f, 20.f, 0.f); } } for (AXGearCCPawn* P : B) { if (P != J) { Put(P, 30.f, 20.f, 180.f); } } };
		if (TestStep == 0 && T >= 3.f) { PutAll(); J->Sk.EN = 100.f; J->Sk.PulseReadyAt = 0.f; J->Sk.CloakLockUntil = 0.f; Mark(TEXT("置いた")); }
		else if (TestStep == 1 && T >= 5.f) { Mark(TEXT("右クリックを押して 1 秒（透明が入っている）")); }
		else if (TestStep == 2 && T >= 6.5f) { Mark(TEXT("透明の間に E を押した後（押したまま）")); }
		else if (TestStep == 3 && T >= 7.8f) { Mark(TEXT("右クリックを押したまま 1.8 秒（離すまで入らない）")); }
		else if (TestStep == 4 && T >= 9.4f) { Mark(TEXT("離して押し直して 1 秒（透明が入る = 待ちの 3 秒は付かない）")); }
		else if (TestStep == 5 && T >= 11.f) { PutAll(); J->Sk.Ult = 100.f; J->Sk.PulseReadyAt = 0.f; J->Sk.EN = 100.f; Mark(TEXT("置き直した・奥の手と E の再使用を満に（右クリックは離している）")); }
		else if (TestStep == 6 && T >= 12.6f) { Mark(TEXT("F を押した後（ミラージュの透明）")); }
		else if (TestStep == 7 && T >= 13.5f) { J->Sk.PulseReadyAt = 0.f; Mark(TEXT("ミラージュの透明の間に E を押した後（解けない）")); }
		else if (TestStep == 8 && T >= 14.8f) { Mark(TEXT("ミラージュの間に右クリックも押して 0.8 秒")); }
		else if (TestStep == 9 && T >= 15.5f) { Mark(TEXT("両方の透明の間に E を押した後（右クリックの透明だけ解ける・欄は立ったまま）")); }
		else if (TestStep == 10 && T >= 18.6f) { Mark(TEXT("ミラージュが切れた後（欄が下りる）")); }
		else if (TestStep == 11 && T >= 19.f) { Mark(TEXT("台本の終わり")); }
		J->Move->bSkillAlt = (T >= 4.f && T < 7.9f) || (T >= 8.4f && T < 10.f) || (T >= 14.f && T < 16.f);
		J->Move->bSkillE = (T >= 6.f && T < 6.1f) || (T >= 13.f && T < 13.1f) || (T >= 15.f && T < 15.1f);
		J->Move->bSkillF = (T >= 12.f && T < 12.1f);
		J->Move->bSkillQ = false;
		J->Move->bFire = false;
		J->Move->FireYawDeg = 180.f; J->Move->FirePitchDeg = 0.f;
		return;
	}
'''.replace("\n", nl)
s = s.replace(anchor, blk + anchor)
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok script 27")
