# -*- coding: utf-8 -*-
"""完成フェーズ 段 2 の薄い通し（tools/look/cc_final/s2_plan.md §0）:
   A-1 機体のチーム・ロール・鍵を複製（届いたら役割・形・色を当て直す）
   A-3 網の役（Local / ServerRemote / ClientOwn / ClientProxy）・APawn の動きの複製を切る（自前の姿 NetState を 30 /s）・入ってきた持ち主の機体を置く
   A-7 入力 = 刻みごとに 1 つ + 番号・丸めた値で手元も踏む
   B-1 入力の口 ServerMove（Unreliable・新しい分 + 前の 2 つ）→ サーバーは機体ごとの列（溜め 4・上限 12）から 1 刻みに 1 つ
   B-2 姿を配る（番号 Seq・くり返し Rep・位置・向き・速度・ブースト・落下の旗）
   B-3 自機の予測と照合（番号で控えと比べる・5 cm / 0.5° を越えたら戻して残りの入力を踏み直す・見えは 0.1 秒で寄せる）
   B-4 他機の補間（100 ms 遅らせる・届かない間は 0.25 秒まで速度で先へ）
   計器 [CC-NET]（5 秒ごと・累計）・食い違いの証人 [CC-PARITY]
   🔴 スタンドアロンとリッスンの親の自機は Local = 入力を丸めない・口を通さない = 今のゲートがそのまま T1。"""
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


# ══════════════ 運動 ══════════════
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("#include \"XGearCCMovement.generated.h\"\n", "#include \"XGearCCMovement.generated.h\"\n\nstruct FXGearCCNetState;\n"),
    ("	static FCCInput ScriptInput(int64 RelStep);\n",
     "	static FCCInput ScriptInput(int64 RelStep);\n"
     "\n"
     "	// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網の役。Local = スタンドアロン・親の自機・仮配置・リグ（今までどおり）════\n"
     "	enum class ECCNetMode : uint8 { Local, ServerRemote, ClientOwn, ClientProxy };\n"
     "	ECCNetMode NetMode = ECCNetMode::Local;   // 機体が毎フレーム決める（ServerRemote = サーバーの、遠くの持ち主の機体 / ClientOwn = 予測 / ClientProxy = 刻まない）\n"
     "	static FCCInput Quantized(const FCCInput& In);   // 網で送る形に丸めた入力（手元の予測もこの値で踏む = 丸める前で踏むと照合がずれる）\n"
     "	// --- クライアントの自機（予測）---\n"
     "	struct FCCSaved { uint32 Seq = 0; FCCInput In; FCCMoveState After; };\n"
     "	TArray<FCCSaved> History;      // 番号ごとの入力と、踏んだ後の状態（3 秒分）\n"
     "	TArray<FCCInput> Outbox;       // まだ送っていない入力（機体が口へ流す）\n"
     "	uint32 InSeq = 0;\n"
     "	bool Reconcile(const FXGearCCNetState& S, float& OutErrCm, float& OutShiftCm, int32& OutReplayed);   // true = 戻した\n"
     "	void SnapToNet(const FXGearCCNetState& S);   // 正解へ跳ぶ（控えを捨てる）\n"
     "	void ResetNet();\n"
     "	// --- サーバーの、遠くの持ち主の機体 ---\n"
     "	TArray<FCCInput> InQueue;      // 届いた入力の列（1 刻みに 1 つ使う）\n"
     "	FCCInput LastIn;\n"
     "	uint32 AckSeq = 0, LastQueuedSeq = 0;\n"
     "	int32 RepSince = 0;            // 最後に本物の入力を使ってから、くり返した刻み\n"
     "	bool bRebuffer = true;         // 列が空になった → 溜め直す（溜めの数に届くまで前の入力をくり返す）\n"
     "	uint8 PlaceSerial = 0;         // 置き直しのたびに進む（StopNow）\n"
     "	void QueueServerInput(const FCCInput& In);\n"
     "	// --- 計器（[CC-NET]・累計）---\n"
     "	int64 NetUsed = 0, NetStarve = 0, NetDropOver = 0, NetRebuffers = 0, NetDup = 0;\n"
     "	int64 NetAcks = 0, NetAckMiss = 0, NetCorr = 0, NetCorrBig = 0, NetReplayed = 0, NetOwnSteps = 0;\n"
     "	double NetCorrSumCm = 0.0;\n"
     "	float NetCorrMaxCm = 0.f, NetErrMaxCm = 0.f;\n"),
    ("	void StepOnce(float Dt);       // 1 刻みぶん進める（TickComponent が長いフレームを割って呼ぶ）\n",
     "	void StepOnce(float Dt);       // 1 刻みぶん進める（TickComponent が長いフレームを割って呼ぶ）\n"
     "	void ConsumeServerInput();     // 🔴 段 2: サーバーが 1 刻みに入力を 1 つだけ使う\n"),
])

