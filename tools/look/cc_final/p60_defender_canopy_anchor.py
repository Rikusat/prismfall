# -*- coding: utf-8 -*-
"""段 4 波 2 その 2: ディフェンダー E 結晶の天蓋・F アンカーフィールド・壁の下見（手元）・壁の見え・計器。
   - 天蓋: 区画の種類 3（r 9 m・5 秒・HP 1,500・再使用 20 秒）。サーバーの弾の線が、外から入る敵の弾だけを球の面で止めて天蓋の HP を削る。見せ弾も同じ式で止まる
   - アンカーフィールド: 区画の種類 2（r 16 m・6 秒）。🔴 効き（頭打ち × 0.65・ブースト不可）は運動の刻みの中で両側が判定する（監査役の案 = 配った区画 + 位置）
       = サーバーから遅れて知る型（SpeedK を配る）を使わない → 出入りの戻しが出ない。自陣の拠点の区画の中の機体には効かない・自陣の拠点の区画の中からは出せない
   - 壁の下見: Q を押している間、置き場の床に節の板（白 = 生える・赤 = 生えない）。右クリックで 90° 回す（手元の向き = サーバーと同じ数え方）
   - 壁の見え: 緑がかった石に見えた（M_XGear_Crystal）→ 半透明の発光（M_XG_CCViewEmissive の MID）
   - 計器: ディフェンダーは「壁 N」を出す"""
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
    ("		constexpr float GuardDamageK = 0.85f;",
     "		constexpr float CanopyRM = 9.f, CanopySec = 5.f, CanopyHP = 1500.f, CanopyCdSec = 20.f;\n"
     "		constexpr float AnchorRM = 16.f, AnchorSec = 6.f, AnchorSlowK = 0.65f;\n"
     "		constexpr float GuardDamageK = 0.85f;"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	bool bWallVertical = false;               // 下見の向き（右クリックで 90° 回す）\n",
     "	bool bWallVertical = false;               // 下見の向き（右クリックで 90° 回す）\n	float CanopyReadyAt = 0.f;                // 天蓋の再使用が明けるサーバーの時刻\n"),
    ("	int8 PushApplied = -1;", "	bool bWallVertLocal = false, bPrevQKey = false, bPrevAltKey = false;   // 壁の下見の向き（手元）\n	int8 PushApplied = -1;"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	int32 WallsPlaced = 0;       // 証人（台本）\n", "	int32 WallsPlaced = 0;       // 証人（台本）\n	TArray<float> FieldHP;       // GS->Fields と同じ並び（天蓋の HP・ほかは 0）\n	int64 CanopyHits = 0;\n"),
])
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	int32 PushSteps = 0;           // 押された刻み（累計・証人）\n",
     "	int32 PushSteps = 0;           // 押された刻み（累計・証人）\n"
     "	// 🔴 段 4 波 2: 敵のアンカーフィールド（機体が毎フレーム入れる = 配られた区画）。刻みの中で位置と比べる = 両側で同じ判定\n"
     "	int32 NSlow = 0;\n"
     "	FVector2D SlowCm[4];\n"
     "	float SlowRCm[4] = { 0.f, 0.f, 0.f, 0.f };\n"
     "	bool bInSlowField = false;     // 最後の刻みで区画の中だった\n"
     "	float SpeedKStep = 1.f;        // この刻みの速さの倍率（SpeedK × 区画）\n"),
])
OLD_TOP = ("	const bool bSkillStep = bStun || bNoBoost;\n"
           "	if (bStun) { Steer = 0.f; bBoost = false; bAimSteer = false; }\n"
           "	if (bNoBoost) { bBoost = false; }\n"
           "	const float KeepVMax = VMaxMps, KeepBoostVMax = BoostVMaxMps;\n"
           "	if (!FMath::IsNearlyEqual(SpeedK, 1.f)) { VMaxMps *= SpeedK; BoostVMaxMps *= SpeedK; }\n")
