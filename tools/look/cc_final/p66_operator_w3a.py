# -*- coding: utf-8 -*-
"""段 4 波 3 その 1（オペレーター）: 味方だけに配る器 AXGearCCTeamState・Q ★ リコンスキャン・E ★ 追尾ドローン・F サテライトレイ・特性 ★ 終盤の過負荷・台本 8。
   新しいファイル 4 つは tools/look/cc_final/w3/ から写す（ゲートの最中に書いたので、ソースの木の外に置いてあった）。
   - 器: チームごとに 1 つ・IsNetRelevantFor = 見る側の機体のチームが同じときだけ届く。見えている敵の印（Marks）・着地の予定（Lands = 飛行で使う）
   - スキャン: 押した瞬間に r 70 m の内に居た敵に 5 秒の印（推し）。再使用 18 秒。味方の画面で、印の付いた敵は壁越しでも菱形と HP の棒
   - ドローン: 照準に近い敵（60 m・15°・見通し）か、印の付いた敵へ 24 m/s・最長 8 秒 → 届く（3 m）と 4 秒張り付く（印を付け続ける + 40 /s）。HP 150（敵の弾の線が当たる）。再使用 16 秒
   - レイ: 照準の先 80 m 以内の床 → 区画の種類 4（前触れ 1.5 秒・r 7 m）→ 終わりに中心 350・縁 40%。終盤は 1 発目の後 6 秒の間、奥の手なしでもう 1 回
   - 過負荷: 相が終盤から後 = オペレーターの主射撃 × 1.4
   - 照準の先の床: 機体に照準が乗っていたら、その足元の床（壁の置き場も同じ = 敵の機体の向こうへ飛ばない）"""
import io
import json
import os
import shutil
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


for f in ("XGearCCTeamState.h", "XGearCCTeamState.cpp", "XGearCCDrone.h", "XGearCCDrone.cpp"):
    shutil.copyfile(os.path.join(REPO, "tools", "look", "cc_final", "w3", f), os.path.join(REPO, X, f))
    print("copied", f)