NET_CPP = r'''
// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網の役・入力の列・予測と照合 ════
namespace
{
	constexpr int32 CCNetBufTarget = 4;    // サーバーの溜め（刻み = 33 ms）。入力は 2 つずつ 60 包み /s で届く = 包みの揺れ 1 つぶんを吸う
	constexpr int32 CCNetQueueMax = 12;    // これを越えたら古い方から捨てて追い付く（0.1 秒）
	constexpr int32 CCNetRepeatMax = 30;   // 来ない間、最後の入力をくり返す上限（0.25 秒）。その後は入力なし
	constexpr int32 CCNetHistoryMax = 360; // 控え 3 秒分

	void CCApplyNet(UXGearCCMovement::FCCMoveState& B, const FXGearCCNetState& S)
	{
		B.Pos = S.Pos;
		B.RelRot = FRotator(0.f, S.Yaw, 0.f);
		B.Quat = B.RelRot.Quaternion();
		B.Vel = S.Vel;
		B.YawRateDeg = S.YawRate;
		B.EnvMps = S.EnvMps;
		B.BoostMeter = S.BoostMeter;
		B.BoostIdleT = S.BoostIdleT;
		B.FallVz = S.FallVz;
		B.DropT = S.DropT;
		B.bBoosting = (S.Flags & 1) != 0;
		B.bBoostLock = (S.Flags & 2) != 0;
		B.bDropping = (S.Flags & 4) != 0;
		B.bFallSupported = (S.Flags & 8) != 0;
		B.bFallTipping = (S.Flags & 16) != 0;
		B.bWedgeSlide = (S.Flags & 32) != 0;
	}
}

UXGearCCMovement::FCCInput UXGearCCMovement::Quantized(const FCCInput& In)
{
	FCCInput Q = In;
	Q.Throttle = float(FMath::RoundToInt(FMath::Clamp(In.Throttle, -1.f, 1.f) * 127.f)) / 127.f;
	Q.Steer = float(FMath::RoundToInt(FMath::Clamp(In.Steer, -1.f, 1.f) * 127.f)) / 127.f;
	Q.AimWorldYawDeg = float(FMath::RoundToInt(FRotator::ClampAxis(In.AimWorldYawDeg) / 360.f * 65536.f) & 0xFFFF) * (360.f / 65536.f);
	Q.AimSteerFullDeg = float(FMath::Clamp(FMath::RoundToInt(In.AimSteerFullDeg * 2.f), 0, 255)) * 0.5f;
	return Q;
}

void UXGearCCMovement::ResetNet()
{
	History.Reset();
	Outbox.Reset();
	InQueue.Reset();
	InSeq = 0; AckSeq = 0; LastQueuedSeq = 0; RepSince = 0;
	bRebuffer = true;
	LastIn = FCCInput();
}

void UXGearCCMovement::QueueServerInput(const FCCInput& In)
{
	if (In.Seq <= LastQueuedSeq) { ++NetDup; return; }   // 重ねて送られた分（欠けの補い）
	LastQueuedSeq = In.Seq;
	InQueue.Add(In);
	if (InQueue.Num() > CCNetQueueMax)
	{
		const int32 N = InQueue.Num() - CCNetQueueMax;
		InQueue.RemoveAt(0, N);
		NetDropOver += N;
	}
}

void UXGearCCMovement::ConsumeServerInput()
{
	if (bRebuffer && InQueue.Num() >= CCNetBufTarget) { bRebuffer = false; }
	if (!bRebuffer && InQueue.Num() > 0)
	{
		const FCCInput In = InQueue[0];
		InQueue.RemoveAt(0);
		ApplyInput(In);
		LastIn = In;
		AckSeq = In.Seq;
		RepSince = 0;
		++NetUsed;
		return;
	}
	// 入力が無い刻み: 最後の入力をくり返す（上限まで）→ 入力なし
	if (!bRebuffer && AckSeq > 0) { bRebuffer = true; ++NetRebuffers; }
	ApplyInput((RepSince < CCNetRepeatMax) ? LastIn : FCCInput());
	if (RepSince < 255) { ++RepSince; }
	if (AckSeq > 0) { ++NetStarve; }
}

void UXGearCCMovement::SnapToNet(const FXGearCCNetState& S)
{
	FCCMoveState B;
	CaptureState(B);
	CCApplyNet(B, S);
	RestoreState(B);
	History.Reset();
	SimAccum = 0.f;
	bSimPrevValid = false;
}

bool UXGearCCMovement::Reconcile(const FXGearCCNetState& S, float& OutErrCm, float& OutShiftCm, int32& OutReplayed)
{
	OutErrCm = 0.f; OutShiftCm = 0.f; OutReplayed = 0;
	if (!UpdatedComponent || S.Seq == 0) { return false; }   // サーバーがまだ 1 つも使っていない
	int32 Idx = INDEX_NONE;
	for (int32 i = 0; i < History.Num(); ++i) { if (History[i].Seq == S.Seq) { Idx = i; break; } }
	if (Idx == INDEX_NONE) { ++NetAckMiss; return false; }
	++NetAcks;
	const FCCMoveState Mine = History[Idx].After;
	const float PosErr = float(FVector::Dist(Mine.Pos, S.Pos));
	const float YawErr = FMath::Abs(FMath::FindDeltaAngleDegrees(float(Mine.Quat.Rotator().Yaw), S.Yaw));
	OutErrCm = PosErr;
	NetErrMaxCm = FMath::Max(NetErrMaxCm, PosErr);
	if (S.Rep == 0 && PosErr <= 5.f && YawErr <= 0.5f)
	{
		if (Idx > 0) { History.RemoveAt(0, Idx); }   // 照合した番号は先頭に残す（同じ番号でくり返しが進んだ姿が来たときに比べる）
		return false;
	}
	// 戻す: 番号のときの控えに正解を上書き → 置く → 残りの入力を踏み直す
	const FVector Before = UpdatedComponent->GetComponentLocation();
	const FCCInput Keep = MakeInput();
	TArray<FCCSaved> Rest;
	for (int32 i = Idx + 1; i < History.Num(); ++i) { Rest.Add(History[i]); }
	FCCSaved Base = History[Idx];
	CCApplyNet(Base.After, S);
	History.Reset();
	History.Add(Base);
	RestoreState(Base.After);
	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	for (const FCCSaved& R : Rest)
	{
		ApplyInput(R.In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		bSimPrevValid = true;
		StepOnce(Dt);
		++SimSteps;
		FCCSaved& H = History.AddDefaulted_GetRef();
		H.Seq = R.Seq; H.In = R.In;
		CaptureState(H.After);
	}
	ApplyInput(Keep);
	OutReplayed = Rest.Num();
	OutShiftCm = float(FVector::Dist(Before, UpdatedComponent->GetComponentLocation()));
	++NetCorr;
	NetCorrSumCm += OutShiftCm;
	NetCorrMaxCm = FMath::Max(NetCorrMaxCm, OutShiftCm);
	if (OutShiftCm > 30.f) { ++NetCorrBig; }
	NetReplayed += Rest.Num();
	return true;
}
'''

fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("#include \"XGearCCSimStat.h\"   // 🔴 完成フェーズ 段 1: 刻みの計器（時刻を読むのは向こうだけ）\n",
     "#include \"XGearCCSimStat.h\"   // 🔴 完成フェーズ 段 1: 刻みの計器（時刻を読むのは向こうだけ）\n#include \"XGearCCNet.h\"       // 🔴 段 2: 網で配る姿\n"),
    ("	Velocity = FVector::ZeroVector;\n	SimAccum = 0.f;            // 🔴 置き直し = 余りと補間を捨てる（前の位置から滑って見えない）\n",
     "	Velocity = FVector::ZeroVector;\n	++PlaceSerial;             // 🔴 段 2: 置き直しの番号（クライアントは控えを捨てて正解へ跳ぶ）\n	SimAccum = 0.f;            // 🔴 置き直し = 余りと補間を捨てる（前の位置から滑って見えない）\n"),
    ("		FixedDt = 1.f / Hz;\n		if (const int32 TestN = XGearCCSimStat::StateTestSteps())",
     "		FixedDt = 1.f / Hz;\n"
     "		if (NetMode == ECCNetMode::ClientProxy) { SimAccum = 0.f; bSimPrevValid = false; return; }   // 🔴 段 2: クライアントの他機は刻まない（機体が届いた姿を置く）\n"
     "		if (const int32 TestN = XGearCCSimStat::StateTestSteps())"),
    ("			if (bScript) { ApplyInput(ScriptInput(SimSteps - ScriptStep0)); }   // 🔴 台本（既定 切）= 入力は刻みの番号だけで決まる\n",
     "			FCCInput NetIn;\n"
     "			if (NetMode == ECCNetMode::ClientOwn)\n"
     "			{\n"
     "				// 🔴 段 2: 自機の予測 = 刻みごとに入力を 1 つ（番号つき・丸めた値）→ 手元で踏む → 控える → 送る\n"
     "				NetIn = Quantized(bScript ? ScriptInput(SimSteps - ScriptStep0) : MakeInput());\n"
     "				NetIn.Seq = ++InSeq;\n"
     "				ApplyInput(NetIn);\n"
     "				Outbox.Add(NetIn);\n"
     "			}\n"
     "			else if (NetMode == ECCNetMode::ServerRemote) { ConsumeServerInput(); }\n"
     "			else if (bScript) { ApplyInput(ScriptInput(SimSteps - ScriptStep0)); }   // 🔴 台本（既定 切）= 入力は刻みの番号だけで決まる\n"),
    ("			++SimSteps;\n			if (bScript)\n			{\n				const int64 Rel = SimSteps - ScriptStep0;\n",
     "			++SimSteps;\n"
     "			if (NetMode == ECCNetMode::ClientOwn)\n"
     "			{\n"
     "				FCCSaved& H = History.AddDefaulted_GetRef();\n"
     "				H.Seq = NetIn.Seq; H.In = NetIn;\n"
     "				CaptureState(H.After);\n"
     "				if (History.Num() > CCNetHistoryMax) { History.RemoveAt(0, History.Num() - CCNetHistoryMax); }\n"
     "				++NetOwnSteps;\n"
     "			}\n"
     "			if (bScript)\n			{\n				const int64 Rel = SimSteps - ScriptStep0;\n"),
    ("\nvoid UXGearCCMovement::StepOnce(float Dt)\n{\n", NET_CPP + "\nvoid UXGearCCMovement::StepOnce(float Dt)\n{\n"),
])

