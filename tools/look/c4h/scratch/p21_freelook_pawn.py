# -*- coding: utf-8 -*-
# C-4H 段 2 p21（Ric 2026-11-17・docs/78 §5d の判定）: 定数・動き・機体
#   ① 採用 = 挙動 2（Ric の読み）+ エイム 3「照準へ舵」。照準へ舵の感度 0.080 → 0.100（Ric が乗った値 = 段 3 × 0.080・274 秒）
#   ② Shift = 自由アングル: 進行方向を固定（舵の入力を全部 無視・回っていた分もその場で止める）+ 全方向エイム（保持の組の「エイム自由」をそのまま写す）
#      押している間（既定）/ 切り替え・離したとき = なめらか（既定）/ すぐ / 船体がその向きへ向き直る
#   ③ 入力の付け替え: ブースト = Space（前 = Shift）/ ブレーキ = B（前 = Alt・Space）
from patchlib import rd, wr, rep

# ================================================================ Tuning
s, crlf, P = rd("XGearCCTuning.h")
s = rep(s, '{ TEXT("2 機敏（推し）"),     13.5f,', '{ TEXT("2 機敏（採用）"),     13.5f,', name="t1")
s = rep(s, '{ TEXT("2 保持（推し）"),          2, 0.060f,', '{ TEXT("2 保持（= 自由アングルの数）"), 2, 0.060f,', name="t2")
s = rep(s, '{ TEXT("3 照準へ舵・速い"),        3, 0.080f, 0.7f, 0.00f, 150.f, 50.f, 45.f, 0.f, 0.0f, 30.f },',
        '{ TEXT("3 照準へ舵（採用）"),      3, 0.100f, 0.7f, 0.00f, 150.f, 50.f, 45.f, 0.f, 0.0f, 30.f },   // 🔴 C-4H 段 2: 感度 0.080 → 0.100 = Ric が乗った値（段 3 × 0.080 を 274 秒）= 既定の段 2（× 1.0）で再現する', name="t3")
s = rep(s, "\tconstexpr int32 AimDefault = 2;", "\tconstexpr int32 AimDefault = 3;           // 🔴 C-4H 段 2（Ric 2026-11-17）: 照準へ舵を採用", name="t4")
s = rep(s, "\tconstexpr float AimArmPitchMaxDeg = 2.f;", '''\tconstexpr float AimArmPitchMaxDeg = 2.f;
\t// ---- 🔴 C-4H 段 2（Ric 2026-11-17・docs/78 §5d）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）----
\t//   視点の作り = エイムの組 2（保持）の「エイム自由」をそのまま写す（Ric「キー 7 で回る組にある WASD で移動・エイム自由の、エイム自由の挙動をそのまま」）。
\t//   数（感度・追従・上下の比と限り）の既定 = 組 2 の数（Ric が保持で乗った値 = 0.060 を 188 秒）。照準へ舵と同じ数にする案 = xgear.CCFreeLookNums 1（キー U）。
\t//   左右の範囲 = 全方向（Ric「全方向エイム」= 180 = 真後ろまで）。🔴 組 2 そのまま（±150°）は xgear.CCFreeLookYaw 150 = [F]
\tconstexpr int32 FreeLookAimSet        = 2;      // 自由アングルの数の元 = エイムの組 2（保持）
\tconstexpr int32 FreeLookToggleDefault = 0;      // 0 = 押している間（推し）/ 1 = 切り替え。xgear.CCFreeLookToggle・キー T
\tconstexpr int32 FreeLookReturnDefault = 1;      // 0 = すぐ / 1 = なめらか（推し）/ 2 = 船体がその向きへ向き直る。xgear.CCFreeLookReturn・キー Y
\tconstexpr float FreeLookReturnTauSec  = 0.12f;  // なめらか = カメラが船首へ戻る時定数 s（180° を 0.6 秒で 1° の内）。xgear.CCFreeLookTau
\tconstexpr float FreeLookDoneDeg       = 1.0f;   // 戻り切った = カメラと照準の差がこれ未満（ここで進行方向の固定を外す = 戻りの間は舵を渡さない）
\tconstexpr float FreeLookYawLimitDeg   = 180.f;  // 左右の範囲（船首から）。180 = 全方向
\tconstexpr int32 FreeLookNumsDefault   = 0;      // 0 = 保持の組の数そのまま / 1 = 今のエイムの組と同じ数。xgear.CCFreeLookNums・キー U''', name="t5")
wr(P, s, crlf)

