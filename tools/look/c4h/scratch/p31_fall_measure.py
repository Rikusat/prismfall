# -*- coding: utf-8 -*-
# C-4H 段 3 p31: 測る版（Ric の X 群の判定 2026-11-17）
#   ① 既定 = プレイヤーの設定の 1 か所（PlayerDefaults）: 挙動 3・エイム 3・照準 0.160・自由アングル 0.096・離したとき = 船体が向き直る
#      （0.096 = Ric の実走のログで、段 4 のとき自由アングルの行に出ていた数。そのとき照準は 0.160 = 2,032 秒）
#   ② 筒の撤去の切り替え（xgear.CCHatchFall 0 = 筒 / 1 = 撤去）・落とし口の一覧（配置ファイルの drop 行）
#   ③ 宙の決まりの切り替え（xgear.CCAirRule 0 = 今の作り = 宙でも地上の式 / 1 = 自由落下 = 宙では推さない・曲がらない・ブーストしない）
#   ④ どの機体も降下ごとに [CC-FALL]（落ち始め・着地・着地の 1 秒後）
#   ⑤ 落とし口の入り方の行列（段 17 = xgear.CCRig 17・盤面 B）
#   🔴 この版では既定の落ち方を変えない（HatchFall 0・AirRule 0）= 行列で測ってから決める
import io, os
from patchlib import rd, wr, rep

# ================================================================ Tuning
s, crlf, P = rd("XGearCCTuning.h")
s = rep(s, '''	struct FHandSet
	{''', '''	// ==== 🔴 C-4H 段 3（Ric 2026-11-17・docs/78 §5d）: プレイヤーの設定の既定 = この 1 か所 ====
	//   C-6 の設定画面（HUD・導線）はここに並んだ値を書き換える。今は CFG（cvar）と確認部屋のキーで変える。保存はまだ無い
	//   （C-6 で設定の永続化の抽象 = docs/53 §2 の置き場へ載せる）。数の出どころ = Ric の X 群の実走（ric_run_x_1658.log）
	namespace PlayerDefaults
	{
		constexpr int32 HandSet         = 3;       // 挙動の組 = 3 鋭い（xgear.CCHand・キー 8 = 2 ↔ 3）
		constexpr int32 AimSet          = 3;       // エイムの組 = 3 照準へ舵（xgear.CCAim・キー 9）
		constexpr float AimSensDeg      = 0.160f;  // 照準の感度 °/カウント（xgear.CCAimSens = 直に・キー 0 = 段 × 0.6〜1.6）。Ric が乗った値 = 段 4 × 0.100 を 2,032 秒
		constexpr float FreeLookSensDeg = 0.096f;  // 自由アングルの感度 °/カウント（同じ段 4 のとき自由アングルの行に出ていた数 = Ric の判定の「0.096」）
		constexpr int32 FreeLookToggle  = 0;       // 0 = 押している間 / 1 = 切り替え（xgear.CCFreeLookToggle・キー T）
		constexpr int32 FreeLookReturn  = 2;       // 0 = すぐ / 1 = なめらか / 2 = 船体がその向きへ向き直る（xgear.CCFreeLookReturn・キー Y）
		constexpr int32 FreeLookNums    = 0;       // 0 = 自由アングルの数（感度は上の FreeLookSensDeg）/ 1 = 照準と同じ数（xgear.CCFreeLookNums・キー U）
	}
	struct FHandSet
	{''', name="t0")
s = rep(s, '''		{ TEXT("2 機敏（採用）"),     13.5f,''', '''		{ TEXT("2 機敏"),             13.5f,''', name="t1")
s = rep(s, '''		{ TEXT("3 鋭い"),             15.0f,''', '''		{ TEXT("3 鋭い（採用）"),     15.0f,''', name="t2")
s = rep(s, '''	constexpr int32 HandDefault = 2;        // 既定 = CC の推し（Ric が確認部屋で選ぶ）''',
        '''	constexpr int32 HandDefault = PlayerDefaults::HandSet;   // 🔴 段 3: Ric 2026-11-17 = 組 3''', name="t3")