# ══════════════ 機体 ══════════════
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("#include \"XGearLATrail.h\"\n", "#include \"XGearLATrail.h\"\n#include \"XGearCCNet.h\"            // 🔴 完成フェーズ 段 2: 網で配る構造体\n"),
    ("	virtual UPawnMovementComponent* GetMovementComponent() const override;\n",
     "	virtual UPawnMovementComponent* GetMovementComponent() const override;\n"
     "	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;\n"
     "\n"
     "	// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網 ════\n"
     "	UPROPERTY(ReplicatedUsing = OnRep_Config) uint8 ConfigSerial = 0;   // Configure のたびに進む（クライアントは 1 以上を待ってから予測を始める）\n"
     "	UPROPERTY(ReplicatedUsing = OnRep_NetState) FXGearCCNetState NetState;   // サーバーが毎フレーム書く・30 /s で配る\n"
     "	UFUNCTION() void OnRep_Config();\n"
     "	UFUNCTION() void OnRep_NetState();\n"
     "	UFUNCTION(Server, Unreliable) void ServerMove(const TArray<FXGearCCNetInput>& Ins);   // 確かめ = data/cc_net_registry.json\n"
     "	bool bSpawnPlaced = false;        // 規則の側が出撃点へ置いた（入ってきた持ち主の機体を 1 回だけ置く）\n"
     "	bool bNetReady = false;           // クライアントの自機: 設定と盤面の見えと最初の姿が届いた = 予測を始めた\n"
     "	void TickNet(float Dt);\n"
     "	struct FCCSnap { double RecvT = 0.0; FVector Pos = FVector::ZeroVector; float Yaw = 0.f; FVector Vel = FVector::ZeroVector; };\n"
     "	TArray<FCCSnap> Snaps;            // 届いた姿（他機の補間）\n"
     "	TArray<FXGearCCNetInput> SentTail;\n"
     "	bool bNetStateSeen = false, bViewReady = false, bNetScriptOn = false, bParityDone = false;\n"
     "	uint8 SeenPlaceSerial = 0;\n"
     "	float SendWait = 0.f, NetLogT = 0.f, NetAge = 0.f;\n"
     "	int64 NetPackets = 0, NetInputsSent = 0, NetSnapsRecv = 0, NetHardSnaps = 0, NetPacketsRecv = 0;\n"
     "	FVector VisOffset = FVector::ZeroVector;   // 戻したときの見えの段差（0.1 秒で寄せる）\n"
     "	void LogParity(const TCHAR* Side);\n"),
    ("	int32 Team = 0;                 // 0 = A / 1 = B\n	int32 RoleIdx = 0;              // XGearCC::Roles の添字\n	FString GearKey;                // 取込の鍵（例 CC_ASSAULT_01）。空 = 役割の名前から決める\n",
     "	UPROPERTY(ReplicatedUsing = OnRep_Config) int32 Team = 0;                 // 0 = A / 1 = B\n"
     "	UPROPERTY(ReplicatedUsing = OnRep_Config) int32 RoleIdx = 0;              // XGearCC::Roles の添字\n"
     "	UPROPERTY(ReplicatedUsing = OnRep_Config) FString GearKey;                // 取込の鍵（例 CC_ASSAULT_01）。空 = 役割の名前から決める\n"),
])

