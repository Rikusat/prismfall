# -*- coding: utf-8 -*-
"""段 5 の前 ①（Ric 2026-11-20）: 誤射なしの行（Ric の追記 17 項の 6 = docs/89 §13.2「味方への誤射なし・自分の爆風で自分も傷つかない」）。
   🔴 ダメージの口で「味方に入ったダメージ」を数えるだけでは構造上 0（弾は味方を通り抜け・爆風は味方を飛ばし・CanHarm が味方を 0 にする）= 空振りの合格。
   → 「誤射が起きうる場面」の証人を一緒に数える（弾の道に味方・爆風の内に味方と撃った本人・範囲のスキルの内に味方）+ 守りを外す陰性対照（xgear.CCFFTest 1）で同じ場面にダメージが入る事を見せる。
   ① 規則の計器（試合の全部・台本も無人の試合も同じ行）[CC-FF] = 10 秒ごと + 試合の終わり:
        味方と自分に入ったダメージ・味方と自分に掛かった効果（押し・封印）・場面の証人 4 つ・敵に入ったダメージ（陽性対照）
   ② 陰性対照 xgear.CCFFTest（既定 0・サーバー）: 1 = 誤射の守りを外す（CanHarm が同じチームと自分を通す・弾が味方に当たる・爆風が味方と撃った本人に入る）
   ③ 台本 20（単独）: B のディフェンダー S（重砲 = 爆風 r 3.5 m）が A の敵 E を撃つ。弾の道に B の味方 A1・E の 2 m 横に B の味方 A2 /
        10 秒 = S が 3 m 先の床を撃つ（爆風の内に S 本人と A1）/ 13 秒 = B のアサルト A2 のゲートインパクト（r 14 m の内に味方と敵）/
        15 秒 = B のジャマー J のパルス（r 16 m の内に味方と敵）/ 17 秒 = [CC-FF] と HP の前後の行"""
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


def insert_before_line(s, prefix, block, rel):
    hits = [m for m in re.finditer(r"(?m)^" + re.escape(prefix), s)]
    if len(hits) != 1:
        raise SystemExit("PATCH FAIL %s insert-before expected 1 found %d :: %r" % (rel, len(hits), prefix[:90]))
    i = hits[0].start()
    return s[:i] + block + s[i:]


# ================================================================ XGearCCRules.h
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; };\n",
        "FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; bool bFFPath = false; };\n", rel)
s = rep(s, "	int32 RuleTestMode() const;\n",
        "	int32 RuleTestMode() const;\n"
        "	static int32 FFTestMode();   // 🔴 誤射の試し（陰性対照・xgear.CCFFTest）: 1 = 誤射の守りを外す。既定 0\n"
        "	// 🔴 段 5 の前 ①（17 項の 6・docs/89 §13.2）: 誤射なしの計器。試合の全部で数える（台本も無人の試合も同じ行 [CC-FF]）\n"
        "	double FFDamage = 0.0, FoeDamage = 0.0;      // 味方と自分に入ったダメージ（0 のはず）/ 敵に入ったダメージ（陽性対照）\n"
        "	int32 FFEffect = 0;                          // 味方と自分に掛かった敵対の効果（押し・封印）\n"
        "	int32 FFPathAlly = 0, FFSplashAlly = 0, FFSplashSelf = 0, FFSkillAlly = 0;   // 誤射が起きうる場面の証人（弾の道に味方・爆風の内に味方・爆風の内に撃った本人・範囲のスキルの内に味方）\n"
        "	float FFLogT = 0.f;\n"
        "	void LogFF(const TCHAR* Why);\n"
        "	float TestFFHP[4] = { 0.f, 0.f, 0.f, 0.f };  // 台本 20: S・A1・A2・J の HP（試しの前）\n"
        "	int64 TestFFShots0 = 0;\n"
        "	bool TestFFLogged = false;\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCRules.cpp
rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "static int32 GXGearCCRuleTest = 0;\n",
        "static int32 GXGearCCRuleTest = 0;\n"
        "// 🔴 段 5 の前 ①: 誤射の試し（陰性対照・サーバー・既定 0）\n"
        "static int32 GXGearCCFFTest = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFFTest(TEXT(\"xgear.CCFFTest\"), GXGearCCFFTest,\n"
        "	TEXT(\"CC 誤射の試し（陰性対照・17 項の 6）: 1 = 誤射の守りを外す（同じチームと自分にも効く・弾が味方に当たる・爆風が味方と撃った本人に入る）= [CC-FF] の行が誤射を名指しできる事を確かめる。既定 0\"));\n", rel)