fix(os.path.join(X, "XGearCCTuning.h"), [
    ("		constexpr float GuardDamageK = 0.85f;",
     "		// オペレーター\n"
     "		constexpr float ScanRM = 70.f, ScanSec = 5.f, ScanCdSec = 18.f;\n"
     "		constexpr float DroneRangeM = 60.f, DroneConeDeg = 15.f, DroneSpeedMps = 24.f, DroneChaseSec = 8.f, DroneReachM = 3.f;\n"
     "		constexpr float DroneAttachSec = 4.f, DroneDps = 40.f, DroneHP = 150.f, DroneCdSec = 16.f;\n"
     "		constexpr float RayRangeM = 80.f, RayRM = 7.f, RayWindupSec = 1.5f, RayDamage = 350.f, RayEdgeK = 0.4f, RayEndgameFreeSec = 6.f;\n"
     "		constexpr float OverloadK = 1.4f;   // 終盤の過負荷\n"
     "		constexpr float GuardDamageK = 0.85f;"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	float CanopyReadyAt = 0.f;                // 天蓋の再使用が明けるサーバーの時刻\n",
     "	float CanopyReadyAt = 0.f;                // 天蓋の再使用が明けるサーバーの時刻\n"
     "	float ScanReadyAt = 0.f, DroneReadyAt = 0.f, RayFreeUntil = 0.f;   // オペレーター: 再使用が明ける時刻・終盤の 2 発目が撃てる終わりの時刻\n"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("class AXGearCCPawn;\n", "class AXGearCCPawn;\nclass AXGearCCTeamState;\nclass AXGearCCDrone;\n"),
    ("	void TickDefenderFields(AXGearCCPawn* P, bool bCan, uint8 Edge);\n",
     "	void TickDefenderFields(AXGearCCPawn* P, bool bCan, uint8 Edge);\n"
     "	void TickOperator(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n"
     "	void TickDrones(float Dt);\n"
     "	void EnsureTeamStates();\n"
     "	TWeakObjectPtr<AXGearCCTeamState> TeamSt[2];          // 味方だけに配る器（チームごと）\n"
     "	TArray<TWeakObjectPtr<AXGearCCDrone>> Drones;\n"
     "	int32 MarksMade = 0, RayHits = 0, RayCasts = 0, DronesDown = 0, DronesSent = 0;   // 証人（台本）\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("	FVector Aim = Eye + Dir * (Skill::WallRangeMaxM * 100.f);\n	FHitResult H;\n	if (W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 6000.f, Obj, Q)) { Aim = H.ImpactPoint; }\n",
     "	FVector Aim = Eye + Dir * (Skill::WallRangeMaxM * 100.f);\n	FHitResult H;\n"
     "	{\n"
     "		// 🔴 照準が機体に乗っていたら、その機体の所（足元の床は下で引く）= 敵の機体の向こうへ飛ばない\n"
     "		FCollisionObjectQueryParams ObjA;\n"
     "		ObjA.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "		ObjA.AddObjectTypesToQuery(ECC_Pawn);\n"
     "		FCollisionQueryParams Qa(SCENE_QUERY_STAT(XGearCCWallAim), false, P);\n"
     "		if (W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 6000.f, ObjA, Qa)) { Aim = H.ImpactPoint; }\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("#include \"XGearCCWall.h\"\n", "#include \"XGearCCWall.h\"\n#include \"XGearCCTeamState.h\"\n#include \"XGearCCDrone.h\"\n"),
    ("AXGearCCPawn* UXGearCCRules::PickByAim(",
     "namespace\n"
     "{\n"
     "	// 照準の先の床の 1 点（MaxM まで）。照準が機体に乗っていたら、その足元。床が無い = false\n"
     "	bool AimFloorPoint(UWorld* W, const AXGearCCPawn* P, float MaxM, FVector& Out)\n"
     "	{\n"
     "		FCollisionObjectQueryParams ObjA, ObjS;\n"
     "		ObjA.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "		ObjA.AddObjectTypesToQuery(ECC_Pawn);\n"
     "		ObjS.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "		const FVector Here = P->GetActorLocation(), Eye = Here + FVector(0.f, 0.f, 30.f), Dir = AimDirOf(P);\n"
     "		FVector Aim = Eye + Dir * (MaxM * 100.f);\n"
     "		FHitResult H;\n"
     "		if (W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 12000.f, ObjA, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCAimFloor), false, P))) { Aim = H.ImpactPoint; }\n"
     "		FVector2D D2(Aim.X - Here.X, Aim.Y - Here.Y);\n"
     "		const float Dist = FMath::Min(float(D2.Size()), MaxM * 100.f);\n"
     "		if (!D2.Normalize()) { return false; }\n"
     "		const FVector2D XY = FVector2D(Here.X, Here.Y) + D2 * Dist;\n"
     "		if (!W->LineTraceSingleByObjectType(H, FVector(XY.X, XY.Y, Here.Z + 1500.f), FVector(XY.X, XY.Y, Here.Z - 2500.f), ObjS, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCAimFloor2), false))) { return false; }\n"
     "		Out = H.ImpactPoint;\n"
     "		return true;\n"
     "	}\n"
     "}\n"
     "\n"
     "AXGearCCPawn* UXGearCCRules::PickByAim("),
    ("void UXGearCCRules::RemoveField(int32 Index)\n",
     "void UXGearCCRules::EnsureTeamStates()\n"
     "{\n"
     "	UWorld* W = GetWorld();\n"
     "	for (int32 t = 0; t < 2; ++t)\n"
     "	{\n"
     "		if (TeamSt[t].IsValid()) { continue; }\n"
     "		FActorSpawnParameters SP;\n"
     "		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;\n"
     "		if (AXGearCCTeamState* Ts = W->SpawnActor<AXGearCCTeamState>(AXGearCCTeamState::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP))\n"
     "		{\n"
     "			Ts->Team = int8(t);\n"
     "			TeamSt[t] = Ts;\n"
     "		}\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::TickOperator(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge)\n"
     "{\n"
     "	UWorld* W = GetWorld();\n"
     "	FXGearCCSkillState& K = P->Sk;\n"
     "	const float T = MatchT();\n"
     "	AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(P->Team, 0, 1)].Get();\n"
     "	// ---- Q ★ リコンスキャン: 押した瞬間に r 70 m の内に居た敵に 5 秒の印（味方だけに配る）----\n"
     "	if (bCan && (Edge & 1) != 0)\n"
     "	{\n"
     "		if (Now() < K.ScanReadyAt) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f リコンスキャン %s → 使えない（再使用まで %.1f 秒）\"), T, *P->GetName(), K.ScanReadyAt - Now()); }\n"
     "		else if (Ts)\n"
     "		{\n"
     "			int32 N = 0;\n"
     "			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
     "			{\n"
     "				if (It->bDead || It->Team == P->Team) { continue; }\n"
     "				if (FVector::Dist(It->GetActorLocation(), P->GetActorLocation()) > Skill::ScanRM * 100.f) { continue; }\n"
     "				Ts->ServerMark(*It, Now() + Skill::ScanSec);\n"
     "				++N; ++MarksMade;\n"
     "			}\n"
     "			K.ScanReadyAt = Now() + Skill::ScanCdSec;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f リコンスキャン %s（r %.0f m・敵 %d 機に %.0f 秒の印）\"), T, *P->GetName(), Skill::ScanRM, N, Skill::ScanSec);\n"
     "		}\n"
     "	}\n"
     "	// ---- E ★ 追尾ドローン ----\n"
     "	if (bCan && (Edge & 2) != 0)\n"
     "	{\n"
     "		if (Now() < K.DroneReadyAt) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 追尾ドローン %s → 使えない（再使用まで %.1f 秒）\"), T, *P->GetName(), K.DroneReadyAt - Now()); }\n"
     "		else\n"
     "		{\n"
     "			AXGearCCPawn* Tg = PickByAim(P, false, Skill::DroneConeDeg, Skill::DroneRangeM, false);\n"
     "			if (!Tg && Ts)\n"
     "			{\n"
     "				// 印の付いた敵のうち、照準にいちばん近い物（壁越しでも）\n"
     "				float BestA = 181.f;\n"
     "				for (const FXGearCCMark& M : Ts->Marks)\n"
     "				{\n"
     "					AXGearCCPawn* C = M.Target;\n"
     "					if (!C || C->bDead || Now() >= M.EndTime || !CanHarm(P, C)) { continue; }\n"
     "					const float A = AngleDeg(AimDirOf(P), EyeOf(C) - EyeOf(P));\n"
     "					if (A < BestA) { BestA = A; Tg = C; }\n"
     "				}\n"
     "			}\n"
     "			if (!Tg) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 追尾ドローン %s → （照準の先にも、印の付いた敵にも相手が居ない）\"), T, *P->GetName()); }\n"
     "			else\n"
     "			{\n"
     "				FActorSpawnParameters SP;\n"
     "				SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;\n"
     "				if (AXGearCCDrone* Dr = W->SpawnActor<AXGearCCDrone>(AXGearCCDrone::StaticClass(), P->GetActorLocation() + FVector(0.f, 0.f, 200.f), FRotator::ZeroRotator, SP))\n"
     "				{\n"
     "					Dr->Team = int8(P->Team);\n"
     "					Dr->Owner0 = P;\n"
     "					Dr->Target = Tg;\n"
     "					Dr->HP = Skill::DroneHP;\n"
     "					Drones.Add(Dr);\n"
     "					++DronesSent;\n"
     "					K.DroneReadyAt = Now() + Skill::DroneCdSec;\n"
     "					UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 追尾ドローン %s → %s（間隔 %.1f m）\"), T, *P->GetName(), *Tg->GetName(), float(FVector::Dist(Tg->GetActorLocation(), P->GetActorLocation())) / 100.f);\n"
     "				}\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	// ---- F サテライトレイ（奥の手・終盤は 2 発）----\n"
     "	const bool bFree = Now() < K.RayFreeUntil;\n"
     "	if (bCan && (Edge & 4) != 0 && (K.Ult >= 100.f || bFree))\n"
     "	{\n"
     "		FVector Pt = FVector::ZeroVector;\n"
     "		if (P->InOwnBaseZone()) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f サテライトレイ %s → 出せない（自陣の拠点の区画の中）\"), T, *P->GetName()); }\n"
     "		else if (!AimFloorPoint(W, P, Skill::RayRangeM, Pt)) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f サテライトレイ %s → 指せない（照準の先に床が無い）\"), T, *P->GetName()); }\n"
     "		else\n"
     "		{\n"
     "			const bool bEnd = (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime);\n"
     "			if (bFree) { K.RayFreeUntil = 0.f; }\n"
     "			else { K.Ult = 0.f; if (bEnd) { K.RayFreeUntil = Now() + Skill::RayEndgameFreeSec; } }\n"
     "			FXGearCCField Fd;\n"
     "			Fd.Pos = Pt + FVector(0.f, 0.f, 80.f);\n"
     "			Fd.R = Skill::RayRM;\n"
     "			Fd.EndTime = Now() + Skill::RayWindupSec;\n"
     "			Fd.Kind = 4;\n"
     "			Fd.Team = int8(P->Team);\n"
     "			GS->Fields.Add(Fd);\n"
     "			FieldOwners.Add(P);\n"
     "			FieldHP.Add(0.f);\n"
     "			++RayCasts;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f サテライトレイ %s（機体から %.1f m・前触れ %.1f 秒・r %.0f m%s）\"), T, *P->GetName(), float(FVector::Dist2D(Pt, P->GetActorLocation())) / 100.f,\n"
     "			       Skill::RayWindupSec, Skill::RayRM, bFree ? TEXT(\"・終盤の 2 発目\") : (bEnd ? TEXT(\"・終盤 = 6 秒の間もう 1 発\") : TEXT(\"\")));\n"
     "		}\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::TickDrones(float Dt)\n"
     "{\n"
     "	for (int32 i = Drones.Num() - 1; i >= 0; --i)\n"
     "	{\n"
     "		AXGearCCDrone* D = Drones[i].Get();\n"
     "		if (!D) { Drones.RemoveAt(i); continue; }\n"
     "		AXGearCCPawn* Tg = D->Target.Get();\n"
     "		const TCHAR* End = nullptr;\n"
     "		if (!Tg || Tg->bDead) { End = TEXT(\"相手が居なくなった\"); }\n"
     "		else if (!D->bAttached)\n"
     "		{\n"
     "			D->ChaseT += Dt;\n"
     "			const FVector Goal = Tg->GetActorLocation() + FVector(0.f, 0.f, 200.f), Pos = D->GetActorLocation();\n"
     "			const float Dist = float(FVector::Dist(Pos, Goal));\n"
     "			if (Dist <= Skill::DroneReachM * 100.f)\n"
     "			{\n"
     "				D->bAttached = true;\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 追尾ドローンが張り付いた → %s（追った %.2f 秒）\"), MatchT(), *Tg->GetName(), D->ChaseT);\n"
     "			}\n"
     "			else if (D->ChaseT >= Skill::DroneChaseSec) { End = TEXT(\"届かなかった\"); }\n"
     "			else { D->SetActorLocation(Pos + (Goal - Pos).GetSafeNormal() * FMath::Min(Dist, Skill::DroneSpeedMps * 100.f * Dt)); }\n"
     "		}\n"
     "		else\n"
     "		{\n"
     "			D->AttachT += Dt;\n"
     "			D->SetActorLocation(Tg->GetActorLocation() + FVector(0.f, 0.f, 200.f));\n"
     "			if (AXGearCCTeamState* Ts = TeamSt[FMath::Clamp(int32(D->Team), 0, 1)].Get()) { Ts->ServerMark(Tg, Now() + 0.5f); }\n"
     "			ApplyDamage(Tg, Skill::DroneDps * Dt, D->Owner0.Get(), TEXT(\"ドローン\"));\n"
     "			if (D->AttachT >= Skill::DroneAttachSec) { End = TEXT(\"張り付きの終わり\"); }\n"
     "		}\n"
     "		if (End)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 追尾ドローンが消えた（%s）\"), MatchT(), End);\n"
     "			D->Destroy();\n"
     "			Drones.RemoveAt(i);\n"
     "		}\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::RemoveField(int32 Index)\n"),
    ("		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 1) { TickDefender(P, Dt, bCan, Edge); TickDefenderFields(P, bCan, Edge); }\n",
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 1) { TickDefender(P, Dt, bCan, Edge); TickDefenderFields(P, bCan, Edge); }\n"
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 3) { TickOperator(P, Dt, bCan, Edge); }\n"),
    ("	// ---- 1. この回りに集める効果を戻す・時間で切れる物を進める ----\n",
     "	EnsureTeamStates();\n"
     "	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }\n"
     "	TickDrones(Dt);\n"
     "	// ---- 1. この回りに集める効果を戻す・時間で切れる物を進める ----\n"),
    ("		if (Now() >= Fd.EndTime)\n		{\n",
     "		if (Now() >= Fd.EndTime)\n		{\n"
     "			if (Fd.Kind == 4)\n"
     "			{\n"
     "				// サテライトレイ: 前触れの終わり = 中心 350・縁 40%（敵対の効果の口を通る = 拠点の安全地帯の中には効かない）\n"
     "				AXGearCCPawn* Ow = FieldOwners.IsValidIndex(i) ? FieldOwners[i].Get() : nullptr;\n"
     "				int32 NHit = 0;\n"
     "				for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
     "				{\n"
     "					AXGearCCPawn* T2 = *It;\n"
     "					if (T2->bDead || int32(Fd.Team) == T2->Team) { continue; }\n"
     "					const FVector Dd = T2->GetActorLocation() - FVector(Fd.Pos);\n"
     "					const float D2 = float(Dd.Size2D()) / 100.f;\n"
     "					if (D2 > Fd.R || FMath::Abs(Dd.Z) > 600.f) { continue; }\n"
     "					const float Dm = ApplyDamage(T2, Skill::RayDamage * FMath::Lerp(1.f, Skill::RayEdgeK, D2 / FMath::Max(Fd.R, 0.1f)), Ow, TEXT(\"サテライトレイ\"));\n"
     "					if (Dm > 0.f)\n"
     "					{\n"
     "						++NHit; ++RayHits;\n"
     "						UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f サテライトレイが当たった %s（中心から %.2f m・%.1f）\"), MatchT(), *T2->GetName(), D2, Dm);\n"
     "					}\n"
     "				}\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f サテライトレイの着弾（当たった %d 機）\"), MatchT(), NHit);\n"
     "			}\n"),
    ("	if (GS) { GS->Fields.Reset(); }\n",
     "	if (GS) { GS->Fields.Reset(); }\n"
     "	for (const TWeakObjectPtr<AXGearCCDrone>& Dr : Drones) { if (Dr.IsValid()) { Dr->Destroy(); } }\n"
     "	Drones.Reset();\n"
     "	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(1.0e9f); } }\n"),
])
fix(os.path.join(X, "XGearCCCombat.cpp"), [
    ("#include \"XGearCCWall.h\"\n", "#include \"XGearCCWall.h\"\n#include \"XGearCCDrone.h\"\n"),
    ("				const float D = ApplyDamage(T, Wp.Damage * K, Pr.Owner.Get(), Wp.Name);\n",
     "				// 🔴 段 4 波 3: 終盤の過負荷（オペレーターの主射撃 +40%・相が終盤から後）\n"
     "				const float OverK = (Pr.Owner.IsValid() && Pr.Owner->RoleIdx == 3 && (GS->Phase == EXGearCCPhase::Endgame || GS->Phase == EXGearCCPhase::Overtime)) ? Skill::OverloadK : 1.f;\n"
     "				const float D = ApplyDamage(T, Wp.Damage * K * OverK, Pr.Owner.Get(), Wp.Name);\n"),
    ("			if (AXGearCCWall* Wl = Cast<AXGearCCWall>(Hit.GetActor()))\n",
     "			if (AXGearCCDrone* Dr = Cast<AXGearCCDrone>(Hit.GetActor()))\n"
     "			{\n"
     "				// 🔴 段 4 波 3: 追尾ドローン（敵の弾だけ削る・HP 150）\n"
     "				if (int32(Dr->Team) != Pr.Team)\n"
     "				{\n"
     "					Dr->HP -= Wp.Damage;\n"
     "					if (Dr->HP <= 0.f)\n"
     "					{\n"
     "						++DronesDown;\n"
     "						UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 追尾ドローンが落とされた\"), MatchT());\n"
     "						Dr->Destroy();\n"
     "					}\n"
     "				}\n"
     "			}\n"
     "			if (AXGearCCWall* Wl = Cast<AXGearCCWall>(Hit.GetActor()))\n"),
])
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("					const bool bAlly = (Ot->Team == Me->Team);\n					if (!bAlly)\n					{\n",
     "					const bool bAlly = (Ot->Team == Me->Team);\n"
     "					// 🔴 段 4 波 3: 印の付いた敵（スキャン・ドローン = 味方だけに届く器）は、壁越しでも印と HP の棒を出す\n"
     "					const AXGearCCTeamState* TsH = AXGearCCTeamState::Get(GetWorld(), Me->Team);\n"
     "					const AXGearCCGameState* GsH = AXGearCCGameState::Get(GetWorld());\n"
     "					const bool bMarked = !bAlly && TsH && GsH && TsH->IsMarked(Ot, GsH->Now());\n"
     "					if (!bAlly && !bMarked)\n					{\n"),
    ("					if (!bAlly && !Me->HitSeen.Contains(const_cast<AXGearCCPawn*>(Ot))) { continue; }", "					if (!bAlly && !bMarked && !Me->HitSeen.Contains(const_cast<AXGearCCPawn*>(Ot))) { continue; }"),
])
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("#include \"XGearCCWall.h\"\n", "#include \"XGearCCWall.h\"\n#include \"XGearCCDrone.h\"\n"),
    ("	if (WallsV.Num() > 0) { bSkillGeom = true; }\n",
     "	if (WallsV.Num() > 0) { bSkillGeom = true; }\n"
     "	TArray<const AXGearCCDrone*> DronesV;\n"
     "	for (TActorIterator<AXGearCCDrone> Dt2(W); Dt2; ++Dt2) { DronesV.Add(*Dt2); }\n"
     "	if (DronesV.Num() > 0) { bSkillGeom = true; }\n"),
    ("				C.A = 0.45f;   // 薄い帯（手前の機体を隠さない）\n",
     "				C.A = 0.45f;   // 薄い帯（手前の機体を隠さない）\n"
     "				if (Fd.Kind == 4)\n"
     "				{\n"
     "					// サテライトレイの前触れ = 赤い輪。着弾が近づくほど明るい\n"
     "					const float Kt = FMath::Clamp(1.f - (Fd.EndTime - GSv->Now()) / Skill::RayWindupSec, 0.f, 1.f);\n"
     "					C = FLinearColor(1.f, 0.28f, 0.18f, 1.f) * (4.f + 10.f * Kt);\n"
     "					C.A = 0.5f + 0.4f * Kt;\n"
     "				}\n"),
    ("				if (Fd.Kind == 3)\n				{\n",
     "				if (Fd.Kind == 4)\n"
     "				{\n"
     "					// 落ちてくる先の細い光の線（床の点から真上へ）\n"
     "					const FVector U0 = Ct + FVector(0.f, 0.f, 30.f), U1 = Ct + FVector(0.f, 0.f, 6000.f);\n"
     "					const FVector SdU = FVector::CrossProduct(FVector::UpVector, (CamP - U0).GetSafeNormal()).GetSafeNormal() * 10.f;\n"
     "					Quad(U0, U1, SdU, C, C);\n"
     "				}\n"
     "				if (Fd.Kind == 3)\n				{\n"),
    ("	if (bWallPreview)\n	{\n		// 壁の下見",
     "	// 🔴 段 4 波 3: 追尾ドローン = 菱形の骨（チームの色・張り付いている間は明るい）\n"
     "	for (const AXGearCCDrone* Dr : DronesV)\n"
     "	{\n"
     "		const FLinearColor Td = XGearCCCfg::TeamColor(Dr->Team, LocalTeam);\n"
     "		const FLinearColor Cd = FLinearColor(Td.R * 0.6f + 0.4f, Td.G * 0.6f + 0.4f, Td.B * 0.6f + 0.4f, 1.f) * (Dr->bAttached ? 12.f : 7.f);\n"
     "		const FVector Dp = Dr->GetActorLocation();\n"
     "		const float Rd = 55.f;\n"
     "		const FVector Ax[3] = { FVector(Rd, 0.f, 0.f), FVector(0.f, Rd, 0.f), FVector(0.f, 0.f, Rd) };\n"
     "		for (int32 a = 0; a < 3; ++a)\n"
     "		{\n"
     "			for (int32 b = a + 1; b < 3; ++b)\n"
     "			{\n"
     "				for (int32 sa = -1; sa <= 1; sa += 2)\n"
     "				{\n"
     "					for (int32 sb = -1; sb <= 1; sb += 2)\n"
     "					{\n"
     "						const FVector La = Dp + Ax[a] * float(sa), Lb = Dp + Ax[b] * float(sb);\n"
     "						const FVector Sd = FVector::CrossProduct((Lb - La).GetSafeNormal(), (CamP - Lb).GetSafeNormal()).GetSafeNormal() * 4.f;\n"
     "						Quad(La, Lb, Sd, Cd, Cd);\n"
     "					}\n"
     "				}\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	if (bWallPreview)\n	{\n		// 壁の下見"),
])

