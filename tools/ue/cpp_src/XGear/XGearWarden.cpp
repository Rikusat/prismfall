#include "XGearWarden.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVSGameMode.h"

using namespace XGearTuning;

extern int32 GXGearNaNResetCount;

AXGearWarden::AXGearWarden()
{
	PrimaryActorTick.bCanEverTick = true;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	Capsule->SetCapsuleSize(300.f, 600.f);                       // 12m 体の概形（判定は距離ベース）
	Capsule->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Capsule->SetCollisionObjectType(ECC_WorldDynamic);
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);      // 物理押し合いなし（執行は距離判定）
	SetRootComponent(Capsule);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Capsule);
	Mesh->SetRelativeLocation(FVector(0.f, 0.f, -600.f));        // モデル原点（底面）を接地側へ
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetCastShadow(false);
}

void AXGearWarden::BeginPlay()
{
	Super::BeginPlay();
	BaseZ = GetActorLocation().Z;
	// 現在位置から巡回リング上の最近角へ
	const FVector D = GetActorLocation() - PatrolCenter;
	PatrolAngleRad = FMath::Atan2(D.Y, D.X);
	UE_LOG(LogTemp, Warning, TEXT("[WARDEN] ACTIVE patrolR=%.0fm chase=%.1fm/s（🔴調整枠・裁定3）"),
	       WardenPatrolRadiusM, WardenChaseMps);
}

AXGearPawn* AXGearWarden::FindTarget() const
{
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (P && P->IsVulnerable() && !P->IsImmune())
	{
		return P;
	}
	return nullptr;
}

void AXGearWarden::SetState(EWardenState NewState)
{
	if (State == NewState)
	{
		return;
	}
	State = NewState;
	StateTimer = 0.f;
	static const TCHAR* Names[] = {TEXT("PATROL"), TEXT("DETECT"), TEXT("CHASE"), TEXT("ATTACK"), TEXT("RECOVER")};
	UE_LOG(LogTemp, Log, TEXT("[WARDEN] state=%s"), Names[static_cast<int32>(NewState)]);
}

void AXGearWarden::MoveTowards(const FVector& TargetLoc, float SpeedMps, float Dt)
{
	FVector Dir = TargetLoc - GetActorLocation();
	Dir.Z = 0.f;
	const FVector Step = Dir.GetSafeNormal() * SpeedMps * M2CM * Dt;   // 操舵の積分（NaN ゲート対象）
	FVector NewLoc = GetActorLocation() + Step;
	NewLoc.Z = BaseZ;
	SetActorLocation(NewLoc);
	if (!Dir.IsNearlyZero())
	{
		SetActorRotation(FRotator(0.f, Dir.Rotation().Yaw, 0.f));
	}
}

void AXGearWarden::GuardAgainstNaN()
{
	const FVector L = GetActorLocation();
	if (L.ContainsNaN() || L.SizeSquared2D() > FMath::Square(2000.f * M2CM))
	{
		++GXGearNaNResetCount;
		UE_LOG(LogTemp, Warning, TEXT("[WARDEN] NaN/逸脱を検知しリセット loc=%s (累計 %d)"),
		       *L.ToString(), GXGearNaNResetCount);
		SetActorLocation(PatrolCenter + FVector(WardenPatrolRadiusM * M2CM, 0.f, BaseZ));
		SetState(EWardenState::Patrol);
	}
}

