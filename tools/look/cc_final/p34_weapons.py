# -*- coding: utf-8 -*-
"""完成フェーズ 段 3: 主射撃（docs/89 §3）。
   - 表 XGearCC::Weapons（5 ロール）+ 散り方 PelletDir（サーバーと見せ弾が同じ式）
   - 入力に 射撃（1 ビット）・撃つ向き（ヨー uint16・ピッチ int16 = 0.01° 刻み）= 手元も丸めた値で
   - サーバー = UXGearCCRules::TickCombat（XGearCCCombat.cpp）: 間隔・弾の線の当たり・誘導・着弾の爆風・距離で減る・味方は通り抜ける
   - 見せ弾 = AXGearCCCombatView（各クライアント・当たりもダメージも無い）。自分の弾は手元で先に出す（MultiFire の自分の分は捨てる）
   - 当たった知らせ = ClientHit（持ち主だけ・Unreliable）→ HUD の当たりの印と数
   - 試し: xgear.CCNetAutoFire 1（クライアントの自機がいちばん近い敵を自動で狙って撃つ）・xgear.CCRuleTest 2（的を自機の前に並べる）・[CC-SHOT]
   - 後から入ってきた持ち主の機体を規則に載せる"""
import io
import json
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


# ══════ 表 ══════
fix(os.path.join(X, "XGearCCTuning.h"), [
    ("	inline const float RoleHP[] = { 800.f, 1600.f, 1100.f, 1400.f, 1150.f };\n",
     "	inline const float RoleHP[] = { 800.f, 1600.f, 1100.f, 1400.f, 1150.f };\n"
     "	// 🔴 完成フェーズ 段 3（docs/89 §3）: 主射撃。A パルス砲 / D 重砲 / S ニードル / O 誘導ダート / J アーク散弾\n"
     "	struct FWeapon\n"
     "	{\n"
     "		const TCHAR* Name;\n"
     "		float Interval, Damage;          // 撃つ間隔 秒・1 発（1 粒）のダメージ\n"
     "		int32 Count; float SpreadDeg;    // 1 回に出る数・散りの半角 °\n"
     "		float SpeedMps, RangeM;          // 弾速・射程\n"
     "		float SplashRM, SplashK;         // 着弾の爆風の半径 m・その倍率（直撃した相手のほかに）\n"
     "		float HomingDegPerSec, HomingConeDeg;   // 誘導: 1 秒に曲がれる角・発射の向きからの内\n"
     "		float FalloffFromM, FalloffK;    // この距離から射程までで、ダメージが FalloffK 倍へ減る（0 = 減らない）\n"
     "		float TracerWidthM, TracerSec, TracerGlow;   // 見せ弾の太さ m・尾の長さ（秒ぶん）・光の強さ\n"
     "	};\n"
     "	inline const FWeapon Weapons[] = {\n"
     "		{ TEXT(\"パルス砲\"),   1.f / 8.f,  35.f, 1, 0.f, 170.f, 110.f, 0.f,  0.f,  0.f,  0.f,  0.f, 1.f,  0.22f, 0.020f, 14.f },\n"
     "		{ TEXT(\"重砲\"),       0.8f,      152.f, 1, 0.f, 110.f,  90.f, 3.5f, 0.5f, 0.f,  0.f,  0.f, 1.f,  0.60f, 0.030f, 18.f },\n"
     "		{ TEXT(\"ニードル\"),   1.f / 6.f,  28.f, 1, 0.f, 190.f, 100.f, 0.f,  0.f,  0.f,  0.f,  0.f, 1.f,  0.14f, 0.022f, 12.f },\n"
     "		{ TEXT(\"誘導ダート\"), 1.0f,       60.f, 3, 3.f,  90.f, 120.f, 0.f,  0.f,  70.f, 25.f, 0.f, 1.f,  0.30f, 0.040f, 14.f },\n"
     "		{ TEXT(\"アーク散弾\"), 0.5f,       14.f, 6, 4.f, 220.f,  45.f, 0.f,  0.f,  0.f,  0.f, 25.f, 0.4f, 0.12f, 0.012f, 10.f },\n"
     "	};\n"
     "	// 散り方（サーバーの弾と見せ弾が同じ式）: 1 つ = 向きそのまま / 3 つ = 左右の扇 / それより多い = 輪\n"
     "	inline FVector PelletDir(const FWeapon& W, int32 i, const FRotator& Base)\n"
     "	{\n"
     "		if (W.Count <= 1 || W.SpreadDeg <= 0.f) { return Base.Vector(); }\n"
     "		if (W.Count == 3) { return FRotator(Base.Pitch, Base.Yaw + W.SpreadDeg * float(i - 1), 0.f).Vector(); }\n"
     "		const float A = 6.2831853f * float(i) / float(W.Count);\n"
     "		return FRotator(Base.Pitch + W.SpreadDeg * FMath::Sin(A), Base.Yaw + W.SpreadDeg * FMath::Cos(A), 0.f).Vector();\n"
     "	}\n"),
])

