#include "XGearCCPawn.h"
#include "XGearCCGameMode.h"
#include "XGearCCMovement.h"
#include "XGearCCTuning.h"
#include "XGearLook.h"          // 世界の見え（質感の版）= 全モード共通（docs/78 §3.0 の ①）
#include "XGearShell.h"         // シェルの状態を読むだけ（確認部屋 / 試合 以外は止まる）
#include "XGearSpringArm.h"     // 前後の遅れを打ち消すアーム（部品）
#include "AssetRegistry/AssetRegistryModule.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "UObject/ConstructorHelpers.h"

using namespace XGearCC;

// ---- カメラの CFG（-1 = XGearCCTuning の値）。Ric が部屋で動かす ----
static float GXGearCCCamArmK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCamArmK(TEXT("xgear.CCCamArmK"), GXGearCCCamArmK,
	TEXT("CC: カメラのアーム長 = これ × max(船幅, 0.6 × 船長)（-1 = 既定 1.5）"));
static float GXGearCCCamHeight = -999.f;
static FAutoConsoleVariableRef CVarXGearCCCamHeight(TEXT("xgear.CCCamHeight"), GXGearCCCamHeight,
	TEXT("CC: カメラの注視点の高さ m（-999 = 既定 0.45）"));
static float GXGearCCCamPitch = -999.f;
static FAutoConsoleVariableRef CVarXGearCCCamPitch(TEXT("xgear.CCCamPitch"), GXGearCCCamPitch,
	TEXT("CC: カメラのピッチ °（-999 = 既定 -8）"));
static float GXGearCCCamFov = -1.f;
static FAutoConsoleVariableRef CVarXGearCCCamFov(TEXT("xgear.CCCamFov"), GXGearCCCamFov,
	TEXT("CC: カメラの画角 °（-1 = 既定 88）"));
static int32 GXGearCCCamCollide = 1;
static FAutoConsoleVariableRef CVarXGearCCCamCollide(TEXT("xgear.CCCamCollide"), GXGearCCCamCollide,
	TEXT("CC: カメラが壁の手前で止まる（1 = 既定 / 0 = 壁を抜ける）"));
static int32 GXGearCCCamCfgSerial = 0;
static FAutoConsoleCommand CmdXGearCCCamApply(TEXT("xgear.CCCamApply"),
	TEXT("CC: xgear.CCCam* を変えたあとに呼ぶ（次のフレームで反映）"),
	FConsoleCommandDelegate::CreateLambda([]() { ++GXGearCCCamCfgSerial; }));

static UStaticMesh* CCLoadMeshIn(const FString& Dir)
{
	TArray<FAssetData> Found;
	if (IAssetRegistry* AR = IAssetRegistry::Get())
	{
		AR->GetAssetsByPath(FName(*Dir), Found, true);
	}
	for (const FAssetData& A : Found)
	{
		if (A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh")))
		{
			return Cast<UStaticMesh>(A.GetAsset());
		}
	}
	return nullptr;
}

AXGearCCPawn::AXGearCCPawn()
{
	PrimaryActorTick.bCanEverTick = true;

	Hull = CreateDefaultSubobject<UBoxComponent>(TEXT("Hull"));
	Hull->SetCollisionProfileName(TEXT("Pawn"));
	Hull->SetBoxExtent(FVector(160.f, 100.f, 42.f));
	SetRootComponent(Hull);

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Hull);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 当たりは船体の箱だけ
	Body->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Body->SetStaticMesh(Cube.Object);   // 資産が無いときの仮の形（箱）。ApplyGear が差し替える
	}

	UnderGlow = CreateDefaultSubobject<UPointLightComponent>(TEXT("UnderGlow"));
	UnderGlow->SetupAttachment(Hull);
	UnderGlow->SetCastShadows(false);
	UnderGlow->SetIntensity(UnderGlowLm);
	UnderGlow->SetAttenuationRadius(UnderGlowRadiusM * M2Cm);
	UnderGlow->SetSourceRadius(40.f);

	Headlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Headlight"));
	Headlight->SetupAttachment(Hull);
	Headlight->SetCastShadows(false);
	Headlight->SetIntensity(HeadlightLm * HeadlightOtherMul);
	Headlight->SetAttenuationRadius(HeadlightRangeM * M2Cm);
	Headlight->SetInnerConeAngle(HeadlightInnerDeg);
	Headlight->SetOuterConeAngle(HeadlightOuterDeg);
	Headlight->SetRelativeRotation(FRotator(HeadlightPitchDeg, 0.f, 0.f));

	Arm = CreateDefaultSubobject<UXGearSpringArm>(TEXT("Arm"));
	Arm->SetupAttachment(Hull);
	Arm->bUsePawnControlRotation = false;
	Arm->bInheritPitch = false;
	Arm->bInheritRoll = false;
	Arm->bInheritYaw = true;
	Arm->bEnableCameraLag = true;
	Arm->bEnableCameraRotationLag = true;
	Arm->CameraLagSpeed = CamLagSpeed;
	Arm->CameraRotationLagSpeed = CamRotLagSpeed;
	Arm->LagCompFwd = 1.f;                 // 前後の遅れは打ち消す（PRISMFALL の候補 4 と同じ扱い）

	Cam = CreateDefaultSubobject<UCameraComponent>(TEXT("Cam"));
	Cam->SetupAttachment(Arm);

	Move = CreateDefaultSubobject<UXGearCCMovement>(TEXT("Move"));
	Move->UpdatedComponent = Hull;

	bUseControllerRotationYaw = false;
	AutoPossessAI = EAutoPossessAI::Disabled;
}