# ================================================================ Movement
s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, "\tbool bBoost = false;           // 🔴 C-4H: ブーストの入力（Shift・リグ）\n",
        "\tbool bBoost = false;           // 🔴 C-4H: ブーストの入力（段 2 から Space・リグ）\n"
        "\tbool bHeadingLock = false;     // 🔴 C-4H 段 2: 自由アングル（Shift）= 進行方向を固定（舵の入力を全部 無視し、回っていた分もその場で止める）\n", name="m1")
wr(P, s, crlf)
s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, "\tYawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / Lag()));\n",
        "\tif (bHeadingLock)\n"
        "\t{\n"
        "\t\tYawRateDeg = 0.f;   // 🔴 C-4H 段 2: 自由アングル = 進行方向を固定（押した瞬間に回っていた分も止める = 舵の遅れのぶん回り続けない）。壁の応答（縁で機首を寄せる）は物理なので残す\n"
        "\t}\n"
        "\telse\n"
        "\t{\n"
        "\t\tYawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / Lag()));\n"
        "\t}\n", name="m2")
wr(P, s, crlf)

# ================================================================ Pawn header
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, "\tfloat BoostVis = 0.f;           // ブーストの画面側（画角・距離）0〜1\n",
        "\tfloat BoostVis = 0.f;           // ブーストの画面側（画角・距離）0〜1\n"
        "\t// ---- 🔴 C-4H 段 2（Ric 2026-11-17）: Shift = 自由アングル（進行方向を固定 + 全方向エイム）----\n"
        "\tenum class EFreeLook : uint8 { Off, On, Return };\n"
        "\tEFreeLook FreeLook = EFreeLook::Off;\n"
        "\tbool bFreeLookWant = false;      // 入力の要求（押している間 = Shift / 切り替え = 押すたびに入れ替わる）\n"
        "\tbool bFreeLookToggled = false;   // 切り替え式の状態\n"
        "\tbool bShiftPrev = false;\n"
        "\tfloat FreeLookYawW = 0.f;        // 自由アングルの視点（世界のヨー）\n"
        "\tfloat FreeLookPitch = 0.f;       // 自由アングルの上下（基底のピッチからの差）\n"
        "\tfloat FreeLookHull0 = 0.f;       // 入ったときの船体の向き（証人）\n"
        "\tfloat FreeLookT = 0.f;           // 状態に入ってからの秒\n"
        "\tfloat FreeLookReturnSec = -1.f;  // 直近の戻り（離してから船首に戻り切るまで）の秒\n"
        "\tint32 FreeLookStarts = 0, FreeLookEnds = 0;\n"
        "\tbool IsFreeLookLocked() const { return FreeLook != EFreeLook::Off; }\n"
        "\tvoid EndFreeLook(const TCHAR* Why);   // 止める（置き直し・エイムの組の切り替え・リグ・シェルの画面）= 進行方向の固定が残る道をふさぐ\n"
        "\tconst TCHAR* FreeLookStateName() const;\n"
        "\tfloat BasePitch() const { return BasePitchDeg; }\n", name="ph1")
wr(P, s, crlf)

