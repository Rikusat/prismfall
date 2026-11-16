# -*- coding: utf-8 -*-
# C-4H p03: XGearCCPawn = ブーストの入力・挙動の組の受け取り・エイム（マウスの動いた量 → 照準の角）・カメラ
from patchlib import rd, wr, rep

# ---------------------------------------------------------------- header
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	void SetDrive(float Throttle, float Steer, bool bBrake);
''', '''	void SetDrive(float Throttle, float Steer, bool bBrake, bool bBoost = false);

	// ---- 🔴 C-4H（Ric 2026-11-16・docs/84 §3）: エイム = マウスの動いた量 → 照準の角。PRISMFALL のエイムとは別の作り（移植していない）----
	//   角は UE のヨー（右 = 正）・ピッチ（上 = 正）。照準は画面の中心 = カメラの向き
	float AimYawOffDeg = 0.f;       // 照準の左右の目標（船首に対して）
	float AimPitchDeg = 0.f;        // 照準の上下の目標（カメラの基底のピッチに対して）
	bool bAimNoseLock = true;       // 組「保持」: 船首に付いている（false = 世界に対して保っている）
	float AimWorldYaw = 0.f;        // 組「保持」: 世界に対して保つ向き
	float AimIdleT = 0.f;           // マウスが止まってからの秒
	float ViewYawW = 0.f;           // カメラの向き（世界のヨー・追従の後）
	float ViewPitch = 0.f;          // カメラのピッチ（世界・追従の後）
	float FollowYawW = 0.f;         // 船体のヨーへの追従（遅れ = CamRotLagSpeed）
	bool bAimInit = false;
	int32 AimModeSeen = -1;
	double AimInX = 0.0, AimInY = 0.0;   // 受け取ったマウスの入力の累計（計器）
	int32 AimInFrames = 0;               // 入力が 0 でなかったフレームの数
	int32 AimRecenters = 0;
	float BoostVis = 0.f;           // ブーストの画面側（画角・距離）0〜1
	int32 MouseCapState = -1;       // 1 = マウスを捕まえている（カーソルを隠す）/ 0 = 返した
	float ViewYawRelDeg() const;    // カメラの向き − 船首（計器）
	void ResetAim();                // 照準を船首・基底のピッチへ戻す（置き直し・中クリック）
	void AimRecenter();             // 中クリック（製品の口）
''', name="h1")
s = rep(s, '''	float LogT = 0.f;
''', '''	float LogT = 0.f;
	void TickAim(float Dt);
	void TickMouseCapture();
	float BaseArmCm = 300.f, BaseFovDeg = 88.f, BasePitchDeg = -8.f;   // ApplyCameraCfg が書く（エイムとブーストの画面側の基底）
	float AimLogT = 0.f;
	float CapRetryT = 0.f;
	bool bPrevMMB = false;