PAWN_NET = r'''
// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網 ════
void AXGearCCPawn::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCPawn, Team);
	DOREPLIFETIME(AXGearCCPawn, RoleIdx);
	DOREPLIFETIME(AXGearCCPawn, GearKey);
	DOREPLIFETIME(AXGearCCPawn, ConfigSerial);
	DOREPLIFETIME(AXGearCCPawn, NetState);
}

namespace
{
	FXGearCCNetInput CCToNet(const UXGearCCMovement::FCCInput& In)
	{
		FXGearCCNetInput N;
		N.Seq = In.Seq;
		N.Throttle = int8(FMath::RoundToInt(FMath::Clamp(In.Throttle, -1.f, 1.f) * 127.f));
		N.Steer = int8(FMath::RoundToInt(FMath::Clamp(In.Steer, -1.f, 1.f) * 127.f));
		N.Bits = (In.bBrake ? 1 : 0) | (In.bBoost ? 2 : 0) | (In.bHeadingLock ? 4 : 0) | (In.bAimSteer ? 8 : 0);
		N.AimYaw = uint16(FMath::RoundToInt(FRotator::ClampAxis(In.AimWorldYawDeg) / 360.f * 65536.f) & 0xFFFF);
		N.AimFull = uint8(FMath::Clamp(FMath::RoundToInt(In.AimSteerFullDeg * 2.f), 0, 255));
		return N;
	}
	UXGearCCMovement::FCCInput CCFromNet(const FXGearCCNetInput& N)
	{
		UXGearCCMovement::FCCInput In;
		In.Seq = N.Seq;
		In.Throttle = float(N.Throttle) / 127.f;
		In.Steer = float(N.Steer) / 127.f;
		In.bBrake = (N.Bits & 1) != 0;
		In.bBoost = (N.Bits & 2) != 0;
		In.bHeadingLock = (N.Bits & 4) != 0;
		In.bAimSteer = (N.Bits & 8) != 0;
		In.AimWorldYawDeg = float(N.AimYaw) * (360.f / 65536.f);
		In.AimSteerFullDeg = float(N.AimFull) * 0.5f;
		return In;
	}
}

void AXGearCCPawn::OnRep_Config()
{
	ApplyRole(RoleIdx);
	ApplyGear(GearKey, true);
	ApplyTeamLook();
	if (IsLocallyControlled())
	{
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { It->ApplyTeamLook(); }   // 自機のチームが決まった = 全機の相対色を塗り直す
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 設定が届いた %s ｜ チーム %d・役割 %s・鍵 %s・版 %d"), *GetName(), Team, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name, *GearKey, int32(ConfigSerial));
}

void AXGearCCPawn::ServerMove_Implementation(const TArray<FXGearCCNetInput>& Ins)
{
	// 確かめ: 1 包みの入力は 8 つまで・番号は増える方だけ（重なりは捨てる）・値は型で範囲の内（int8・uint16）・1 刻みに使うのは 1 つ（列の上限 12 = 時間の水増しは捨てられる）
	if (!Move || Ins.Num() > 8) { return; }
	++NetPacketsRecv;
	for (const FXGearCCNetInput& N : Ins) { Move->QueueServerInput(CCFromNet(N)); }
}

void AXGearCCPawn::OnRep_NetState()
{
	bNetStateSeen = true;
	++NetSnapsRecv;
	FCCSnap Sn;
	Sn.RecvT = FPlatformTime::Seconds();
	Sn.Pos = NetState.Pos; Sn.Yaw = NetState.Yaw; Sn.Vel = NetState.Vel;
	Snaps.Add(Sn);
	if (Snaps.Num() > 40) { Snaps.RemoveAt(0, Snaps.Num() - 40); }
	if (Move && bNetReady && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn)
	{
		if (NetState.Serial != SeenPlaceSerial)
		{
			SeenPlaceSerial = NetState.Serial;   // サーバーが置き直した = 控えを捨てて跳ぶ
			Move->SnapToNet(NetState);
			VisOffset = FVector::ZeroVector;
			++NetHardSnaps;
			return;
		}
		const FVector Before = Hull->GetComponentLocation();
		float Err = 0.f, Shift = 0.f;
		int32 Replayed = 0;
		if (Move->Reconcile(NetState, Err, Shift, Replayed))
		{
			VisOffset = (Shift < 300.f) ? (VisOffset + Before - Hull->GetComponentLocation()) : FVector::ZeroVector;   // 3 m 超は即座に置く
		}
	}
}

void AXGearCCPawn::LogParity(const TCHAR* Side)
{
	// 🔴 食い違いの証人: 刻みが読むのに状態の構造体に入っていない物（運動の数・箱・cvar）。サーバーとクライアントの行を道具が比べる（tools/net/xgear_net_parity.py）
	static const TCHAR* Names[] = {
		TEXT("xgear.CCSimHz"), TEXT("xgear.CCGrip"), TEXT("xgear.CCRudderLag"), TEXT("xgear.CCRudderKV"), TEXT("xgear.CCRudderVRef"), TEXT("xgear.CCGroundFollow"),
		TEXT("xgear.CCHover"), TEXT("xgear.CCStepMax"), TEXT("xgear.CCFall"), TEXT("xgear.CCFallMin"), TEXT("xgear.CCAirSupport"), TEXT("xgear.CCWedgeSlide"),
		TEXT("xgear.CCTipMps"), TEXT("xgear.CCAirRule"), TEXT("xgear.CCEdgeScrub"), TEXT("xgear.CCEdgeAlign"), TEXT("xgear.CCDropEdgeHold"),
		TEXT("xgear.CCRide"), TEXT("xgear.CCHand"), TEXT("xgear.CCMobK"), TEXT("xgear.CCVMax"), TEXT("xgear.CCAcc"), TEXT("xgear.CCOmega0"), TEXT("xgear.CCBoostInf"),
		TEXT("xgear.CCRoleHullK"), TEXT("xgear.CCAssaultHullK"), TEXT("xgear.CCKitAsset"), TEXT("xgear.CCCoreScale"), TEXT("xgear.CCBridge") };
	FString Cv;
	for (const TCHAR* N : Names)
	{
		const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(N);
		Cv += FString::Printf(TEXT("%s=%s;"), N + 6, V ? *V->GetString() : TEXT("?"));
	}
	const FVector E = Hull->GetUnscaledBoxExtent();
	UE_LOG(LogTemp, Warning, TEXT("[CC-PARITY] %s ｜ %s ｜ 役割 %d ｜ 数 VMax=%.4f;Acc=%.4f;Om=%.4f;Leg=%d;Brk=%.4f;Cst=%.4f;Ovr=%.4f;Rev=%.4f;VRef=%.4f;StopK=%.4f;KV=%.4f;Lag=%.4f;Grip=%.4f;BrkT=%.4f;BVMax=%.4f;BAcc=%.4f;BTurn=%.4f;BSec=%.4f;BReg=%.4f;BDel=%.4f;BMin=%.4f;BInf=%d ｜ 箱 %.3f×%.3f×%.3f（運動 %.3f・%.3f・%.3f）｜ cvar %s"),
	       Side, *GetName(), RoleIdx, Move->VMaxMps, Move->AccMps2, Move->Omega0Deg, Move->bLegacy ? 1 : 0, Move->BrakeAccMps2, Move->CoastAccMps2, Move->OverBleedMps2, Move->RevRatioK,
	       Move->RudderVRefMps, Move->StopK, Move->RudderKVK, Move->RudderLagS, Move->GripK, Move->BrakeTurnK, Move->BoostVMaxMps, Move->BoostAccK, Move->BoostTurnK,
	       Move->BoostSec, Move->BoostRegenSec, Move->BoostRegenDelay, Move->BoostMinStart, Move->bBoostInfinite ? 1 : 0,
	       E.X, E.Y, E.Z, Move->HalfLenCm, Move->HalfWidCm, Move->HalfHeightCm, *Cv);
}

void AXGearCCPawn::TickNet(float Dt)
{
	if (!Move) { return; }
	using EM = UXGearCCMovement::ECCNetMode;
	const ENetMode NM = GetNetMode();
	EM Want = EM::Local;
	if (NM == NM_Client)
	{
		Want = EM::ClientProxy;
		if (IsLocallyControlled())
		{
			if (!bNetReady)
			{
				if (!bViewReady)
				{
					for (TActorIterator<AXGearCCBoardView> It(GetWorld()); It; ++It) { if (It->bSelfInit) { bViewReady = true; } }
				}
				if (bViewReady && ConfigSerial > 0 && bNetStateSeen)
				{
					// 🔴 当たり（盤面の見えの最初の適用）と箱（ロール）が決まってから予測を始める。始まりの姿 = サーバーの姿
					bNetReady = true;
					SeenPlaceSerial = NetState.Serial;
					Move->ResetNet();
					Move->SnapToNet(NetState);
					UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機の予測を始める %s ｜ 順の証人: 盤面の見え 済み・設定の版 %d・最初の姿 済み ｜ 位置 (%.1f, %.1f, %.1f) cm・役割 %s"),
					       *GetName(), int32(ConfigSerial), NetState.Pos.X, NetState.Pos.Y, NetState.Pos.Z, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name);
				}
			}
			if (bNetReady) { Want = EM::ClientOwn; }
		}
	}
	else if (NM != NM_Standalone)
	{
		const APlayerController* PC = Cast<APlayerController>(GetController());
		if (PC && !PC->IsLocalController()) { Want = EM::ServerRemote; }
	}
	if (Move->NetMode != Want)
	{
		if (Want == EM::ServerRemote) { Move->ResetNet(); }
		Move->NetMode = Want;
	}
	NetAge += Dt;
	// ---- サーバー: 姿を書く（複製は 30 /s）----
	if (NM != NM_Client && NM != NM_Standalone)
	{
		NetState.Seq = (Want == EM::ServerRemote) ? Move->AckSeq : 0;
		NetState.Rep = uint8(FMath::Min(Move->RepSince, 255));
		NetState.T = GetWorld()->GetTimeSeconds();
		NetState.Pos = Hull->GetComponentLocation();
		NetState.Yaw = float(Hull->GetComponentRotation().Yaw);
		NetState.Vel = Move->Velocity;
		NetState.YawRate = Move->YawRateDeg;
		NetState.EnvMps = Move->EnvMps;
		NetState.BoostMeter = Move->BoostMeter;
		NetState.BoostIdleT = Move->BoostIdleT;
		NetState.FallVz = Move->FallVzPublic();
		NetState.DropT = Move->DropT;
		NetState.Flags = (Move->bBoosting ? 1 : 0) | (Move->bBoostLock ? 2 : 0) | (Move->bDropping ? 4 : 0) | (Move->bFallSupported ? 8 : 0) | (Move->bFallTipping ? 16 : 0) | (Move->bWedgeSlide ? 32 : 0);
		NetState.Serial = Move->PlaceSerial;
	}
	// ---- クライアントの他機（と、予測を始める前の自機）: 届いた姿を 100 ms 遅らせて置く ----
	if (Want == EM::ClientProxy && Snaps.Num() > 0)
	{
		const double Tr = FPlatformTime::Seconds() - 0.1;
		FVector P = Snaps[0].Pos, V = Snaps[0].Vel;
		float Y = Snaps[0].Yaw;
		const FCCSnap& Last = Snaps.Last();
		if (Tr >= Last.RecvT)
		{
			const float Ex = float(FMath::Min(Tr - Last.RecvT, 0.25));   // 届かない間は 0.25 秒だけ速度で先へ
			P = Last.Pos + Last.Vel * Ex; Y = Last.Yaw; V = Last.Vel;
		}
		else
		{
			for (int32 i = Snaps.Num() - 2; i >= 0; --i)
			{
				if (Snaps[i].RecvT <= Tr)
				{
					const FCCSnap& A = Snaps[i];
					const FCCSnap& B = Snaps[i + 1];
					const float K = float((Tr - A.RecvT) / FMath::Max(B.RecvT - A.RecvT, 1e-4));
					P = FMath::Lerp(A.Pos, B.Pos, K);
					Y = A.Yaw + FMath::FindDeltaAngleDegrees(A.Yaw, B.Yaw) * K;
					V = FMath::Lerp(A.Vel, B.Vel, K);
					break;
				}
			}
		}
		Hull->SetWorldLocationAndRotation(P, FRotator(0.f, Y, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
		Move->Velocity = V;
	}
	// ---- クライアントの自機: 入力を送る（60 包み /s = 新しい分 + 前の 2 つ）----
	if (Want == EM::ClientOwn)
	{
		SendWait += Dt;
		if (Move->Outbox.Num() >= 2 || (Move->Outbox.Num() >= 1 && SendWait >= 1.f / 60.f))
		{
			TArray<FXGearCCNetInput> Pack = SentTail;
			for (const UXGearCCMovement::FCCInput& In : Move->Outbox) { Pack.Add(CCToNet(In)); }
			if (Pack.Num() > 8) { Pack.RemoveAt(0, Pack.Num() - 8); }
			NetInputsSent += Move->Outbox.Num();
			ServerMove(Pack);
			++NetPackets;
			SentTail.Reset();
			for (int32 i = FMath::Max(0, Pack.Num() - 2); i < Pack.Num(); ++i) { SentTail.Add(Pack[i]); }
			Move->Outbox.Reset();
			SendWait = 0.f;
		}
		VisOffset = FMath::VInterpTo(VisOffset, FVector::ZeroVector, Dt, 10.f);   // 0.1 秒で寄せる
		// 台本（xgear.CCScript 1）= 刻みの番号で決まる入力を、予測の道（番号つき・送る）に載せる
		if (!bNetScriptOn && XGearCCSimStat::ScriptMode() != 0 && Move->NetOwnSteps >= 600)
		{
			bNetScriptOn = true;
			Move->bScript = true;
			Move->ScriptStep0 = Move->SimSteps;
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機の台本を始める %s ｜ 予測の刻み %lld から"), *GetName(), Move->NetOwnSteps);
		}
	}
	// ---- 食い違いの証人（1 回）----
	if (!bParityDone && NetAge >= 4.f)
	{
		if (Want == EM::ClientOwn && Move->NetOwnSteps >= 240) { bParityDone = true; LogParity(TEXT("クライアント")); }
		else if (Want == EM::ServerRemote && Move->NetUsed >= 240) { bParityDone = true; LogParity(TEXT("サーバー")); }
	}
	// ---- 計器（5 秒ごと・累計）----
	NetLogT += Dt;
	if (NetLogT >= 5.f)
	{
		NetLogT = 0.f;
		if (Want == EM::ClientOwn)
		{
			int32 NProxy = 0;
			int64 ProxySteps = 0, ProxySnaps = 0;
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (*It != this && It->Move) { ++NProxy; ProxySteps += It->Move->SimSteps; ProxySnaps += It->NetSnapsRecv; }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] 自機 %s ｜ 予測の刻み %lld・送った包み %lld（入力 %lld）・届いた姿 %lld・照合 %lld（番号が控えに無い %lld）｜ 戻し %lld 回（平均 %.2f cm・最大 %.2f cm・30 cm 超 %lld）・踏み直した刻み %lld・跳んだ %lld ｜ 照合の差の最大 %.3f cm ｜ 控え %d ｜ 他機 %d 機の刻み %lld（0 が条件）・届いた姿 %lld"),
			       *GetName(), Move->NetOwnSteps, NetPackets, NetInputsSent, NetSnapsRecv, Move->NetAcks, Move->NetAckMiss,
			       Move->NetCorr, Move->NetCorr > 0 ? Move->NetCorrSumCm / double(Move->NetCorr) : 0.0, Move->NetCorrMaxCm, Move->NetCorrBig, Move->NetReplayed, NetHardSnaps,
			       Move->NetErrMaxCm, Move->History.Num(), NProxy, ProxySteps, ProxySnaps);
		}
		else if (Want == EM::ServerRemote)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET] サーバー %s ｜ 届いた包み %lld・使った入力 %lld・くり返した刻み %lld・溜め直し %lld 回・溢れて捨てた %lld・重なり %lld ｜ 列 %d・最後に使った番号 %u"),
			       *GetName(), NetPacketsRecv, Move->NetUsed, Move->NetStarve, Move->NetRebuffers, Move->NetDropOver, Move->NetDup, Move->InQueue.Num(), Move->AckSeq);
		}
	}
}
'''

fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("#include \"XGearCCMovement.h\"\n", "#include \"XGearCCMovement.h\"\n#include \"XGearCCNet.h\"            // 🔴 完成フェーズ 段 2: 網\n#include \"XGearCCBoardView.h\"      // 予測を始める前に、盤面の見えの最初の適用を待つ\n#include \"XGearCCSimStat.h\"\n#include \"Net/UnrealNetwork.h\"\n"),
    ("	bUseControllerRotationYaw = false;\n	AutoPossessAI = EAutoPossessAI::Disabled;\n}\n",
     "	bUseControllerRotationYaw = false;\n	AutoPossessAI = EAutoPossessAI::Disabled;\n"
     "	// 🔴 完成フェーズ 段 2（監査 D-2）: エンジンの既定の動きの複製は切る = 自前の姿（NetState）を 30 /s で配る。8 機 = 全員に配る\n"
     "	SetReplicatingMovement(false);\n"
     "	SetNetUpdateFrequency(30.f);\n"
     "	bAlwaysRelevant = true;\n"
     "}\n"),
    ("	Team = InTeam;\n	GearKey = InGearKey;\n", "	Team = InTeam;\n	GearKey = InGearKey;\n	if (HasAuthority()) { ++ConfigSerial; }   // 🔴 段 2: 設定の版（クライアントは届いてから予測を始める）\n"),
    ("	XGEAR_GT_SCOPE(\"CCPawn.Tick\");\n	Super::Tick(DeltaSeconds);\n", "	XGEAR_GT_SCOPE(\"CCPawn.Tick\");\n	Super::Tick(DeltaSeconds);\n	TickNet(DeltaSeconds);   // 🔴 段 2: 網の役を決める・他機の姿を置く・入力を送る（スタンドアロンでは何もしない）\n"),
    ("			VisRoot->SetWorldLocationAndRotation(FMath::Lerp(Move->PrevSimPos, CurP, A), FRotator(0.f, Y, 0.f));\n",
     "			VisRoot->SetWorldLocationAndRotation(FMath::Lerp(Move->PrevSimPos, CurP, A) + VisOffset, FRotator(0.f, Y, 0.f));   // VisOffset = 戻したときの段差（段 2・普段は 0）\n"),
    ("	const bool bMe = IsPlayerControlled();\n	if (IsFrozenByShell())\n",
     "	const bool bMe = IsLocallyControlled();   // 🔴 段 2: 手元で操縦している機体だけがキーを読む（サーバーの、遠くの持ち主の機体は届いた入力で動く）\n	if (IsFrozenByShell())\n"),
    ("void AXGearCCPawn::Tick(float DeltaSeconds)\n{\n", PAWN_NET + "\nvoid AXGearCCPawn::Tick(float DeltaSeconds)\n{\n"),
])