s = rep(s, '''		{ TEXT("3 照準へ舵（採用）"),      3, 0.100f, 0.7f, 0.00f, 150.f, 50.f, 45.f, 0.f, 0.0f, 30.f },   // 🔴 C-4H 段 2: 感度 0.080 → 0.100 = Ric が乗った値（段 3 × 0.080 を 274 秒）= 既定の段 2（× 1.0）で再現する''',
        '''		{ TEXT("3 照準へ舵（採用）"),      3, PlayerDefaults::AimSensDeg, 0.7f, 0.00f, 150.f, 50.f, 45.f, 0.f, 0.0f, 30.f },   // 🔴 段 3: 感度 = プレイヤーの設定（0.160）''', name="t4")
s = rep(s, '''	constexpr int32 AimDefault = 3;           // 🔴 C-4H 段 2（Ric 2026-11-17）: 照準へ舵を採用''',
        '''	constexpr int32 AimDefault = PlayerDefaults::AimSet;     // 🔴 C-4H 段 2（Ric 2026-11-17）: 照準へ舵を採用''', name="t5")
s = rep(s, '''	constexpr int32 FreeLookToggleDefault = 0;      // 0 = 押している間（推し）/ 1 = 切り替え。xgear.CCFreeLookToggle・キー T
	constexpr int32 FreeLookReturnDefault = 1;      // 0 = すぐ / 1 = なめらか（推し）/ 2 = 船体がその向きへ向き直る。xgear.CCFreeLookReturn・キー Y''',
        '''	constexpr int32 FreeLookToggleDefault = PlayerDefaults::FreeLookToggle;   // 0 = 押している間 / 1 = 切り替え。xgear.CCFreeLookToggle・キー T
	constexpr int32 FreeLookReturnDefault = PlayerDefaults::FreeLookReturn;   // 🔴 段 3: 2 = 船体がその向きへ向き直る（Ric 2026-11-17）。xgear.CCFreeLookReturn・キー Y''', name="t6")
s = rep(s, '''	constexpr int32 FreeLookNumsDefault   = 0;      // 0 = 保持の組の数そのまま / 1 = 今のエイムの組と同じ数。xgear.CCFreeLookNums・キー U''',
        '''	constexpr int32 FreeLookNumsDefault   = PlayerDefaults::FreeLookNums;     // 0 = 自由アングルの数（感度 = PlayerDefaults::FreeLookSensDeg・ほかは保持の組）/ 1 = 照準と同じ。xgear.CCFreeLookNums・キー U''', name="t7")
wr(P, s, crlf)

# ================================================================ Ext
s, crlf, P = rd("XGearCCExt.h")
s = rep(s, '''	float BridgeUpFrac(int32 Index);
}''', '''	float BridgeUpFrac(int32 Index);
	// 🔴 C-4H 段 3（Ric 2026-11-17・docs/78 §5d）: 落とし口（配置ファイルの drop 行）と筒の撤去（xgear.CCHatchFall）
	int32 HatchFall();                                    // 0 = 鎖の筒（C-2P）/ 1 = 自由落下（筒を撤去）
	int32 NumHatches();
	bool GetHatch(int32 I, FVector2D& OutC, float& OutZTop, float& OutZFloor, float& OutSize);
	FString HatchName(int32 I);                           // 例 "SE#0"
	int32 HatchAt(const FVector2D& MapXY, float MarginM);  // 落とし口の外接円 + MarginM の内 = 添字 / 外 = -1
	void SetBridgeCmd(int32 Cmd);                         // リグ用: xgear.CCBridge を書く（-1 = 配置ファイルの既定）
	int32 BridgeCmd();
}''', name="eh")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCExt.cpp")
s = rep(s, '''static int32 GXGearCCRelic = 1;''', '''// 🔴 C-4H 段 3（Ric 2026-11-17「筒が長すぎる。自由落下でよい」）: 鎖の筒の撤去 = 隠して当たりも切る。資産と配置ファイルの行は残す（docs/70 = CFG で戻せる）
static int32 GXGearCCHatchFall = 0;
static FAutoConsoleVariableRef CVarXGearCCHatchFall(TEXT("xgear.CCHatchFall"), GXGearCCHatchFall,
	TEXT("CC 落とし口の降り方（C-4H 段 3）: 0 = 鎖の筒（C-2P・橋が倒れた姿のときだけ在る）/ 1 = 自由落下（筒を撤去 = 隠して当たりも切る・仮の形の札も出さない）"));
static int32 GXGearCCRelic = 1;''', name="e1")
s = rep(s, '''	struct FPh
	{''', '''	struct FHatch
	{
		FString Bridge;
		int32 Idx = 0;
		FVector2D C = FVector2D::ZeroVector;
		float ZTop = 0.f, ZFloor = 0.f, Size = 5.f;
	};
	TArray<FHatch> GHatches;
	struct FPh
	{''', name="e2")