# ---- 台本 8 ----
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("#include \"XGearCCBoard.h\"\n", "#include \"XGearCCBoard.h\"\n#include \"XGearCCTeamState.h\"\n#include \"XGearCCDrone.h\"\n"),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 8 && InPlay())\n"
     "	{\n"
     "		// 台本 8（スキル 波 3 = オペレーター）: コアの内部に A のオペレーター（O）と B の 2 機（B0・B1）。xgear.CCEndgameSec 60 と一緒に回す（60 秒から終盤）\n"
     "		//   4 = Q スキャン / 10 = E ドローン（B0 へ・張り付いて 160）/ 27 = E 2 機目（B0 を 54 m に離して、B0 がドローンを撃ち落とす）/ 36 = F レイ（B0 の足元・B1 は 5 m 横）\n"
     "		//   62 = F（終盤の 1 発目）・64 = F（奥の手なしの 2 発目）・66 = F（3 発目 = 出ない）/ 68〜70.5 = O が B1 を撃つ（過負荷 ×1.4）\n"
     "		TArray<AXGearCCPawn*> A, B;\n"
     "		AXGearCCPawn* Human = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Human = P; } else { (P->Team == 0 ? A : B).Add(P); } } }\n"
     "		AXGearCCPawn* O = nullptr;\n"
     "		for (AXGearCCPawn* P : A) { if (P->RoleIdx == 3) { O = P; break; } }\n"
     "		if (!O || B.Num() < 2 || !O->Move) { return; }\n"
     "		AXGearCCPawn* B0 = B[0];\n"
     "		AXGearCCPawn* B1 = B[1];\n"
     "		const float T = GS->Elapsed();\n"
     "		float ZF = 0.f;\n"
     "		const bool bLevel = O->InteriorFloorZM(ZF);\n"
     "		auto Put = [&](AXGearCCPawn* P, float Xm, float Ym, float Yaw) { if (bLevel) { P->PlaceAtLevel(FVector2D(Xm, Ym), Yaw, ZF); } else { P->PlaceAt(FVector2D(Xm, Ym), Yaw); } };\n"
     "		const AXGearCCTeamState* TsA = TeamSt[0].Get();\n"
     "		auto Mark = [&](const TCHAR* What)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ 印 %d・B0 の HP %.1f・B1 の HP %.1f・出したドローン %d・落とされた %d・レイ %d 発（当たり %d）・O の奥の手 %.0f・当たった弾 %lld・相 %d\"), T, TestStep, What,\n"
     "			       TsA ? TsA->Marks.Num() : -1, B0->HP, B1->HP, DronesSent, DronesDown, RayCasts, RayHits, O->Sk.Ult, ShotsHit, int32(GS->Phase));\n"
     "			++TestStep;\n"
     "		};\n"
     "		auto PutAll = [&]() { Put(O, 14.f, 0.f, 180.f); Put(B0, -16.f, 0.f, 0.f); Put(B1, -16.f, 5.f, 0.f); if (Human) { Put(Human, 26.f, 7.f, 180.f); } };\n"
     "		auto AimFloor = [&](AXGearCCPawn* To) { const FRotator R = ((To->GetActorLocation() - FVector(0.f, 0.f, 100.f)) - (O->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); O->Move->FireYawDeg = R.Yaw; O->Move->FirePitchDeg = R.Pitch; };\n"
     "		auto AimBody = [&](AXGearCCPawn* To) { const FRotator R = (To->GetActorLocation() - O->GetActorLocation()).Rotation(); O->Move->FireYawDeg = R.Yaw; O->Move->FirePitchDeg = R.Pitch; };\n"
     "		if (TestStep == 0 && T >= 3.f) { PutAll(); Mark(TEXT(\"置いた\")); }\n"
     "		else if (TestStep == 1 && T >= 4.5f) { Mark(TEXT(\"O が Q を押した後（スキャン = 印 2）\")); }\n"
     "		else if (TestStep == 2 && T >= 9.6f) { Mark(TEXT(\"5 秒の後（印 0）\")); }\n"
     "		else if (TestStep == 3 && T >= 12.f) { Mark(TEXT(\"ドローンが張り付いている所（印 1）\")); }\n"
     "		else if (TestStep == 4 && T >= 16.5f) { Mark(TEXT(\"ドローンの終わりの後（B0 に 4 秒 × 40）\")); }\n"
     "		else if (TestStep == 5 && T >= 26.5f) { Put(B0, -40.f, 0.f, 0.f); Mark(TEXT(\"B0 を 54 m に離した\")); }\n"
     "		else if (TestStep == 6 && T >= 30.f) { Mark(TEXT(\"2 機目を B0 が撃ち落とした後（B0 の HP は変わらない）\")); }\n"
     "		else if (TestStep == 7 && T >= 35.5f) { PutAll(); O->Sk.Ult = 100.f; B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; Mark(TEXT(\"置き直した・奥の手を満に・HP を満に\")); }\n"
     "		else if (TestStep == 8 && T >= 38.f) { Mark(TEXT(\"レイの着弾の後（B0 = 中心 350・B1 = 5 m 横）\")); }\n"
     "		else if (TestStep == 9 && T >= 61.f) { PutAll(); O->Sk.Ult = 100.f; B0->HP = B0->MaxHP; B1->HP = B1->MaxHP; Mark(TEXT(\"終盤・置き直した・奥の手を満に・HP を満に\")); }\n"
     "		else if (TestStep == 10 && T >= 67.5f) { Mark(TEXT(\"終盤の F を 3 回 押した後（2 発だけ出る）\")); }\n"
     "		else if (TestStep == 11 && T >= 71.5f) { Mark(TEXT(\"O が B1 を 2.5 秒 撃った後（過負荷 × 1.4）\")); }\n"
     "		else if (TestStep == 12 && T >= 72.f) { Mark(TEXT(\"台本の終わり\")); }\n"
     "		O->Move->bSkillQ = (T >= 4.f && T < 4.2f);\n"
     "		O->Move->bSkillE = (T >= 10.f && T < 10.2f) || (T >= 27.f && T < 27.2f);\n"
     "		O->Move->bSkillF = (T >= 36.f && T < 36.2f) || (T >= 62.f && T < 62.2f) || (T >= 64.f && T < 64.2f) || (T >= 66.f && T < 66.2f);\n"
     "		O->Move->bFire = (T >= 68.f && T < 70.5f);\n"
     "		if (T >= 68.f && T < 70.5f) { AimBody(B1); }\n"
     "		else if (T >= 35.9f && T < 67.f) { AimFloor(B0); }\n"
     "		else { AimBody(B0); }\n"
     "		// B0 は 27.2〜29.5 秒、飛んでくるドローンを撃つ\n"
     "		if (B0->Move)\n"
     "		{\n"
     "			AXGearCCDrone* Dr = nullptr;\n"
     "			for (const TWeakObjectPtr<AXGearCCDrone>& Dw : Drones) { if (Dw.IsValid()) { Dr = Dw.Get(); break; } }\n"
     "			B0->Move->bFire = (T >= 27.2f && T < 29.5f) && Dr != nullptr;\n"
     "			if (Dr) { const FRotator Rb = (Dr->GetActorLocation() - (B0->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); B0->Move->FireYawDeg = Rb.Yaw; B0->Move->FirePitchDeg = Rb.Pitch; }\n"
     "		}\n"
     "		return;\n"
     "	}\n"),
])