void AXGearWarden::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Dt = FMath::Min(DeltaSeconds, MaxSimDt);   // D-3 安定化パターン
	StateTimer += Dt;

	AXGearPawn* Vulnerable = FindTarget();
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	AXGearPawn* Player = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	const float DistM = Player ? FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) / M2CM : 1e9f;

	switch (State)
	{
	case EWardenState::Patrol:
	{
		// 固定リング巡回（§2b.6 / 解析位置 = 積分なし）
		PatrolAngleRad += (WardenPatrolMps / WardenPatrolRadiusM) * Dt;
		const FVector P = PatrolCenter + FVector(FMath::Cos(PatrolAngleRad), FMath::Sin(PatrolAngleRad), 0.f)
			* WardenPatrolRadiusM * M2CM;
		SetActorLocation(FVector(P.X, P.Y, BaseZ));
		SetActorRotation(FRotator(0.f, FMath::RadiansToDegrees(PatrolAngleRad) + 90.f, 0.f));
		if (Vulnerable && DistM < WardenAggroRangeM)
		{
			Target = Vulnerable;
			SetState(EWardenState::Detect);
		}
		break;
	}
	case EWardenState::Detect:
	{
		AXGearPawn* T = Target.Get();
		if (!T || !T->IsVulnerable() || T->IsImmune() || DistM > WardenDeaggroRangeM)
		{
			SetState(EWardenState::Patrol);
			break;
		}
		// R-3 テレグラフ: 索敵ビーム（§2b.2 DETECT）
		DrawDebugLine(GetWorld(), GetActorLocation() + FVector(0, 0, 600.f),
		              T->GetActorLocation(), FColor::Red, false, -1.f, 0, 8.f);
		if (StateTimer >= WardenDetectSec)
		{
			SetState(EWardenState::Chase);
		}
		break;
	}
	case EWardenState::Chase:
	{
		AXGearPawn* T = Target.Get();
		if (!T || !T->IsVulnerable() || T->IsImmune() || DistM > WardenDeaggroRangeM)
		{
			SetState(EWardenState::Patrol);
			break;
		}
		MoveTowards(T->GetActorLocation(), WardenChaseMps, Dt);   // 🔴 調整枠の本体（裁定3）
		if (FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM < WardenAttackRangeM)
		{
			SetState(EWardenState::Attack);
		}
		break;
	}
	case EWardenState::Attack:
	{
		// windup 1.2s = 回避窓（§2b.2）。打撃範囲を予告表示（R-3: 段階的に強めるの最終段）
		DrawDebugCylinder(GetWorld(), FVector(GetActorLocation().X, GetActorLocation().Y, 5.f),
		                  FVector(GetActorLocation().X, GetActorLocation().Y, 50.f),
		                  WardenAttackRangeM * M2CM, 32, FColor::Red, false, -1.f, 0, 6.f);
		// B-3: 「ハンマーが見える」— windup 中は 12m 体全体が振りかぶる（リフト）→ 命中時に叩きつけ
		const float Raise = WardenSlamLiftCm * FMath::Clamp(StateTimer / WardenWindupSec, 0.f, 1.f);
		Mesh->SetRelativeLocation(FVector(0.f, 0.f, -600.f + Raise));
		if (StateTimer >= WardenWindupSec)
		{
			Mesh->SetRelativeLocation(FVector(0.f, 0.f, -600.f));   // 叩きつけ（即座に落とす）
			DrawDebugSphere(GetWorld(), GetActorLocation() + FVector(0, 0, 50.f),
			                WardenAttackRangeM * M2CM, 24, FColor::Red, false, 0.5f, 0, 10.f);
			AXGearPawn* T = Target.Get();
			const bool bHit = T && T->IsVulnerable() && !T->IsImmune()
				&& FVector::Dist2D(T->GetActorLocation(), GetActorLocation()) / M2CM < WardenAttackRangeM * 1.2f;
			if (bHit)
			{
				UE_LOG(LogTemp, Warning, TEXT("[WARDEN] ATTACK 命中 → 執行"));
				T->ExecuteKill(this);
			}
			else
			{
				UE_LOG(LogTemp, Log, TEXT("[WARDEN] ATTACK 空振り（回避成功）"));
			}
			SetState(EWardenState::Recover);
		}
		break;
	}
	case EWardenState::Recover:
	{
		if (StateTimer >= WardenRecoverSec)
		{
			const FVector D = GetActorLocation() - PatrolCenter;
			PatrolAngleRad = FMath::Atan2(D.Y, D.X);
			SetState(EWardenState::Patrol);
		}
		break;
	}
	}

	// プレイヤー側の回復条件（§2b.4「Guardian 非 aggro 時のみ」）へ状態を供給
	if (Player)
	{
		Player->SetChasedByWarden(State != EWardenState::Patrol && Target.Get() == Player);
	}

	GuardAgainstNaN();
}
