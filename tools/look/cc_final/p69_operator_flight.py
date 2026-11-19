# -*- coding: utf-8 -*-
"""段 4 波 3 その 2: オペレーターの飛行（docs/89 §4.4・§13.3）= 自分で始める物 = 予測する = 運動の刻みの中の枝。
   - 入り切り = 右クリックの押した瞬間（刻みの中）。入る条件: 飛べる役・EN > 5・コアから 45 m の外・落下中でない
   - 高さ = 最後に下に在った床（FlyBaseZCm）+ 12 m へ 10 m/s で寄せる。速さ × 0.9。落下の枝は通らない。EN は運動が持つ（FlyEN: 12 /s 減る・1.5 秒後に 12 /s 戻る）
   - 切る（押す・EN 切れ）: 下に床が在れば飛行を終える（今の落下の枝で降りる = 無傷）/ 無ければ 5 秒の猶予（浮いたまま動ける）
       → 猶予の間の右クリック = 着地の指定（照準の先 40 m 以内の床・コアから 45 m の外・動く物と壁の上は不可 = 刻みの中の線 = 両側で同じ判定）→ 自動で飛んで降りる
       → 猶予が切れた = 近い足場を探して自動で降りる。猶予の間に床の上へ来た = 降りる
   - コアから 45 m の内へは、飛んだまま入れない（円の縁へ押し戻す）
   - 持ち主へ: NetOwn に 飛行・自動着地（Flags2 の 2・4）・基準の床・EN・猶予・着地の点。照合で飛行の旗を比べる
   - 規則: 飛んでいる機体は制圧に数えない（コア・サブ拠点）。着地の予定は味方だけに配る器（Lands）
   - 台本 10（単独）: 周回の道の 1 点から道の横へ飛ぶ → EN 切れ → 猶予 → 自動着地 / 2 回目 = 空洞の上で切って、出発点を指して戻る"""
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
    ("		constexpr float OverloadK = 1.4f;   // 終盤の過負荷\n",
     "		constexpr float OverloadK = 1.4f;   // 終盤の過負荷\n"
     "		// 飛行（docs/89 §13.3）\n"
     "		constexpr float FlyHeightM = 12.f, FlySpeedK = 0.9f, FlyClimbMps = 10.f, FlyAutoMps = 16.f;\n"
     "		constexpr float FlyEnPerSec = 12.f, FlyStartEN = 5.f, FlyGraceSec = 5.f, FlyDesignateM = 40.f, FlyNoFlyRM = 45.f;\n"
     "		constexpr float FlyBaseDropCm = 800.f;   // 下の床がこれより低い = 空洞として扱う（基準の床を下げない）\n"),
])
SP = "	UPROPERTY() uint8 SpeedPct = 100; // 🔴 段 4: 速さの倍率 %（減速・バフ・0.01 刻み = 運動の状態の SpeedK）\n"
fix(os.path.join(X, "XGearCCNet.h"), [
    (SP, SP +
     "	// 🔴 段 4 波 3: 飛行（Flags2 の 2 = 飛んでいる・4 = 自動で着地へ向かっている）\n"
     "	UPROPERTY() float FlyBaseZ = 0.f;\n"
     "	UPROPERTY() float FlyEN = 100.f;\n"
     "	UPROPERTY() float FlyGraceT = 0.f;\n"
     "	UPROPERTY() float LandX = 0.f;\n"
     "	UPROPERTY() float LandY = 0.f;\n"),
], multi={SP: 2})
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("X(float, FireYawDeg) X(float, FirePitchDeg) X(float, SpeedK)", "X(float, FireYawDeg) X(float, FirePitchDeg) X(float, SpeedK) X(float, FlyBaseZCm) X(float, FlyEN) X(float, FlyIdleT) X(float, FlyGraceT) X(float, LandXCm) X(float, LandYCm)"),
    ("X(bool, bPrevSkAlt) X(bool, bSkOptV)", "X(bool, bPrevSkAlt) X(bool, bSkOptV) X(bool, bFlying) X(bool, bAutoLand)"),
    ("	bool bSkOptV = false;          // 🔴 壁の下見の向き",
     "	// 🔴 段 4 波 3: 飛行（オペレーター）。設定 = 機体が毎フレーム入れる（ロール・試合の有無・コアの位置 = 両側で同じ）\n"
     "	bool bFlightRole = false;\n"
     "	bool bNoFlyOn = false;\n"
     "	FVector2D NoFlyCm = FVector2D::ZeroVector;\n"
     "	float NoFlyRCm = 4500.f;\n"
     "	bool bFlying = false, bAutoLand = false;   // 状態の欄\n"
     "	float FlyBaseZCm = 0.f, FlyEN = 100.f, FlyIdleT = 0.f, FlyGraceT = 0.f, LandXCm = 0.f, LandYCm = 0.f;\n"
     "	bool bFlyFloor = false;                    // 最後の刻みで下に床が在った（計器）\n"
     "	int32 FlyStarts = 0, FlyLands = 0, FlyDesignates = 0, FlyAutoFinds = 0, FlyNoFlyHits = 0;   // 証人（累計）\n"
     "	bool FlyFloorBelow(const FVector& P, float& OutZ) const;       // 真下 30 m までの床（動く物・結晶の壁は床に数えない）\n"
     "	bool FlyDesignate(const FVector& From, FVector2D& Out) const;   // 照準の先の着地の点（40 m・床が在る・コアの円の外）\n"
     "	bool FlyFindLanding(const FVector& From, FVector2D& Out) const; // いちばん近い足場\n"
     "	bool bSkOptV = false;          // 🔴 壁の下見の向き"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("#include \"Misc/ScopeExit.h\"\n", "#include \"Misc/ScopeExit.h\"\n#include \"GameFramework/Actor.h\"\n"),
    # 持ち主の正解 → 状態
    ("		B.SpeedK = float(S.SpeedPct) / 100.f;\n",
     "		B.SpeedK = float(S.SpeedPct) / 100.f;\n"
     "		B.bFlying = (S.Flags2 & 2) != 0;\n"
     "		B.bAutoLand = (S.Flags2 & 4) != 0;\n"
     "		B.FlyBaseZCm = S.FlyBaseZ; B.FlyEN = S.FlyEN; B.FlyGraceT = S.FlyGraceT; B.LandXCm = S.LandX; B.LandYCm = S.LandY;\n"),
    ("(Mine.bNoBoost == ((S.Flags2 & 1) != 0));", "(Mine.bNoBoost == ((S.Flags2 & 1) != 0)) && (Mine.bFlying == ((S.Flags2 & 2) != 0)) && (Mine.bAutoLand == ((S.Flags2 & 4) != 0));"),
    # 速さ × 0.9
    ("	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f);\n", "	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f) * (bFlying ? XGearCC::Skill::FlySpeedK : 1.f);\n"),
    # 自動着地の間は入力を捨てる
    ("	ON_SCOPE_EXIT { VMaxMps = KeepVMax; BoostVMaxMps = KeepBoostVMax; if (bFrozenStep || bSkillStep) { ApplyInput(FrozenKeep); } };\n",
     "	const bool bAutoStep = bAutoLand;   // 🔴 飛行の自動着地 = 入力を捨ててブレーキ（進むのは下の飛行の枝）\n"
     "	if (bAutoStep) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }\n"
     "	ON_SCOPE_EXIT { VMaxMps = KeepVMax; BoostVMaxMps = KeepBoostVMax; if (bFrozenStep || bSkillStep || bAutoStep) { ApplyInput(FrozenKeep); } };\n"),
    ("	if (bSkillQ && !bPrevSkQ) { bSkOptV = false; }\n", "	const bool bAltDown = bSkillAlt && !bPrevSkAlt;   // 右クリックの押した瞬間（飛行の入り切り・着地の指定）\n	if (bSkillQ && !bPrevSkQ) { bSkOptV = false; }\n"),
    # 高さ
    ("	float WantZ;\n	if (GroundFollowOn())\n	{\n",
     "	float WantZ = float(Cur.Z);\n"
     "	bool bFlyStep = false;\n"
     "	if (bFlightRole)\n"
     "	{\n"
     "		// 🔴 段 4 波 3: 飛行（docs/89 §13.3）。全部この刻みの中 = サーバーと予測が同じ判定\n"
     "		using namespace XGearCC;\n"
     "		const bool bInNoFly = bNoFlyOn && FVector2D::DistSquared(FVector2D(Cur.X, Cur.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm;\n"
     "		bool bWantLand = false;\n"
     "		if (bAltDown && !bFrozen && !bStun)\n"
     "		{\n"
     "			if (!bFlying)\n"
     "			{\n"
     "				if (FlyEN > Skill::FlyStartEN && !bInNoFly && !bDropping) { bFlying = true; bAutoLand = false; FlyGraceT = 0.f; FlyBaseZCm = FloorZCm; ++FlyStarts; }\n"
     "			}\n"
     "			else if (FlyGraceT > 0.f && !bAutoLand)\n"
     "			{\n"
     "				FVector2D Pt;\n"
     "				if (FlyDesignate(Cur, Pt)) { bAutoLand = true; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyDesignates; }\n"
     "			}\n"
     "			else if (!bAutoLand) { bWantLand = true; }\n"
     "		}\n"
     "		if (bFlying && FlyGraceT <= 0.f)\n"
     "		{\n"
     "			FlyEN = FMath::Max(0.f, FlyEN - Skill::FlyEnPerSec * Dt);\n"
     "			FlyIdleT = 0.f;\n"
     "			if (FlyEN <= 0.f) { bWantLand = true; }\n"
     "		}\n"
     "		else if (!bFlying)\n"
     "		{\n"
     "			FlyIdleT += Dt;\n"
     "			if (FlyIdleT >= Skill::EnRegenWaitSec) { FlyEN = FMath::Min(100.f, FlyEN + Skill::EnRegenPerSec * Dt); }\n"
     "		}\n"
     "		if (bFlying)\n"
     "		{\n"
     "			float Zf = 0.f;\n"
     "			const bool bFloor = FlyFloorBelow(Cur + FVector(Delta.X, Delta.Y, 0.f), Zf) && Zf >= FlyBaseZCm - Skill::FlyBaseDropCm;\n"
     "			bFlyFloor = bFloor;\n"
     "			if (bFloor) { FlyBaseZCm = Zf; }\n"
     "			if (bAutoLand)\n"
     "			{\n"
     "				const FVector2D To(LandXCm - Cur.X, LandYCm - Cur.Y);\n"
     "				const float Dl = float(To.Size());\n"
     "				if (Dl <= 100.f)\n"
     "				{\n"
     "					if (bFloor) { bFlying = false; bAutoLand = false; FlyGraceT = 0.f; ++FlyLands; }\n"
     "					else { bAutoLand = false; FlyGraceT = 0.5f; }   // 着いたのに床が無い = 探し直す\n"
     "				}\n"
     "				else\n"
     "				{\n"
     "					const FVector2D St = To / Dl * FMath::Min(Dl, Skill::FlyAutoMps * 100.f * Dt);\n"
     "					Delta.X = St.X;\n"
     "					Delta.Y = St.Y;\n"
     "				}\n"
     "			}\n"
     "			else if (FlyGraceT > 0.f)\n"
     "			{\n"
     "				if (bFloor) { bFlying = false; FlyGraceT = 0.f; ++FlyLands; }   // 猶予の間に床の上へ来た = 降りる\n"
     "				else\n"
     "				{\n"
     "					FlyGraceT -= Dt;\n"
     "					if (FlyGraceT <= 0.f)\n"
     "					{\n"
     "						FVector2D Pt;\n"
     "						if (FlyFindLanding(Cur, Pt)) { bAutoLand = true; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyAutoFinds; }\n"
     "						FlyGraceT = 0.5f;   // 自動で降りる間も猶予の中（EN は減らない）。見つからなければ 0.5 秒ごとに探し直す\n"
     "					}\n"
     "				}\n"
     "			}\n"
     "			else if (bWantLand)\n"
     "			{\n"
     "				if (bFloor) { bFlying = false; ++FlyLands; }\n"
     "				else { FlyGraceT = Skill::FlyGraceSec; }\n"
     "			}\n"
     "		}\n"
     "		if (bFlying)\n"
     "		{\n"
     "			WantZ = FMath::FInterpConstantTo(float(Cur.Z), FlyBaseZCm + Skill::FlyHeightM * 100.f + HoverCm() + HalfHeightCm, Dt, Skill::FlyClimbMps * 100.f);\n"
     "			FloorNormalW = FVector::UpVector;\n"
     "			FloorZCm = FlyBaseZCm;\n"
     "			FloorSamplesHit = 1;\n"
     "			FallVz = 0.f;\n"
     "			bFlyStep = true;\n"
     "		}\n"
     "	}\n"
     "	if (bFlyStep)\n"
     "	{\n"
     "		// 高さは上で決めた（飛行）\n"
     "	}\n"
     "	else if (GroundFollowOn())\n	{\n"),
    # コアの円の縁へ押し戻す（飛んでいる間）
    ("	// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画には入れない = 刻みの終わりで区画の縁へ押し戻し",
     "	// 🔴 段 4 波 3: 飛んだままコアから 45 m の内へは入れない（円の縁へ押し戻す = 拠点の区画と同じ形）\n"
     "	if (bFlying && bNoFlyOn)\n"
     "	{\n"
     "		const FVector Lf = UpdatedComponent->GetComponentLocation();\n"
     "		const FVector2D Df(Lf.X - NoFlyCm.X, Lf.Y - NoFlyCm.Y);\n"
     "		const float Dn = float(Df.Size());\n"
     "		if (Dn < NoFlyRCm && Dn > 1.f)\n"
     "		{\n"
     "			const FVector2D Nf = Df / Dn;\n"
     "			UpdatedComponent->SetWorldLocation(FVector(NoFlyCm.X + Nf.X * NoFlyRCm, NoFlyCm.Y + Nf.Y * NoFlyRCm, Lf.Z), false, nullptr, ETeleportType::TeleportPhysics);\n"
     "			const float Vn = float(Velocity.X * Nf.X + Velocity.Y * Nf.Y);\n"
     "			if (Vn < 0.f) { Velocity.X -= Nf.X * Vn; Velocity.Y -= Nf.Y * Vn; }\n"
     "			++FlyNoFlyHits;\n"
     "		}\n"
     "	}\n"
     "	// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画には入れない = 刻みの終わりで区画の縁へ押し戻し"),
    ("UXGearCCMovement::FFloor UXGearCCMovement::SampleFloor(const FVector& C, float YawDeg) const\n",
     "// 🔴 段 4 波 3: 飛行の床の読み（真下 30 m・動く物と結晶の壁は床に数えない）。静的な盤面だけを読む = 両側で同じ\n"
     "bool UXGearCCMovement::FlyFloorBelow(const FVector& P, float& OutZ) const\n"
     "{\n"
     "	const UWorld* W = GetWorld();\n"
     "	if (!W) { return false; }\n"
     "	FCollisionObjectQueryParams Obj;\n"
     "	Obj.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyFloor), false, GetOwner());\n"
     "	for (int32 Try = 0; Try < 3; ++Try)\n"
     "	{\n"
     "		FHitResult H;\n"
     "		if (!W->LineTraceSingleByObjectType(H, FVector(P.X, P.Y, P.Z + 50.f), FVector(P.X, P.Y, P.Z - 3000.f), Obj, Q)) { return false; }\n"
     "		if (H.GetActor() && H.GetActor()->ActorHasTag(TEXT(\"CCWall\"))) { Q.AddIgnoredActor(H.GetActor()); continue; }   // 結晶の壁の天面は床でない\n"
     "		if (H.ImpactNormal.Z < 0.5f) { return false; }\n"
     "		if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }   // 動く橋の上は床に数えない\n"
     "		OutZ = float(H.ImpactPoint.Z);\n"
     "		return true;\n"
     "	}\n"
     "	return false;\n"
     "}\n"
     "\n"
     "bool UXGearCCMovement::FlyDesignate(const FVector& From, FVector2D& Out) const\n"
     "{\n"
     "	const UWorld* W = GetWorld();\n"
     "	if (!W) { return false; }\n"
     "	FCollisionObjectQueryParams Obj;\n"
     "	Obj.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyAim), false, GetOwner());\n"
     "	const FVector Eye = From + FVector(0.f, 0.f, 30.f), Dir = FRotator(FirePitchDeg, FireYawDeg, 0.f).Vector();\n"
     "	FHitResult H;\n"
     "	if (!W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 12000.f, Obj, Q)) { return false; }\n"
     "	if (H.ImpactNormal.Z < 0.5f) { return false; }   // 壁の面は指せない\n"
     "	if (H.GetActor() && H.GetActor()->ActorHasTag(TEXT(\"CCWall\"))) { return false; }\n"
     "	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }\n"
     "	const FVector2D Pt(H.ImpactPoint.X, H.ImpactPoint.Y);\n"
     "	if (FVector2D::Distance(Pt, FVector2D(From.X, From.Y)) > XGearCC::Skill::FlyDesignateM * 100.f) { return false; }\n"
     "	if (bNoFlyOn && FVector2D::DistSquared(Pt, NoFlyCm) < NoFlyRCm * NoFlyRCm) { return false; }\n"
     "	Out = Pt;\n"
     "	return true;\n"
     "}\n"
     "\n"
     "bool UXGearCCMovement::FlyFindLanding(const FVector& From, FVector2D& Out) const\n"
     "{\n"
     "	// 近い輪から順に 16 方向（5 m 刻み・80 m まで）。最初に床が在った点\n"
     "	for (int32 r = 1; r <= 16; ++r)\n"
     "	{\n"
     "		for (int32 k = 0; k < 16; ++k)\n"
     "		{\n"
     "			const float A = 6.2831853f * float(k) / 16.f;\n"
     "			const FVector P(From.X + FMath::Cos(A) * float(r) * 500.f, From.Y + FMath::Sin(A) * float(r) * 500.f, From.Z);\n"
     "			if (bNoFlyOn && FVector2D::DistSquared(FVector2D(P.X, P.Y), NoFlyCm) < NoFlyRCm * NoFlyRCm) { continue; }\n"
     "			float Z = 0.f;\n"
     "			if (FlyFloorBelow(P, Z)) { Out = FVector2D(P.X, P.Y); return true; }\n"
     "		}\n"
     "	}\n"
     "	return false;\n"
     "}\n"
     "\n"
     "UXGearCCMovement::FFloor UXGearCCMovement::SampleFloor(const FVector& C, float YawDeg) const\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("	PrimaryActorTick.bCanEverTick = true;\n	bReplicates = true;\n", "	PrimaryActorTick.bCanEverTick = true;\n	Tags.Add(TEXT(\"CCWall\"));   // 飛行の床の読みが、壁の天面を床に数えない\n	bReplicates = true;\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("	NetState.SpeedPct = NetOwn.SpeedPct;\n", "	NetState.SpeedPct = NetOwn.SpeedPct;\n	NetState.FlyBaseZ = NetOwn.FlyBaseZ; NetState.FlyEN = NetOwn.FlyEN; NetState.FlyGraceT = NetOwn.FlyGraceT; NetState.LandX = NetOwn.LandX; NetState.LandY = NetOwn.LandY;\n"),
    ("		NetState.Flags2 = (Move->bNoBoost ? 1 : 0);\n",
     "		NetState.Flags2 = (Move->bNoBoost ? 1 : 0) | (Move->bFlying ? 2 : 0) | (Move->bAutoLand ? 4 : 0);\n"
     "		NetState.FlyBaseZ = Move->FlyBaseZCm; NetState.FlyEN = Move->FlyEN; NetState.FlyGraceT = Move->FlyGraceT; NetState.LandX = Move->LandXCm; NetState.LandY = Move->LandYCm;\n"),
    ("		NetOwn.SpeedPct = NetState.SpeedPct;\n", "		NetOwn.SpeedPct = NetState.SpeedPct;\n		NetOwn.FlyBaseZ = NetState.FlyBaseZ; NetOwn.FlyEN = NetState.FlyEN; NetOwn.FlyGraceT = NetState.FlyGraceT; NetOwn.LandX = NetState.LandX; NetOwn.LandY = NetState.LandY;\n"),
    ("	// 🔴 段 4 波 2: 敵のアンカーフィールド（減速 + ブースト不可）を運動へ入れる",
     "	// 🔴 段 4 波 3: 飛行の設定（飛べる役・コアの周りの飛べない円）= 盤面の表とロールから（両側で同じ）\n"
     "	if (Move)\n"
     "	{\n"
     "		Move->bFlightRole = (RoleIdx == 3) && (MaxHP > 0.f);\n"
     "		Move->bNoFlyOn = true;\n"
     "		Move->NoFlyCm = FVector2D::ZeroVector;   // コアの中心 = 盤面の原点\n"
     "		Move->NoFlyRCm = Skill::FlyNoFlyRM * 100.f;\n"
     "		if (!Move->bFlightRole && Move->bFlying && HasAuthority()) { Move->bFlying = false; Move->bAutoLand = false; }\n"
     "	}\n"
     "	// 🔴 段 4 波 2: 敵のアンカーフィールド（減速 + ブースト不可）を運動へ入れる"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("	if (!B || !P || P->bDead) { return false; }\n	if (P->MapXY().Size() > B->ZoneRM) { return false; }\n",
     "	if (!B || !P || P->bDead) { return false; }\n	if (P->Move && P->Move->bFlying) { return false; }   // 🔴 段 4 波 3: 飛んでいる機体は制圧に数えない\n	if (P->MapXY().Size() > B->ZoneRM) { return false; }\n"),
    ("			if (!It->bDead && FVector2D::Distance(It->MapXY(), SubXY[i]) <= GXGearCCSubR) { ++N[FMath::Clamp(It->Team, 0, 1)]; }",
     "			if (!It->bDead && !(It->Move && It->Move->bFlying) && FVector2D::Distance(It->MapXY(), SubXY[i]) <= GXGearCCSubR) { ++N[FMath::Clamp(It->Team, 0, 1)]; }"),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 10 && InPlay())\n"
     "	{\n"
     "		// 台本 10（スキル 波 3 = 飛行）: A のオペレーター（O）を周回の道の 1 点に、道の横向きに置く。\n"
     "		//   4 秒 = 右クリックで飛ぶ → 前へ全開（EN 切れ 12.3 秒 → 下に床が無ければ猶予 5 秒 → 自動で近い足場へ）\n"
     "		//   40 秒 = 出発点に置き直して飛ぶ → 43.5 秒 = 右クリック（空洞の上なら猶予）→ 44.5 秒 = 出発点を指して右クリック（着地の指定）\n"
     "		AXGearCCPawn* O = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (!P->IsPlayerControlled() && P->Team == 0 && P->RoleIdx == 3) { O = P; break; } } }\n"
     "		const UXGearCCBoard* Bd = UXGearCCBoard::Get(GetWorld());\n"
     "		if (!O || !O->Move || !Bd || Bd->Loops.Num() < 1 || Bd->Loops[0].Pts.Num() < 2) { return; }\n"
     "		const float T = GS->Elapsed();\n"
     "		const FVector2D S0 = Bd->Loops[0].Pts[0], S1 = Bd->Loops[0].Pts[1];\n"
     "		const float RoadYaw = FMath::RadiansToDegrees(FMath::Atan2(S1.Y - S0.Y, S1.X - S0.X));\n"
     "		UXGearCCMovement* M = O->Move;\n"
     "		if (TestStep == 0 && T >= 3.f) { O->PlaceAt(S0, RoadYaw + GXGearCCRuleTestSide); TestStartCm = O->GetActorLocation(); ++TestStep; UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 10: 置いた（道の向き %.0f°・機体の向き %.0f°）\"), T, RoadYaw, RoadYaw + GXGearCCRuleTestSide); }\n"
     "		else if (TestStep == 1 && T >= 40.f) { O->SetDrive(0.f, 0.f, true); O->PlaceAt(S0, RoadYaw + GXGearCCRuleTestSide); ++TestStep; UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 10: 出発点に置き直した\"), T); }\n"
     "		// 入力\n"
     "		M->bSkillAlt = (T >= 4.f && T < 4.1f) || (T >= 41.f && T < 41.1f) || (T >= 43.5f && T < 43.6f) || (T >= 44.5f && T < 44.6f);\n"
     "		if ((T >= 4.5f && T < 30.f) || (T >= 41.5f && T < 43.5f)) { O->SetDrive(1.f, 0.f, false); }\n"
     "		else if (T >= 30.f && T < 40.f) { O->SetDrive(0.f, 0.f, true); }\n"
     "		else if (T >= 43.5f) { O->SetDrive(0.f, 0.f, true); }\n"
     "		if (T >= 44.f) { const FRotator R = (TestStartCm - FVector(0.f, 0.f, 100.f) - (O->GetActorLocation() + FVector(0.f, 0.f, 30.f))).Rotation(); M->FireYawDeg = R.Yaw; M->FirePitchDeg = R.Pitch; }\n"
     "		// 0.5 秒ごとの行\n"
     "		const int32 Slot = FMath::FloorToInt(T * 2.f);\n"
     "		if (Slot != TestSlot && T >= 3.f && T < 60.f)\n"
     "		{\n"
     "			TestSlot = Slot;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 飛行: 飛んでいる %d・基準の床からの高さ %.2f m・EN %.1f・下に床 %d・猶予 %.2f・自動 %d・速さ %.1f・出発点から %.1f m・落下中 %d ｜ 始めた %d・降りた %d・指した %d・自動で探した %d・HP %.0f\"), T,\n"
     "			       M->bFlying ? 1 : 0, (float(O->GetActorLocation().Z) - M->FlyBaseZCm) / 100.f, M->FlyEN, M->bFlyFloor ? 1 : 0, M->FlyGraceT, M->bAutoLand ? 1 : 0, M->FwdSpeedMps,\n"
     "			       float(FVector::Dist2D(O->GetActorLocation(), TestStartCm)) / 100.f, M->bDropping ? 1 : 0, M->FlyStarts, M->FlyLands, M->FlyDesignates, M->FlyAutoFinds, O->HP);\n"
     "		}\n"
     "		return;\n"
     "	}\n"),
    ("static int32 GXGearCCRuleTest = 0;\n", "static int32 GXGearCCRuleTest = 0;\nstatic float GXGearCCRuleTestSide = -90.f;\nstatic FAutoConsoleVariableRef CVarXGearCCRuleTestSide(TEXT(\"xgear.CCRuleTestSide\"), GXGearCCRuleTestSide,\n	TEXT(\"CC 規則の台本 10（飛行）: 機体を道の向きから何度 回して置くか（−90 = 右・90 = 左）。既定 −90\"));\n"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	int32 SkillTestPh = 0;\n", "	int32 SkillTestPh = 0;\n	int32 TestSlot = -1;\n	FVector TestStartCm = FVector::ZeroVector;\n"),
])
fix(os.path.join(X, "XGearCCTeamState.h"), [
    ("	void ServerPrune(float Now);", "	void ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime);   // 着地の予定（在れば書き換える）\n	void ServerPrune(float Now);"),
])
fix(os.path.join(X, "XGearCCTeamState.cpp"), [
    ("void AXGearCCTeamState::ServerPrune(float Now)\n",
     "void AXGearCCTeamState::ServerLand(AXGearCCPawn* Who, const FVector& Pos, float EndTime)\n"
     "{\n"
     "	if (!HasAuthority() || !Who) { return; }\n"
     "	for (FXGearCCLandPlan& L : Lands) { if (L.Who == Who) { L.Pos = Pos; L.EndTime = EndTime; return; } }\n"
     "	FXGearCCLandPlan L;\n"
     "	L.Who = Who;\n"
     "	L.Pos = Pos;\n"
     "	L.EndTime = EndTime;\n"
     "	Lands.Add(L);\n"
     "}\n"
     "\n"
     "void AXGearCCTeamState::ServerPrune(float Now)\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));\n",
     "		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));\n"
     "		// 🔴 段 4 波 3: 着地の予定は味方だけに配る器へ（N-16）\n"
     "		if (P->Move->bAutoLand) { if (AXGearCCTeamState* Tl = TeamSt[FMath::Clamp(P->Team, 0, 1)].Get()) { Tl->ServerLand(P, FVector(P->Move->LandXCm, P->Move->LandYCm, P->Move->FlyBaseZCm), Now() + 0.5f); } }\n"),
])
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : int32(Me->NetSkill.EN),", "Me->RoleIdx == 1 ? int32(Me->NetSkill.Charges) : (Me->RoleIdx == 3 && Me->Move ? int32(Me->Move->FlyEN) : int32(Me->NetSkill.EN)),"),
    ("				if (Me->StatusBits != 0)\n",
     "				if (Me->Move && Me->Move->bFlying && Me->Move->FlyGraceT > 0.f)\n"
     "				{\n"
     "					Mid(0.56f, Me->Move->bAutoLand ? FString(TEXT(\"着地へ向かっている\")) : FString::Printf(TEXT(\"着地の場所を照準で指す（右クリック）  %.1f\"), Me->Move->FlyGraceT), FLinearColor(1.f, 0.9f, 0.4f));\n"
     "				}\n"
     "				if (Me->StatusBits != 0)\n"),
])
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("#include \"XGearCCDrone.h\"\n", "#include \"XGearCCDrone.h\"\n#include \"XGearCCTeamState.h\"\n"),
    ("	if (DronesV.Num() > 0) { bSkillGeom = true; }\n",
     "	if (DronesV.Num() > 0) { bSkillGeom = true; }\n"
     "	const AXGearCCTeamState* TsV = AXGearCCTeamState::Get(W, LocalTeamEarly);\n"
     "	if (TsV && TsV->Lands.Num() > 0) { bSkillGeom = true; }\n"),
    ("	bool bSkillGeom = false;\n", "	bool bSkillGeom = false;\n	const int32 LocalTeamEarly = XGearCCCfg::LocalTeam(W);\n"),
    ("	// 🔴 段 4 波 3: 追尾ドローン = 菱形の骨",
     "	// 🔴 段 4 波 3: 着地の予定（味方だけに届く器）= 床の輪 + 機体からの線\n"
     "	if (TsV)\n"
     "	{\n"
     "		for (const FXGearCCLandPlan& Lp : TsV->Lands)\n"
     "		{\n"
     "			if (!Lp.Who) { continue; }\n"
     "			FLinearColor Cl = FLinearColor(1.f, 1.f, 1.f, 1.f) * 6.f;\n"
     "			Cl.A = 0.8f;\n"
     "			const FVector Lc = FVector(Lp.Pos) + FVector(0.f, 0.f, 10.f);\n"
     "			FVector Pv = Lc + FVector(250.f, 0.f, 0.f);\n"
     "			for (int32 k = 1; k <= 24; ++k)\n"
     "			{\n"
     "				const float A = 6.2831853f * float(k) / 24.f;\n"
     "				const FVector Cu = Lc + FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 250.f;\n"
     "				Quad(Pv, Cu, FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 12.f, Cl, Cl);\n"
     "				Pv = Cu;\n"
     "			}\n"
     "			const FVector Wp = Lp.Who->GetActorLocation();\n"
     "			const FVector Sd = FVector::CrossProduct((Lc - Wp).GetSafeNormal(), (CamP - Lc).GetSafeNormal()).GetSafeNormal() * 4.f;\n"
     "			Quad(Wp, Lc, Sd, Cl, Cl);\n"
     "		}\n"
     "	}\n"
     "	// 🔴 段 4 波 3: 追尾ドローン = 菱形の骨"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {e["name"] for e in reg["server_only_writes"]}
if "着地の予定（Lands）" not in names:
    reg["server_only_writes"].append({"name": "着地の予定（Lands）", "pattern": "(->|\\.)Lands\\.(Add|Emplace|Insert|RemoveAt|Reset|Empty)\\w*\\s*\\(", "allow_files": ["XGearCCTeamState\\.cpp"]})
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "飛行" not in r["checks"]:
        r["checks"] += " ｜ 飛行（オペレーター）= 右クリックの押した瞬間を刻みの中で数える（入る条件 = 役・EN・コアから 45 m の外・落下中でない）。着地の指定は刻みの中の線でサーバーが確かめる（40 m・床が在る・コアの円の外・動く物と壁の上は不可 = N-16）"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p69")

# 倒された機体は飛行を終える（サーバー。持ち主へは Flags2 の照合で届く）
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("	if (Target->Move) { Target->Move->bFrozen = true; Target->Move->StopNow(); }\n", "	if (Target->Move) { Target->Move->bFrozen = true; Target->Move->StopNow(); Target->Move->bFlying = false; Target->Move->bAutoLand = false; Target->Move->FlyGraceT = 0.f; }\n"),
])
print("ok p69 kill")