# ---- 台帳・許可表 ----
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
have = {r["name"] for r in reg["replicated"]}
ROWS = [
    ("AXGearCCTeamState::Team", "味方だけ（アクタの IsNetRelevantFor = 見る側の機体のチームが同じとき）", "器のチーム"),
    ("AXGearCCTeamState::Marks", "味方だけ（アクタの IsNetRelevantFor）", "見えている敵の印（スキャン・追尾ドローン）。🔴 敵のクライアントにはアクタごと届かない（N-10）"),
    ("AXGearCCTeamState::Lands", "味方だけ（アクタの IsNetRelevantFor）", "着地の予定（オペレーターの飛行・N-16）"),
    ("AXGearCCDrone::Team", "全員", "追尾ドローンの側"),
    ("AXGearCCDrone::bAttached", "全員", "張り付いている（見え）"),
]
for n, to, note in ROWS:
    if n not in have:
        reg["replicated"].append({"name": n, "to": to, "rate": "変わったとき・上限 10〜30 /s", "note": note})
names = {e["name"] for e in reg["server_only_writes"]}
if "見えている敵の印（Marks）" not in names:
    reg["server_only_writes"].append({"name": "見えている敵の印（Marks）", "pattern": "(->|\\.)Marks\\.(Add|Emplace|Insert|RemoveAt|Reset|Empty)\\w*\\s*\\(", "allow_files": ["XGearCCTeamState\\.cpp"]})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
fix("tools/xgear_cc_guard.py", [
    ("CC_CLASSES = {\"XGearCCWall\",", "CC_CLASSES = {\"XGearCCTeamState\", \"XGearCCDrone\", \"XGearCCWall\","),
])
print("ok p66")