''', name="h2")
wr(P, s, crlf)

# ---------------------------------------------------------------- cpp
s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''static int32 GXGearCCCamCfgSerial = 0;
''', '''static float GXGearCCBoostFov = -1.f;
static FAutoConsoleVariableRef CVarXGearCCBoostFov(TEXT("xgear.CCBoostFov"), GXGearCCBoostFov,
	TEXT("CC C-4H: ブースト全開で画角に足す °（-1 = 既定 8 / 0 = 画角を動かさない）。カメラの揺れは無い（docs/80 §8.1）"));
static int32 GXGearCCCamCfgSerial = 0;
''', name="c0")
s = rep(s, '''	// 上限は真実源（GameMode）から。GameMode が無い場面（単体の試験）だけ表の値
	const float Mob = 1.f + MobCompress * (Roles[RoleIdx].Mob - 1.f);
	Move->VMaxMps = GM ? GM->RoleVMax(RoleIdx) : VMax100 * Mob;
	Move->AccMps2 = GM ? GM->RoleAcc(RoleIdx) : Acc100 * Mob;
	Move->Omega0Deg = GM ? GM->RoleOmega0(RoleIdx) : Omega0Deg100 * Mob;
''', '''	// 上限は真実源（GameMode）から。GameMode が無い場面（単体の試験）だけ表の値
	if (GM)
	{
		GM->FillMove(RoleIdx, Move);   // 🔴 C-4H: 挙動の組（xgear.CCRide / CCHand）の数を全部ここで配る
		return;
	}
	const float Mob = 1.f + MobCompress * (Roles[RoleIdx].Mob - 1.f);
	Move->VMaxMps = VMax100 * Mob;
	Move->AccMps2 = Acc100 * Mob;
	Move->Omega0Deg = Omega0Deg100 * Mob;
''', name="c1")
s = rep(s, '''	Arm->TargetArmLength = ArmK * FMath::Max(HullWidM, 0.6f * HullLenM) * M2Cm;
	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm));
	Arm->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
''', '''	Arm->TargetArmLength = ArmK * FMath::Max(HullWidM, 0.6f * HullLenM) * M2Cm;
	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm));
	Arm->SetUsingAbsoluteRotation(false);
	Arm->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
	BaseArmCm = Arm->TargetArmLength;      // 🔴 C-4H: エイムとブーストの画面側はこの基底に足す
	BaseFovDeg = Fov;
	BasePitchDeg = Pitch;
	AimModeSeen = -1;                      // 基底を置き直した = エイムの側も次のフレームで掛け直す
''', name="c2")
s = rep(s, '''void AXGearCCPawn::SetDrive(float Throttle, float Steer, bool bBrake)
{
	Move->Throttle = Throttle;
	Move->Steer = Steer;
	Move->bBrake = bBrake;
}
''', '''void AXGearCCPawn::SetDrive(float Throttle, float Steer, bool bBrake, bool bBoost)
{
	Move->Throttle = Throttle;
	Move->Steer = Steer;
	Move->bBrake = bBrake;
	Move->bBoost = bBoost;
}

// ════ 🔴 C-4H: エイム（docs/84 §3）════
float AXGearCCPawn::ViewYawRelDeg() const
{
	return FRotator::NormalizeAxis(ViewYawW - GetActorRotation().Yaw);
}

void AXGearCCPawn::ResetAim()
{
	AimYawOffDeg = 0.f;
	AimPitchDeg = 0.f;
	bAimNoseLock = true;
	AimIdleT = 0.f;
	bAimInit = false;      // 次の TickAim でカメラの向きを船首へ置き直す（滑って戻さない）
}

void AXGearCCPawn::AimRecenter()
{
	// 中クリック: 照準を船首・基底のピッチへ。追従の時定数で戻る（置き直しと違い、滑って戻る）
	AimYawOffDeg = 0.f;
	AimPitchDeg = 0.f;
	bAimNoseLock = true;
	++AimRecenters;
}

void AXGearCCPawn::TickMouseCapture()
{
	// マウスを捕まえる（カーソルを隠し、動いた量を読む）のは「エイムの組が 1 以上・自機・シェルの画面が出ていない」間だけ。
	// シェルは画面を出すときに自分でカーソルを出す（XGearShell::ShowScreen）= 画面の間はここでは触らない
	APlayerController* PC = Cast<APlayerController>(GetController());
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	if (!PC || !GM) { return; }
	const bool bWant = GM->Aim().Mode != 0 && !IsFrozenByShell();
	CapRetryT -= GetWorld()->GetDeltaSeconds();
	if (bWant)
	{
		// シェルのフォーカス返還（GameAndUI・カーソルは出たまま）が後から来る = カーソルが出ていたら掛け直す
		if (MouseCapState != 1 || PC->bShowMouseCursor || CapRetryT <= 0.f)
		{
			const bool bLog = (MouseCapState != 1 || PC->bShowMouseCursor);
			PC->bShowMouseCursor = false;
			FInputModeGameOnly Mode;
			PC->SetInputMode(Mode);
			MouseCapState = 1;
			CapRetryT = 1.0f;
			if (bLog)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] マウスを捕まえた（カーソルを隠す・入力 = ゲームだけ）｜ エイムの組 %s"), GM->Aim().Name);
			}
		}
	}
	else if (MouseCapState == 1)
	{
		MouseCapState = 0;
		if (GM->Aim().Mode == 0 && !IsFrozenByShell())
		{
			// エイム無し（C-4H の前）へ戻した = 前の入力の形へ（カーソルを出す）
			PC->bShowMouseCursor = true;
			FInputModeGameAndUI Mode;
			Mode.SetHideCursorDuringCapture(false);
			Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
			PC->SetInputMode(Mode);
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] マウスを返した ｜ エイムの組 %s"), GM->Aim().Name);
	}
}

void AXGearCCPawn::TickAim(float Dt)
{
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!GM || !PC || !Arm || !Cam) { return; }
	const FAimSet& A = GM->Aim();
	const float HullYaw = GetActorRotation().Yaw;
	// ---- ブーストの画面側（画角・距離。🔴 揺れは無い）。エイムの組に依らない ----
	{
		const bool bOn = Move && Move->bBoosting;
		const float Rate = bOn ? (1.f / BoostFovInSec) : (1.f / BoostFovOutSec);
		BoostVis = FMath::FInterpConstantTo(BoostVis, bOn ? 1.f : 0.f, Dt, Rate);
		const float FovAdd = (GXGearCCBoostFov >= 0.f ? GXGearCCBoostFov : BoostFovDeg) * FMath::SmoothStep(0.f, 1.f, BoostVis);
		Cam->SetFieldOfView(BaseFovDeg + FovAdd);
		Arm->TargetArmLength = BaseArmCm + BoostArmM * M2Cm * FMath::SmoothStep(0.f, 1.f, BoostVis);
	}
	if (A.Mode == 0)
	{
		if (AimModeSeen != 0)
		{
			// エイム無し = C-4H の前のカメラ（船首の後ろ・アームが船体のヨーを継ぐ・向きの遅れはアームの物）
			AimModeSeen = 0;
			Arm->SetUsingAbsoluteRotation(false);
			Arm->SetRelativeRotation(FRotator(BasePitchDeg, 0.f, 0.f));
			Cam->SetRelativeRotation(FRotator::ZeroRotator);
			ResetAim();
		}
		ViewYawW = HullYaw; ViewPitch = BasePitchDeg;
		return;
	}
	if (AimModeSeen != A.Mode)
	{
		AimModeSeen = A.Mode;
		ResetAim();
	}
	// ---- 入力（マウスの動いた量）。🔴 リグ・框の撮影（bRigDriven）・シェルの画面の間は読まず、照準は船首・基底のまま ----
	float MX = 0.f, MY = 0.f;
	const bool bRead = !bRigDriven && !IsFrozenByShell();
	if (bRead)
	{
		PC->GetInputMouseDelta(MX, MY);
		const bool bMMB = PC->IsInputKeyDown(EKeys::MiddleMouseButton);
		if (bMMB && !bPrevMMB) { AimRecenter(); }
		bPrevMMB = bMMB;
	}
	else
	{
		AimYawOffDeg = 0.f; AimPitchDeg = 0.f; bAimNoseLock = true;
	}
	const bool bMoved = !FMath::IsNearlyZero(MX) || !FMath::IsNearlyZero(MY);
	const float Sens = GM->AimSensDeg();
	if (bMoved)
	{
		AimInX += MX; AimInY += MY; ++AimInFrames;
		AimIdleT = 0.f;
	}
	else
	{
		AimIdleT += Dt;
	}
	// ---- 船体のヨーへの追従（船首に付いている間のカメラの遅れ = 前のアームの向きの遅れと同じ速さ）----
	if (!bAimInit || LagHoldFrames > 0)
	{
		FollowYawW = HullYaw;
	}
	else
	{
		FollowYawW += FRotator::NormalizeAxis(HullYaw - FollowYawW) * FMath::Clamp(Dt * CamRotLagSpeed, 0.f, 1.f);
	}
	// ---- 左右 ----
	float TargetYawW;
	if (A.Mode == 2)
	{
		// 保持: マウスを動かしたら、その向きを世界に対して保つ
		if (bMoved && bAimNoseLock)
		{
			bAimNoseLock = false;
			AimWorldYaw = bAimInit ? ViewYawW : (HullYaw + AimYawOffDeg);   // いまのカメラの向きから始める（跳ばない）
		}
		if (!bAimNoseLock)
		{
			AimWorldYaw += MX * Sens;
			float Off = FRotator::NormalizeAxis(AimWorldYaw - HullYaw);
			if (FMath::Abs(Off) > A.YawLimitDeg)
			{
				Off = FMath::Clamp(Off, -A.YawLimitDeg, A.YawLimitDeg);   // 限りに当たった = 船体が照準を引きずる
				AimWorldYaw = HullYaw + Off;
			}
			AimYawOffDeg = Off;
			// 照準が船首の近くへ戻り、マウスが止まっている = 船首に付き直す（角はそのまま持つ = 視点は跳ばない・滑らない）
			if (FMath::Abs(Off) <= A.RelockDeg && AimIdleT >= A.RelockIdleSec)
			{
				bAimNoseLock = true;
			}
			TargetYawW = AimWorldYaw;
		}
		else
		{
			TargetYawW = FollowYawW + AimYawOffDeg;
		}
	}
	else
	{
		// 船首基準（1）・照準へ舵（3）: 角は船体に対して持つ
		AimYawOffDeg = FMath::Clamp(AimYawOffDeg + MX * Sens, -A.YawLimitDeg, A.YawLimitDeg);
		TargetYawW = FollowYawW + AimYawOffDeg;
	}
	// ---- 上下（世界のピッチ = 基底 + 照準）----
	AimPitchDeg = FMath::Clamp(AimPitchDeg + MY * Sens * A.PitchK, -A.PitchDownDeg - BasePitchDeg, A.PitchUpDeg - BasePitchDeg);
	const float TargetPitch = BasePitchDeg + AimPitchDeg;
	// ---- 追従（時定数 FollowTau・0 = 遅れなし）----
	const float Tau = GM->AimTauSec();
	if (!bAimInit || LagHoldFrames > 0)
	{
		ViewYawW = TargetYawW; ViewPitch = TargetPitch;
		bAimInit = true;
	}
	else
	{
		const float K = (Tau > 1e-4f) ? (1.f - FMath::Exp(-Dt / Tau)) : 1.f;
		ViewYawW += FRotator::NormalizeAxis(TargetYawW - ViewYawW) * K;
		ViewPitch += (TargetPitch - ViewPitch) * K;
	}
	// ---- カメラへ: アーム（カメラの位置）は AimArmPitchMaxDeg までしか上を向かない。それより上はカメラだけが見上げる ----
	const float ArmPitch = FMath::Min(ViewPitch, FMath::Max(AimArmPitchMaxDeg, BasePitchDeg));
	Arm->bEnableCameraRotationLag = false;      // 向きの遅れはここで持つ（アームの遅れと二重にしない）
	Arm->SetUsingAbsoluteRotation(true);
	Arm->SetWorldRotation(FRotator(ArmPitch, ViewYawW, 0.f));
	Cam->SetRelativeRotation(FRotator(ViewPitch - ArmPitch, 0.f, 0.f));
	// ---- 証人（1 秒に 1 行）----
	AimLogT -= Dt;
	if (AimLogT <= 0.f)
	{
		AimLogT = 1.f;
		UE_LOG(LogTemp, Log,
		       TEXT("[CC-AIM] t=%.1f 組 %s ｜ 読む=%d（リグ %d・シェルで止まる %d）｜ 照準 左右 %+.2f° 上下 %+.2f°（船首に付く %d）｜ カメラ − 船首 %+.2f°・ピッチ %+.2f°（基底 %+.1f°）")
		       TEXT(" ｜ マウスの入力 累計 x %.1f y %.1f（%d フレーム）｜ 感度 %.3f °/入力・追従 %.3f s ｜ 中クリック %d 回 ｜ マウスの捕まえ %d"),
		       GetWorld()->GetTimeSeconds(), A.Name, bRead ? 1 : 0, bRigDriven ? 1 : 0, IsFrozenByShell() ? 1 : 0, AimYawOffDeg, AimPitchDeg, bAimNoseLock ? 1 : 0,
		       ViewYawRelDeg(), ViewPitch, BasePitchDeg, AimInX, AimInY, AimInFrames, Sens, Tau, AimRecenters, MouseCapState);
	}
}
''', name="c3")
s = rep(s, '''	SetActorLocationAndRotation(W, FRotator(0.f, AXGearCCGameMode::MapYawToWorld(InMapYawDeg), 0.f), false, nullptr,
	                            ETeleportType::TeleportPhysics);
	SnapToFloor();
	LagHoldFrames = 3;
''', '''	SetActorLocationAndRotation(W, FRotator(0.f, AXGearCCGameMode::MapYawToWorld(InMapYawDeg), 0.f), false, nullptr,
	                            ETeleportType::TeleportPhysics);
	SnapToFloor();
	LagHoldFrames = 3;
	ResetAim();            // 🔴 C-4H: 置き直し = 照準も船首へ（カメラは滑らずに置き直す）
''', name="c4")
s = rep(s, '''	float T = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) + (PC->IsInputKeyDown(EKeys::S) ? -1.f : 0.f);
	const float St = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
	const bool bBr = PC->IsInputKeyDown(EKeys::LeftAlt) || PC->IsInputKeyDown(EKeys::SpaceBar);
	if (FMath::IsNearlyZero(T) && !bBr && AXGearCCGameMode::IdleFwdOn())
	{
		T = IdleFwdK;   // アイドリング前進（操縦されている機体だけ）
	}
	SetDrive(T, St, bBr);
''', '''	float T = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) + (PC->IsInputKeyDown(EKeys::S) ? -1.f : 0.f);
	float St = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
	const bool bBr = PC->IsInputKeyDown(EKeys::LeftAlt) || PC->IsInputKeyDown(EKeys::SpaceBar);
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	if (FMath::IsNearlyZero(T) && !bBr && AXGearCCGameMode::IdleFwdOn())
	{
		T = GM ? GM->Hand().IdleFwdK : IdleFwdK;   // アイドリング前進（操縦されている機体だけ）。🔴 C-4H: 割合は挙動の組から
	}
	// 🔴 C-4H: Shift = ブースト（CORE CONQUEST の入力だけ。PRISMFALL の入力は別のクラス = 変えていない）
	const bool bBoostKey = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
	// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）
	if (GM && GM->Aim().Mode == 3 && GM->Aim().SteerDeg > 0.f)
	{
		St = FMath::Clamp(St + AimYawOffDeg / GM->Aim().SteerDeg, -1.f, 1.f);
	}
	SetDrive(T, St, bBr, bBoostKey);
''', name="c5")
s = rep(s, '''			SetDrive(0.f, 0.f, true);   // 置いてあるだけの機体は動かない（bot は C-3）
		}
	}
''', '''			SetDrive(0.f, 0.f, true);   // 置いてあるだけの機体は動かない（bot は C-3）
		}
	}
	if (bMe)
	{
		TickMouseCapture();
	}
''', name="c6")
# Turbo: 組 0 = 速さの割合（前のまま）/ 組 1 以降 = ブーストの見え（巡航で常に全開にしない）
s = rep(s, '''				XGearLookLA::NoteTurbo(S01);
''', '''				XGearLookLA::NoteTurbo(Move->bLegacy ? S01 : BoostVis);   // 🔴 C-4H: 組 1 以降 = ブーストの間だけ（巡航で常に全開のモーションブラーにしない）
''', name="c7")
# 既存の Cam->SetRelativeRotation(Zero) は LA の挙動のビットの中 = エイムが後から上書きする。TickAim は Tick の終わりで呼ぶ
s = rep(s, '''	TickSlopeStats(DeltaSeconds);
	if (bMe && Cam)
	{
''', '''	TickSlopeStats(DeltaSeconds);
	if (bMe && Cam)
	{
		TickAim(DeltaSeconds);   // 🔴 C-4H: エイムとブーストの画面側（上の L-A の挙動のビットが置いたカメラの相対回転を、エイムの組が 1 以上なら上書きする）
''', name="c8")
wr(P, s, crlf)
print("ok")