# ================================================================ Pawn cpp
s, crlf, P = rd("XGearCCPawn.cpp")
# ResetAim / AimRecenter / EndFreeLook
s = rep(s, '''void AXGearCCPawn::ResetAim()
{
	AimYawOffDeg = 0.f;''', '''void AXGearCCPawn::ResetAim()
{
	if (FreeLook != EFreeLook::Off || bFreeLookToggled)
	{
		EndFreeLook(TEXT("置き直し・エイムの組の切り替え"));   // 🔴 C-4H 段 2: 進行方向の固定を残さない
	}
	AimYawOffDeg = 0.f;''', name="p1")
s = rep(s, '''void AXGearCCPawn::AimRecenter()
{
	// 中クリック: 照準を船首・基底のピッチへ。追従の時定数で戻る（置き直しと違い、滑って戻る）
	AimYawOffDeg = 0.f;''', '''void AXGearCCPawn::AimRecenter()
{
	// 中クリック: 照準を船首・基底のピッチへ。追従の時定数で戻る（置き直しと違い、滑って戻る）
	if (FreeLook == EFreeLook::On)
	{
		// 🔴 C-4H 段 2: 自由アングルの間 = 視点を船首へ（自由アングルのまま = 進行方向の固定は続く）
		FreeLookYawW = GetActorRotation().Yaw;
		FreeLookPitch = 0.f;
		++AimRecenters;
		return;
	}
	AimYawOffDeg = 0.f;''', name="p2")
s = rep(s, '''void AXGearCCPawn::TickMouseCapture()
{''', '''void AXGearCCPawn::EndFreeLook(const TCHAR* Why)
{
	const bool bWas = (FreeLook != EFreeLook::Off) || bFreeLookToggled;
	FreeLook = EFreeLook::Off;
	bFreeLookWant = false;
	bFreeLookToggled = false;
	if (Move) { Move->bHeadingLock = false; }
	AimYawOffDeg = 0.f;
	AimPitchDeg = 0.f;
	bAimNoseLock = true;
	AimIdleT = 0.f;
	bAimInit = false;    // カメラは次の TickAim で船首へ置き直す
	if (bWas)
	{
		++FreeLookEnds;
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングルを止めた（%s）= 進行方向の固定を外し、照準とカメラを船首へ"), Why);
	}
}

const TCHAR* AXGearCCPawn::FreeLookStateName() const
{
	switch (FreeLook)
	{
	case EFreeLook::On:     return TEXT("入（進行方向を固定）");
	case EFreeLook::Return: return TEXT("戻り中（進行方向を固定）");
	default:                return TEXT("切");
	}
}

void AXGearCCPawn::TickMouseCapture()
{''', name="p3")

