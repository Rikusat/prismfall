# -*- coding: utf-8 -*-
"""完成フェーズ 段 1 の残り A・C・D（tools/look/cc_final/s1_remaining_plan.md）:
   A  1 刻みの重さの計器 [CC-SIMCOST]（xgear.CCSimCost 1・時刻を読むのは XGearCCSimStat.cpp だけ）
   C  時間の倍率 xgear.CCTimeK（描かないサーバーの早回し）+ 刻みの番号で決まる台本 [CC-SCRIPT]（xgear.CCScript 1）= 「1 倍と 4 倍で同じ結果」の元
   D  入力と状態の構造体（FCCInput・FCCMoveState）+ 出し入れ + 刻みを直に踏む口 + 自己試験 [CC-STATE]（xgear.CCStateTest N・負 = 陰性対照）
   既定は全部 切 = 今の挙動は 1 つも変えない。"""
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


FIELDS = [
    ("float", "Throttle Steer AimWorldYawDeg AimSteerFullDeg SteerOut YawRateDeg EnvMps FwdSpeedMps SideSpeedMps BoostMeter BoostIdleT BoostUsedSec "
              "DropT DropStartZCm LastDropM LastDropSec LastHitSpeedMps EdgeAlignDegSum FloorTiltDeg FloorZCm FallStartYawDeg LandFloorZCm LastLipM "
              "FallBlockNz FallBlockFloorZCm FallBlockZCm WedgeT WedgeSlideZ0 FallVz PrevSimYaw"),
    ("int32", "BoostStarts WallHits EdgeHits DropCount FloorHits FloorSamplesHit DropEdgeHoldTicks FallStarts FallWallHits LipReturns FallBlockedSub "
              "FallBlockSamples FallTipSub LastNRim FallUnwedges FallSlides"),
    ("int64", "EvSeq FallStartSeq LipReturnSeq SimSteps"),
    ("bool", "bBrake bBoost bHeadingLock bAimSteer bBoosting bBoostLock bDropping bFallSupported bFallTipping bFallHatchKnown bWedgeSlide bSimPrevValid"),
    ("FVector", "FloorNormalW FallStartPosCm FallStartVelCm LandPosCm LandVelCm LastRimDirW WedgeRefPos FallHatchCenterW PrevSimPos"),
    ("FString", "FallWallWhat FallBlockWhat"),
]
macro = "#define XGEAR_CC_MOVE_FIELDS(X) \\\n" + " \\\n".join("	" + " ".join("X(%s, %s)" % (t, n) for n in names.split()) for t, names in FIELDS) + "\n"
nfield = sum(len(n.split()) for _t, n in FIELDS)