# ══════ 規則 ══════
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	float MatchT() const;                       // 試合の頭からの秒（出撃の秒読みの間は負）\n",
     "	float MatchT() const;                       // 試合の頭からの秒（出撃の秒読みの間は負）\n"
     "	int64 ShotsFired = 0, ShotsHit = 0;         // 弾（サーバー）: 撃った数・敵の機体に当たった数\n"),
    ("	void TickTest();\n",
     "	void TickTest();\n"
     "	// ---- 弾（XGearCCCombat.cpp）----\n"
     "	struct FProj { TWeakObjectPtr<AXGearCCPawn> Owner; int32 Team = 0, Weapon = 0; FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; };\n"
     "	TArray<FProj> Projs;\n"
     "	void TickCombat(float Dt);\n"
     "	void FireFrom(AXGearCCPawn* P);\n"
     "	void SplashAt(const FVector& At, const FProj& Pr, AXGearCCPawn* Direct);\n"
     "	void AdoptLateJoiners();\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("	TickTest();\n	TickRespawn();\n	TickCore(Dt);\n",
     "	AdoptLateJoiners();\n	TickTest();\n	TickRespawn();\n	TickCombat(Dt);\n	TickCore(Dt);\n"),
    ("	if (GS->Phase == EXGearCCPhase::PreMatch)\n	{\n		if (Now() >= PreEndTime) { StartPlaying(); }\n		return;\n	}\n",
     "	if (GS->Phase == EXGearCCPhase::PreMatch)\n	{\n		AdoptLateJoiners();\n		if (Now() >= PreEndTime) { StartPlaying(); }\n		return;\n	}\n"),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::AdoptLateJoiners()\n"
     "{\n"
     "	// 後から入ってきた持ち主の機体（描かないサーバーに繋いだクライアント）を規則に載せる: 規則の側が出撃点へ置いた後（bSpawnPlaced）\n"
     "	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n"
     "	{\n"
     "		AXGearCCPawn* P = *It;\n"
     "		if (!P->bSpawnPlaced || Homes.ContainsByPredicate([P](const FHome& H) { return H.P.Get() == P; })) { continue; }\n"
     "		FHome H;\n"
     "		H.P = P;\n"
     "		H.XY = P->MapXY();\n"
     "		H.Yaw = P->MapYawDeg();\n"
     "		Homes.Add(H);\n"
     "		P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];\n"
     "		P->HP = P->MaxHP;\n"
     "		P->SetDead(false);\n"
     "		if (P->Move) { P->Move->bFrozen = !InPlay(); }\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 後から入った機体を載せた %s（チーム %s・%s・HP %.0f）\"), MatchT(), *P->GetName(), P->Team == 0 ? TEXT(\"A\") : TEXT(\"B\"),\n"
     "		       Roles[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)].Name, P->MaxHP);\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 2 && InPlay())\n"
     "	{\n"
     "		// 的の台本（T3）: 人の機体（居なければ A の 1 機目）の前 50〜80 m に、相手のチームの機体を並べ続ける（倒れて復帰したら置き直す）\n"
     "		AXGearCCPawn* Me = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Me = P; break; } } }\n"
     "		if (!Me) { return; }\n"
     "		const FHome* MyHome = Homes.FindByPredicate([Me](const FHome& H) { return H.P.Get() == Me; });\n"
     "		const float Yaw = FMath::DegreesToRadians(MyHome->Yaw);\n"
     "		const FVector2D Fwd(FMath::Cos(Yaw), FMath::Sin(Yaw)), Side(-FMath::Sin(Yaw), FMath::Cos(Yaw));\n"
     "		int32 k = 0;\n"
     "		for (const FHome& H : Homes)\n"
     "		{\n"
     "			AXGearCCPawn* P = H.P.Get();\n"
     "			if (!P || P->Team == Me->Team || P->bDead) { continue; }\n"
     "			const FVector2D Slot = MyHome->XY + Fwd * (50.f + 10.f * float(k)) + Side * (8.f * (float(k) - 1.5f));\n"
     "			if (FVector2D::Distance(P->MapXY(), Slot) > 3.f) { P->PlaceAt(Slot, MyHome->Yaw + 180.f); }\n"
     "			++k;\n"
     "		}\n"
     "		return;\n"
     "	}\n"),
    ("		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 得点 A %.2f・B %.2f ｜ コア = %s%s・進み %.0f%% ｜ サブ拠点 %d・%d\"), MatchT(), GS->ScoreA, GS->ScoreB,\n",
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 弾（サーバー）: 撃った %lld・敵の機体に当たった %lld・飛んでいる %d\"), MatchT(), ShotsFired, ShotsHit, Projs.Num());\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 得点 A %.2f・B %.2f ｜ コア = %s%s・進み %.0f%% ｜ サブ拠点 %d・%d\"), MatchT(), GS->ScoreA, GS->ScoreB,\n"),
])