# PollInput: 付け替え + 自由アングルの要求 + 舵の固定
s = rep(s, '''	float T = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) + (PC->IsInputKeyDown(EKeys::S) ? -1.f : 0.f);
	float St = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
	const bool bBr = PC->IsInputKeyDown(EKeys::LeftAlt) || PC->IsInputKeyDown(EKeys::SpaceBar);
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	if (FMath::IsNearlyZero(T) && !bBr && AXGearCCGameMode::IdleFwdOn())
	{
		T = GM ? GM->Hand().IdleFwdK : IdleFwdK;   // アイドリング前進（操縦されている機体だけ）。🔴 C-4H: 割合は挙動の組から
	}
	// 🔴 C-4H: Shift = ブースト（CORE CONQUEST の入力だけ。PRISMFALL の入力は別のクラス = 変えていない）
	const bool bBoostKey = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
	KeySteerIn = St;
	// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）
	if (GM && GM->Aim().Mode == 3 && GM->Aim().SteerDeg > 0.f)
	{
		St = FMath::Clamp(St + AimYawOffDeg / GM->Aim().SteerDeg, -1.f, 1.f);
	}
	SetDrive(T, St, bBr, bBoostKey);''', '''	float T = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) + (PC->IsInputKeyDown(EKeys::S) ? -1.f : 0.f);
	float St = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
	// 🔴 C-4H 段 2（Ric 2026-11-17）: ブレーキ = B（前 = Alt・Space）/ ブースト = Space（前 = Shift）/ Shift = 自由アングル。
	//    CORE CONQUEST の入力だけ（PRISMFALL の入力は別のクラス = 変えていない）
	const bool bBr = PC->IsInputKeyDown(EKeys::B);
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	if (FMath::IsNearlyZero(T) && !bBr && AXGearCCGameMode::IdleFwdOn())
	{
		T = GM ? GM->Hand().IdleFwdK : IdleFwdK;   // アイドリング前進（操縦されている機体だけ）。🔴 C-4H: 割合は挙動の組から
	}
	const bool bBoostKey = PC->IsInputKeyDown(EKeys::SpaceBar);
	const bool bShift = PC->IsInputKeyDown(EKeys::LeftShift) || PC->IsInputKeyDown(EKeys::RightShift);
	if (GM && GM->Aim().Mode != 0)
	{
		if (GM->FreeLookToggle() == 1)
		{
			if (bShift && !bShiftPrev) { bFreeLookToggled = !bFreeLookToggled; }   // 押すたびに入れ替わる
			bFreeLookWant = bFreeLookToggled;
		}
		else
		{
			bFreeLookToggled = false;
			bFreeLookWant = bShift;                                                  // 押している間だけ
		}
	}
	else
	{
		bFreeLookWant = false;
		bFreeLookToggled = false;
	}
	bShiftPrev = bShift;
	const bool bLock = bFreeLookWant || IsFreeLookLocked();
	if (bLock)
	{
		St = 0.f;            // 🔴 進行方向を固定 = A / D も照準の舵も効かない（戻り切るまで = 戻りの間も渡さない）
		KeySteerIn = 0.f;
	}
	else
	{
		KeySteerIn = St;
		// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）
		if (GM && GM->Aim().Mode == 3 && GM->Aim().SteerDeg > 0.f)
		{
			St = FMath::Clamp(St + AimYawOffDeg / GM->Aim().SteerDeg, -1.f, 1.f);
		}
	}
	if (Move) { Move->bHeadingLock = bLock; }
	SetDrive(T, St, bBr, bBoostKey);''', name="p4")

# Tick: シェルで止まる・自機でない = 固定を外す
s = rep(s, '''	if (IsFrozenByShell())
	{
		SetDrive(0.f, 0.f, true);
	}
	else if (!bRigDriven)''', '''	if (IsFrozenByShell())
	{
		SetDrive(0.f, 0.f, true);
		if (FreeLook != EFreeLook::Off || bFreeLookToggled) { EndFreeLook(TEXT("シェルの画面（Esc など）")); }
	}
	else if (!bRigDriven)''', name="p5")
s = rep(s, '''	if (bMe)
	{
		TickMouseCapture();
	}''', '''	if (bMe)
	{
		TickMouseCapture();
	}
	else if (Move)
	{
		Move->bHeadingLock = false;   // 🔴 C-4H 段 2: 自由アングルは操縦している機体だけ
	}''', name="p6")

