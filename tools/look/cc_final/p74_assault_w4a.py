# -*- coding: utf-8 -*-
"""段 4 波 4 その 1: 外からの押し（運動の状態）+ アサルト（Q ブレードラッシュ・E アーマーブレイク・F ゲートインパクト・特性 追い風）+ 封印の旗 + 台本 11。
   - 外からの押し: 運動の状態の欄 ExtVX・ExtVY・ExtT・ExtT0。サーバーの規則が AddPush で書く。刻みの中で Delta に足し、ExtT0 秒で直線に 0 へ（進む距離 = 初めの速さ × 秒 ÷ 2）
   - 突進 = 自分で始める = 予測する: Q の押した瞬間（刻みの中）・再使用の残り DashCdT（状態の欄）・DashT 0.35 秒の間、照準の向き（2D）へ 22 m ぶんの速さで Delta を置き換える
       入る条件: 突進できる役・再使用が明けている・動けない / 麻痺 / 封印 / 飛行でない
   - 封印 bSilence（運動の状態の欄・サーバーの規則が書く = 手元の「使える」とずれないように持ち主へ配る）
   - 持ち主へ NetOwn: 押し・突進・再使用・封印（Flags2 の 16）。照合で比べる
   - 規則: 突進が触れた敵に 1 回だけ 120 + 横へ押す / 破甲（受けるダメージ × 1.25・4 秒）/ ゲートインパクト（r 14 m・150 + 外へ 14 m・6 秒 味方の制圧 × 2）/ 追い風（撃破かアシストで突進の再使用が半分）"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs, multi=None):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        want = (multi or {}).get(old, 1)
        if c != want:
            raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (rel, want, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("		// ディフェンダー\n",
     "		// アサルト\n"
     "		constexpr float DashSec = 0.35f, DashDistM = 22.f, DashCdSec = 8.f, DashDamage = 120.f, DashTouchM = 1.f;\n"
     "		constexpr float DashPushMps = 24.f, DashPushSec = 0.4f;                    // 触れた敵を横へ（24 × 0.4 ÷ 2 = 4.8 m）\n"
     "		constexpr float BreakBuffSec = 6.f, BreakSec = 4.f, BreakK = 1.25f, BreakCdSec = 14.f;\n"
     "		constexpr float ImpactRM = 14.f, ImpactDamage = 150.f, ImpactPushM = 14.f, ImpactPushSec = 0.5f, ImpactCapSec = 6.f, ImpactCapK = 2.f;\n"
     "		constexpr float AssistSec = 8.f, TailwindK = 0.5f;\n"
     "		// ディフェンダー\n"),
])
FLY = "	UPROPERTY() float LandY = 0.f;\n"
fix(os.path.join(X, "XGearCCNet.h"), [
    (FLY, FLY +
     "	// 🔴 段 4 波 4: 外からの押し・突進（Flags2 の 16 = 封印）\n"
     "	UPROPERTY() float ExtVX = 0.f;\n"
     "	UPROPERTY() float ExtVY = 0.f;\n"
     "	UPROPERTY() float ExtT = 0.f;\n"
     "	UPROPERTY() float ExtT0 = 0.f;\n"
     "	UPROPERTY() float DashT = 0.f;\n"
     "	UPROPERTY() float DashCdT = 0.f;\n"
     "	UPROPERTY() float DashDirX = 1.f;\n"
     "	UPROPERTY() float DashDirY = 0.f;\n"),
], multi={FLY: 2})
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("X(float, LandXCm) X(float, LandYCm) X(float, FlyStuckT)", "X(float, LandXCm) X(float, LandYCm) X(float, FlyStuckT) X(float, ExtVX) X(float, ExtVY) X(float, ExtT) X(float, ExtT0) X(float, DashT) X(float, DashCdT) X(float, DashDirX) X(float, DashDirY)"),
    ("X(bool, bFlying) X(bool, bAutoLand) X(bool, bFlyDesc)", "X(bool, bFlying) X(bool, bAutoLand) X(bool, bFlyDesc) X(bool, bSilence)"),
    ("	// 🔴 段 4 波 3: 飛行（オペレーター）。設定 = 機体が毎フレーム入れる",
     "	// 🔴 段 4 波 4: 外からの押し（サーバーの規則が書く = 突進が触れた・ゲートインパクト・倒れる橋）。ExtT0 秒で直線に 0 へ\n"
     "	float ExtVX = 0.f, ExtVY = 0.f, ExtT = 0.f, ExtT0 = 0.f;\n"
     "	void AddPush(const FVector2D& DirW, float V0Cm, float Sec) { const FVector2D D = DirW.GetSafeNormal(); ExtVX = float(D.X) * V0Cm; ExtVY = float(D.Y) * V0Cm; ExtT = Sec; ExtT0 = Sec; ++PushesIn; }\n"
     "	int32 PushesIn = 0;            // 受けた押しの数（証人）\n"
     "	// 🔴 段 4 波 4: 突進（アサルト・自機が予測する）と封印（規則が書く・持ち主へ配る）\n"
     "	bool bDashRole = false;        // 設定: 突進できる役（機体が入れる）\n"
     "	float DashT = 0.f, DashCdT = 0.f, DashDirX = 1.f, DashDirY = 0.f;   // 状態の欄\n"
     "	bool bSilence = false;         // 封印 = スキルが使えない（状態の欄）\n"
     "	int32 DashStarts = 0;          // 証人\n"
     "	// 🔴 段 4 波 3: 飛行（オペレーター）。設定 = 機体が毎フレーム入れる"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("		B.bFlyDesc = (S.Flags2 & 8) != 0;\n",
     "		B.bFlyDesc = (S.Flags2 & 8) != 0;\n"
     "		B.bSilence = (S.Flags2 & 16) != 0;\n"
     "		B.ExtVX = S.ExtVX; B.ExtVY = S.ExtVY; B.ExtT = S.ExtT; B.ExtT0 = S.ExtT0;\n"
     "		B.DashT = S.DashT; B.DashCdT = S.DashCdT; B.DashDirX = S.DashDirX; B.DashDirY = S.DashDirY;\n"),
    ("&& (FMath::Abs(Mine.FlyEN - S.FlyEN) < 1.5f);",
     "&& (FMath::Abs(Mine.FlyEN - S.FlyEN) < 1.5f) && (Mine.bSilence == ((S.Flags2 & 16) != 0))\n"
     "		&& (FMath::Abs(Mine.ExtT - S.ExtT) < 0.03f) && (FMath::Abs(Mine.DashCdT - S.DashCdT) < 0.06f) && ((Mine.DashT > 0.f) == (S.DashT > 0.f));   // 🔴 段 4 波 4: 押し・突進・封印"),
    ("	const bool bAltDown = bSkillAlt && !bPrevSkAlt;   // 右クリックの押した瞬間（飛行の入り切り・着地の指定）\n",
     "	const bool bAltDown = bSkillAlt && !bPrevSkAlt;   // 右クリックの押した瞬間（飛行の入り切り・着地の指定）\n"
     "	const bool bQDown = bSkillQ && !bPrevSkQ;         // Q の押した瞬間（突進）\n"),
    ("	const FVector Cur = UpdatedComponent->GetComponentLocation();\n	FVector Delta = Velocity * Dt;\n",
     "	const FVector Cur = UpdatedComponent->GetComponentLocation();\n	FVector Delta = Velocity * Dt;\n"
     "	// 🔴 段 4 波 4: 突進（アサルト）= 自分で始める = 予測する。0.35 秒の間、照準の向き（2D）へ 22 m ぶんの速さで進む（壁は下の掃きが止める）\n"
     "	DashCdT = FMath::Max(0.f, DashCdT - Dt);\n"
     "	if (bDashRole && bQDown && DashCdT <= 0.f && DashT <= 0.f && !bFrozen && !bStun && !bSilence && !bFlying)\n"
     "	{\n"
     "		const float Yd = FMath::DegreesToRadians(FireYawDeg);\n"
     "		DashDirX = FMath::Cos(Yd); DashDirY = FMath::Sin(Yd);\n"
     "		DashT = XGearCC::Skill::DashSec;\n"
     "		DashCdT = XGearCC::Skill::DashCdSec;\n"
     "		++DashStarts;\n"
     "	}\n"
     "	if (DashT > 0.f)\n"
     "	{\n"
     "		const float Use = FMath::Min(DashT, Dt);\n"
     "		const float Vd = XGearCC::Skill::DashDistM * 100.f / XGearCC::Skill::DashSec;\n"
     "		Delta.X = DashDirX * Vd * Use;\n"
     "		Delta.Y = DashDirY * Vd * Use;\n"
     "		DashT -= Dt;\n"
     "	}\n"
     "	// 🔴 段 4 波 4: 外からの押し（規則が書いた速さを、残りの秒に比例して足す）\n"
     "	if (ExtT > 0.f)\n"
     "	{\n"
     "		const float Ke = ExtT / FMath::Max(ExtT0, 0.01f);\n"
     "		Delta.X += ExtVX * Ke * Dt;\n"
     "		Delta.Y += ExtVY * Ke * Dt;\n"
     "		ExtT -= Dt;\n"
     "	}\n"),
    ("		if (bAltDown && !bFrozen && !bStun)\n		{\n			if (!bFlying)\n			{\n				if (FlyEN > Skill::FlyStartEN && !bInNoFly && !bDropping)", "		if (bAltDown && !bFrozen && !bStun)\n		{\n			if (!bFlying)\n			{\n				if (FlyEN > Skill::FlyStartEN && !bInNoFly && !bDropping && !bSilence)"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("NetState.LandX = NetOwn.LandX; NetState.LandY = NetOwn.LandY;\n",
     "NetState.LandX = NetOwn.LandX; NetState.LandY = NetOwn.LandY;\n"
     "	NetState.ExtVX = NetOwn.ExtVX; NetState.ExtVY = NetOwn.ExtVY; NetState.ExtT = NetOwn.ExtT; NetState.ExtT0 = NetOwn.ExtT0;\n"
     "	NetState.DashT = NetOwn.DashT; NetState.DashCdT = NetOwn.DashCdT; NetState.DashDirX = NetOwn.DashDirX; NetState.DashDirY = NetOwn.DashDirY;\n"),
    ("| (Move->bFlyDesc ? 8 : 0);\n",
     "| (Move->bFlyDesc ? 8 : 0) | (Move->bSilence ? 16 : 0);\n"
     "		NetState.ExtVX = Move->ExtVX; NetState.ExtVY = Move->ExtVY; NetState.ExtT = Move->ExtT; NetState.ExtT0 = Move->ExtT0;\n"
     "		NetState.DashT = Move->DashT; NetState.DashCdT = Move->DashCdT; NetState.DashDirX = Move->DashDirX; NetState.DashDirY = Move->DashDirY;\n"),
    ("NetOwn.LandX = NetState.LandX; NetOwn.LandY = NetState.LandY;\n",
     "NetOwn.LandX = NetState.LandX; NetOwn.LandY = NetState.LandY;\n"
     "		NetOwn.ExtVX = NetState.ExtVX; NetOwn.ExtVY = NetState.ExtVY; NetOwn.ExtT = NetState.ExtT; NetOwn.ExtT0 = NetState.ExtT0;\n"
     "		NetOwn.DashT = NetState.DashT; NetOwn.DashCdT = NetState.DashCdT; NetOwn.DashDirX = NetState.DashDirX; NetOwn.DashDirY = NetState.DashDirY;\n"),
    ("		Move->bFlightRole = (RoleIdx == 3) && (MaxHP > 0.f);\n", "		Move->bFlightRole = (RoleIdx == 3) && (MaxHP > 0.f);\n		Move->bDashRole = (RoleIdx == 0) && (MaxHP > 0.f);\n"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	float ScanReadyAt = 0.f, DroneReadyAt = 0.f, RayFreeUntil = 0.f;",
     "	// アサルト: 破甲の弾が出る終わりの時刻・再使用・この突進で当てた敵 / 受ける側: 破甲の終わりの時刻・当ててきた敵（アシスト）\n"
     "	float BreakBuffUntil = 0.f, BreakReadyAt = 0.f, ArmorBreakUntil = 0.f;\n"
     "	TArray<TWeakObjectPtr<class AXGearCCPawn>> DashHit;\n"
     "	TArray<TWeakObjectPtr<class AXGearCCPawn>> HitBy;\n"
     "	TArray<float> HitByT;\n"
     "	float ScanReadyAt = 0.f, DroneReadyAt = 0.f, RayFreeUntil = 0.f;"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	void TickOperator(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n",
     "	void TickOperator(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	void TickAssault(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	float CapBoostUntil[2] = { 0.f, 0.f };   // ゲートインパクトの後 = 味方の制圧の速さ × 2 の終わりの時刻\n"
     "	int32 DashHits = 0, ImpactHits = 0, Tailwinds = 0;   // 証人（台本）\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("			const float K = (N[T] >= 3) ? 1.5f : ((N[T] == 2) ? 1.25f : 1.f);\n", "			const float K = ((N[T] >= 3) ? 1.5f : ((N[T] == 2) ? 1.25f : 1.f)) * ((Now() < CapBoostUntil[T]) ? Skill::ImpactCapK : 1.f);   // 🔴 段 4 波 4: ゲートインパクトの後 6 秒 = × 2\n"),
    ("	if (Target->RoleIdx == 1 && int32(GS->CoreOwner) == Target->Team && InCore(Target)) { Amount *= Skill::GuardDamageK; }   // 🔴 段 4 波 2: 守りの構え\n",
     "	if (Target->RoleIdx == 1 && int32(GS->CoreOwner) == Target->Team && InCore(Target)) { Amount *= Skill::GuardDamageK; }   // 🔴 段 4 波 2: 守りの構え\n"
     "	if (Now() < Target->Sk.ArmorBreakUntil) { Amount *= Skill::BreakK; }   // 🔴 段 4 波 4: 破甲（受けるダメージ +25%・誰の弾でも）\n"
     "	if (From)\n"
     "	{\n"
     "		// アシストの記録（8 秒以内に当てた敵 = 追い風）\n"
     "		const int32 Ih = Target->Sk.HitBy.IndexOfByKey(From);\n"
     "		if (Ih == INDEX_NONE) { Target->Sk.HitBy.Add(From); Target->Sk.HitByT.Add(Now()); }\n"
     "		else { Target->Sk.HitByT[Ih] = Now(); }\n"
     "	}\n"),
    ("	const float Wait = (GS->Phase == EXGearCCPhase::Playing) ? GXGearCCRespawnSec : GXGearCCRespawnEndSec;\n",
     "	// 🔴 段 4 波 4: 追い風（アサルト）= 撃破かアシストで突進の再使用が半分\n"
     "	{\n"
     "		TArray<AXGearCCPawn*> Cred;\n"
     "		if (From) { Cred.Add(From); }\n"
     "		for (int32 i = 0; i < Target->Sk.HitBy.Num(); ++i) { AXGearCCPawn* Hb = Target->Sk.HitBy[i].Get(); if (Hb && Hb != From && Now() - Target->Sk.HitByT[i] <= Skill::AssistSec) { Cred.Add(Hb); } }\n"
     "		for (AXGearCCPawn* C : Cred) { if (C->RoleIdx == 0 && C->Move && !C->bDead) { C->Move->DashCdT *= Skill::TailwindK; ++Tailwinds; } }\n"
     "	}\n"
     "	const float Wait = (GS->Phase == EXGearCCPhase::Playing) ? GXGearCCRespawnSec : GXGearCCRespawnEndSec;\n"),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 11 && InPlay())\n"
     "	{\n"
     "		// 台本 11（スキル 波 4 = アサルト）: コアの内部に A のアサルト（As）と B の 2 機。\n"
     "		//   4 = Q 突進（B0 が進む線の上 14 m 先）/ 5 = Q（再使用の内 = 出ない）/ 13 = Q（8 秒後 = 出る）/ 16 = E → 16.5〜18.5 B1 を撃つ（破甲）\n"
     "		//   25 = F ゲートインパクト（B0 6 m・B1 10 m）/ 25.5 = Q → 26 = B0・B1 を倒す（追い風 × 2・コアを A が × 2 で制圧 = 3 秒）\n"
     "		TArray<AXGearCCPawn*> A, B;\n"
     "		AXGearCCPawn* Human = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }\n"
     "		AXGearCCPawn* As = nullptr;\n"
     "		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 0) { As = P; break; } }\n"
     "		if (!As || B.Num() < 2 || !As->Move) { return; }\n"
     "		AXGearCCPawn* B0 = B[0];\n"
     "		AXGearCCPawn* B1 = B[1];\n"
     "		const float T = GS->Elapsed();\n"
     "		float ZF = 0.f;\n"
     "		const bool bLevel = As->InteriorFloorZM(ZF);\n"
     "		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };\n"
     "		auto Mark = [&](const TCHAR* What)\n"
     "		{\n"
     "			const FVector2D Pa = As->MapXY(), P0 = B0->MapXY(), P1 = B1->MapXY();\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ As (%.2f, %.2f)・B0 (%.2f, %.2f) HP %.1f・B1 (%.2f, %.2f) HP %.1f ｜ 突進 %d 回（当てた %d）・再使用の残り %.2f・衝撃で当てた %d・追い風 %d・当たった弾 %lld・コアの持ち主 %d\"), T, TestStep, What,\n"
     "			       Pa.X, Pa.Y, P0.X, P0.Y, B0->HP, P1.X, P1.Y, B1->HP, As->Move->DashStarts, DashHits, As->Move->DashCdT, ImpactHits, Tailwinds, ShotsHit, int32(GS->CoreOwner));\n"
     "			++TestStep;\n"
     "		};\n"
     "		auto AimBody = [&](AXGearCCPawn* To) { const FRotator R = (To->GetActorLocation() - As->GetActorLocation()).Rotation(); As->Move->FireYawDeg = R.Yaw; As->Move->FirePitchDeg = R.Pitch; };\n"
     "		if (TestStep == 0 && T >= 3.f) { Put(As, 14.f, 0.f, 180.f); Put(B0, 0.f, 0.f, 0.f); Put(B1, -16.f, 0.f, 0.f); if (Human) { Put(Human, 26.f, 8.f, 180.f); } B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; Mark(TEXT(\"置いた\")); }\n"
     "		else if (TestStep == 1 && T >= 4.6f) { Mark(TEXT(\"Q の 0.6 秒後（突進 22 m・B0 に 120 + 横へ押す）\")); }\n"
     "		else if (TestStep == 2 && T >= 5.6f) { Mark(TEXT(\"再使用の内の Q の後（出ない）\")); }\n"
     "		else if (TestStep == 3 && T >= 12.8f) { Put(As, 14.f, 0.f, 180.f); Put(B0, 0.f, 12.f, 0.f); Put(B1, -16.f, 0.f, 0.f); Mark(TEXT(\"置き直した（B0 は線の外）\")); }\n"
     "		else if (TestStep == 4 && T >= 13.7f) { Mark(TEXT(\"8 秒後の Q の後（出る・誰にも触れない）\")); }\n"
     "		else if (TestStep == 5 && T >= 15.8f) { Put(As, 14.f, 0.f, 180.f); Put(B1, -16.f, 0.f, 0.f); B1->HP = B1->MaxHP; Mark(TEXT(\"置き直した（破甲の前）\")); }\n"
     "		else if (TestStep == 6 && T >= 19.5f) { Mark(TEXT(\"E の後に B1 を 2 秒 撃った後（1 発目 35・2 発目から × 1.25）\")); }\n"
     "		else if (TestStep == 7 && T >= 24.8f) { Put(As, 14.f, 0.f, 180.f); Put(B0, 8.f, 0.f, 0.f); Put(B1, 14.f, 10.f, 0.f); B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; As->Sk.Ult = 100.f; Mark(TEXT(\"置き直した（B0 6 m・B1 10 m）・奥の手を満に\")); }\n"
     "		else if (TestStep == 8 && T >= 25.45f) { Mark(TEXT(\"F の 0.45 秒後（150 + 外へ 14 m）\")); }\n"
     "		else if (TestStep == 9 && T >= 26.f) { Mark(TEXT(\"Q の 0.5 秒後・B0 と B1 を倒す前\")); Kill(B0, As, TEXT(\"台本\")); Kill(B1, As, TEXT(\"台本\")); }\n"
     "		else if (TestStep == 10 && T >= 26.2f) { Mark(TEXT(\"倒した 0.2 秒後（追い風 × 2 = 再使用が 1/4）\")); }\n"
     "		else if (TestStep == 11 && T >= 33.f) { Mark(TEXT(\"台本の終わり（コアは A の物）\")); }\n"
     "		As->Move->bSkillQ = (T >= 4.f && T < 4.1f) || (T >= 5.f && T < 5.1f) || (T >= 13.f && T < 13.1f) || (T >= 25.5f && T < 25.6f);\n"
     "		As->Move->bSkillE = (T >= 16.f && T < 16.1f);\n"
     "		As->Move->bSkillF = (T >= 25.f && T < 25.1f);\n"
     "		As->Move->bFire = (T >= 16.5f && T < 18.5f);\n"
     "		if (T >= 15.8f && T < 19.f) { AimBody(B1); }\n"
     "		else if (T >= 25.3f) { As->Move->FireYawDeg = 90.f; As->Move->FirePitchDeg = 0.f; }\n"
     "		else { As->Move->FireYawDeg = 180.f; As->Move->FirePitchDeg = 0.f; }\n"
     "		return;\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("void UXGearCCRules::EnsureTeamStates()\n",
     "void UXGearCCRules::TickAssault(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)\n"
     "{\n"
     "	UWorld* W = GetWorld();\n"
     "	FXGearCCSkillState& K = P->Sk;\n"
     "	const float T = MatchT();\n"
     "	// ---- Q ブレードラッシュ: 突進そのものは運動の刻み（予測）。ここは「触れた敵に 1 回だけ 120 + 横へ押す」----\n"
     "	if (P->Move->DashT > 0.f && !P->bDead)\n"
     "	{\n"
     "		const FVector Here = P->GetActorLocation();\n"
     "		const FVector2D Dd(P->Move->DashDirX, P->Move->DashDirY);\n"
     "		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
     "		{\n"
     "			AXGearCCPawn* E = *It;\n"
     "			if (E == P || E->bDead || !E->Move || !CanHarm(P, E) || K.DashHit.Contains(E)) { continue; }\n"
     "			const FVector To = E->GetActorLocation() - Here;\n"
     "			if (FMath::Abs(To.Z) > 300.f || To.Size2D() > P->Move->PushRCm + E->Move->PushRCm + Skill::DashTouchM * 100.f) { continue; }\n"
     "			K.DashHit.Add(E);\n"
     "			++DashHits;\n"
     "			const float Dm = ApplyDamage(E, Skill::DashDamage, P, TEXT(\"ブレードラッシュ\"));\n"
     "			const float Side = (Dd.X * To.Y - Dd.Y * To.X) >= 0.f ? 1.f : -1.f;   // 相手が進む向きの左 = 左へ押す\n"
     "			E->Move->AddPush(FVector2D(-Dd.Y, Dd.X) * Side, Skill::DashPushMps * 100.f, Skill::DashPushSec);\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f ブレードラッシュが触れた %s → %s（%.0f・横へ押す）\"), T, *P->GetName(), *E->GetName(), Dm);\n"
     "		}\n"
     "	}\n"
     "	else if (K.DashHit.Num() > 0) { K.DashHit.Reset(); }\n"
     "	// ---- E アーマーブレイク: 6 秒の間、自分の弾が当たった敵に 4 秒の破甲 ----\n"
     "	if (bCan && (Edge & 2) != 0)\n"
     "	{\n"
     "		if (Now() < K.BreakReadyAt) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f アーマーブレイク %s → 使えない（再使用まで %.1f 秒）\"), T, *P->GetName(), K.BreakReadyAt - Now()); }\n"
     "		else\n"
     "		{\n"
     "			K.BreakBuffUntil = Now() + Skill::BreakBuffSec;\n"
     "			K.BreakReadyAt = Now() + Skill::BreakCdSec;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f アーマーブレイク %s（%.0f 秒の間、当てた敵に %.0f 秒の破甲）\"), T, *P->GetName(), Skill::BreakBuffSec, Skill::BreakSec);\n"
     "		}\n"
     "	}\n"
     "	// ---- F ゲートインパクト（奥の手）: r 14 m に 150 + 外へ 14 m。その後 6 秒、味方の制圧の速さ × 2 ----\n"
     "	if (bCan && (Edge & 4) != 0 && K.Ult >= 100.f)\n"
     "	{\n"
     "		K.Ult = 0.f;\n"
     "		int32 N = 0;\n"
     "		const FVector Here = P->GetActorLocation();\n"
     "		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
     "		{\n"
     "			AXGearCCPawn* E = *It;\n"
     "			if (E == P || E->bDead || !E->Move || !CanHarm(P, E)) { continue; }\n"
     "			const FVector To = E->GetActorLocation() - Here;\n"
     "			if (FMath::Abs(To.Z) > 600.f || To.Size2D() > Skill::ImpactRM * 100.f) { continue; }\n"
     "			ApplyDamage(E, Skill::ImpactDamage, P, TEXT(\"ゲートインパクト\"));\n"
     "			if (!E->bDead) { E->Move->AddPush(FVector2D(To.X, To.Y), 2.f * Skill::ImpactPushM * 100.f / Skill::ImpactPushSec, Skill::ImpactPushSec); }\n"
     "			++N; ++ImpactHits;\n"
     "		}\n"
     "		CapBoostUntil[FMath::Clamp(P->Team, 0, 1)] = Now() + Skill::ImpactCapSec;\n"
     "		FXGearCCField Fd;\n"
     "		Fd.Pos = Here;\n"
     "		Fd.R = Skill::ImpactRM;\n"
     "		Fd.EndTime = Now() + 0.45f;\n"
     "		Fd.Kind = 5;   // 衝撃の輪（見えだけ）\n"
     "		Fd.Team = int8(P->Team);\n"
     "		GS->Fields.Add(Fd);\n"
     "		FieldOwners.Add(P);\n"
     "		FieldHP.Add(0.f);\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f ゲートインパクト %s（r %.0f m・当たった %d 機・%.0f 秒 味方の制圧 × %.0f）\"), T, *P->GetName(), Skill::ImpactRM, N, Skill::ImpactCapSec, Skill::ImpactCapK);\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::EnsureTeamStates()\n"),
    ("		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 3) { TickOperator(P, Dt, bCan, Edge); }\n",
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 3) { TickOperator(P, Dt, bCan, Edge); }\n"
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 0) { TickAssault(P, Dt, bCan, Edge); }\n"),
    ("		P->StatusBits = (P->Move->bStun ? 1 : 0) | ((K.SlowKTick < 1.f || P->Move->bInSlowField) ? 2 : 0) | (K.SilenceT > 0.f ? 4 : 0);\n",
     "		P->Move->bSilence = (K.SilenceT > 0.f) && !P->bDead;   // 🔴 段 4 波 4: 封印は運動の状態にも（突進・飛行の「使える」が両側で合う）\n"
     "		P->StatusBits = (P->Move->bStun ? 1 : 0) | ((K.SlowKTick < 1.f || P->Move->bInSlowField) ? 2 : 0) | (K.SilenceT > 0.f ? 4 : 0) | ((Now() < K.ArmorBreakUntil) ? 8 : 0);\n"),
    ("	if (P->Move) { P->Move->SkillEdge = 0; P->Move->bStun = false; P->Move->bNoBoost = false; P->Move->SpeedK = 1.f; }\n",
     "	if (P->Move) { P->Move->SkillEdge = 0; P->Move->bStun = false; P->Move->bNoBoost = false; P->Move->SpeedK = 1.f; P->Move->bSilence = false; P->Move->ExtT = 0.f; P->Move->DashT = 0.f; }\n"),
    ("		P->Sk.CanopyReadyAt = Old.CanopyReadyAt; P->Sk.ScanReadyAt = Old.ScanReadyAt; P->Sk.DroneReadyAt = Old.DroneReadyAt;\n",
     "		P->Sk.CanopyReadyAt = Old.CanopyReadyAt; P->Sk.ScanReadyAt = Old.ScanReadyAt; P->Sk.DroneReadyAt = Old.DroneReadyAt; P->Sk.BreakReadyAt = Old.BreakReadyAt;\n"),
])
fix(os.path.join(X, "XGearCCCombat.cpp"), [
    ("				if (D > 0.f)\n				{\n					++ShotsHit;\n",
     "				if (D > 0.f)\n				{\n					++ShotsHit;\n"
     "					if (Pr.Owner.IsValid() && Now() < Pr.Owner->Sk.BreakBuffUntil) { T->Sk.ArmorBreakUntil = Now() + Skill::BreakSec; }   // 🔴 段 4 波 4: アーマーブレイクの弾が当たった = 破甲 4 秒\n"),
])
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("				if (Fd.Kind == 4)\n				{\n					// サテライトレイの前触れ = 赤い輪。着弾が近づくほど明るい\n",
     "				if (Fd.Kind == 5)\n"
     "				{\n"
     "					// ゲートインパクトの衝撃の輪（置いた側の色・0.45 秒）\n"
     "					C = FLinearColor(Tcf.R * 0.5f + 0.5f, Tcf.G * 0.5f + 0.5f, Tcf.B * 0.5f + 0.5f, 1.f) * 12.f;\n"
     "					C.A = 0.9f;\n"
     "				}\n"
     "				if (Fd.Kind == 4)\n				{\n					// サテライトレイの前触れ = 赤い輪。着弾が近づくほど明るい\n"),
])
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("(Me->StatusBits & 4) ? TEXT(\"封印\") : TEXT(\"\")),", "(Me->StatusBits & 4) ? TEXT(\"封印 \") : TEXT(\"\")) + FString((Me->StatusBits & 8) ? TEXT(\"破甲\") : TEXT(\"\")),"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {e["name"] for e in reg["server_only_writes"]}
if "外からの押し・封印・突進の再使用（運動の状態）" not in names:
    reg["server_only_writes"].append({"name": "外からの押し・封印・突進の再使用（運動の状態）", "pattern": "Move->(AddPush\\s*\\(|(bSilence|DashCdT|ExtT|ExtVX|ExtVY)\\s*(=[^=]|\\*=|\\+=|-=))",
                                      "allow_files": ["XGearCCRules\\.cpp", "XGearCCSkills\\.cpp", "XGearCCMovement\\.cpp"]})
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "突進" not in r["checks"]:
        r["checks"] += " ｜ 突進（アサルト）= Q の押した瞬間を刻みの中で数える（入る条件 = 役・再使用が明けている・動けない / 麻痺 / 封印 / 飛行でない）。距離と時間は表の数（クライアントは送らない）。触れた敵・ダメージ・押しはサーバーの規則"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p74")