NEW_TOP = ("	bInSlowField = false;\n"
           "	if (NSlow > 0 && UpdatedComponent)\n"
           "	{\n"
           "		const FVector L0 = UpdatedComponent->GetComponentLocation();\n"
           "		for (int32 i = 0; i < NSlow; ++i) { if (FVector2D::DistSquared(FVector2D(L0.X, L0.Y), SlowCm[i]) <= SlowRCm[i] * SlowRCm[i]) { bInSlowField = true; break; } }\n"
           "	}\n"
           "	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f);\n"
           "	const bool bNoBoostStep = bNoBoost || bInSlowField;\n"
           "	const bool bSkillStep = bStun || bNoBoostStep;\n"
           "	if (bStun) { Steer = 0.f; bBoost = false; bAimSteer = false; }\n"
           "	if (bNoBoostStep) { bBoost = false; }\n"
           "	const float KeepVMax = VMaxMps, KeepBoostVMax = BoostVMaxMps;\n"
           "	if (!FMath::IsNearlyEqual(SpeedKStep, 1.f)) { VMaxMps *= SpeedKStep; BoostVMaxMps *= SpeedKStep; }\n")
fix(os.path.join(X, "XGearCCMovement.cpp"), [(OLD_TOP, NEW_TOP), ("(SpeedK < 0.999f", "(SpeedKStep < 0.999f")], multi={"(SpeedK < 0.999f": 3})

fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("		GS->Fields.Add(Fd);\n		FieldOwners.Add(P);\n", "		GS->Fields.Add(Fd);\n		FieldOwners.Add(P);\n		FieldHP.Add(0.f);\n"),
    ("	FieldOwners.Reset();\n", "	FieldOwners.Reset();\n	FieldHP.Reset();\n"),
    ("			GS->Fields.RemoveAt(i); FieldOwners.RemoveAt(i);\n", "			GS->Fields.RemoveAt(i); FieldOwners.RemoveAt(i); FieldHP.RemoveAt(i);\n"),
    ("(K.SlowKTick < 1.f ? 2 : 0)", "((K.SlowKTick < 1.f || P->Move->bInSlowField) ? 2 : 0)"),
    ("		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));\n", "		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));\n		P->NetSkill.ReadyE = K.CanopyReadyAt;\n"),
    ("void UXGearCCRules::ResetSkill(AXGearCCPawn* P, bool bKeepUlt)\n{\n",
     "void UXGearCCRules::TickDefenderFields(AXGearCCPawn* P, bool bCan, uint8 Edge)\n"
     "{\n"
     "	FXGearCCSkillState& K = P->Sk;\n"
     "	const float T = MatchT();\n"
     "	// ---- E 結晶の天蓋: 自分の位置に r 9 m の半球を 5 秒。外からの敵の弾だけ止める（機体は通れる）。HP 1,500 ----\n"
     "	if (bCan && (Edge & 2) != 0)\n"
     "	{\n"
     "		if (Now() < K.CanopyReadyAt)\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の天蓋 %s → 使えない（再使用まで %.1f 秒）\"), T, *P->GetName(), K.CanopyReadyAt - Now());\n"
     "		}\n"
     "		else\n"
     "		{\n"
     "			FXGearCCField Fd;\n"
     "			Fd.Pos = P->GetActorLocation();\n"
     "			Fd.R = Skill::CanopyRM;\n"
     "			Fd.EndTime = Now() + Skill::CanopySec;\n"
     "			Fd.Kind = 3;\n"
     "			Fd.Team = int8(P->Team);\n"
     "			GS->Fields.Add(Fd);\n"
     "			FieldOwners.Add(P);\n"
     "			FieldHP.Add(Skill::CanopyHP);\n"
     "			K.CanopyReadyAt = Now() + Skill::CanopyCdSec;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の天蓋 %s（r %.0f m・%.0f 秒・HP %.0f）\"), T, *P->GetName(), Fd.R, Skill::CanopySec, Skill::CanopyHP);\n"
     "		}\n"
     "	}\n"
     "	// ---- F アンカーフィールド（奥の手）: r 16 m・6 秒。中の敵は 35% 減速 + ブースト不可（効きは運動の刻みの中）----\n"
     "	if (bCan && (Edge & 4) != 0 && K.Ult >= 100.f)\n"
     "	{\n"
     "		if (P->InOwnBaseZone())\n"
     "		{\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f アンカーフィールド %s → 出せない（自陣の拠点の区画の中 = 敵対の効果は中から外へ効かない）\"), T, *P->GetName());\n"
     "		}\n"
     "		else\n"
     "		{\n"
     "			K.Ult = 0.f;\n"
     "			FXGearCCField Fd;\n"
     "			Fd.Pos = P->GetActorLocation();\n"
     "			Fd.R = Skill::AnchorRM;\n"
     "			Fd.EndTime = Now() + Skill::AnchorSec;\n"
     "			Fd.Kind = 2;\n"
     "			Fd.Team = int8(P->Team);\n"
     "			GS->Fields.Add(Fd);\n"
     "			FieldOwners.Add(P);\n"
     "			FieldHP.Add(0.f);\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f アンカーフィールド %s（r %.0f m・%.0f 秒）\"), T, *P->GetName(), Fd.R, Skill::AnchorSec);\n"
     "		}\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::ResetSkill(AXGearCCPawn* P, bool bKeepUlt)\n{\n"),
    ("		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 1) { TickDefender(P, Dt, bCan, Edge); }\n",
     "		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 1) { TickDefender(P, Dt, bCan, Edge); TickDefenderFields(P, bCan, Edge); }\n"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	void TickDefender(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n", "	void TickDefender(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n	void TickDefenderFields(AXGearCCPawn* P, bool bCan, uint8 Edge);\n"),
])

# ---- サーバーの弾: 天蓋 ----
fix(os.path.join(X, "XGearCCCombat.cpp"), [
    ("		if (W->LineTraceSingleByObjectType(Hit, A, B, Obj, Q))\n",
     "		// 🔴 段 4 波 2: 結晶の天蓋（区画の種類 3）= 外から入る敵の弾だけを球の面で止める\n"
     "		FVector B2 = B;\n"
     "		int32 CanopyIdx = INDEX_NONE;\n"
     "		for (int32 f = 0; f < GS->Fields.Num(); ++f)\n"
     "		{\n"
     "			const FXGearCCField& Fd = GS->Fields[f];\n"
     "			if (Fd.Kind != 3 || int32(Fd.Team) == Pr.Team) { continue; }\n"
     "			const FVector Cc(Fd.Pos);\n"
     "			const float Rc = Fd.R * 100.f;\n"
     "			const FVector Mv = A - Cc, Dv = B2 - A;\n"
     "			const float Cq = float(Mv.SizeSquared()) - Rc * Rc;\n"
     "			if (Cq <= 0.f) { continue; }   // 中から撃った弾は止めない\n"
     "			const float Aq = float(Dv.SizeSquared()), Bq = float(FVector::DotProduct(Mv, Dv));\n"
     "			const float Disc = Bq * Bq - Aq * Cq;\n"
     "			if (Aq < 1.f || Disc < 0.f) { continue; }\n"
     "			const float Tq = (-Bq - FMath::Sqrt(Disc)) / Aq;\n"
     "			if (Tq >= 0.f && Tq <= 1.f) { B2 = A + Dv * Tq; CanopyIdx = f; }\n"
     "		}\n"
     "		if (W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q))\n"),
    ("		else\n		{\n			Pr.Pos = B;\n",
     "		else if (CanopyIdx != INDEX_NONE)\n"
     "		{\n"
     "			++CanopyHits;\n"
     "			if (FieldHP.IsValidIndex(CanopyIdx))\n"
     "			{\n"
     "				FieldHP[CanopyIdx] -= Wp.Damage;\n"
     "				if (FieldHP[CanopyIdx] <= 0.f)\n"
     "				{\n"
     "					UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 結晶の天蓋が割れた\"), MatchT());\n"
     "					GS->Fields.RemoveAt(CanopyIdx); FieldOwners.RemoveAt(CanopyIdx); FieldHP.RemoveAt(CanopyIdx);\n"
     "				}\n"
     "			}\n"
     "			bGone = true;\n"
     "		}\n"
     "		else\n		{\n			Pr.Pos = B;\n"),
])

# ---- 見え ----
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("#include \"XGearCCGameState.h\"\n", "#include \"XGearCCGameState.h\"\n#include \"XGearCCMovement.h\"\n#include \"XGearCCWall.h\"\n#include \"GameFramework/PlayerController.h\"\n"),
    ("		if (W->LineTraceSingleByObjectType(Hit, A, B, Obj, Q))\n",
     "		// 🔴 段 4 波 2: 見せ弾も、敵の天蓋の面で止まる（サーバーと同じ式）\n"
     "		FVector B2 = B;\n"
     "		bool bCanopy = false;\n"
     "		if (const AXGearCCGameState* GSc = AXGearCCGameState::Get(W))\n"
     "		{\n"
     "			for (const FXGearCCField& Fd : GSc->Fields)\n"
     "			{\n"
     "				if (Fd.Kind != 3 || int32(Fd.Team) == T.Team || GSc->Now() >= Fd.EndTime) { continue; }\n"
     "				const FVector Cc(Fd.Pos);\n"
     "				const float Rc = Fd.R * 100.f;\n"
     "				const FVector Mv = A - Cc, Dv = B2 - A;\n"
     "				const float Cq = float(Mv.SizeSquared()) - Rc * Rc;\n"
     "				if (Cq <= 0.f) { continue; }\n"
     "				const float Aq = float(Dv.SizeSquared()), Bq = float(FVector::DotProduct(Mv, Dv));\n"
     "				const float Disc = Bq * Bq - Aq * Cq;\n"
     "				if (Aq < 1.f || Disc < 0.f) { continue; }\n"
     "				const float Tq = (-Bq - FMath::Sqrt(Disc)) / Aq;\n"
     "				if (Tq >= 0.f && Tq <= 1.f) { B2 = A + Dv * Tq; bCanopy = true; }\n"
     "			}\n"
     "		}\n"
     "		if (!W->LineTraceSingleByObjectType(Hit, A, B2, Obj, Q) && bCanopy)\n"
     "		{\n"
     "			FFlash Fc;\n"
     "			Fc.Pos = B2; Fc.Team = T.Team; Fc.R = 60.f;\n"
     "			Flashes.Add(Fc);\n"
     "			Tracers.RemoveAtSwap(i);\n"
     "			continue;\n"
     "		}\n"
     "		if (Hit.bBlockingHit)\n"),
    ("	if (GSv && GSv->Fields.Num() > 0) { bSkillGeom = true; }\n",
     "	if (GSv && GSv->Fields.Num() > 0) { bSkillGeom = true; }\n"
     "	// 🔴 段 4 波 2: 壁の下見（手元の自機がディフェンダーで Q を押している間）\n"
     "	const AXGearCCPawn* MeV = nullptr;\n"
     "	if (const APlayerController* PCv = W->GetFirstPlayerController()) { MeV = Cast<AXGearCCPawn>(PCv->GetPawn()); }\n"
     "	const bool bWallPreview = MeV && MeV->Move && MeV->RoleIdx == 1 && MeV->Move->bSkillQ && !MeV->bDead;\n"
     "	if (bWallPreview) { bSkillGeom = true; }\n"),
    ("				FLinearColor C = FLinearColor(0.15f, 1.f, 0.35f, 1.f) * 5.f;\n",
     "				// 区画の色: 1 回復 = 緑 / 2 アンカー = 琥珀 / 3 天蓋 = 置いた側の色\n"
     "				const FLinearColor Tcf = XGearCCCfg::TeamColor(Fd.Team, LocalTeam);\n"
     "				FLinearColor C = ((Fd.Kind == 2) ? FLinearColor(1.f, 0.55f, 0.15f, 1.f) : ((Fd.Kind == 3) ? FLinearColor(Tcf.R * 0.6f + 0.4f, Tcf.G * 0.6f + 0.4f, Tcf.B * 0.6f + 0.4f, 1.f) : FLinearColor(0.15f, 1.f, 0.35f, 1.f))) * 5.f;\n"),
    ("				const FVector Ct = FVector(Fd.Pos) - FVector(0.f, 0.f, 30.f);   // 機体の原点の少し下 = 床の上に立つ帯（高さ 0.5 m）\n",
     "				const FVector Ct = FVector(Fd.Pos) - FVector(0.f, 0.f, 30.f);   // 機体の原点の少し下 = 床の上に立つ帯（高さ 0.5 m）\n"
     "				if (Fd.Kind == 3)\n"
     "				{\n"
     "					// 天蓋 = 半球の骨（3 本の弧）。面は塗らない（中が見える・軽い）\n"
     "					for (int32 m = 0; m < 3; ++m)\n"
     "					{\n"
     "						const float Az = 3.14159265f * float(m) / 3.f;\n"
     "						const FVector Hd(FMath::Cos(Az), FMath::Sin(Az), 0.f);\n"
     "						FVector Pv = Ct + Hd * (Fd.R * 100.f);\n"
     "						for (int32 k = 1; k <= 16; ++k)\n"
     "						{\n"
     "							const float El = 3.14159265f * float(k) / 16.f;\n"
     "							const FVector Cu = Ct + Hd * (FMath::Cos(El) * Fd.R * 100.f) + FVector(0.f, 0.f, FMath::Sin(El) * Fd.R * 100.f);\n"
     "							const FVector Sd = FVector::CrossProduct((Cu - Pv).GetSafeNormal(), (CamP - Cu).GetSafeNormal()).GetSafeNormal() * 8.f;\n"
     "							Quad(Pv, Cu, Sd, C, C);\n"
     "							Pv = Cu;\n"
     "						}\n"
     "					}\n"
     "				}\n"),
    ("	Mesh->CreateMeshSection_LinearColor(0, V, Tri, Nrm, UV, Col, Tan, false);\n",
     "	if (bWallPreview)\n"
     "	{\n"
     "		// 壁の下見: 置き場の床に節の板（白 = 生える・赤 = 生えない）。置き場の式はサーバーと同じ関数\n"
     "		FVector Cw = FVector::ZeroVector;\n"
     "		float Yw = 0.f;\n"
     "		uint8 Mk = 0;\n"
     "		if (AXGearCCWall::FindPlace(W, MeV, MeV->Move->FireYawDeg, MeV->Move->FirePitchDeg, MeV->bWallVertLocal, Cw, Yw, Mk))\n"
     "		{\n"
     "			const float Yr = FMath::DegreesToRadians(Yw);\n"
     "			const FVector Rt(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f), Fw(FMath::Cos(Yr), FMath::Sin(Yr), 0.f);\n"
     "			for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)\n"
     "			{\n"
     "				FLinearColor Cp = ((Mk & (1 << i)) != 0) ? FLinearColor(0.6f, 0.9f, 1.f, 1.f) * 6.f : FLinearColor(1.f, 0.15f, 0.1f, 1.f) * 6.f;\n"
     "				Cp.A = 0.8f;\n"
     "				const FVector Cn = Cw + AXGearCCWall::NodeOffsetCm(i, Yw) + FVector(0.f, 0.f, 6.f);\n"
     "				const FVector Hw = Rt * (Skill::WallNodeWM * 50.f - 8.f);\n"
     "				Quad(Cn - Hw, Cn + Hw, Fw * (Skill::WallThickM * 50.f), Cp, Cp);\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	Mesh->CreateMeshSection_LinearColor(0, V, Tri, Nrm, UV, Col, Tan, false);\n"),
])
fix(os.path.join(X, "XGearCCWall.h"), [
    ("	int32 SolidState[5] = { -1, -1, -1, -1, -1 };\n", "	int32 SolidState[5] = { -1, -1, -1, -1, -1 };\n	bool bMatInit = false;\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("#include \"Materials/MaterialInterface.h\"\n", "#include \"Materials/MaterialInterface.h\"\n#include \"Materials/MaterialInstanceDynamic.h\"\n"),
    ("	const bool bView = W->GetNetMode() != NM_DedicatedServer;\n",
     "	const bool bView = W->GetNetMode() != NM_DedicatedServer;\n"
     "	if (bView && !bMatInit)\n"
     "	{\n"
     "		// 見え: 半透明の発光（CC の見えの器の材）。M_XGear_Crystal は緑がかった石に写った（枚 s4_script6）\n"
     "		bMatInit = true;\n"
     "		if (UMaterialInterface* Bm = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/Materials/M_XG_CCViewEmissive.M_XG_CCViewEmissive\")))\n"
     "		{\n"
     "			for (UStaticMeshComponent* S : Slabs)\n"
     "			{\n"
     "				if (UMaterialInstanceDynamic* M = S->CreateAndSetMaterialInstanceDynamicFromMaterial(0, Bm))\n"
     "				{\n"
     "					M->SetScalarParameterValue(TEXT(\"EmissiveMul\"), 1.8f);\n"
     "					M->SetScalarParameterValue(TEXT(\"OpacityMul\"), 0.55f);\n"
     "				}\n"
     "			}\n"
     "		}\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("	Move->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton);\n",
     "	Move->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton);\n"
     "	// 壁の下見の向き（手元）: Q を押した = 横に戻す・下見の間の右クリック = 90° 回す（サーバーの数え方と同じ）\n"
     "	if (Move->bSkillQ && !bPrevQKey) { bWallVertLocal = false; }\n"
     "	if (Move->bSkillQ && Move->bSkillAlt && !bPrevAltKey) { bWallVertLocal = !bWallVertLocal; }\n"
     "	bPrevQKey = Move->bSkillQ;\n"
     "	bPrevAltKey = Move->bSkillAlt;\n"),
    ("	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる\n	if (Move)\n	{\n",
     "	// 🔴 段 4 波 2: 敵のアンカーフィールド（減速 + ブースト不可）を運動へ入れる = 刻みの中で両側が同じ判定をする。自陣の拠点の区画の中では効かない\n"
     "	if (Move)\n"
     "	{\n"
     "		Move->NSlow = 0;\n"
     "		const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());\n"
     "		if (GSf && !bDead && !InOwnBaseZone())\n"
     "		{\n"
     "			const float LeadF = (Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn) ? float(Move->History.Num()) * Move->FixedDt : 0.f;\n"
     "			for (const FXGearCCField& Fd : GSf->Fields)\n"
     "			{\n"
     "				if (Fd.Kind != 2 || int32(Fd.Team) == Team || GSf->Now() + LeadF >= Fd.EndTime || Move->NSlow >= 4) { continue; }\n"
     "				Move->SlowCm[Move->NSlow] = FVector2D(Fd.Pos.X, Fd.Pos.Y);\n"
     "				Move->SlowRCm[Move->NSlow] = Fd.R * 100.f;\n"
     "				++Move->NSlow;\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる\n	if (Move)\n	{\n"),
])
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("				Mid(0.955f, FString::Printf(TEXT(\"EN %d   奥の手 %d%%%s\"), int32(Me->NetSkill.EN), int32(Me->NetSkill.Ult),",
     "				Mid(0.955f, FString::Printf(TEXT(\"%s %d   奥の手 %d%%%s\"), Me->RoleIdx == 1 ? TEXT(\"壁\") : TEXT(\"EN\"), Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : int32(Me->NetSkill.EN), int32(Me->NetSkill.Ult),"),
])