# ══════ 運動: 入力の欄 ══════
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("X(float, Throttle)", "X(float, FireYawDeg) X(float, FirePitchDeg) X(float, Throttle)"),
    ("X(bool, bFrozen)", "X(bool, bFrozen) X(bool, bFire)"),
    ("	bool bHeadingLock = false;     // 🔴 C-4H 段 2",
     "	// 🔴 段 3: 射撃の入力（刻みが運ぶだけ = 運動には効かない。サーバーの規則が読む）\n"
     "	bool bFire = false;\n"
     "	float FireYawDeg = 0.f, FirePitchDeg = 0.f;   // 撃つ向き（世界のヨー・ピッチ。砲口から照準の先へ）\n"
     "	bool bHeadingLock = false;     // 🔴 C-4H 段 2"),
    ("		float AimWorldYawDeg = 0.f, AimSteerFullDeg = 30.f;\n		uint32 Seq = 0;\n",
     "		float AimWorldYawDeg = 0.f, AimSteerFullDeg = 30.f;\n		bool bFire = false;\n		float FireYawDeg = 0.f, FirePitchDeg = 0.f;\n		uint32 Seq = 0;\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	In.bAimSteer = bAimSteer; In.AimWorldYawDeg = AimWorldYawDeg; In.AimSteerFullDeg = AimSteerFullDeg;\n",
     "	In.bAimSteer = bAimSteer; In.AimWorldYawDeg = AimWorldYawDeg; In.AimSteerFullDeg = AimSteerFullDeg;\n	In.bFire = bFire; In.FireYawDeg = FireYawDeg; In.FirePitchDeg = FirePitchDeg;\n"),
    ("	bAimSteer = In.bAimSteer; AimWorldYawDeg = In.AimWorldYawDeg; AimSteerFullDeg = In.AimSteerFullDeg;\n",
     "	bAimSteer = In.bAimSteer; AimWorldYawDeg = In.AimWorldYawDeg; AimSteerFullDeg = In.AimSteerFullDeg;\n	bFire = In.bFire; FireYawDeg = In.FireYawDeg; FirePitchDeg = In.FirePitchDeg;\n"),
    ("	Q.AimSteerFullDeg = float(FMath::Clamp(FMath::RoundToInt(In.AimSteerFullDeg * 2.f), 0, 255)) * 0.5f;\n",
     "	Q.AimSteerFullDeg = float(FMath::Clamp(FMath::RoundToInt(In.AimSteerFullDeg * 2.f), 0, 255)) * 0.5f;\n"
     "	Q.FireYawDeg = float(FMath::RoundToInt(FRotator::ClampAxis(In.FireYawDeg) / 360.f * 65536.f) & 0xFFFF) * (360.f / 65536.f);\n"
     "	Q.FirePitchDeg = float(FMath::Clamp(FMath::RoundToInt(In.FirePitchDeg * 100.f), -9000, 9000)) / 100.f;\n"),
    ("	bBoost = false;        // 🔴 C-4H: 置き直し = ブーストも切り、計器を満に戻す（リグの出発の条件を揃える）\n",
     "	bBoost = false;        // 🔴 C-4H: 置き直し = ブーストも切り、計器を満に戻す（リグの出発の条件を揃える）\n	bFire = false;\n"),
])
fix(os.path.join(X, "XGearCCNet.h"), [
    ("	UPROPERTY() uint8 Bits = 0;       // 1 ブレーキ / 2 ブースト / 4 進行方向の固定 / 8 照準へ舵\n",
     "	UPROPERTY() uint8 Bits = 0;       // 1 ブレーキ / 2 ブースト / 4 進行方向の固定 / 8 照準へ舵 / 16 射撃\n"),
    ("	UPROPERTY() uint8 AimFull = 0;    // 舵いっぱいになる角 × 2（0.5° 刻み）\n",
     "	UPROPERTY() uint8 AimFull = 0;    // 舵いっぱいになる角 × 2（0.5° 刻み）\n"
     "	UPROPERTY() uint16 FireYaw = 0;   // 撃つ向き（世界のヨー）0〜65535 = 0〜360°\n"
     "	UPROPERTY() int16 FirePitch = 0;  // 撃つ向きのピッチ × 100（0.01° 刻み・±90°）\n"),
])