UPawnMovementComponent* AXGearCCPawn::GetMovementComponent() const
{
	return Move;
}

void AXGearCCPawn::Configure(int32 InTeam, int32 InRole, const FString& InGearKey)
{
	Team = InTeam;
	GearKey = InGearKey;
	ApplyRole(InRole);
	ApplyGear(GearKey);
	ApplyTeamLook();
}

void AXGearCCPawn::BeginPlay()
{
	Super::BeginPlay();
	ApplyRole(RoleIdx);
	// 自機の BeginPlay はフレーム 0 = 資産の登録簿がまだ答えないことがある。ここで見つからなくても行は出さない
	// （GameMode の最初の Tick と、下の再試行が入れ直す。最終の状態は GameMode の [CC-GEAR-SUM] が数える）
	ApplyGear(GearKey, true);
	ApplyCameraCfg();
	SnapToFloor();
}

void AXGearCCPawn::ApplyRole(int32 InRole)
{
	RoleIdx = FMath::Clamp(InRole, 0, RoleCount() - 1);
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	// 上限は真実源（GameMode）から。GameMode が無い場面（単体の試験）だけ表の値
	const float Mob = 1.f + MobCompress * (Roles[RoleIdx].Mob - 1.f);
	Move->VMaxMps = GM ? GM->RoleVMax(RoleIdx) : VMax100 * Mob;
	Move->AccMps2 = GM ? GM->RoleAcc(RoleIdx) : Acc100 * Mob;
	Move->Omega0Deg = GM ? GM->RoleOmega0(RoleIdx) : Omega0Deg100 * Mob;
}