# ---- 台本 6 の続き（天蓋・アンカーフィールド）----
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ D の HP %.1f・壁の残り %d・置いた壁 %d・壁に当たった弾 %lld（削った %.0f）・B0 と D の間隔 %.1f m・B0 の速さ %.1f\"), T, TestStep, What,\n"
     "			       D->HP, D->Sk.WallCharges, WallsPlaced, WallHits, WallDamage, float(FVector::Dist2D(B0->GetActorLocation(), D->GetActorLocation())) / 100.f, B0->Move ? B0->Move->FwdSpeedMps : 0.f);\n",
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 %d: %s ｜ D の HP %.1f・壁の残り %d・置いた壁 %d・壁に当たった弾 %lld（削った %.0f）・B0 と D の間隔 %.1f m・B0 の速さ %.1f ｜ 天蓋に当たった弾 %lld・区画 %d・B0 は敵の区画の中 %d・B0 の最高速 %.2f\"), T, TestStep, What,\n"
     "			       D->HP, D->Sk.WallCharges, WallsPlaced, WallHits, WallDamage, float(FVector::Dist2D(B0->GetActorLocation(), D->GetActorLocation())) / 100.f, B0->Move ? B0->Move->FwdSpeedMps : 0.f,\n"
     "			       CanopyHits, GS->Fields.Num(), (B0->Move && B0->Move->bInSlowField) ? 1 : 0, B0->Move ? B0->Move->VMaxMps : 0.f);\n"),
    ("		else if (TestStep == 9 && T >= 34.f) { Mark(TEXT(\"台本の終わり\")); }\n",
     "		else if (TestStep == 9 && T >= 35.5f) { PutAll(); D->HP = D->MaxHP; Mark(TEXT(\"置き直した・D の HP を満に\")); }\n"
     "		else if (TestStep == 10 && T >= 36.3f) { Mark(TEXT(\"D が E を押した後（天蓋）\")); }\n"
     "		else if (TestStep == 11 && T >= 40.f) { Mark(TEXT(\"B0 が外から 3 秒 撃った所（天蓋が止める = D の HP は満）\")); }\n"
     "		else if (TestStep == 12 && T >= 43.f) { Mark(TEXT(\"天蓋が消えた後も 1.8 秒 撃った所（D に当たる）\")); }\n"
     "		else if (TestStep == 13 && T >= 44.9f) { PutAll(); D->Sk.Ult = 100.f; Mark(TEXT(\"置き直した・奥の手を満に\")); }\n"
     "		else if (TestStep == 14 && T >= 45.3f) { Mark(TEXT(\"D が F を押した後（アンカーフィールド）\")); }\n"
     "		else if (TestStep == 15 && T >= 47.2f) { Mark(TEXT(\"B0 がブーストを押して区画の中を走っている所（頭打ち × 0.65・ブースト不可）\")); }\n"
     "		else if (TestStep == 16 && T >= 52.5f) { Mark(TEXT(\"区画が消えた後\")); B0->SetDrive(0.f, 0.f, true); }\n"
     "		else if (TestStep == 17 && T >= 53.f) { Mark(TEXT(\"台本の終わり\")); }\n"
     "		D->Move->bSkillE = (T >= 36.f && T < 36.2f);\n"
     "		D->Move->bSkillF = (T >= 45.f && T < 45.2f);\n"),
    ("			B0->Move->bFire = (T >= 6.f && T < 13.f);\n", "			B0->Move->bFire = (T >= 6.f && T < 13.f) || (T >= 37.f && T < 43.f);\n"),
    ("		if (T >= 22.f && T < 33.f && TestStep >= 7) { B0->SetDrive(1.f, 0.f, false); }\n		else if (T >= 22.f && T < 33.f) { B0->SetDrive(1.f, 0.f, false); }\n",
     "		if (T >= 22.f && T < 33.f) { B0->SetDrive(1.f, 0.f, false); }\n		if (T >= 45.5f && T < 52.5f) { B0->SetDrive(1.f, 0.f, false, true); }\n"),
])
print("ok p60")