# ══════════════ 規則の側: 入ってきた持ち主の機体を置く ══════════════
fix(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("		Me->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));\n		for (const FXGearCCSpawn& S : Brd().Spawns)\n",
     "		Me->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));\n		Me->bSpawnPlaced = true;\n		for (const FXGearCCSpawn& S : Brd().Spawns)\n"),
    ("	XGearCCSimStat::Report(GetWorld());\n",
     "	XGearCCSimStat::Report(GetWorld());\n"
     "	// 🔴 段 2: 後から入ってきた持ち主の機体（描かないサーバーに繋いだクライアント）を出撃点へ置いて設定する（1 回だけ）\n"
     "	for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)\n"
     "	{\n"
     "		AXGearCCPawn* NP = It->IsValid() ? Cast<AXGearCCPawn>((*It)->GetPawn()) : nullptr;\n"
     "		if (NP && !NP->bSpawnPlaced)\n"
     "		{\n"
     "			NP->bSpawnPlaced = true;\n"
     "			const int32 RoleSel = FMath::Clamp(GXGearCCRole < 0 ? 0 : GXGearCCRole, 0, RoleCount() - 1);\n"
     "			NP->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));\n"
     "			for (const FXGearCCSpawn& S : Brd().Spawns)\n"
     "			{\n"
     "				if (S.Team == PlayerTeam) { NP->PlaceAt(S.P, S.YawDeg); break; }\n"
     "			}\n"
     "			NP->FallZM = Brd().FallZM;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 入ってきた持ち主の機体を置いた %s ｜ チーム %d・役割 %s ｜ 位置 (%.1f, %.1f)\"), *NP->GetName(), PlayerTeam, Roles[RoleSel].Name, NP->MapXY().X, NP->MapXY().Y);\n"
     "		}\n"
     "	}\n"),
])