void AXGearCCPawn::ApplyGear(const FString& Key, bool bQuietIfMissing)
{
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	FString K = Key;
	bool bSub = false;
	if (K.IsEmpty() && GM)
	{
		K = GM->GearKeyForRole(RoleIdx, &bSub);
	}
	GearKey = K;
	UStaticMesh* M = K.IsEmpty() ? nullptr : CCLoadMeshIn(FString::Printf(TEXT("/Game/XGear/AI/%s"), *K));
	float YawFix = 0.f;
	const bool bHaveFix = (GM && M) ? GM->GearYawFix(K, YawFix) : false;
	FVector Org = FVector::ZeroVector, Ext(50.0, 31.0, 13.0);
	if (M)
	{
		Body->SetStaticMesh(M);
		const FBoxSphereBounds B = M->GetBounds();
		Org = B.Origin;
		Ext = B.BoxExtent;
		bGearLoaded = true;
	}
	else
	{
		// 仮の形（箱 100cm 立方）: ASSAULT の比（長 0.983 : 幅 0.625 : 高 0.263）に合わせる
		Ext = FVector(50.f, 50.f, 50.f);
		bGearLoaded = false;
	}
	GearYawFixDeg = YawFix;
	const float C = FMath::Abs(FMath::Cos(FMath::DegreesToRadians(YawFix)));
	const float S = FMath::Abs(FMath::Sin(FMath::DegreesToRadians(YawFix)));
	FVector Scale3(1.f);
	float ExL, ExW, ExH;
	if (M)
	{
		const float EX = float(Ext.X), EY = float(Ext.Y), EZ = float(Ext.Z);
		const float RX = C * EX + S * EY;             // 機首の向き（+X）に沿った半長
		const float RY = S * EX + C * EY;
		const float Sc = HullLongestM * M2Cm / (2.f * FMath::Max3(RX, RY, EZ));
		Scale3 = FVector(Sc);
		ExL = RX * Sc; ExW = RY * Sc; ExH = EZ * Sc;
	}
	else
	{
		ExL = HullLongestM * M2Cm * 0.5f; ExW = ExL * (0.625f / 0.983f); ExH = ExL * (0.263f / 0.983f);
		Scale3 = FVector(ExL / 50.f, ExW / 50.f, ExH / 50.f);
	}
	const float BoxH = FMath::Max(ExH, HullMinHalfHM * M2Cm);
	Hull->SetBoxExtent(FVector(ExL, ExW, BoxH), false);
	Body->SetRelativeScale3D(Scale3);
	Body->SetRelativeRotation(FRotator(0.f, YawFix, 0.f));
	const FVector OrgS = FRotator(0.f, YawFix, 0.f).RotateVector(Org * Scale3);
	Body->SetRelativeLocation(FVector(-OrgS.X, -OrgS.Y, -OrgS.Z + double(ExH - BoxH)));
	HullLenM = 2.f * ExL / M2Cm;
	HullWidM = 2.f * ExW / M2Cm;
	HullHgtM = 2.f * ExH / M2Cm;
	Move->HalfHeightCm = BoxH;
	UnderGlow->SetRelativeLocation(FVector(0.f, 0.f, -BoxH + UnderGlowZM * M2Cm));
	Headlight->SetRelativeLocation(FVector(ExL - 15.f, 0.f, 0.f));
	ApplyCameraCfg();
	if (!M && bQuietIfMissing)
	{
		return;
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[CC-GEAR] %s 役割=%s 鍵=%s%s ｜ メッシュ=%s ｜ 機首の補正 %.0f°%s ｜ 船体 長 %.2f × 幅 %.2f × 高 %.2f m（最長辺 %.1fm へ等倍 ×%.3f）")
	       TEXT(" ｜ 当たりの箱 半 %.2f × %.2f × %.2f m ｜ 胴体の相対ヨー %.1f°（動かさない = 自転なし）"),
	       *GetName(), Roles[RoleIdx].Key, K.IsEmpty() ? TEXT("(無し)") : *K,
	       bSub ? TEXT("（🔴 この役割の資産が無い → ASSAULT の資産で代用）") : TEXT(""),
	       M ? *M->GetName() : TEXT("🔴 無い（仮の箱）"), YawFix,
	       (M && !bHaveFix) ? TEXT("（🔴 cc_gears.txt に無い = 0 と置いた）") : TEXT(""),
	       HullLenM, HullWidM, HullHgtM, HullLongestM, Scale3.X, ExL / M2Cm, ExW / M2Cm, BoxH / M2Cm,
	       BodyRelYawDeg());
}

void AXGearCCPawn::ApplyCameraCfg()
{
	const float ArmK = GXGearCCCamArmK > 0.f ? GXGearCCCamArmK : CamArmK;
	const float HgtM = GXGearCCCamHeight > -900.f ? GXGearCCCamHeight : CamHeightM;
	const float Pitch = GXGearCCCamPitch > -900.f ? GXGearCCCamPitch : CamPitchDeg;
	const float Fov = GXGearCCCamFov > 0.f ? GXGearCCCamFov : CamFovDeg;
	Arm->TargetArmLength = ArmK * FMath::Max(HullWidM, 0.6f * HullLenM) * M2Cm;
	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm));
	Arm->SetRelativeRotation(FRotator(Pitch, 0.f, 0.f));
	Arm->bDoCollisionTest = (GXGearCCCamCollide != 0);
	Arm->ProbeSize = 14.f;
	Cam->SetFieldOfView(Fov);
	CamCfgSeen = GXGearCCCamCfgSerial;
	if (IsPlayerControlled())
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)）/ 注視点の高さ %.2fm / ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d"),
		       Arm->TargetArmLength / M2Cm, ArmK, HullWidM, HullLenM, HgtM, Pitch, Fov, GXGearCCCamCollide);
	}
}

