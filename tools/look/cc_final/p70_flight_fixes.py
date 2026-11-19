# -*- coding: utf-8 -*-
"""段 4 波 3: 飛行の台本 10 の 1 本目で見つけた物の直し。
   1. 「下に床が在る」の読みが、地上の運動の床の読み（SampleFloor = 見えの線・足元 3 × 3 点）と違う物だった（物の種類 WorldStatic の線 1 本）
      = 盤面の外の「床でない物」を床と読んで飛行を終え、地上の枝では床が無く、底なしに落ち続けた（出発点から 196 m・高さ −2,000 m）
      → 飛行の床の読みも SampleFloor（9 点のうち 5 点以上が床）にする = 降りられる所だけを床と呼ぶ
   2. 盤面の境界（param bounds）の外へは飛べない（docs/89 §13.3 の最後の行）= 境界の 5 m 内側の四角へ押し戻す
   3. 安全の網（規則）: 落下の下限（param fall_z）より 30 m 下へ落ちた機体は、出撃点へ戻す（倒した数に数えない）
   4. 台本 10 の 2 回目: 空洞の上（出発点から約 75 m）で切る → 1 秒後に、出発点から 50 m の床を指す"""
import os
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


fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	float NoFlyRCm = 4500.f;\n", "	float NoFlyRCm = 4500.f;\n	bool bBoundsOn = false;                    // 設定: 盤面の境界（飛んでいる間だけ効く・世界の座標 cm）\n	FVector2D BoundsMinCm = FVector2D::ZeroVector, BoundsMaxCm = FVector2D::ZeroVector;\n"),
    ("	bool FlyFloorBelow(const FVector& P, float& OutZ) const;       // 真下 30 m までの床（動く物・結晶の壁は床に数えない）\n",
     "	bool FlyFloorBelow(const FVector& P, float YawDeg, float& OutZ) const;   // 真下の「降りられる床」= 地上の運動と同じ読み（足元 3 × 3 点のうち 5 点以上）\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("			const bool bFloor = FlyFloorBelow(Cur + FVector(Delta.X, Delta.Y, 0.f), Zf) && Zf >= FlyBaseZCm - Skill::FlyBaseDropCm;\n",
     "			const bool bAnyFloor = FlyFloorBelow(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw, Zf);\n"
     "			const bool bFloor = bAnyFloor && Zf >= FlyBaseZCm - Skill::FlyBaseDropCm;\n"),
    ("					if (bFloor) { bFlying = false; bAutoLand = false; FlyGraceT = 0.f; ++FlyLands; }\n",
     "					if (bAnyFloor) { FlyBaseZCm = Zf; bFlying = false; bAutoLand = false; FlyGraceT = 0.f; ++FlyLands; }   // 自動の着地は、低い床でも降りる\n"),
    # 床の読みを SampleFloor に
    ("	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }\n	const FVector2D Pt(H.ImpactPoint.X, H.ImpactPoint.Y);\n",
     "	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }\n	const FVector2D Pt(H.ImpactPoint.X, H.ImpactPoint.Y);\n"
     "	{ float Zc = 0.f; if (!FlyFloorBelow(FVector(Pt.X, Pt.Y, From.Z), 0.f, Zc)) { return false; } }   // 降りられる床か（地上の運動と同じ読み）\n"),
    ("			if (FlyFloorBelow(P, Z)) { Out = FVector2D(P.X, P.Y); return true; }\n",
     "			if (bBoundsOn && (P.X < BoundsMinCm.X || P.X > BoundsMaxCm.X || P.Y < BoundsMinCm.Y || P.Y > BoundsMaxCm.Y)) { continue; }\n"
     "			if (FlyFloorBelow(P, 0.f, Z)) { Out = FVector2D(P.X, P.Y); return true; }\n"),
    ("	// 🔴 段 4 波 3: 飛んだままコアから 45 m の内へは入れない",
     "	// 🔴 段 4 波 3: 飛んだまま盤面の境界の外へは出られない（docs/89 §13.3）= 四角の内へ押し戻す\n"
     "	if (bFlying && bBoundsOn)\n"
     "	{\n"
     "		const FVector Lb = UpdatedComponent->GetComponentLocation();\n"
     "		const float Xc = FMath::Clamp(float(Lb.X), float(BoundsMinCm.X), float(BoundsMaxCm.X)), Yc = FMath::Clamp(float(Lb.Y), float(BoundsMinCm.Y), float(BoundsMaxCm.Y));\n"
     "		if (Xc != float(Lb.X) || Yc != float(Lb.Y))\n"
     "		{\n"
     "			UpdatedComponent->SetWorldLocation(FVector(Xc, Yc, Lb.Z), false, nullptr, ETeleportType::TeleportPhysics);\n"
     "			if (Xc != float(Lb.X)) { Velocity.X = 0.f; }\n"
     "			if (Yc != float(Lb.Y)) { Velocity.Y = 0.f; }\n"
     "			++FlyNoFlyHits;\n"
     "		}\n"
     "	}\n"
     "	// 🔴 段 4 波 3: 飛んだままコアから 45 m の内へは入れない"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("		Move->NoFlyRCm = Skill::FlyNoFlyRM * 100.f;\n",
     "		Move->NoFlyRCm = Skill::FlyNoFlyRM * 100.f;\n"
     "		if (const UXGearCCBoard* Bf = UXGearCCBoard::Get(GetWorld()))\n"
     "		{\n"
     "			// 盤面の境界（param bounds・m）→ 世界（x × 100・y × −100）。5 m 内側\n"
     "			Move->bBoundsOn = true;\n"
     "			Move->BoundsMinCm = FVector2D((Bf->BoundsMin.X + 5.f) * 100.f, -(Bf->BoundsMax.Y - 5.f) * 100.f);\n"
     "			Move->BoundsMaxCm = FVector2D((Bf->BoundsMax.X - 5.f) * 100.f, -(Bf->BoundsMin.Y + 5.f) * 100.f);\n"
     "		}\n"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	FVector TestStartCm = FVector::ZeroVector;\n", "	FVector TestStartCm = FVector::ZeroVector, TestFwd = FVector::ForwardVector;\n	int32 FellOut = 0;           // 落下の下限より下へ落ちて、出撃点へ戻した数\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("void UXGearCCRules::TickRespawn()\n{\n",
     "void UXGearCCRules::TickRespawn()\n{\n"
     "	// 🔴 段 4 波 3: 安全の網。落下の下限（param fall_z）より 30 m 下へ落ちた機体は、出撃点へ戻す（倒した数に数えない）\n"
     "	if (const UXGearCCBoard* Bz = UXGearCCBoard::Get(GetWorld()))\n"
     "	{\n"
     "		for (FHome& H : Homes)\n"
     "		{\n"
     "			AXGearCCPawn* P = H.P.Get();\n"
     "			if (!P || P->bDead || float(P->GetActorLocation().Z) / 100.f >= Bz->FallZM - 30.f) { continue; }\n"
     "			++FellOut;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 落ちた機体 %s（高さ %.1f m）を出撃点へ戻した\"), MatchT(), *P->GetName(), float(P->GetActorLocation().Z) / 100.f);\n"
     "			if (P->Move) { P->Move->bFlying = false; P->Move->bAutoLand = false; P->Move->FlyGraceT = 0.f; }\n"
     "			P->PlaceAt(H.XY, H.Yaw);\n"
     "		}\n"
     "	}\n"),
    ("O->PlaceAt(S0, RoadYaw + GXGearCCRuleTestSide); TestStartCm = O->GetActorLocation(); ++TestStep;", "O->PlaceAt(S0, RoadYaw + GXGearCCRuleTestSide); TestStartCm = O->GetActorLocation(); TestFwd = O->GetActorForwardVector(); ++TestStep;"),
    ("		M->bSkillAlt = (T >= 4.f && T < 4.1f) || (T >= 41.f && T < 41.1f) || (T >= 43.5f && T < 43.6f) || (T >= 44.5f && T < 44.6f);\n"
     "		if ((T >= 4.5f && T < 30.f) || (T >= 41.5f && T < 43.5f)) { O->SetDrive(1.f, 0.f, false); }\n"
     "		else if (T >= 30.f && T < 40.f) { O->SetDrive(0.f, 0.f, true); }\n"
     "		else if (T >= 43.5f) { O->SetDrive(0.f, 0.f, true); }\n"
     "		if (T >= 44.f) { const FRotator R = (TestStartCm - FVector(0.f, 0.f, 100.f) - (O->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); M->FireYawDeg = R.Yaw; M->FirePitchDeg = R.Pitch; }\n",
     "		// 2 回目: 41 秒 = 飛ぶ・46.5 秒 = 空洞の上で切る（猶予）・47.5 秒 = 出発点から 50 m の床を指す\n"
     "		M->bSkillAlt = (T >= 4.f && T < 4.1f) || (T >= 41.f && T < 41.1f) || (T >= 46.5f && T < 46.6f) || (T >= 47.5f && T < 47.6f);\n"
     "		if ((T >= 4.5f && T < 20.f) || (T >= 41.5f && T < 46.5f)) { O->SetDrive(1.f, 0.f, false); }\n"
     "		else if (T >= 20.f && T < 40.f) { O->SetDrive(0.f, 0.f, true); }\n"
     "		else if (T >= 46.5f) { O->SetDrive(0.f, 0.f, true); }\n"
     "		if (T >= 47.f)\n"
     "		{\n"
     "			const FVector Pd = TestStartCm + TestFwd * 5000.f - FVector(0.f, 0.f, 100.f);\n"
     "			const FRotator R = (Pd - (O->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation();\n"
     "			M->FireYawDeg = R.Yaw; M->FirePitchDeg = R.Pitch;\n"
     "		}\n"),
])
# 床の読みの関数を丸ごと差し替える（前の本体を残さない）
_p = os.path.join(REPO, X, "XGearCCMovement.cpp")
_raw = open(_p, "rb").read()
_crlf = b"\r\n" in _raw
_s = _raw.decode("utf-8").replace("\r\n", "\n")
_a = _s.index("bool UXGearCCMovement::FlyFloorBelow(const FVector& P, float& OutZ) const\n")
_b = _s.index("bool UXGearCCMovement::FlyDesignate(")
_new = ("bool UXGearCCMovement::FlyFloorBelow(const FVector& P, float YawDeg, float& OutZ) const\n"
        "{\n"
        "	// 🔴 地上の運動と同じ床の読み（SampleFloor = 足元 3 × 3 点）。9 点のうち 5 点以上が床 = 降りられる床\n"
        "	//    前は物の種類の線 1 本 = 盤面の外の「床でない物」を床と読んで、降りた先で底なしに落ちた（台本 10 の 1 本目）\n"
        "	const FFloor F = SampleFloor(P, YawDeg);\n"
        "	if (F.NHit < 5 || F.Z > P.Z) { return false; }\n"
        "	OutZ = F.Z;\n"
        "	return true;\n"
        "}\n"
        "\n")
_s = _s[:_a] + _new + _s[_b:]
if _crlf:
    _s = _s.replace("\n", "\r\n")
open(_p, "wb").write(_s.encode("utf-8"))
print("ok FlyFloorBelow")
print("ok p70")