# ══════════════ 台帳 ══════════════
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
have = {r["name"] for r in reg["replicated"]}
for n, note in (("Team", "機体のチーム（届いたら相対色を塗り直す）"), ("RoleIdx", "機体のロール（届いたら運動の数と箱を当て直す）"), ("GearKey", "機体の資産の鍵"),
                ("ConfigSerial", "設定の版（クライアントは 1 以上を待ってから予測を始める）"),
                ("NetState", "機体の姿（番号 Seq・くり返し Rep・位置・向き・速度・ブースト・落下の旗・置き直しの番号）= 自機の照合と他機の補間。薄い版 = 小数は float のまま（大きさは未測定）")):
    k = "AXGearCCPawn::" + n
    if k not in have:
        reg["replicated"].append({"name": k, "to": "全員", "rate": "変わったとき・上限 30 /s（AXGearCCPawn の ctor = SetNetUpdateFrequency(30)）", "note": note})
if not any(r["name"] == "ServerMove" for r in reg["rpcs"]):
    reg["rpcs"].append({"name": "ServerMove", "class": "AXGearCCPawn", "dir": "Server", "reliable": False, "rate": "60 包み /s（新しい分 + 前の 2 つ・1 包み 8 入力まで）",
                        "checks": "1 包み 8 入力まで（越えたら包みごと捨てる）・番号は増える方だけ（重なりは捨てる）・値は型で範囲の内（int8・uint16・uint8）・サーバーは 1 刻みに 1 つだけ使う・列の上限 12（溢れた分は古い方から捨てる = 時間の水増しは効かない）"})
reg["inherited"] = [{
    "name": "AXGearCCPawn（APawn の既定の動きの複製）",
    "to": "—",
    "rate": "切った（ctor = SetReplicatingMovement(false)）",
    "note": "段 2 で切った = 姿は AXGearCCPawn::NetState で配る（監査役 D-2）"}]
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p20")