void AXGearCCPawn::ApplyTeamLook()
{
	AXGearCCGameMode* GM = AXGearCCGameMode::Get(GetWorld());
	const FLinearColor Col = bHasColorOverride ? ColorOverride : (GM ? GM->TeamColor(Team) : Neutral);
	const bool bMe = IsPlayerControlled();
	UnderGlow->SetLightColor(Col, true);
	UnderGlow->SetIntensity(UnderGlowLm * (GM ? GM->GlowMul() : 1.f));
	const FLinearColor Hl = FMath::Lerp(Neutral, Col, HeadlightTeamMix);
	Headlight->SetLightColor(Hl, true);
	Headlight->SetIntensity(HeadlightLm * (bMe ? 1.f : HeadlightOtherMul) * (GM ? GM->HeadMul() : 1.f));
	if (!bMe)
	{
		UnderGlow->SetMaxDrawDistance(LightCullM * M2Cm);
		UnderGlow->SetMaxDistanceFadeRange(50.f * M2Cm);
		Headlight->SetMaxDrawDistance(LightCullM * M2Cm);
		Headlight->SetMaxDistanceFadeRange(50.f * M2Cm);
	}
	else
	{
		UnderGlow->SetMaxDrawDistance(0.f);
		Headlight->SetMaxDrawDistance(0.f);
	}
	bLookApplied = (GM != nullptr);
}

void AXGearCCPawn::SetHeadlightOn(bool bOn)
{
	Headlight->SetVisibility(bOn);
}

bool AXGearCCPawn::IsFrozenByShell() const
{
	// シェルが居るなら、確認部屋か試合のときだけ動く（選択画面・終了画面では止まる）。
	// シェルの凍結（SetPawnsFrozen）は AXGearPawn しか数えないので、CC の機体は自分でシェルを読む
	for (TActorIterator<AXGearShell> It(GetWorld()); It; ++It)
	{
		return !(It->IsPracticeLive() || It->IsMatchLive());
	}
	return false;
}

void AXGearCCPawn::SetDrive(float Throttle, float Steer, bool bBrake)
{
	Move->Throttle = Throttle;
	Move->Steer = Steer;
	Move->bBrake = bBrake;
}

void AXGearCCPawn::SnapToFloor()
{
	FHitResult Hit;
	FCollisionQueryParams P(SCENE_QUERY_STAT(XGearCCSnap), false, this);
	const FVector L = GetActorLocation();
	const float Half = Hull->GetScaledBoxExtent().Z;
	if (GetWorld()->LineTraceSingleByChannel(Hit, FVector(L.X, L.Y, L.Z + 2000.f), FVector(L.X, L.Y, L.Z - 5000.f),
	                                         ECC_Visibility, P))
	{
		SetActorLocation(FVector(L.X, L.Y, Hit.ImpactPoint.Z + HoverM * M2Cm + Half), false, nullptr,
		                 ETeleportType::TeleportPhysics);
	}
}

void AXGearCCPawn::PlaceAt(const FVector2D& InMapXY, float InMapYawDeg)
{
	Move->StopNow();
	const FVector W = AXGearCCGameMode::MapToWorld(InMapXY, GetActorLocation().Z);
	SetActorLocationAndRotation(W, FRotator(0.f, AXGearCCGameMode::MapYawToWorld(InMapYawDeg), 0.f), false, nullptr,
	                            ETeleportType::TeleportPhysics);
	SnapToFloor();
	LagHoldFrames = 3;
}

FVector2D AXGearCCPawn::MapXY() const
{
	return AXGearCCGameMode::WorldToMap(GetActorLocation());
}

float AXGearCCPawn::MapYawDeg() const
{
	return FRotator::NormalizeAxis(-GetActorRotation().Yaw);
}