fix(os.path.join(X, "XGearCCMovement.h"), [
    ("#include \"XGearCCMovement.generated.h\"\n",
     "#include \"XGearCCMovement.generated.h\"\n\n"
     "// 🔴 完成フェーズ 段 1（docs/86 §3-3）: 運動の状態の欄の一覧（%d 個 + 位置・向き・速度）。出し入れ・比べはこの一覧から作る = 欄を足したらここに足す\n"
     "//   （足し忘れ = 自己試験 xgear.CCStateTest が不一致で名指しする）。数える欄（WallHits など）も入れてある = 踏み直した後に数が狂わない\n" % nfield
     + macro),
    ("	void StopNow();                // 速度と舵を 0 に（置き直しのとき）\n",
     "	void StopNow();                // 速度と舵を 0 に（置き直しのとき）\n"
     "	// 🔴 完成フェーズ 段 1（docs/86 §3-2・§3-3）: 入力と状態の構造体（予測の土台）。docs の FCCInput / FCCMoveState\n"
     "	struct FCCInput\n"
     "	{\n"
     "		float Throttle = 0.f, Steer = 0.f;\n"
     "		bool bBrake = false, bBoost = false, bHeadingLock = false, bAimSteer = false;\n"
     "		float AimWorldYawDeg = 0.f, AimSteerFullDeg = 30.f;\n"
     "		uint32 Seq = 0;\n"
     "	};\n"
     "	struct FCCMoveState\n"
     "	{\n"
     "		FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector;\n"
     "		FRotator Rot = FRotator::ZeroRotator;\n"
     "#define XGEAR_CC_X(T, N) T N{};\n"
     "		XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)\n"
     "#undef XGEAR_CC_X\n"
     "	};\n"
     "	FCCInput MakeInput() const;                 // 今の入力の欄 → 構造体\n"
     "	void ApplyInput(const FCCInput& In);        // 構造体 → 入力の欄\n"
     "	void CaptureState(FCCMoveState& Out) const;\n"
     "	void RestoreState(const FCCMoveState& In);\n"
     "	static bool StateEqual(const FCCMoveState& A, const FCCMoveState& B, FString& OutWhy);\n"
     "	void SimulateSteps(const TArray<FCCInput>& Ins);   // 刻みを直に踏む（予測のやり直し・自己試験）。余り（SimAccum）は触らない\n"
     "	void RunStateTest(int32 N, bool bNegControl);      // 控える → N 刻み → 戻す → もう一度 → 比べる → 元へ戻す（xgear.CCStateTest）\n"
     "	// 台本（xgear.CCScript）: 入力を刻みの番号だけで決める = フレームの切れ方・時間の倍率に依らず同じ結果になるはず\n"
     "	bool bScript = false;\n"
     "	int64 ScriptStep0 = 0;\n"
     "	void BeginScript();\n"
     "	static FCCInput ScriptInput(int64 RelStep);\n"),
])