s = rep(s, '''		for (const TWeakObjectPtr<AActor>& W : Br.Chute)
		{
			if (AActor* A = W.Get()) { A->SetActorHiddenInGame(!bDown); A->SetActorEnableCollision(bDown); }
		}''', '''		const bool bChute = bDown && GXGearCCHatchFall == 0;   // 🔴 段 3: 自由落下（1）= 筒を撤去
		for (const TWeakObjectPtr<AActor>& W : Br.Chute)
		{
			if (AActor* A = W.Get()) { A->SetActorHiddenInGame(!bChute); A->SetActorEnableCollision(bChute); }
		}''', name="e3")
s = rep(s, '''	GBridges.Reset();
	GRelics.Reset();
	GPhs.Reset();''', '''	GBridges.Reset();
	GRelics.Reset();
	GPhs.Reset();
	GHatches.Reset();''', name="e4")
s = rep(s, '''	if (K == TEXT("drop")) { ++GDrops; return true; }''', '''	if (K == TEXT("drop"))
	{
		// drop | 橋の名前 | 中心 x | y | 床板の高さ | 内部の床の高さ | 口の大きさ m
		if (P.Num() > 6)
		{
			FHatch H;
			H.Bridge = P[1];
			for (const FHatch& O : GHatches) { H.Idx += (O.Bridge == H.Bridge) ? 1 : 0; }
			H.C = FVector2D(Num(2), Num(3)); H.ZTop = Num(4); H.ZFloor = Num(5); H.Size = FMath::Max(Num(6), 0.5f);
			GHatches.Add(H);
		}
		++GDrops;
		return true;
	}''', name="e5")
s = rep(s, '''	int32 N = 0;
	for (const FPh& H : GPhs) { N += (H.Key == TEXT("PH_RELIC")) ? 0 : 1; }
	return N;
}''', '''	int32 N = 0;
	for (const FPh& H : GPhs) { N += (H.Key == TEXT("PH_RELIC") || (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE")))) ? 0 : 1; }
	return N;
}
int32 XGearCCExt::HatchFall() { return GXGearCCHatchFall; }
int32 XGearCCExt::NumHatches() { return GHatches.Num(); }
bool XGearCCExt::GetHatch(int32 I, FVector2D& OutC, float& OutZTop, float& OutZFloor, float& OutSize)
{
	if (!GHatches.IsValidIndex(I)) { return false; }
	const FHatch& H = GHatches[I];
	OutC = H.C; OutZTop = H.ZTop; OutZFloor = H.ZFloor; OutSize = H.Size;
	return true;
}
FString XGearCCExt::HatchName(int32 I) { return GHatches.IsValidIndex(I) ? FString::Printf(TEXT("%s#%d"), *GHatches[I].Bridge, GHatches[I].Idx) : FString(TEXT("-")); }
int32 XGearCCExt::HatchAt(const FVector2D& MapXY, float MarginM)
{
	for (int32 i = 0; i < GHatches.Num(); ++i)
	{
		if (FVector2D::Distance(MapXY, GHatches[i].C) <= GHatches[i].Size * 0.7072f + MarginM) { return i; }
	}
	return -1;
}
void XGearCCExt::SetBridgeCmd(int32 Cmd) { GXGearCCBridge = Cmd; }
int32 XGearCCExt::BridgeCmd() { return GXGearCCBridge; }''', name="e6")
s = rep(s, '''			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 増築: 可動橋 %d・落とし口 %d・レリック %d・仮の形 %d 個（xgear.CCBridge %d・xgear.CCPlaceholder %d）"),
			       GBridges.Num(), GDrops, GRelics.Num(), GPhs.Num(), GXGearCCBridge, GXGearCCPlaceholder);''',
        '''			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 増築: 可動橋 %d・落とし口 %d（位置を読んだ %d）・レリック %d・仮の形 %d 個（xgear.CCBridge %d・xgear.CCPlaceholder %d・🔴 段 3: 落とし口の降り方 xgear.CCHatchFall %d = %s）"),
			       GBridges.Num(), GDrops, GHatches.Num(), GRelics.Num(), GPhs.Num(), GXGearCCBridge, GXGearCCPlaceholder,
			       GXGearCCHatchFall, GXGearCCHatchFall == 0 ? TEXT("鎖の筒") : TEXT("自由落下（筒を撤去）"));''', name="e7")