float AXGearCCPawn::SpeedMps() const
{
	return Move ? Move->Velocity.Size2D() / M2Cm : 0.f;
}

float AXGearCCPawn::BodyRelYawDeg() const
{
	return Body ? FRotator::NormalizeAxis(Body->GetRelativeRotation().Yaw - GearYawFixDeg) : 0.f;
}

void AXGearCCPawn::PollInput(float Dt)
{
	APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		SetDrive(0.f, 0.f, true);
		return;
	}
	float T = (PC->IsInputKeyDown(EKeys::W) ? 1.f : 0.f) + (PC->IsInputKeyDown(EKeys::S) ? -1.f : 0.f);
	const float St = (PC->IsInputKeyDown(EKeys::D) ? 1.f : 0.f) - (PC->IsInputKeyDown(EKeys::A) ? 1.f : 0.f);
	const bool bBr = PC->IsInputKeyDown(EKeys::LeftAlt) || PC->IsInputKeyDown(EKeys::SpaceBar);
	if (FMath::IsNearlyZero(T) && !bBr && AXGearCCGameMode::IdleFwdOn())
	{
		T = IdleFwdK;   // アイドリング前進（操縦されている機体だけ）
	}
	SetDrive(T, St, bBr);
}

void AXGearCCPawn::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bLookApplied)
	{
		ApplyRole(RoleIdx);
		ApplyTeamLook();
	}
	if (CamCfgSeen != GXGearCCCamCfgSerial)
	{
		ApplyCameraCfg();
	}
	// 資産の形がまだ無い（鍵は在る）→ 0.5 秒おきに探し直す。最後の 1 回だけ行を出す（見つからなければ 🔴 の行が残る）
	if (!bGearLoaded && !GearKey.IsEmpty() && GearRetryLeft > 0)
	{
		GearRetryT -= DeltaSeconds;
		if (GearRetryT <= 0.f)
		{
			GearRetryT = 0.5f;
			--GearRetryLeft;
			ApplyGear(GearKey, GearRetryLeft > 0);
		}
	}
	// 置き直しの直後の数フレームはカメラの遅れを切る（アームは遅れが切れている間、前の位置を今の位置で上書きする）
	const bool bLag = (LagHoldFrames <= 0);
	if (LagHoldFrames > 0) { --LagHoldFrames; }
	Arm->bEnableCameraLag = bLag;
	Arm->bEnableCameraRotationLag = bLag;
	const bool bMe = IsPlayerControlled();
	if (IsFrozenByShell())
	{
		SetDrive(0.f, 0.f, true);
	}
	else if (!bRigDriven)
	{
		if (bMe)
		{
			PollInput(DeltaSeconds);
		}
		else
		{
			SetDrive(0.f, 0.f, true);   // 置いてあるだけの機体は動かない（bot は C-3）
		}
	}
	if (bMe && Cam)
	{
		// 世界の見え（質感の版）は全モード共通。項目ごとに「上書きする / しない」を毎回書く
		const bool bLook = XGearLook::WantsCameraPP();
		Cam->PostProcessBlendWeight = bLook ? 1.f : 0.f;
		if (bLook)
		{
			XGearLook::ApplyCameraPP(Cam->PostProcessSettings, GetWorld());
		}
		LogT -= DeltaSeconds;
		if (LogT <= 0.f)
		{
			LogT = 1.f;
			const FVector2D P = MapXY();
			UE_LOG(LogTemp, Log,
			       TEXT("[CC-PAWN] t=%.1f 位置 (%.1f, %.1f) 向き %.1f° 速さ %.2f m/s（前後 %.2f / 横 %.2f）舵 %.1f°/s 入力 T=%.2f S=%.2f B=%d")
			       TEXT(" ｜ 胴体の相対ヨー %.2f° ｜ 壁 %d 回 ｜ 役割 %s"),
			       GetWorld()->GetTimeSeconds(), P.X, P.Y, MapYawDeg(), SpeedMps(), Move->FwdSpeedMps, Move->SideSpeedMps,
			       Move->YawRateDeg, Move->Throttle, Move->Steer, Move->bBrake ? 1 : 0, BodyRelYawDeg(), Move->WallHits,
			       Roles[RoleIdx].Key);
		}
	}
}