EQ = r'''
// ════ 🔴 完成フェーズ 段 1（docs/86 §3-2・§3-3）: 入力と状態の構造体・出し入れ・自己試験・台本 ════
UXGearCCMovement::FCCInput UXGearCCMovement::MakeInput() const
{
	FCCInput In;
	In.Throttle = Throttle; In.Steer = Steer; In.bBrake = bBrake; In.bBoost = bBoost; In.bHeadingLock = bHeadingLock;
	In.bAimSteer = bAimSteer; In.AimWorldYawDeg = AimWorldYawDeg; In.AimSteerFullDeg = AimSteerFullDeg;
	return In;
}

void UXGearCCMovement::ApplyInput(const FCCInput& In)
{
	Throttle = In.Throttle; Steer = In.Steer; bBrake = In.bBrake; bBoost = In.bBoost; bHeadingLock = In.bHeadingLock;
	bAimSteer = In.bAimSteer; AimWorldYawDeg = In.AimWorldYawDeg; AimSteerFullDeg = In.AimSteerFullDeg;
}

void UXGearCCMovement::CaptureState(FCCMoveState& Out) const
{
	Out.Pos = UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector;
	Out.Rot = UpdatedComponent ? UpdatedComponent->GetComponentRotation() : FRotator::ZeroRotator;
	Out.Vel = Velocity;
#define XGEAR_CC_X(T, N) Out.N = N;
	XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)
#undef XGEAR_CC_X
}

void UXGearCCMovement::RestoreState(const FCCMoveState& In)
{
	if (UpdatedComponent) { UpdatedComponent->SetWorldLocationAndRotation(In.Pos, In.Rot, false, nullptr, ETeleportType::TeleportPhysics); }
	Velocity = In.Vel;
#define XGEAR_CC_X(T, N) N = In.N;
	XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)
#undef XGEAR_CC_X
}

namespace
{
	FString CCDesc(float V) { return FString::Printf(TEXT("%.6f"), V); }
	FString CCDesc(int32 V) { return FString::FromInt(V); }
	FString CCDesc(int64 V) { return FString::Printf(TEXT("%lld"), V); }
	FString CCDesc(bool V) { return V ? TEXT("1") : TEXT("0"); }
	FString CCDesc(const FVector& V) { return FString::Printf(TEXT("(%.4f, %.4f, %.4f)"), V.X, V.Y, V.Z); }
	FString CCDesc(const FString& V) { return V; }
}

bool UXGearCCMovement::StateEqual(const FCCMoveState& A, const FCCMoveState& B, FString& OutWhy)
{
	// 同じプロセスで同じ状態から同じ入力を踏む = ビットまで同じはず（許す幅 0）
	if (!(A.Pos == B.Pos)) { OutWhy = FString::Printf(TEXT("位置 %s ≠ %s（差 %.5f cm）"), *CCDesc(A.Pos), *CCDesc(B.Pos), FVector::Dist(A.Pos, B.Pos)); return false; }
	if (!(A.Rot == B.Rot)) { OutWhy = FString::Printf(TEXT("向き %.5f ≠ %.5f"), A.Rot.Yaw, B.Rot.Yaw); return false; }
	if (!(A.Vel == B.Vel)) { OutWhy = FString::Printf(TEXT("速度 %s ≠ %s"), *CCDesc(A.Vel), *CCDesc(B.Vel)); return false; }
#define XGEAR_CC_X(T, N) if (!(A.N == B.N)) { OutWhy = FString::Printf(TEXT("%s %s ≠ %s"), TEXT(#N), *CCDesc(A.N), *CCDesc(B.N)); return false; }
	XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)
#undef XGEAR_CC_X
	return true;
}

void UXGearCCMovement::SimulateSteps(const TArray<FCCInput>& Ins)
{
	if (!UpdatedComponent) { return; }
	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);
	for (const FCCInput& In : Ins)
	{
		ApplyInput(In);
		PrevSimPos = UpdatedComponent->GetComponentLocation();
		PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;
		bSimPrevValid = true;
		StepOnce(Dt);
		++SimSteps;
	}
}

void UXGearCCMovement::RunStateTest(int32 N, bool bNegControl)
{
	if (!UpdatedComponent || N <= 0) { return; }
	FCCMoveState S0, S1, S2;
	CaptureState(S0);
	TArray<FCCInput> Ins;
	Ins.Init(MakeInput(), N);
	SimulateSteps(Ins);
	CaptureState(S1);
	RestoreState(S0);
	if (bNegControl) { YawRateDeg += 5.f; }   // 陰性対照: 戻し忘れた欄が 1 つ在る形（舵の利き）= 不一致が出なければ、この試験は見えていない
	SimulateSteps(Ins);
	CaptureState(S2);
	RestoreState(S0);
	FString Why;
	const bool bEq = StateEqual(S1, S2, Why);
	XGearCCSimStat::NoteStateTest(bEq, bEq ? FString() : FString::Printf(TEXT("%s ｜ %s"), GetOwner() ? *GetOwner()->GetName() : TEXT("?"), *Why));
}

void UXGearCCMovement::BeginScript()
{
	StopNow();
	bScript = true;
	ScriptStep0 = SimSteps;
	XGearCCSimStat::NoteScript(GetOwner() ? GetOwner()->GetName() : FString(TEXT("?")), 0, UpdatedComponent ? UpdatedComponent->GetComponentLocation() : FVector::ZeroVector,
	                           UpdatedComponent ? UpdatedComponent->GetComponentRotation().Yaw : 0.f, 0.f);
}

UXGearCCMovement::FCCInput UXGearCCMovement::ScriptInput(int64 RelStep)
{
	// 刻みの番号だけで決まる入力: 2 秒ごとに 直進 → 右 → 直進 → 左・10〜15 秒はブースト・50 秒から止まる
	FCCInput In;
	const int64 Ph = (RelStep / 240) % 4;
	In.Throttle = (RelStep < 6000) ? 1.f : 0.f;
	In.Steer = (Ph == 1) ? 0.5f : ((Ph == 3) ? -0.5f : 0.f);
	In.bBoost = (RelStep >= 1200 && RelStep < 1800);
	In.bBrake = (RelStep >= 6000);
	return In;
}
'''

fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("#include \"XGearCCTuning.h\"\n#include \"Components/PrimitiveComponent.h\"\n",
     "#include \"XGearCCTuning.h\"\n#include \"XGearCCSimStat.h\"   // 🔴 完成フェーズ 段 1: 刻みの計器（時刻を読むのは向こうだけ）\n#include \"Components/PrimitiveComponent.h\"\n"),
    ("		FixedDt = 1.f / Hz;\n		SimAccum += Total;\n",
     "		FixedDt = 1.f / Hz;\n"
     "		if (const int32 TestN = XGearCCSimStat::StateTestSteps()) { RunStateTest(TestN, XGearCCSimStat::StateTestNeg()); }   // 🔴 自己試験（既定 切）\n"
     "		SimAccum += Total;\n"),
    ("			bSimPrevValid = true;\n			StepOnce(FixedDt);\n			++SimSteps;\n		}\n		SimAccum = FMath::Max(0.f, SimAccum - float(NStep) * FixedDt);\n",
     "			bSimPrevValid = true;\n"
     "			if (bScript) { ApplyInput(ScriptInput(SimSteps - ScriptStep0)); }   // 🔴 台本（既定 切）= 入力は刻みの番号だけで決まる\n"
     "			{\n"
     "				XGearCCSimStat::FStepScope CostScope;   // 🔴 1 刻みの重さ（xgear.CCSimCost 1 のときだけ測る）\n"
     "				StepOnce(FixedDt);\n"
     "			}\n"
     "			++SimSteps;\n"
     "			if (bScript)\n"
     "			{\n"
     "				const int64 Rel = SimSteps - ScriptStep0;\n"
     "				if (Rel % 600 == 0)\n"
     "				{\n"
     "					XGearCCSimStat::NoteScript(GetOwner() ? GetOwner()->GetName() : FString(TEXT(\"?\")), Rel, UpdatedComponent->GetComponentLocation(),\n"
     "					                           UpdatedComponent->GetComponentRotation().Yaw, float(Velocity.Size2D()) / 100.f);\n"
     "				}\n"
     "				if (Rel >= 7200) { bScript = false; ApplyInput(FCCInput()); }   // 60 秒ぶんで終わり\n"
     "			}\n"
     "		}\n"
     "		SimAccum = FMath::Max(0.f, SimAccum - float(NStep) * FixedDt);\n"),
    ("		for (int32 Sub = 0; Sub < NSub; ++Sub)\n		{\n			StepOnce(Dt);\n		}\n",
     "		for (int32 Sub = 0; Sub < NSub; ++Sub)\n		{\n			XGearCCSimStat::FStepScope CostScope;\n			StepOnce(Dt);\n		}\n"),
    ("void UXGearCCMovement::StepOnce(float Dt)\n{\n", EQ + "\nvoid UXGearCCMovement::StepOnce(float Dt)\n{\n"),
])

fix(os.path.join(X, "XGearCCSimStat.h"), [
    ("	int32 StateTestSteps();              // xgear.CCStateTest（0 = 切 / N = 毎フレーム N 刻みぶん先を 2 回踏んで比べる）\n",
     "	int32 StateTestSteps();              // xgear.CCStateTest（0 = 切 / N = 毎フレーム |N| 刻みぶん先を 2 回踏んで比べる）\n"
     "	bool StateTestNeg();                 // xgear.CCStateTest が負 = 陰性対照（2 回目の前に欄を 1 つ狂わせる = 不一致が出るはず）\n"),
])
fix(os.path.join(X, "XGearCCSimStat.cpp"), [
    ("int32 XGearCCSimStat::StateTestSteps() { return FMath::Clamp(GXGearCCStateTest, 0, 120); }\n",
     "int32 XGearCCSimStat::StateTestSteps() { return FMath::Clamp(FMath::Abs(GXGearCCStateTest), 0, 120); }\n"
     "bool XGearCCSimStat::StateTestNeg() { return GXGearCCStateTest < 0; }\n"),
    ("N > 0 = 全機体が毎フレーム、", "N ≠ 0 = 全機体が毎フレーム、"),
    ("5 秒ごとに [CC-STATE]。既定 0\"));", "5 秒ごとに [CC-STATE]。負の数 = 陰性対照（2 回目の前に舵の利きを狂わせる = 不一致が出るはず）。既定 0\"));"),
    ("UE_LOG(LogTemp, Warning, TEXT(\"[CC-STATE] 自己試験（状態を戻して %d 刻み踏み直す）｜",
     "UE_LOG(LogTemp, Warning, TEXT(\"[CC-STATE] 自己試験（状態を戻して %d 刻み踏み直す%s）｜"),
    ("			       StateTestSteps(), GTestN, GTestEq, GTestNe,", "			       StateTestSteps(), StateTestNeg() ? TEXT(\"・陰性対照 = 欄を 1 つ狂わせた\") : TEXT(\"\"), GTestN, GTestEq, GTestNe,"),
])