# ══════ 機体 ══════
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	void SetDead(bool bIn);           // 姿を隠して当たりを切る / 戻す\n",
     "	void SetDead(bool bIn);           // 姿を隠して当たりを切る / 戻す\n"
     "	// ---- 🔴 段 3: 主射撃 ----\n"
     "	float FireCredit = 0.f;           // サーバーの規則が使う（撃つ間隔）\n"
     "	float LocalFireCredit = 0.f;      // クライアントの自機の見せ弾の間隔（サーバーと同じ式）\n"
     "	FVector MuzzleWorld(const FVector& Dir) const;   // 砲口（船体の中心の少し上・向きへ半長 + 0.6 m）\n"
     "	void TickFireInput();             // 手元の自機: 左クリックと照準の先 → 運動の入力の欄（bFire・撃つ向き）\n"
     "	UFUNCTION(NetMulticast, Unreliable) void MultiFire(FVector_NetQuantize Origin, FVector_NetQuantizeNormal Dir, uint8 Weapon);   // 見せ弾（全員）\n"
     "	UFUNCTION(Client, Unreliable) void ClientHit(AXGearCCPawn* Target, float Damage, bool bKill);                                  // 当たった知らせ（撃った持ち主だけ）\n"
     "	float HitFlashT = 0.f, HitNumT = 0.f, HitNum = 0.f, KillFlashT = 0.f;   // HUD の当たりの印・数・撃破\n"
     "	int64 SrvHits = 0;                // サーバーから届いた当たりの数（T3）\n"),
])
PAWN_FIRE = r'''
// ════ 🔴 段 3: 主射撃（docs/89 §3）════
FVector AXGearCCPawn::MuzzleWorld(const FVector& Dir) const
{
	return Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f) + Dir * ((Move ? Move->HalfLenCm : 160.f) + 60.f);
}

void AXGearCCPawn::TickFireInput()
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !Move || !Cam) { return; }
	bool bWant = PC->IsInputKeyDown(EKeys::LeftMouseButton);
	// 照準の先 = カメラの中心の線が最初に当たる所（無ければ 300 m 先）→ 砲口からそこへの向き
	const FVector CL = Cam->GetComponentLocation(), CF = Cam->GetForwardVector();
	FVector Target = CL + CF * 30000.f;
	{
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		Obj.AddObjectTypesToQuery(ECC_WorldDynamic);
		Obj.AddObjectTypesToQuery(ECC_Pawn);
		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCAim), false, this);
		FHitResult H;
		const float Skip = float(FVector::Dist(CL, Hull->GetComponentLocation())) + 250.f;   // 自機の手前（カメラと船体の間の物）は狙わない
		if (GetWorld()->LineTraceSingleByObjectType(H, CL + CF * Skip, Target, Obj, Q)) { Target = H.ImpactPoint; }
	}
	if (XGearCCSimStat::NetAutoFire())
	{
		// 試し（T3）: いちばん近い敵（射程の内）の中心を自動で狙って撃つ
		const float Range = Weapons[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].RangeM * 100.f;
		float Best = Range;
		bWant = false;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			if (It->Team == Team || It->bDead) { continue; }
			const float D = float(FVector::Dist(It->GetActorLocation(), GetActorLocation()));
			if (D < Best) { Best = D; Target = It->GetActorLocation(); bWant = true; }
		}
	}
	const FVector From = Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f);
	const FRotator R = (Target - From).GetSafeNormal().Rotation();
	Move->bFire = bWant && !bDead;
	Move->FireYawDeg = R.Yaw;
	Move->FirePitchDeg = R.Pitch;
}

void AXGearCCPawn::MultiFire_Implementation(FVector_NetQuantize Origin, FVector_NetQuantizeNormal Dir, uint8 Weapon)
{
	if (GetNetMode() == NM_Client && IsLocallyControlled()) { return; }   // 自分の弾は手元で先に出してある（TickNet）
	if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld())) { CV->AddShot(this, Origin, Dir, Weapon); }
}

void AXGearCCPawn::ClientHit_Implementation(AXGearCCPawn* Target, float Damage, bool bKill)
{
	++SrvHits;
	HitFlashT = 0.25f;
	HitNum = (HitNumT > 0.f) ? HitNum + Damage : Damage;   // 続けて当てている間は足していく
	HitNumT = 1.2f;
	if (bKill) { KillFlashT = 2.5f; }
}
'''
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("#include \"XGearCCBoardView.h\"      // 予測を始める前に、盤面の見えの最初の適用を待つ\n",
     "#include \"XGearCCBoardView.h\"      // 予測を始める前に、盤面の見えの最初の適用を待つ\n#include \"XGearCCCombatView.h\"     // 🔴 段 3: 見せ弾\n"),
    ("\nvoid AXGearCCPawn::NetAutoFollow()\n{\n", PAWN_FIRE + "\nvoid AXGearCCPawn::NetAutoFollow()\n{\n"),
    ("			else { PollInput(DeltaSeconds); }\n", "			else { PollInput(DeltaSeconds); }\n			TickFireInput();   // 🔴 段 3: 左クリックと照準の先 → 入力の欄\n"),
    ("		N.Bits = (In.bBrake ? 1 : 0) | (In.bBoost ? 2 : 0) | (In.bHeadingLock ? 4 : 0) | (In.bAimSteer ? 8 : 0);\n",
     "		N.Bits = (In.bBrake ? 1 : 0) | (In.bBoost ? 2 : 0) | (In.bHeadingLock ? 4 : 0) | (In.bAimSteer ? 8 : 0) | (In.bFire ? 16 : 0);\n"
     "		N.FireYaw = uint16(FMath::RoundToInt(FRotator::ClampAxis(In.FireYawDeg) / 360.f * 65536.f) & 0xFFFF);\n"
     "		N.FirePitch = int16(FMath::Clamp(FMath::RoundToInt(In.FirePitchDeg * 100.f), -9000, 9000));\n"),
    ("		In.bAimSteer = (N.Bits & 8) != 0;\n",
     "		In.bAimSteer = (N.Bits & 8) != 0;\n		In.bFire = (N.Bits & 16) != 0;\n		In.FireYawDeg = float(N.FireYaw) * (360.f / 65536.f);\n		In.FirePitchDeg = float(FMath::Clamp(int32(N.FirePitch), -9000, 9000)) / 100.f;\n"),
    ("		VisOffset = FMath::VInterpTo(VisOffset, FVector::ZeroVector, Dt, 10.f);   // 0.1 秒で寄せる\n",
     "		VisOffset = FMath::VInterpTo(VisOffset, FVector::ZeroVector, Dt, 10.f);   // 0.1 秒で寄せる\n"
     "		// 🔴 段 3: 自分の見せ弾は手元で先に出す（サーバーと同じ間隔の式。当たりとダメージはサーバーが決める）\n"
     "		{\n"
     "			const FWeapon& Wp = Weapons[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)];\n"
     "			if (bDead || Move->bFrozen || MaxHP <= 0.f) { LocalFireCredit = 0.f; }\n"
     "			else\n"
     "			{\n"
     "				LocalFireCredit = FMath::Min(LocalFireCredit + Dt, Wp.Interval);\n"
     "				if (Move->bFire && LocalFireCredit >= Wp.Interval)\n"
     "				{\n"
     "					LocalFireCredit -= Wp.Interval;\n"
     "					const FVector D = FRotator(Move->FirePitchDeg, Move->FireYawDeg, 0.f).Vector();\n"
     "					if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld())) { CV->AddShot(this, MuzzleWorld(D), D, RoleIdx); }\n"
     "				}\n"
     "			}\n"
     "		}\n"),
    ("			       Move->NetErrMaxCm, Move->NetCorrWinMaxCm, Move->NetErrWinMaxCm, float(Move->NetCorrSumCm), Move->History.Num(), NProxy, ProxySteps, ProxySnaps);\n",
     "			       Move->NetErrMaxCm, Move->NetCorrWinMaxCm, Move->NetErrWinMaxCm, float(Move->NetCorrSumCm), Move->History.Num(), NProxy, ProxySteps, ProxySnaps);\n"
     "			if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld()))\n"
     "			{\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SHOT] 自機 %s ｜ 見せ弾 %lld 発・手元で敵に当たって見えた %lld・サーバーから届いた当たり %lld ｜ HP %.0f / %.0f\"), *GetName(), CV->LocalShots, CV->LocalHits, SrvHits, HP, MaxHP);\n"
     "			}\n"),
    ("	XGearLookLB::TickGearShadow(this);   // 🔴 Ric 2026-11-13: 機体は影を落とさない\n	if (!bLookApplied)\n",
     "	HitFlashT = FMath::Max(0.f, HitFlashT - DeltaSeconds);\n	HitNumT = FMath::Max(0.f, HitNumT - DeltaSeconds);\n	KillFlashT = FMath::Max(0.f, KillFlashT - DeltaSeconds);\n"
     "	XGearLookLB::TickGearShadow(this);   // 🔴 Ric 2026-11-13: 機体は影を落とさない\n	if (!bLookApplied)\n"),
])
fix(os.path.join(X, "XGearCCSimStat.h"), [
    ("	int32 NetAutoLoop();", "	bool NetAutoFire();                  // xgear.CCNetAutoFire（1 = 自機がいちばん近い敵を自動で狙って撃つ = T3）\n	int32 NetAutoLoop();"),
])
fix(os.path.join(X, "XGearCCSimStat.cpp"), [
    ("int32 XGearCCSimStat::NetAutoLoop() { return GXGearCCNetAuto; }\n",
     "int32 XGearCCSimStat::NetAutoLoop() { return GXGearCCNetAuto; }\n"
     "static int32 GXGearCCNetAutoFire = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCNetAutoFire(TEXT(\"xgear.CCNetAutoFire\"), GXGearCCNetAutoFire,\n"
     "	TEXT(\"CC 網の試し（完成フェーズ 段 3・T3）: 1 = 手元の自機が、射程の内のいちばん近い敵を自動で狙って撃つ。既定 0\"));\n"
     "bool XGearCCSimStat::NetAutoFire() { return GXGearCCNetAutoFire != 0; }\n"),
])

