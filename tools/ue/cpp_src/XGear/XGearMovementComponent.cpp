#include "XGearMovementComponent.h"

#include "Components/CapsuleComponent.h"
#include "GameFramework/Pawn.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

UXGearMovementComponent::UXGearMovementComponent()
{
	// FloatingPawnMovement 側の加速モデルは使わない（TickComponent を置換）が、
	// 速度上限だけはエンジン側の飛行制限にも効くので合わせておく
	MaxSpeed = MoveSpeedMaxMps * M2CM;
}

float UXGearMovementComponent::GroundZ() const
{
	if (!UpdatedComponent)
	{
		return 0.f;
	}
	const FVector From = UpdatedComponent->GetComponentLocation();
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearHover), false, GetOwner());
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, From - FVector(0, 0, 10.f * M2CM),
	                                         ECC_Visibility, Params))
	{
		return Hit.ImpactPoint.Z;
	}
	return 0.f;
}

void UXGearMovementComponent::TickComponent(float DeltaTime, ELevelTick TickType,
                                            FActorComponentTickFunction* ThisTickFunction)
{
	// 🔴 UFloatingPawnMovement の加速モデル（Acceleration/Deceleration）は通さず、
	//    docs/02 §1c.1 の式で置換する。基底の Tick は UPawnMovementComponent まで。
	UPawnMovementComponent::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!PawnOwner || !UpdatedComponent || ShouldSkipUpdate(DeltaTime))
	{
		return;
	}

	// 🔴 NaN 事故対応（2026-08-14 D-3 実測）: ヒッチで dt が跳ねると高度 PD が発散する。
	// ①dt をクランプ ②位置/速度の NaN・逸脱は検知してリセット（発散の伝播を断つ）
	DeltaTime = FMath::Min(DeltaTime, MaxSimDt);

	const FVector Loc = UpdatedComponent->GetComponentLocation();
	const bool bBadLoc = Loc.ContainsNaN()
		|| FMath::Abs(Loc.Z) > 1000.f * M2CM
		|| Loc.SizeSquared2D() > FMath::Square(2000.f * M2CM);
	if (Velocity.ContainsNaN() || bBadLoc)
	{
		extern int32 GXGearNaNResetCount;
		++GXGearNaNResetCount;
		UE_LOG(LogTemp, Warning,
		       TEXT("XGearMovement: NaN/逸脱を検知しリセット actor=%s loc=%s vel=%s (累計 %d)"),
		       *PawnOwner->GetName(), *Loc.ToString(), *Velocity.ToString(), GXGearNaNResetCount);
		Velocity = FVector::ZeroVector;
		// v3: 復帰先は分散リング（同一点に重ねると同心カプセルの接触法線が退化し NaN を再生産する）
		FVector ResetLoc(0.f, 0.f, 150.f);
		if (const AXGearPawn* GearPawn = Cast<AXGearPawn>(PawnOwner))
		{
			ResetLoc = GearPawn->ScatterResetLocation();
		}
		UpdatedComponent->SetWorldLocation(ResetLoc, false, nullptr, ETeleportType::TeleportPhysics);
		return;
	}

	// D-3: クライアントの受信側（他者の機体）は dead reckoning のみ —
	// 受信スナップ間を最後に受け取った速度で外挿する（位置スナップは ReplicatedMovement が上書き）。
	// FloatingPawnMovement 系にはエンジン側の平滑化がないため、この最小補間を自前で持つ。
	if (PawnOwner->GetLocalRole() == ROLE_SimulatedProxy)
	{
		Velocity = PawnOwner->GetReplicatedMovement().LinearVelocity;
		FHitResult ProxyHit;
		SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, ProxyHit);
		UpdateComponentVelocity();
		return;
	}

	const FVector Input = ConsumeInputVector().GetClampedToMaxSize(1.f);
	FVector V = Velocity;

	// 加速: a = thrust × dir（§1c.1）
	V += Input * (ThrustMps2 * M2CM) * DeltaTime;

	// 抗力: v -= v × hover_drag × dt（摩擦ではない。水平成分のみ）
	const float Drag = FMath::Clamp(HoverDrag * DeltaTime, 0.f, 1.f);
	V.X *= (1.f - Drag);
	V.Y *= (1.f - Drag);

	// 速度上限（水平のみ。§1c.1）
	FVector H(V.X, V.Y, 0.f);
	const float MaxCms = MoveSpeedMaxMps * M2CM;
	if (H.SizeSquared() > FMath::Square(MaxCms))
	{
		H = H.GetSafeNormal() * MaxCms;
		V.X = H.X;
		V.Y = H.Y;
	}

	// 高度: z → hover_height に PD 制御で追従（§1c.1。カプセル底面が地面+0.15m）
	// 🔴 減衰は半陰的（÷(1+d·dt)）にする。陽的（−d·V·dt）は dt が大きいと符号反転して発散する
	//    （D-3 の NaN 事故の根本原因）。誤差もクランプし、トレース失敗時の暴走を防ぐ。
	float HalfHeight = 0.f;
	if (const UCapsuleComponent* Cap = Cast<UCapsuleComponent>(UpdatedComponent))
	{
		HalfHeight = Cap->GetScaledCapsuleHalfHeight();
	}
	const float TargetZ = GroundZ() + HoverHeightM * M2CM + HalfHeight;
	const float ErrZ = FMath::Clamp(TargetZ - UpdatedComponent->GetComponentLocation().Z,
	                                -HoverErrClampM * M2CM, HoverErrClampM * M2CM);
	V.Z = (V.Z + HoverStiffness * ErrZ * DeltaTime) / (1.f + HoverDamping * DeltaTime);

	// 絶対上限（ノックバック多重加算・想定外の発散の最終防壁）
	V = V.GetClampedToMaxSize(SpeedHardCapMps * M2CM);

	// 非正規化数フラッシュ: 指数減衰で 1e-38 級まで縮んだ速度を明示的に 0 にする（v3・仮説 A-1 の遮断）
	if (V.SizeSquared() < 1e-6f)
	{
		V = FVector::ZeroVector;
	}

	Velocity = V;

	FHitResult Hit;
	SafeMoveUpdatedComponent(Velocity * DeltaTime, UpdatedComponent->GetComponentQuat(), true, Hit);
	if (Hit.IsValidBlockingHit())
	{
		SlideAlongSurface(Velocity * DeltaTime, 1.f - Hit.Time, Hit.Normal, Hit, true);
		Velocity = FVector::VectorPlaneProject(Velocity, Hit.Normal);
	}
	UpdateComponentVelocity();
}