s = rep(s, '''		if (H.Key == TEXT("PH_RELIC")) { continue; }
		const float D = float(FVector::Dist(CamLoc, H.PosUE));''', '''		if (H.Key == TEXT("PH_RELIC")) { continue; }
		if (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE"))) { continue; }   // 🔴 段 3: 筒を撤去 = 札も出さない
		const float D = float(FVector::Dist(CamLoc, H.PosUE));''', name="e8")
wr(P, s, crlf)

# ================================================================ Movement
s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, '''	int32 DropEdgeHoldTicks = 0;   // 🔴 C-2P: 落とし口の縁で高さを保った刻みの数（証人 = [CC-DROP] の行）
''', '''	int32 DropEdgeHoldTicks = 0;   // 🔴 C-2P: 落とし口の縁で高さを保った刻みの数（証人 = [CC-DROP] の行）
	// 🔴 C-4H 段 3: 降下の記録（[CC-FALL] の元 = 機体が出す）。落ち始め / 落ちている間の壁 / 着地
	int32 FallStarts = 0;
	FVector FallStartPosCm = FVector::ZeroVector, FallStartVelCm = FVector::ZeroVector;   // 落ち始めの位置・水平の速度（UE）
	float FallStartYawDeg = 0.f;
	int32 FallWallHits = 0;        // 落ちている間に壁へ当たった回数
	FString FallWallWhat;          // 落ちている間に最初に当たった物（類のタグ）
	FVector LandPosCm = FVector::ZeroVector, LandVelCm = FVector::ZeroVector;   // 着地の刻みの位置・速度（縦 = 着く前の落ちる速さ）
	static int32 AirRule();        // xgear.CCAirRule（0 = 宙でも地上の式 / 1 = 自由落下 = 宙では推さない・曲がらない・ブーストしない）
	void BeginFall(const FVector& Cur, float YawDeg);
''', name="mh")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''static float GXGearCCFallMin = 1.0f;''', '''static float GXGearCCFallMin = 1.0f;
// 🔴 C-4H 段 3（Ric 2026-11-17・自由落下）: 宙の決まり。0 = 今の作り（宙でも地上の式 = 推す・曲がる・ブースト）/ 1 = 自由落下（宙では推さない・曲がらない・ブーストしない。
//    縁を越えたときの水平の速さのまま落ちる・向きの回りは 0.15 秒で止まる）。🔴 測る版 = 既定 0（入り方の行列で決める）
static int32 GXGearCCAirRule = 0;
static FAutoConsoleVariableRef CVarXGearCCAirRule(TEXT("xgear.CCAirRule"), GXGearCCAirRule,
	TEXT("CC 宙の決まり（C-4H 段 3）: 0 = 宙でも地上の式 / 1 = 自由落下（宙では推さない・曲がらない・ブーストしない = 縁を越えたときの水平の速さのまま）"));''', name="m0")
s = rep(s, '''bool UXGearCCMovement::GroundFollowOn() { return GXGearCCGroundFollow != 0; }''', '''bool UXGearCCMovement::GroundFollowOn() { return GXGearCCGroundFollow != 0; }
int32 UXGearCCMovement::AirRule() { return GXGearCCAirRule; }
void UXGearCCMovement::BeginFall(const FVector& Cur, float YawDeg)
{
	if (bDropping) { return; }
	bDropping = true;
	DropStartZCm = Cur.Z;
	DropT = 0.f;
	++FallStarts;
	FallStartPosCm = Cur;
	FallStartVelCm = FVector(Velocity.X, Velocity.Y, 0.f);
	FallStartYawDeg = YawDeg;
	FallWallHits = 0;
	FallWallWhat.Reset();
}
static FString CCHitWhat(const FHitResult& Hit)
{
	if (const AActor* HA = Hit.GetActor())
	{
		for (const FName& TagN : HA->Tags)
		{
			const FString TS = TagN.ToString();
			if (TS.StartsWith(TEXT("CCK_CLS_")) || TS.StartsWith(TEXT("CCK_AKEY_")) || TS.StartsWith(TEXT("CCK_FENCE")) || TS == TEXT("CC_FENCE")) { return TS; }
		}
		return HA->GetName();
	}
	return TEXT("?");
}''', name="m1")
# 地上の式を「宙ではない」間だけ回す
i0 = s.index("\t// ---- 前後 ----\n\tfloat VF = FVector::DotProduct(Velocity, Fwd) / M2Cm;")
i1 = s.index("\tSideSpeedMps = VR;\n", i0) + len("\tSideSpeedMps = VR;\n")
block = s[i0:i1]
assert block.count("\tconst FRotator NewRot(0.f, Rot.Yaw + YawRateDeg * Dt, 0.f);\n") == 1
block = block.replace("\tconst FRotator NewRot(0.f, Rot.Yaw + YawRateDeg * Dt, 0.f);\n", "\tNewRot = FRotator(0.f, Rot.Yaw + YawRateDeg * Dt, 0.f);\n")
block = "".join(("\t" + ln) if ln.strip() else ln for ln in block.splitlines(True))
new = ('''	// 🔴 C-4H 段 3: 自由落下（xgear.CCAirRule 1）の宙 = 推さない・曲がらない・ブーストしない。水平の速度は縁を越えたときのまま
	const bool bAir = bDropping && GXGearCCAirRule == 1;
	FRotator NewRot(0.f, Rot.Yaw, 0.f);
	if (bAir)
	{
		bBoosting = false;
		YawRateDeg *= FMath::Exp(-Dt / 0.15f);
		NewRot = FRotator(0.f, Rot.Yaw + YawRateDeg * Dt, 0.f);
		Velocity.Z = 0.f;
		FwdSpeedMps = FVector::DotProduct(Velocity, Fwd) / M2Cm;
		SideSpeedMps = FVector::DotProduct(Velocity, Right) / M2Cm;
	}
	else
	{
''' + block + '''	}
''')
s = s[:i0] + new + s[i1:]
s = rep(s, '''if (!bDropping) { bDropping = true; DropStartZCm = Cur.Z; DropT = 0.f; }''', '''BeginFall(Cur, Rot.Yaw);''', n=2, name="m2")
s = rep(s, '''				if (bDropping)
				{
					bDropping = false;
					++DropCount;''', '''				if (bDropping)
				{
					LandPosCm = Cur;                                              // 🔴 段 3: 着地の記録（縦 = 着く前の落ちる速さ）
					LandVelCm = FVector(Velocity.X, Velocity.Y, FallVz);
					bDropping = false;
					++DropCount;''', name="m3")
s = rep(s, '''			++WallHits;
			if (bEdge) { ++EdgeHits; }''', '''			++WallHits;
			if (bEdge) { ++EdgeHits; }
			if (bDropping)
			{
				++FallWallHits;                                            // 🔴 段 3: 落ちている間の壁（落とし口の向こうの縁・結晶・遮蔽）
				if (FallWallWhat.IsEmpty()) { FallWallWhat = CCHitWhat(Hit); }
			}''', name="m4")
wr(P, s, crlf)

# ================================================================ Pawn
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	void TickSlopeStats(float Dt);''', '''	void TickSlopeStats(float Dt);
	void TickFallLog(float Dt);       // 🔴 C-4H 段 3: 降下の行（[CC-FALL]）。どの機体も出す（リグ・確認部屋）''', name="ph")
s = rep(s, '''	bool bSlopeStatsOn = false;''', '''	// 🔴 C-4H 段 3: 降下の行の状態（リグが読む = 公開）
	int32 FallStartsSeen = 0, FallLandsSeen = 0, FallHatchIdx = -1, FallPostWall0 = 0;
	float FallPostT = -1.f;
	FVector2D FallPostXY = FVector2D::ZeroVector;
	FString LastFallVerdict;          // 直近の着地の判定
	bool bSlopeStatsOn = false;''', name="ph2")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''	TickSlopeStats(DeltaSeconds);''', '''	TickSlopeStats(DeltaSeconds);
	TickFallLog(DeltaSeconds);''', name="p1")
s = rep(s, '''void AXGearCCPawn::TickSlopeStats(float Dt)
{''', '''void AXGearCCPawn::TickFallLog(float Dt)
{
	// 🔴 C-4H 段 3（Ric 2026-11-17 = 筒の撤去・自由落下）: 降下ごとに 3 行。数は動きの記録（UXGearCCMovement::BeginFall・着地）から写すだけ
	if (!Move) { return; }
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	if (Move->FallStarts != FallStartsSeen)
	{
		FallStartsSeen = Move->FallStarts;
		const FVector2D S = AXGearCCGameMode::WorldToMap(Move->FallStartPosCm);
		const FVector2D V(Move->FallStartVelCm.X / M2Cm, -Move->FallStartVelCm.Y / M2Cm);
		FallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 落ち始め %s ｜ 位置 (%.2f, %.2f) 高さ %.2fm・r %.1fm ｜ 水平の速さ %.2f m/s（進む向き %.0f°・機首 %.0f°）｜ 落とし口 %s ｜ xgear.CCHatchFall %d・xgear.CCAirRule %d"),
		       *GetName(), S.X, S.Y, Move->FallStartPosCm.Z / M2Cm, S.Size(), V.Size(), FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)),
		       FRotator::NormalizeAxis(-Move->FallStartYawDeg), FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("🔴 落とし口の外"),
		       XGearCCExt::HatchFall(), UXGearCCMovement::AirRule());
	}
	if (Move->DropCount != FallLandsSeen)
	{
		FallLandsSeen = Move->DropCount;
		const FVector2D S = AXGearCCGameMode::WorldToMap(Move->FallStartPosCm);
		const FVector2D L = AXGearCCGameMode::WorldToMap(Move->LandPosCm);
		const float VH0 = FVector2D(Move->FallStartVelCm.X, Move->FallStartVelCm.Y).Size() / M2Cm;
		const float VH1 = FVector2D(Move->LandVelCm.X, Move->LandVelCm.Y).Size() / M2Cm;
		// 着地の床 = 真下の線が当たった物の類・高さ
		FString FloorWhat = TEXT("（当たらない）");
		float FloorZM = -1e4f;
		{
			FHitResult H;
			FCollisionQueryParams Pq(SCENE_QUERY_STAT(XGearCCFallFloor), false, this);
			const FVector A = Move->LandPosCm + FVector(0.f, 0.f, 200.f), B = Move->LandPosCm - FVector(0.f, 0.f, 3000.f);
			if (GetWorld()->LineTraceSingleByChannel(H, A, B, ECC_Visibility, Pq))
			{
				FloorZM = float(H.ImpactPoint.Z) / M2Cm;
				FloorWhat = TEXT("?");
				if (const AActor* HA = H.GetActor())
				{
					FloorWhat = HA->GetName();
					for (const FName& TagN : HA->Tags) { const FString TS = TagN.ToString(); if (TS.StartsWith(TEXT("CCK_CLS_")) || TS.StartsWith(TEXT("CCK_AKEY_"))) { FloorWhat = TS; break; } }
				}
			}
		}
		FVector2D HC = FVector2D::ZeroVector; float HZTop = 0.f, HZFloor = 0.f, HSize = 0.f;
		const bool bHatch = (FallHatchIdx >= 0) && XGearCCExt::GetHatch(FallHatchIdx, HC, HZTop, HZFloor, HSize);
		const float ZoneR = GM ? GM->ZoneRM : 0.f;
		const float R = L.Size();
		const bool bInZone = (ZoneR > 0.f) && (R + 0.5f * HullLenM <= ZoneR);
		const bool bFloorOk = bHatch && FMath::Abs(FloorZM - HZFloor) <= 0.5f && !FloorWhat.Contains(TEXT("COVER"));
		LastFallVerdict = !bHatch ? TEXT("🔴 落とし口の外から落ちた") : ((bInZone && bFloorOk) ? TEXT("✅ 内部の床") : TEXT("🔴 内部の床の外"));
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地 %s ｜ 落差 %.1fm・%.2f 秒 ｜ 着地 (%.2f, %.2f) r %.1fm（内部の半径 %.0f・機体の半長 %.1f）・床の高さ %.2fm（内部の床 %.2f）・床 %s ｜ 落とし口から水平に %.1fm ｜ 縦の速さ %.1f m/s・水平の速さ %.1f → %.1f m/s ｜ 落ちている間の壁 %d 回（%s）｜ %s"),
		       *GetName(), Move->LastDropM, Move->LastDropSec, L.X, L.Y, R, ZoneR, 0.5f * HullLenM, FloorZM, bHatch ? HZFloor : 0.f, *FloorWhat,
		       FVector2D::Distance(S, L), -Move->LandVelCm.Z / M2Cm, VH0, VH1, Move->FallWallHits, Move->FallWallWhat.IsEmpty() ? TEXT("無し") : *Move->FallWallWhat, *LastFallVerdict);
		FallPostT = 1.0f;
		FallPostXY = MapXY();
		FallPostWall0 = Move->WallHits;
	}
	if (FallPostT > 0.f)
	{
		FallPostT -= Dt;
		if (FallPostT <= 0.f)
		{
			const float Moved = FVector2D::Distance(MapXY(), FallPostXY);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地の 1 秒後 %s ｜ 速さ %.1f m/s・動いた %.1fm・その間の壁 %d 回 ｜ %s"),
			       *GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, Moved >= 1.0f ? TEXT("✅ 動けている") : TEXT("🔴 動けていない（挟まり?）"));
		}
	}
}