s = rep(s, "int32 UXGearCCRules::RuleTestMode() const { return GXGearCCRuleTest; }\n",
        "int32 UXGearCCRules::RuleTestMode() const { return GXGearCCRuleTest; }\n"
        "int32 UXGearCCRules::FFTestMode() { return GXGearCCFFTest; }\n"
        "\n"
        "void UXGearCCRules::LogFF(const TCHAR* Why)\n"
        "{\n"
        "	// 🔴 17 項の 6: 誤射なしの行（台本も無人の試合も同じ行 = tools/net/xgear_ff_check.py が読む）。場面の証人が 0 なら「誤射なし」は確かめていない\n"
        "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-FF] t=%.2f（%s）味方と自分に入ったダメージ %.1f・味方と自分に掛かった効果 %d ｜ 誤射が起きうる場面: 弾の道に味方 %d・爆風の内に味方 %d・爆風の内に撃った本人 %d・範囲のスキルの内に味方 %d ｜ 敵に入ったダメージ %.1f ｜ 誤射の試し xgear.CCFFTest = %d\"),\n"
        "	       MatchT(), Why, FFDamage, FFEffect, FFPathAlly, FFSplashAlly, FFSplashSelf, FFSkillAlly, FoeDamage, GXGearCCFFTest);\n"
        "}\n", rel)
s = rep(s, "	if (From && (From == Target || From->Team == Target->Team)) { return false; }   // 味方への誤射なし・自分の物で自分は傷つかない\n",
        "	if (From && (From == Target || From->Team == Target->Team) && GXGearCCFFTest == 0) { return false; }   // 味方への誤射なし・自分の物で自分は傷つかない（xgear.CCFFTest 1 = 陰性対照で外す）\n", rel)
s = rep(s, "	Target->HP -= Dealt;\n",
        "	Target->HP -= Dealt;\n"
        "	if (From && (From == Target || From->Team == Target->Team)) { FFDamage += Dealt; } else if (From) { FoeDamage += Dealt; }   // 🔴 [CC-FF] の数\n", rel)
