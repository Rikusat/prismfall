# -*- coding: utf-8 -*-
"""完成フェーズ 段 1 ②-1（docs/86 §3-1）: 運動を固定の刻みへ。描画は直前 2 つの刻みの間を補間（VisRoot）。
   刻み = 120 /s（XGearCC::SimHzDefault・docs/86 の設計の値は 60 /s = 🔴 推しで変えた: 補間の遅れを最大 8.3 ms に抑える・運動 1 刻みは線 9〜10 本 = 8 機 × 120 /s でも軽い）。
   戻す = xgear.CCSimHz 0（前のまま = フレームを最大 20 ms に等分）。置き直し（StopNow）で余りと補間を捨てる。"""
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


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("	constexpr float CamArmK      = 1.5f;      // アーム長 = これ × max(船幅, 0.6 × 船長)\n",
     "	constexpr float CamArmK      = 1.5f;      // アーム長 = これ × max(船幅, 0.6 × 船長)\n"
     "	// 🔴 完成フェーズ 段 1（docs/86 §3）: 運動の固定の刻み /s。サーバーとクライアントが同じ刻みで同じ式を回す（予測と照合の前提）。0 = 前のまま（可変）= xgear.CCSimHz\n"
     "	constexpr float SimHzDefault = 120.f;\n"),
])

fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	void StopNow();                // 速度と舵を 0 に（置き直しのとき）\n",
     "	void StopNow();                // 速度と舵を 0 に（置き直しのとき）\n"
     "	// 🔴 完成フェーズ 段 1（docs/86 §3-1）: 固定の刻み。描画は直前の 2 つの刻みの間を補間する（機体が VisRoot に掛ける）\n"
     "	float FixedDt = 0.f;           // 0 = 前のまま（フレームを最大 20 ms に等分）\n"
     "	float SimAccum = 0.f;          // 刻みに満たない余り 秒\n"
     "	FVector PrevSimPos = FVector::ZeroVector;   // 最後の刻みの前の位置\n"
     "	float PrevSimYaw = 0.f;\n"
     "	bool bSimPrevValid = false;\n"
     "	int64 SimSteps = 0;            // 累計の刻み（証人）\n"
     "	float SimAlpha() const { return (FixedDt > 0.f) ? FMath::Clamp(SimAccum / FixedDt, 0.f, 1.f) : 1.f; }\n"
     "	static float SimHz();          // xgear.CCSimHz（−1 = XGearCC::SimHzDefault / 0 = 前のまま）\n"),
])

fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("static int32 GXGearCCAirSupport = 1;   // 🔴 段 3 の既定\n",
     "// 🔴 完成フェーズ 段 1（docs/86 §3-1）: 運動の固定の刻み。0 = 前のまま（可変 = フレームを最大 20 ms に等分）= 前後の比べと陰性対照\n"
     "static float GXGearCCSimHz = -1.f;\n"
     "static FAutoConsoleVariableRef CVarXGearCCSimHz(TEXT(\"xgear.CCSimHz\"), GXGearCCSimHz,\n"
     "	TEXT(\"CC 完成フェーズ: 運動の固定の刻み /s（-1 = 既定 120 / 0 = 前のまま = 可変）。描画は刻みの間を補間する\"));\n"
     "float UXGearCCMovement::SimHz() { return (GXGearCCSimHz < 0.f) ? XGearCC::SimHzDefault : GXGearCCSimHz; }\n"
     "static int32 GXGearCCAirSupport = 1;   // 🔴 段 3 の既定\n"),
    ("	Velocity = FVector::ZeroVector;\n	YawRateDeg = 0.f;\n	FwdSpeedMps = 0.f;\n	SideSpeedMps = 0.f;\n	Throttle = 0.f;\n",
     "	Velocity = FVector::ZeroVector;\n	SimAccum = 0.f;            // 🔴 置き直し = 余りと補間を捨てる（前の位置から滑って見えない）\n	bSimPrevValid = false;\n"
     "	YawRateDeg = 0.f;\n	FwdSpeedMps = 0.f;\n	SideSpeedMps = 0.f;\n	Throttle = 0.f;\n"),
    ("	const float Total = FMath::Min(DeltaTime, 0.25f);\n"
     "	const int32 NSub = FMath::Max(1, FMath::CeilToInt(Total / 0.02f));\n"
     "	const float Dt = Total / float(NSub);\n"
     "	for (int32 Sub = 0; Sub < NSub; ++Sub)\n"
     "	{\n"
     "		StepOnce(Dt);\n"
     "	}\n"
     "	UpdateComponentVelocity();\n",
     "	const float Total = FMath::Min(DeltaTime, 0.25f);\n"
     "	const float Hz = SimHz();\n"
     "	if (Hz > 0.f)\n"
     "	{\n"
     "		// 🔴 完成フェーズ 段 1: 固定の刻み。余りは次のフレームへ持ち越す（時間を捨てない）。描画は PrevSim → 今 を SimAlpha で補間\n"
     "		FixedDt = 1.f / Hz;\n"
     "		SimAccum += Total;\n"
     "		const int32 NStep = FMath::Min(60, FMath::FloorToInt(SimAccum / FixedDt + 1e-4f));\n"
     "		for (int32 Sub = 0; Sub < NStep; ++Sub)\n"
     "		{\n"
     "			PrevSimPos = UpdatedComponent->GetComponentLocation();\n"
     "			PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;\n"
     "			bSimPrevValid = true;\n"
     "			StepOnce(FixedDt);\n"
     "			++SimSteps;\n"
     "		}\n"
     "		SimAccum = FMath::Max(0.f, SimAccum - float(NStep) * FixedDt);\n"
     "	}\n"
     "	else\n"
     "	{\n"
     "		FixedDt = 0.f;\n"
     "		SimAccum = 0.f;\n"
     "		bSimPrevValid = false;\n"
     "		const int32 NSub = FMath::Max(1, FMath::CeilToInt(Total / 0.02f));\n"
     "		const float Dt = Total / float(NSub);\n"
     "		for (int32 Sub = 0; Sub < NSub; ++Sub)\n"
     "		{\n"
     "			StepOnce(Dt);\n"
     "		}\n"
     "	}\n"
     "	UpdateComponentVelocity();\n"),
])

fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	UPROPERTY() TObjectPtr<USceneComponent> TiltRoot;",
     "	UPROPERTY() TObjectPtr<USceneComponent> VisRoot;    // 🔴 完成フェーズ 段 1: 見えの根（固定の刻みの間を補間する）。胴体・灯・カメラの腕はこの下。当たりの箱（Hull）は刻みの位置のまま\n"
     "	UPROPERTY() TObjectPtr<USceneComponent> TiltRoot;"),
])

fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("	TiltRoot = CreateDefaultSubobject<USceneComponent>(TEXT(\"TiltRoot\"));\n	TiltRoot->SetupAttachment(Hull);\n",
     "	VisRoot = CreateDefaultSubobject<USceneComponent>(TEXT(\"VisRoot\"));\n	VisRoot->SetupAttachment(Hull);\n\n"
     "	TiltRoot = CreateDefaultSubobject<USceneComponent>(TEXT(\"TiltRoot\"));\n	TiltRoot->SetupAttachment(VisRoot);\n"),
    ("	UnderGlow->SetupAttachment(Hull);\n", "	UnderGlow->SetupAttachment(VisRoot);\n"),
    ("	Headlight->SetupAttachment(Hull);\n", "	Headlight->SetupAttachment(VisRoot);\n"),
    ("	Arm->SetupAttachment(Hull);\n", "	Arm->SetupAttachment(VisRoot);\n"),
    ("	XGEAR_GT_SCOPE(\"CCPawn.Tick\");\n	Super::Tick(DeltaSeconds);\n",
     "	XGEAR_GT_SCOPE(\"CCPawn.Tick\");\n	Super::Tick(DeltaSeconds);\n"
     "	// 🔴 完成フェーズ 段 1（docs/86 §3-1）: 見えの根 = 直前の 2 つの刻みの間（運動は機体より先に刻む = ここでは今のフレームの刻みが済んでいる）\n"
     "	if (VisRoot && Move)\n"
     "	{\n"
     "		if (Move->FixedDt > 0.f && Move->bSimPrevValid)\n"
     "		{\n"
     "			const float A = Move->SimAlpha();\n"
     "			const FVector CurP = Hull->GetComponentLocation();\n"
     "			const float CurY = Hull->GetComponentRotation().Yaw;\n"
     "			const float Y = Move->PrevSimYaw + FMath::FindDeltaAngleDegrees(Move->PrevSimYaw, CurY) * A;\n"
     "			VisRoot->SetWorldLocationAndRotation(FMath::Lerp(Move->PrevSimPos, CurP, A), FRotator(0.f, Y, 0.f));\n"
     "		}\n"
     "		else\n"
     "		{\n"
     "			VisRoot->SetRelativeLocationAndRotation(FVector::ZeroVector, FRotator::ZeroRotator);\n"
     "		}\n"
     "	}\n"),
])
print("ok p3")