# ══════ HUD: 照準と当たりの印 ══════
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("			    Me->bDead ? FLinearColor(1.f, 0.4f, 0.35f) : FLinearColor::White);\n",
     "			    Me->bDead ? FLinearColor(1.f, 0.4f, 0.35f) : FLinearColor::White);\n"
     "			// 照準（画面の中央）と当たりの印（サーバーから届いた当たり = ClientHit）\n"
     "			if (!Me->bDead)\n"
     "			{\n"
     "				const float Cx = W * 0.5f, Cy = H * 0.5f, Lr = H * 0.012f;\n"
     "				const FLinearColor Cc = (Me->HitFlashT > 0.f) ? FLinearColor(1.f, 0.9f, 0.4f) : FLinearColor(1.f, 1.f, 1.f, 0.85f);\n"
     "				DrawLine(Cx - Lr, Cy, Cx - Lr * 0.35f, Cy, Cc, 2.f); DrawLine(Cx + Lr * 0.35f, Cy, Cx + Lr, Cy, Cc, 2.f);\n"
     "				DrawLine(Cx, Cy - Lr, Cx, Cy - Lr * 0.35f, Cc, 2.f); DrawLine(Cx, Cy + Lr * 0.35f, Cx, Cy + Lr, Cc, 2.f);\n"
     "				if (Me->HitFlashT > 0.f)\n"
     "				{\n"
     "					const float Xr = Lr * 1.5f;\n"
     "					DrawLine(Cx - Xr, Cy - Xr, Cx - Xr * 0.5f, Cy - Xr * 0.5f, Cc, 2.5f); DrawLine(Cx + Xr, Cy - Xr, Cx + Xr * 0.5f, Cy - Xr * 0.5f, Cc, 2.5f);\n"
     "					DrawLine(Cx - Xr, Cy + Xr, Cx - Xr * 0.5f, Cy + Xr * 0.5f, Cc, 2.5f); DrawLine(Cx + Xr, Cy + Xr, Cx + Xr * 0.5f, Cy + Xr * 0.5f, Cc, 2.5f);\n"
     "				}\n"
     "				if (Me->HitNumT > 0.f) { Mid(0.5f + 0.035f, FString::Printf(TEXT(\"%d\"), FMath::RoundToInt(Me->HitNum)), FLinearColor(1.f, 0.9f, 0.4f, FMath::Min(1.f, Me->HitNumT * 2.f))); }\n"
     "				if (Me->KillFlashT > 0.f) { Mid(0.5f + 0.07f, FString(TEXT(\"撃破\")), FLinearColor(1.f, 0.5f, 0.3f)); }\n"
     "			}\n"),
])