fix(os.path.join(X, "XGearCCGameMode.h"), [
    ("	int32 LastRole = -99;", "	int32 LastScript = 0;      // 🔴 完成フェーズ 段 1: xgear.CCScript（台本）を最後に見た値\n	float LastTimeK = 1.f;     // xgear.CCTimeK（時間の倍率）を最後に配った値\n	int32 LastRole = -99;"),
])
fix(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("#include \"XGearCCHUD.h\"\n", "#include \"XGearCCHUD.h\"\n#include \"XGearCCSimStat.h\"    // 🔴 完成フェーズ 段 1: 刻みの計器（[CC-SIMCOST]・[CC-STATE]・[CC-SCRIPT]）\n"),
    ("static int32 GXGearCCRig = 0;\n",
     "static float GXGearCCTimeK = 1.f;\n"
     "static FAutoConsoleVariableRef CVarXGearCCTimeK(TEXT(\"xgear.CCTimeK\"), GXGearCCTimeK,\n"
     "	TEXT(\"CC 時間の倍率（完成フェーズ 段 1 = 描かないサーバーの早回し）: 世界の時間をこの倍で進める（運動の刻みは固定のまま・1 フレームに入る刻みが増える）。既定 1。無人の試合の統計用 = 人が遊ぶ試合では使わない\"));\n"
     "static int32 GXGearCCRig = 0;\n"),
    ("	TickPracticeKeys(DeltaSeconds);\n	TickRig(DeltaSeconds);\n",
     "	TickPracticeKeys(DeltaSeconds);\n	TickRig(DeltaSeconds);\n"
     "	// 🔴 完成フェーズ 段 1: 刻みの計器（既定は全部 切）\n"
     "	XGearCCSimStat::Report(GetWorld());\n"
     "	if (!FMath::IsNearlyEqual(GXGearCCTimeK, LastTimeK))\n"
     "	{\n"
     "		LastTimeK = GXGearCCTimeK;\n"
     "		if (AWorldSettings* WS = GetWorldSettings()) { WS->SetTimeDilation(FMath::Clamp(GXGearCCTimeK, 0.1f, 16.f)); }\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT] 時間の倍率 xgear.CCTimeK %.2f を配った\"), GXGearCCTimeK);\n"
     "	}\n"
     "	if (XGearCCSimStat::ScriptMode() != LastScript)\n"
     "	{\n"
     "		// 台本を載せる機体 = 仮配置の 1 機目（居なければ自機）。600 刻み（5 秒）置いてから始める = 置いた直後の落ち着きを待つ\n"
     "		AXGearCCPawn* SP = (Dummies.Num() > 0 && Dummies[0]) ? Dummies[0].Get() : PlayerPawn();\n"
     "		if (XGearCCSimStat::ScriptMode() == 0) { LastScript = 0; }\n"
     "		else if (SP && SP->Move && SP->Move->SimSteps >= 600) { LastScript = XGearCCSimStat::ScriptMode(); SP->Move->BeginScript(); }\n"
     "	}\n"),
])
print("ok p14 fields=%d" % nfield)