void AXGearCCPawn::TickSlopeStats(float Dt)
{''', name="p2")
if '#include "XGearCCExt.h"' not in s:
    s = rep(s, '#include "XGearCCPawn.h"\n', '#include "XGearCCPawn.h"\n#include "XGearCCExt.h"\n', name="p3")
wr(P, s, crlf)

# ================================================================ GameMode
s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	// ---- エイムのリグ（段 14）----
	void TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);''', '''	// ---- 🔴 C-4H 段 3: 落とし口の入り方の行列（段 17・盤面 B・xgear.CCRig 17）----
	void TickHatchRig(float Dt, AXGearCCPawn* P);
	struct FHatchTrial
	{
		FString Name;
		FVector2D Start = FVector2D::ZeroVector;
		float StartYaw = 0.f, StartZ = 0.f, VTgt = 99.f;
		TArray<FVector2D> Way;
		bool bBoost = false, bExpectDrop = true;
		int32 Hatch = -1;
	};
	TArray<FHatchTrial> HatchTrials;
	int32 HatchTi = 0, HatchWay = 0, HatchPhase = 0, HatchDrop0 = 0, HatchFall0 = 0, HatchWall0 = 0, HatchOk = 0, HatchNg = 0, HatchBridge0 = -1;
	float HatchT = 0.f, HatchVMax = 0.f, HatchVLip = 0.f;
	FString HatchBad;
	// ---- エイムのリグ（段 14）----
	void TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);''', name="g0")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''float AXGearCCGameMode::FreeLookSens() const { return (FreeLookNums() == 1) ? AimSensDeg() : FreeLookSet().SensDeg * AimSensSteps[AimSensStep()]; }''',
        '''float AXGearCCGameMode::FreeLookSens() const { return (FreeLookNums() == 1) ? AimSensDeg() : PlayerDefaults::FreeLookSensDeg * AimSensSteps[AimSensStep()]; }   // 🔴 段 3: 自由アングルの感度 = プレイヤーの設定''', name="c0")