# ══════ 許可表・台帳 ══════
fix("tools/xgear_cc_guard.py", [
    ("\"XGearCCGameState\", \"XGearCCPlayerState\", \"XGearCCPlayerController\", \"XGearCCBoardView\"}",
     "\"XGearCCGameState\", \"XGearCCPlayerState\", \"XGearCCPlayerController\", \"XGearCCBoardView\",\n"
     "              \"XGearCCCombatView\"}   # 段 3: 見せ弾（手元だけ）"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {r["name"] for r in reg["rpcs"]}
if "MultiFire" not in names:
    reg["rpcs"].append({"name": "MultiFire", "class": "AXGearCCPawn", "dir": "NetMulticast", "reliable": False, "rate": "撃つたび（最大 8 /s × 機体）",
                        "checks": "サーバーが呼ぶ（クライアントは呼べない）。中身 = 砲口の位置・向き・武器の番号 = 見せ弾だけ（当たりもダメージも無い）"})
if "ClientHit" not in names:
    reg["rpcs"].append({"name": "ClientHit", "class": "AXGearCCPawn", "dir": "Client", "reliable": False, "rate": "当たるたび",
                        "checks": "サーバーが、撃った持ち主だけに送る。中身 = 相手・減らした量・倒したか = HUD の印（規則の値は別に HP の複製で届く）"})
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "射撃" not in r["checks"]:
        r["checks"] += " ｜ 射撃のビットと撃つ向き（ヨー uint16・ピッチ int16 = ±90° に切る）は入力に乗る。撃つ間隔はサーバーの時計（表の間隔）= 連打しても増えない"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p34")