s = rep(s, "	       Win == 0 ? TEXT(\"A\") : (Win == 1 ? TEXT(\"B\") : TEXT(\"引き分け\")));\n}\n",
        "	       Win == 0 ? TEXT(\"A\") : (Win == 1 ? TEXT(\"B\") : TEXT(\"引き分け\")));\n"
        "	LogFF(TEXT(\"試合の終わり\"));\n}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCCombat.cpp（弾の道の証人・爆風の証人と陰性対照）
rel = os.path.join(X, "XGearCCCombat.cpp")
p, crlf, s = load(rel)
s = rep(s, "		if (T == Direct || T->bDead || T->Team == Pr.Team) { continue; }\n		if (FVector::Dist(T->GetActorLocation(), At) <= W.SplashRM * 100.f)\n		{\n",
        "		if (T == Direct || T->bDead) { continue; }\n"
        "		const bool bIn = FVector::Dist(T->GetActorLocation(), At) <= W.SplashRM * 100.f;\n"
        "		if (bIn && T->Team == Pr.Team) { if (T == Pr.Owner.Get()) { ++FFSplashSelf; } else { ++FFSplashAlly; } }   // 🔴 [CC-FF] 誤射が起きうる場面（爆風の内の味方・撃った本人）\n"
        "		if (T->Team == Pr.Team && FFTestMode() == 0) { continue; }   // 味方と撃った本人は爆風に入らない（xgear.CCFFTest 1 = 陰性対照で外す）\n"
        "		if (bIn)\n		{\n", rel)
s = rep(s, "		Q.AddIgnoredActors(TeamActors[FMath::Clamp(Pr.Team, 0, 1)]);   // 味方（と自分）は通り抜ける\n",
        "		if (FFTestMode() == 0) { Q.AddIgnoredActors(TeamActors[FMath::Clamp(Pr.Team, 0, 1)]); }   // 味方（と自分）は通り抜ける\n"
        "		else if (Pr.Owner.IsValid()) { Q.AddIgnoredActor(Pr.Owner.Get()); }   // 🔴 誤射の試し（陰性対照）: 味方にも当たる（撃った本人の砲口には当たらない）\n", rel)
s = rep(s, "		if (W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q))\n",
        "		// 🔴 [CC-FF] 誤射が起きうる場面: この発の道に味方の機体（撃った本人を除く）が居た = 通り抜けた（1 発に 1 回だけ数える）\n"
        "		if (!Pr.bFFPath)\n"
        "		{\n"
        "			for (AActor* Aa : TeamActors[FMath::Clamp(Pr.Team, 0, 1)])\n"
        "			{\n"
        "				const AXGearCCPawn* Al = Cast<AXGearCCPawn>(Aa);\n"
        "				if (!Al || Al == Pr.Owner.Get() || Al->bDead || !Al->Hull) { continue; }\n"
        "				const FVector Ex = Al->Hull->GetScaledBoxExtent();\n"
        "				if (FMath::PointDistToSegment(Al->Hull->GetComponentLocation(), A, B2) <= 0.5f * float(Ex.X + Ex.Y)) { Pr.bFFPath = true; ++FFPathAlly; break; }\n"
        "			}\n"
        "		}\n"
        "		if (W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q))\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCSkills.cpp（範囲のスキルの証人・効果の数・10 秒ごとの行・台本 20）
rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
# 突進の押し
s = rep(s, "			const float Side = (Dd.X * To.Y - Dd.Y * To.X) >= 0.f ? 1.f : -1.f;   // 相手が進む向きの左 = 左へ押す\n",
        "			const float Side = (Dd.X * To.Y - Dd.Y * To.X) >= 0.f ? 1.f : -1.f;   // 相手が進む向きの左 = 左へ押す\n"
        "			if (E->Team == P->Team) { ++FFEffect; }   // 🔴 [CC-FF]（CanHarm を通った味方 = 陰性対照のときだけ）\n", rel)
# ゲートインパクト: 範囲の内の味方（証人）と押し
s = rep(s, "		const FVector Here = P->GetActorLocation();\n		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n		{\n			AXGearCCPawn* E = *It;\n			if (E == P || E->bDead || !E->Move || !CanHarm(P, E)) { continue; }\n			const FVector To = E->GetActorLocation() - Here;\n			if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::ImpactRM * 100.f) { continue; }\n",
        "		const FVector Here = P->GetActorLocation();\n"
        "		for (TActorIterator<AXGearCCPawn> Ia(W); Ia; ++Ia) { if (*Ia != P && !Ia->bDead && Ia->Team == P->Team && FMath::Abs(float((Ia->GetActorLocation() - Here).Z)) <= 600.f && FVector::Dist2D(Ia->GetActorLocation(), Here) <= Skill::ImpactRM * 100.f) { ++FFSkillAlly; } }   // 🔴 [CC-FF] 範囲の内の味方\n"
        "		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n		{\n			AXGearCCPawn* E = *It;\n			if (E == P || E->bDead || !E->Move || !CanHarm(P, E)) { continue; }\n			const FVector To = E->GetActorLocation() - Here;\n			if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::ImpactRM * 100.f) { continue; }\n"
        "			if (E->Team == P->Team) { ++FFEffect; }   // 🔴 [CC-FF]（陰性対照のときだけ）\n", rel)
# パルス: 範囲の内の味方（証人）と封印
s = rep(s, "				if (E == P || E->bDead || !CanHarm(P, E)) { continue; }\n				const FVector To = E->GetActorLocation() - Here;\n				if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::PulseRM * 100.f) { continue; }\n				E->Sk.SilenceT = Skill::PulseSec;\n",
        "				if (E != P && !E->bDead && E->Team == P->Team && FMath::Abs(float((E->GetActorLocation() - Here).Z)) <= 600.f && FVector::Dist2D(E->GetActorLocation(), Here) <= Skill::PulseRM * 100.f) { ++FFSkillAlly; }   // 🔴 [CC-FF] 範囲の内の味方（証人）\n"
        "				if (E == P || E->bDead || !CanHarm(P, E)) { continue; }\n				const FVector To = E->GetActorLocation() - Here;\n				if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::PulseRM * 100.f) { continue; }\n				E->Sk.SilenceT = Skill::PulseSec;\n"
        "				if (E->Team == P->Team) { ++FFEffect; }   // 🔴 [CC-FF]（陰性対照のときだけ）\n", rel)
# 10 秒ごとの行
s = rep(s, "	EnsureTeamStates();\n	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }\n	TickTeamHP();\n",
        "	EnsureTeamStates();\n	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }\n	TickTeamHP();\n"
        "	FFLogT += Dt;\n	if (FFLogT >= 10.f) { FFLogT = 0.f; LogFF(TEXT(\"10 秒ごと\")); }   // 🔴 [CC-FF] 誤射なしの行（無人の試合も同じ行）\n", rel)
TEST20 = r'''	// ---- 試し（台本 20 = 誤射なし・17 項の 6・docs/89 §13.2）: B のディフェンダー S（重砲 = 爆風 r 3.5 m）が A の敵 E を撃つ。弾の道に B の味方 A1・E の 2 m 横に B の味方 A2 /
	//      10 秒 = S が 3 m 先の床を撃つ（爆風の内に S 本人と A1）/ 13 秒 = B のアサルト A2 のゲートインパクト / 15 秒 = B のジャマー J のパルス / 17 秒 = [CC-FF] と HP の前後
	//      陰性対照 = xgear.CCFFTest 1（誤射の守りを外す = 同じ場面で味方と S にダメージ・効果が入る）
	if (RuleTestMode() == 20 && InPlay())
	{
		auto Pick = [&](int32 Tm, int32 Role) -> AXGearCCPawn* { for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->IsPlayerControlled() && !It->bIsDecoy && It->Team == Tm && It->RoleIdx == Role && It->Move) { return *It; } } return nullptr; };
		AXGearCCPawn* S = Pick(1, 1);
		AXGearCCPawn* A1 = Pick(1, 2);
		AXGearCCPawn* A2 = Pick(1, 0);
		AXGearCCPawn* J = Pick(1, 4);
		AXGearCCPawn* E = Pick(0, 1);
		const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);
		if (S && A1 && A2 && J && E && Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 2)
		{
			const float T = GS->Elapsed();
			FVector2D P0 = FVector2D(Bd->Loops[0].Pts[0]), Dir(1.f, 0.f);
			for (int32 k = 0; k + 1 < Bd->Loops[0].Pts.Num(); ++k)
			{
				const FVector2D Pa = FVector2D(Bd->Loops[0].Pts[k]), Pb = FVector2D(Bd->Loops[0].Pts[k + 1]);
				if (FVector2D::Distance(Pa, Pb) >= 24.f) { P0 = Pa; Dir = (Pb - Pa).GetSafeNormal(); break; }
			}
			const FVector2D Sd(-Dir.Y, Dir.X);
			const float YawMap = FMath::RadiansToDegrees(FMath::Atan2(Dir.Y, Dir.X));
			const int32 Ph = (T < 5.f) ? 0 : (T < 9.5f) ? 1 : (T < 12.5f) ? 2 : (T < 14.5f) ? 3 : (T < 17.f) ? 4 : 5;
			auto Put = [&](AXGearCCPawn* P, const FVector2D& At) { if (FVector2D::Distance(P->MapXY(), At) > 1.f) { P->PlaceAt(At, YawMap); } };
			AXGearCCPawn* All[5] = { S, A1, A2, J, E };
			for (AXGearCCPawn* P : All) { P->SetDrive(0.f, 0.f, true); P->Move->bFire = false; P->Move->bSkillE = false; P->Move->bSkillF = false; }
			if (E->HP < 500.f) { E->HP = E->MaxHP; }   // 的は倒さない（置き直しを起こさない）
			if (Ph != SkillTestPh && Ph >= 1)
			{
				SkillTestPh = Ph;
				if (Ph == 1) { TestFFHP[0] = S->HP; TestFFHP[1] = A1->HP; TestFFHP[2] = A2->HP; TestFFHP[3] = J->HP; TestFFShots0 = ShotsFired; }
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 20: 段 %d（1 = 弾の道と爆風の内に味方 / 2 = 自分の爆風 / 3 = ゲートインパクト / 4 = パルス / 5 = 数える）"), MatchT(), Ph);
			}
			auto AimAt = [&](const FVector& Tg)
			{
				const FVector Fw = (Tg - S->GetActorLocation()).GetSafeNormal();
				const FRotator Rt = (Tg - S->MuzzleWorld(Fw)).Rotation();
				S->Move->FireYawDeg = Rt.Yaw;
				S->Move->FirePitchDeg = Rt.Pitch;
				S->Move->bFire = true;
			};
			if (Ph == 1)
			{
				Put(S, P0); Put(A1, P0 + Dir * 10.f); Put(E, P0 + Dir * 20.f); Put(A2, P0 + Dir * 20.f + Sd * 2.f);
				Put(J, P0 - Dir * 30.f);
				AimAt(E->GetActorLocation() + FVector(0.f, 0.f, 40.f));
			}
			else if (Ph == 2)
			{
				Put(S, P0); Put(A1, P0 + Dir * 1.f + Sd * 1.6f); Put(E, P0 + Dir * 20.f); Put(A2, P0 - Dir * 14.f);
				// S の 3 m 先の床（下へ線を引いて床の点を取る）
				FHitResult Hf;
				FCollisionObjectQueryParams Ow;
				Ow.AddObjectTypesToQuery(ECC_WorldStatic);
				const FVector Fw(Dir.X, -Dir.Y, 0.f);   // 盤面の座標（y は北が正）→ 世界（y は逆）
				const FVector Ft = S->GetActorLocation() + Fw * 300.f;
				if (W->LineTraceSingleByObjectType(Hf, Ft + FVector(0.f, 0.f, 200.f), Ft - FVector(0.f, 0.f, 600.f), Ow)) { AimAt(Hf.ImpactPoint); }
			}
			else if (Ph == 3)
			{
				Put(A2, P0); Put(A1, P0 + Sd * 6.f); Put(S, P0 - Dir * 6.f); Put(E, P0 + Dir * 8.f);
				A2->Sk.Ult = FMath::Max(A2->Sk.Ult, 100.f);
				A2->Move->bSkillF = (T >= 13.f && T < 13.1f);
			}
			else if (Ph == 4)
			{
				Put(J, P0); Put(A1, P0 + Sd * 6.f); Put(S, P0 - Dir * 6.f); Put(A2, P0 - Sd * 6.f); Put(E, P0 + Dir * 8.f);
				J->Move->bSkillE = (T >= 15.f && T < 15.1f);
			}
			else if (Ph == 5 && !TestFFLogged)
			{
				TestFFLogged = true;
				LogFF(TEXT("台本 20"));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 20: HP の前と後 = S %.0f → %.0f・A1 %.0f → %.0f・A2 %.0f → %.0f・J %.0f → %.0f ｜ S が撃った %lld 発"),
				       MatchT(), TestFFHP[0], S->HP, TestFFHP[1], A1->HP, TestFFHP[2], A2->HP, TestFFHP[3], J->HP, ShotsFired - TestFFShots0);
			}
		}
	}
'''
s = insert_before_line(s, "	// ---- 試し（台本 7 = 形 A の T4a）", TEST20, rel)
save(p, crlf, s)
print("ok", rel)
print("ok p96")