s = rep(s, '''			GXGearCCHand = (AimFlickPass == 1) ? 3 : AimSaved[2];   // 1 本目 = 既定（挙動 2）/ 2 本目 = 挙動 3（Ric が照準へ舵と乗った組）''',
        '''			GXGearCCHand = (AimFlickPass == 1) ? ((HandDefault == 3) ? 2 : 3) : AimSaved[2];   // 1 本目 = 既定の組 / 2 本目 = 比べる組（🔴 段 3: 既定が 3 になった = 2 本目は 2）''', name="c1")
s = rep(s, '''	case 14:  // 🔴 C-4H: エイム（合成のマウス入力を PlayerController の入力の口へ）
		TickAimRig(Dt, P, S0);
		break;''', '''	case 14:  // 🔴 C-4H: エイム（合成のマウス入力を PlayerController の入力の口へ）
		TickAimRig(Dt, P, S0);
		break;

	case 17:  // 🔴 C-4H 段 3: 落とし口の入り方の行列（盤面 B）
		TickHatchRig(Dt, P);
		break;''', name="c2")
HR = io.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "p31_hatchrig.cpp.txt"), encoding="utf-8").read()
s = rep(s, "void AXGearCCGameMode::TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n",
        HR + "void AXGearCCGameMode::TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n", name="c3")
if '#include "XGearCCExt.h"' not in s:
    raise SystemExit("GameMode does not include XGearCCExt.h")
wr(P, s, crlf)
print("ok")