# TickAim: 関数ごと書き直す（自由アングルの状態を前に置く。切のときの作りは前と同じ）
i0 = s.index("void AXGearCCPawn::TickAim(float Dt)\n")
i1 = s.index("void AXGearCCPawn::SnapToFloor()\n")
NEW_TICKAIM = r'''void AXGearCCPawn::TickAim(float Dt)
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
		if (FreeLook != EFreeLook::Off || bFreeLookToggled) { EndFreeLook(TEXT("エイムの組 0 = 無し")); }
		ViewYawW = HullYaw; ViewPitch = BasePitchDeg;
		return;
	}
	if (AimModeSeen != A.Mode)
	{
		AimModeSeen = A.Mode;
		ResetAim();   // 🔴 C-4H 段 2: 自由アングルも止める（ResetAim の中）
	}
	// ---- 入力（マウスの動いた量）。🔴 リグ・框の撮影（bRigDriven）・シェルの画面の間は読まず、照準は船首・基底のまま ----
	float MX = 0.f, MY = 0.f;
	const bool bRead = !bRigDriven && !IsFrozenByShell();
	if (bRead)
	{
		// 🔴 生のカウントを読む: GetInputMouseDelta は「軸の感度 × 画角の倍率」を掛け、平滑化（bEnableMouseSmoothing）を通した値 =
		//    止めた後も値が続き、入れた量と合わない（実走 a2: 上下に 239 カウント入れて 203 を受け取った）。視点が定まらない元を入口で断つ
		if (PC->PlayerInput)
		{
			MX = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);
			MY = PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);
		}
		const bool bMMB = PC->IsInputKeyDown(EKeys::MiddleMouseButton);
		if (bMMB && !bPrevMMB) { AimRecenter(); }
		bPrevMMB = bMMB;
	}
	else
	{
		AimYawOffDeg = 0.f; AimPitchDeg = 0.f; bAimNoseLock = true;
		if (FreeLook != EFreeLook::Off || bFreeLookToggled) { EndFreeLook(bRigDriven ? TEXT("リグ（bRigDriven）") : TEXT("シェルの画面（Esc など）")); }
	}
	const bool bMoved = !FMath::IsNearlyZero(MX) || !FMath::IsNearlyZero(MY);
	const float Sens = GM->AimSensDeg();
	if (bMoved)
	{
		AimInX += MX; AimInY += MY; ++AimInFrames;
		AimIdleT = 0.f;
	}
	else if (Move && FMath::Abs(Move->YawRateDeg) >= AimRelockCalmDps)
	{
		AimIdleT = 0.f;      // 船体が回っている間は「止まっている」に数えない（保持の付き直しの条件）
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
	// ---- 🔴 C-4H 段 2: 自由アングル（Shift）の入り・離し ----
	if (bRead)
	{
		if (bFreeLookWant && FreeLook != EFreeLook::On)
		{
			const bool bAgain = (FreeLook == EFreeLook::Return);
			FreeLook = EFreeLook::On;
			FreeLookYawW = bAimInit ? ViewYawW : HullYaw;                                  // いまのカメラの向きから始める（跳ばない）
			FreeLookPitch = (bAimInit ? ViewPitch : BasePitchDeg) - BasePitchDeg;
			FreeLookHull0 = HullYaw;
			FreeLookT = 0.f;
			++FreeLookStarts;
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングル 入（%s・%s）｜ 進行方向を固定（船体の向き %.1f°）・カメラ − 船首 %+.1f° から ｜ 数 = %s（感度 %.4f °/カウント・追従 %.3f s・左右 ±%.0f°）"),
			       GM->FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), bAgain ? TEXT("戻りの途中から") : TEXT("新しく"), MapYawDeg(),
			       FRotator::NormalizeAxis(FreeLookYawW - HullYaw), GM->FreeLookNums() == 1 ? TEXT("今のエイムの組と同じ") : TEXT("保持の組（エイム 2）"),
			       GM->FreeLookSens(), GM->FreeLookTau(), GM->FreeLookYawLimit());
		}
		else if (!bFreeLookWant && FreeLook == EFreeLook::On)
		{
			const int32 Ret = GM->FreeLookReturn();
			const float OnSec = FreeLookT;
			const float RelAtRelease = FRotator::NormalizeAxis(ViewYawW - HullYaw);
			const float PitchAtRelease = FreeLookPitch;
			if (Ret == 2)
			{
				// 船体がその向きへ向き直る: 照準を自由アングルの向きに置く（照準へ舵 = 船体がそこへ切る・ほかの組 = 視点がそのまま残る）
				const float Off = FMath::Clamp(FRotator::NormalizeAxis(FreeLookYawW - HullYaw), -A.YawLimitDeg, A.YawLimitDeg);
				AimYawOffDeg = Off;
				AimWorldYaw = HullYaw + Off;
				AimPitchDeg = FMath::Clamp(FreeLookPitch, -A.PitchDownDeg - BasePitchDeg, A.PitchUpDeg - BasePitchDeg);
				bAimNoseLock = false;
				AimIdleT = 0.f;
				FreeLook = EFreeLook::Off;
				FreeLookReturnSec = 0.f;
				++FreeLookEnds;
			}
			else
			{
				AimYawOffDeg = 0.f; AimPitchDeg = 0.f; bAimNoseLock = true; AimIdleT = 0.f;   // 照準 = 船首へ
				if (Ret == 0)
				{
					bAimInit = false;              // すぐ = カメラも次で船首へ
					FreeLook = EFreeLook::Off;
					FreeLookReturnSec = 0.f;
					++FreeLookEnds;
				}
				else
				{
					FreeLook = EFreeLook::Return;  // なめらか = カメラは時定数で戻る・🔴 戻り切るまで舵を渡さない（進行方向の固定を続ける）
					FreeLookT = 0.f;
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングル 離した（戻り = %s）｜ 離したとき カメラ − 船首 %+.1f°・上下 %+.1f° ｜ 入っていた %.2f 秒・その間の船体の向きの変化 %+.2f°"),
			       AXGearCCGameMode::FreeLookReturnName(Ret), RelAtRelease, PitchAtRelease, OnSec, FRotator::NormalizeAxis(HullYaw - FreeLookHull0));
		}
	}
	// ---- 左右・上下の目標 ----
	float TargetYawW, TargetPitch, TauUse;
	if (FreeLook == EFreeLook::On)
	{
		// 🔴 自由アングル = 保持の組の「エイム自由」をそのまま: 視点は世界に対して持つ・マウスで動かす・船体とは独立（Ric 2026-11-17）
		const FAimSet& FS = GM->FreeLookSet();
		const float FSens = GM->FreeLookSens();
		FreeLookYawW += MX * FSens;
		const float Lim = GM->FreeLookYawLimit();
		if (Lim < 179.9f)
		{
			float Off = FRotator::NormalizeAxis(FreeLookYawW - HullYaw);
			if (FMath::Abs(Off) > Lim) { Off = FMath::Clamp(Off, -Lim, Lim); FreeLookYawW = HullYaw + Off; }
		}
		FreeLookPitch = FMath::Clamp(FreeLookPitch + MY * FSens * FS.PitchK, -FS.PitchDownDeg - BasePitchDeg, FS.PitchUpDeg - BasePitchDeg);
		TargetYawW = FreeLookYawW;
		TargetPitch = BasePitchDeg + FreeLookPitch;
		TauUse = GM->FreeLookTau();
		FreeLookT += Dt;
	}
	else
	{
		// ---- 左右（切 と 戻り中 = 前と同じ作り）----
		if (A.Mode == 2)
		{
			// 保持: マウスを動かしたら、その向きを世界に対して保つ
			if (!FMath::IsNearlyZero(MX) && bAimNoseLock)      // 🔴 外すのは左右の動きだけ（上下だけなら船首に付いたまま）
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
				// 照準が船首の近くにあり、マウスも船体の向きも RelockIdleSec 止まっている = 船首に付き直す（角はそのまま持つ = 視点は跳ばない・滑らない）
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
		else if (A.Mode == 3)
		{
			// 照準へ舵: 照準の向きは世界に対して持つ（船体がそこへ舵を切る = PollInput）。A / D を押している間は照準が船体と一緒に回る
			if (!bAimInit) { AimWorldYaw = HullYaw; }
			if (bRead && !FMath::IsNearlyZero(KeySteerIn)) { AimWorldYaw += FRotator::NormalizeAxis(HullYaw - PrevHullYaw); }
			if (bAimNoseLock) { AimWorldYaw = HullYaw; bAimNoseLock = false; }   // 中クリック・置き直し・自由アングルを離した = 船首へ
			AimWorldYaw += MX * Sens;
			float Off = FRotator::NormalizeAxis(AimWorldYaw - HullYaw);
			if (FMath::Abs(Off) > A.YawLimitDeg)
			{
				Off = FMath::Clamp(Off, -A.YawLimitDeg, A.YawLimitDeg);
				AimWorldYaw = HullYaw + Off;
			}
			AimYawOffDeg = Off;
			TargetYawW = AimWorldYaw;
		}
		else
		{
			// 船首基準（1）: 角は船体に対して持つ
			AimYawOffDeg = FMath::Clamp(AimYawOffDeg + MX * Sens, -A.YawLimitDeg, A.YawLimitDeg);
			TargetYawW = FollowYawW + AimYawOffDeg;
		}
		// ---- 上下（世界のピッチ = 基底 + 照準）----
		AimPitchDeg = FMath::Clamp(AimPitchDeg + MY * Sens * A.PitchK, -A.PitchDownDeg - BasePitchDeg, A.PitchUpDeg - BasePitchDeg);
		TargetPitch = BasePitchDeg + AimPitchDeg;
		TauUse = (FreeLook == EFreeLook::Return) ? GM->FreeLookReturnTau() : GM->AimTauSec();
	}
	PrevHullYaw = HullYaw;
	// ---- 追従（時定数・0 = 遅れなし）----
	if (!bAimInit || LagHoldFrames > 0)
	{
		ViewYawW = TargetYawW; ViewPitch = TargetPitch;
		bAimInit = true;
	}
	else
	{
		const float K = (TauUse > 1e-4f) ? (1.f - FMath::Exp(-Dt / TauUse)) : 1.f;
		ViewYawW += FRotator::NormalizeAxis(TargetYawW - ViewYawW) * K;
		ViewPitch += (TargetPitch - ViewPitch) * K;
	}
	// ---- 🔴 戻り切った = 進行方向の固定を外す（戻りの間のマウスは照準へ足してある = 画面の中心が照準のまま）----
	if (FreeLook == EFreeLook::Return)
	{
		FreeLookT += Dt;
		if (FMath::Abs(FRotator::NormalizeAxis(TargetYawW - ViewYawW)) < FreeLookDoneDeg && FMath::Abs(TargetPitch - ViewPitch) < FreeLookDoneDeg)
		{
			FreeLook = EFreeLook::Off;
			FreeLookReturnSec = FreeLookT;
			++FreeLookEnds;
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM] 自由アングル 戻り切った（%.2f 秒・時定数 %.2f s）= 進行方向の固定を外した"), FreeLookT, GM->FreeLookReturnTau());
		}
	}
	if (Move) { Move->bHeadingLock = (FreeLook != EFreeLook::Off) || bFreeLookWant; }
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
		       TEXT(" ｜ マウスの入力 累計 x %.1f y %.1f カウント（%d フレーム）｜ 感度 %.3f °/カウント・追従 %.3f s ｜ 中クリック %d 回 ｜ マウスの捕まえ %d ｜ 自由アングル %s（入 %d 回・直近の戻り %.2f 秒）"),
		       GetWorld()->GetTimeSeconds(), A.Name, bRead ? 1 : 0, bRigDriven ? 1 : 0, IsFrozenByShell() ? 1 : 0, AimYawOffDeg, AimPitchDeg, bAimNoseLock ? 1 : 0,
		       ViewYawRelDeg(), ViewPitch, BasePitchDeg, AimInX, AimInY, AimInFrames, Sens, TauUse, AimRecenters, MouseCapState,
		       FreeLookStateName(), FreeLookStarts, FreeLookReturnSec);
	}
}

'''
s = s[:i0] + NEW_TICKAIM + s[i1:]
wr(P, s, crlf)
print("ok")
