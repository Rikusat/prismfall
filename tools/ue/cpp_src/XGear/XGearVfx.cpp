#include "XGearVfx.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearGameMode.h"
#include "XGearTuning.h"

using namespace XGearTuning;

// 07_build_field.py が作る GlowColor パラメータ付きエミッシブ材（無ければ Vfx 全体を静かに無効化）
static const TCHAR* GlowMatPath = TEXT("/Game/XGear/Materials/M_XG_Glow.M_XG_Glow");

UMaterialInstanceDynamic* XGearMakeGlowMid(UObject* Outer, const FLinearColor& Color, float GlowK)
{
	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, GlowMatPath);
	if (!Base)
	{
		return nullptr;   // VSlice/V0 等・07 未実行マップ: 呼び出し側は無効化して挙動不変を保つ
	}
	UMaterialInstanceDynamic* Mid = UMaterialInstanceDynamic::Create(Base, Outer);
	Mid->SetVectorParameterValue(TEXT("GlowColor"), Color * GlowK);
	return Mid;
}

// ---------------------------------------------------------------- AXGearShardBurst
AXGearShardBurst::AXGearShardBurst()
{
	PrimaryActorTick.bCanEverTick = true;

	Shards = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Shards"));
	SetRootComponent(Shards);
	Shards->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shards->SetCastShadow(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cone(TEXT("/Engine/BasicShapes/Cone.Cone"));
	if (Cone.Succeeded())
	{
		Shards->SetStaticMesh(Cone.Object);   // 円錐 = 角ばった結晶片の最小近似（docs/21 §3e）
	}

	Flash = CreateDefaultSubobject<UPointLightComponent>(TEXT("Flash"));
	Flash->SetupAttachment(Shards);
	Flash->SetCastShadows(false);
	Flash->SetAttenuationRadius(14.f * M2CM);
}

bool AXGearShardBurst::SpawnBurst(UWorld* World, const FVector& Loc, const FLinearColor& Color,
                                  float ScaleMul)
{
	if (!World || !AXGearGameMode::VisualV8Enabled(World))
	{
		return false;
	}
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AXGearShardBurst* B = World->SpawnActor<AXGearShardBurst>(
		AXGearShardBurst::StaticClass(), Loc + FVector(0, 0, 60.f), FRotator::ZeroRotator, SP);
	if (!B)
	{
		return false;
	}
	B->Init(Color, ScaleMul);
	return true;
}

void AXGearShardBurst::Init(const FLinearColor& Color, float ScaleMul)
{
	ScaleK = FMath::Max(0.3f, ScaleMul);
	Mid = XGearMakeGlowMid(this, Color, VIS_ShardGlowK);
	if (!Mid)
	{
		// マテリアル不在 = 破片は出さないがコア閃だけは点光源で成立させる（[B3] 証明ログは呼び出し側）
		Flash->SetLightColor(Color.ToFColor(true));
		Flash->SetIntensity(VIS_ShardFlashLm);
		SetLifeSpan(VIS_ShardLifeSec);
		return;
	}
	Shards->SetMaterial(0, Mid);
	Flash->SetLightColor(Color.ToFColor(true));
	Flash->SetIntensity(VIS_ShardFlashLm);

	FRandomStream Rng(GetUniqueID());   // Date/乱数シードは actor 由来（再現に十分・外部時刻に依存しない）
	for (int32 i = 0; i < VIS_ShardCount; ++i)
	{
		// 放射方向: 全球のやや上向き寄り（雲が視界に残る = 滞留感）
		FVector Dir = Rng.GetUnitVector();
		Dir.Z = FMath::Abs(Dir.Z) * 0.8f + 0.2f;
		Dir.Normalize();
		const float Speed = VIS_ShardSpeedMps * Rng.FRandRange(0.35f, 1.0f) * M2CM;
		Vel.Add(Dir * Speed);
		SpinRate.Add(FRotator(Rng.FRandRange(-360, 360), Rng.FRandRange(-360, 360),
		                      Rng.FRandRange(-360, 360)));
		const float S = Rng.FRandRange(0.06f, 0.22f) * ScaleK;
		BaseScale.Add(S);
		FTransform T(FRotator(Rng.FRandRange(0, 360), Rng.FRandRange(0, 360), 0),
		             FVector(Rng.FRandRange(-40, 40), Rng.FRandRange(-40, 40), Rng.FRandRange(0, 60)),
		             FVector(S, S, S * 2.2f));   // 縦長円錐 = シャード感
		Shards->AddInstance(T);
	}
}

void AXGearShardBurst::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	LifeT += DeltaSeconds;
	const float Frac = FMath::Clamp(LifeT / VIS_ShardLifeSec, 0.f, 1.f);

	// コア閃 = 0.15s で急減衰 → 残照へ
	Flash->SetIntensity(VIS_ShardFlashLm * FMath::Exp(-LifeT / 0.15f)
	                    + VIS_ShardFlashLm * 0.04f * (1.f - Frac));

	const float Drag = FMath::Clamp(VIS_ShardDrag * DeltaSeconds, 0.f, 1.f);
	for (int32 i = 0; i < Vel.Num(); ++i)
	{
		FTransform T;
		if (!Shards->GetInstanceTransform(i, T, false))
		{
			continue;
		}
		Vel[i] *= (1.f - Drag);
		Vel[i].Z -= VIS_ShardGravityMps2 * M2CM * DeltaSeconds;
		T.SetLocation(T.GetLocation() + Vel[i] * DeltaSeconds);
		T.SetRotation((T.Rotator() + SpinRate[i] * DeltaSeconds).Quaternion());
		const float S = BaseScale[i] * (1.f - Frac * Frac);   // 終盤で縮んで消える
		T.SetScale3D(FVector(S, S, S * 2.2f));
		Shards->UpdateInstanceTransform(i, T, false, /*bMarkRenderStateDirty=*/i == Vel.Num() - 1);
	}
	if (LifeT >= VIS_ShardLifeSec)
	{
		Destroy();
	}
}

// ---------------------------------------------------------------- AXGearGroundDots
AXGearGroundDots::AXGearGroundDots()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void AXGearGroundDots::BeginPlay()
{
	Super::BeginPlay();
	if (!AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		return;
	}
	UStaticMesh* Sphere = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (!Sphere)
	{
		return;
	}
	// 巣中心（Tuning F1 節の数理ミラー: 方位 90/210/330・距離 120m）
	const float NestAng[3] = {90.f, 210.f, 330.f};
	FVector2D Nest[3];
	for (int32 i = 0; i < 3; ++i)
	{
		Nest[i] = FVector2D(F1JrCenterDistM * FMath::Cos(FMath::DegreesToRadians(NestAng[i])),
		                    F1JrCenterDistM * FMath::Sin(FMath::DegreesToRadians(NestAng[i]))) * M2CM;
	}
	for (int32 z = 0; z < 4; ++z)
	{
		UInstancedStaticMeshComponent* L = NewObject<UInstancedStaticMeshComponent>(this);
		L->SetupAttachment(RootComponent);
		L->RegisterComponent();
		L->SetStaticMesh(Sphere);
		L->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		L->SetCastShadow(false);
		if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, ZoneHue[z], VIS_DotGlowK))
		{
			L->SetMaterial(0, Mid);
		}
		DotLayers.Add(L);
	}
	int32 Placed = 0;
	FCollisionQueryParams P(SCENE_QUERY_STAT(GroundDots), false, this);
	for (float R = VIS_DotRingStepM; R < 200.f; R += VIS_DotRingStepM)
	{
		for (int32 k = 0; k < VIS_DotsPerRing; ++k)
		{
			const float A = 2.f * PI * k / VIS_DotsPerRing + R * 0.017f;   // リングごとに位相ずらし
			const FVector2D XY(R * M2CM * FMath::Cos(A), R * M2CM * FMath::Sin(A));
			int32 Zone = 3;
			for (int32 i = 0; i < 3; ++i)
			{
				if (FVector2D::Distance(XY, Nest[i]) / M2CM <= F1JrRadiusM)
				{
					Zone = i;
					break;
				}
			}
			FHitResult Hit;
			if (!GetWorld()->LineTraceSingleByChannel(Hit, FVector(XY.X, XY.Y, 15000.f),
			                                          FVector(XY.X, XY.Y, -15000.f), ECC_Visibility, P))
			{
				continue;
			}
			const float S = VIS_DotSizeM;
			DotLayers[Zone]->AddInstance(FTransform(FRotator::ZeroRotator,
				Hit.ImpactPoint + FVector(0, 0, 4.f), FVector(S, S, S * 0.35f)), true);
			++Placed;
		}
	}
	UE_LOG(LogTemp, Log, TEXT("[VIS] GroundDots %d 粒（リング %d 間隔 / ゾーン色 4 層 / 路面マーカー）"),
	       Placed, int32(VIS_DotRingStepM));
}

// ---------------------------------------------------------------- UXGearTrailComponent
UXGearTrailComponent::UXGearTrailComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UXGearTrailComponent::BeginPlay()
{
	Super::BeginPlay();
	if (!AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		SetComponentTickEnabled(false);
		return;
	}
	Mid = XGearMakeGlowMid(this, FLinearColor(0.25f, 0.55f, 2.0f), VIS_TrailGlowK);
	if (!Mid)
	{
		SetComponentTickEnabled(false);   // マテリアル不在マップでは無効（挙動不変）
		return;
	}
	Ribbon = NewObject<UInstancedStaticMeshComponent>(GetOwner(), TEXT("TrailRibbon"));
	Ribbon->RegisterComponent();
	Ribbon->SetUsingAbsoluteLocation(true);   // 軌跡はワールドに置き去りにする
	Ribbon->SetUsingAbsoluteRotation(true);
	Ribbon->SetWorldLocation(FVector::ZeroVector);
	Ribbon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ribbon->SetCastShadow(false);
	if (UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
	{
		Ribbon->SetStaticMesh(Cube);
	}
	Ribbon->SetMaterial(0, Mid);
	LastP = GetOwner()->GetActorLocation();
	bReady = true;
}

void UXGearTrailComponent::SetTrailColor(const FLinearColor& Color)
{
	if (Mid)
	{
		Mid->SetVectorParameterValue(TEXT("GlowColor"), Color * VIS_TrailGlowK);
	}
}

void UXGearTrailComponent::TickComponent(float DeltaTime, ELevelTick TickType,
                                         FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bReady)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();

	// 既存セグメントのフェード（幅を縮める。期限切れはゼロスケール）
	for (int32 i = 0; i < BornAt.Num(); ++i)
	{
		FTransform T;
		if (!Ribbon->GetInstanceTransform(i, T, true))
		{
			continue;
		}
		const float Age = float(Now - BornAt[i]);
		const float K = FMath::Clamp(1.f - Age / VIS_TrailLifeSec, 0.f, 1.f);
		FVector S = T.GetScale3D();
		S.Y = (VIS_TrailWidthM / 1.f) * K;      // Cube は 100cm 基準 → scale=実寸(m)
		S.Z = 0.02f * K;
		T.SetScale3D(S);
		Ribbon->UpdateInstanceTransform(i, T, true, /*bMarkRenderStateDirty=*/i == BornAt.Num() - 1);
	}

	AccT += DeltaTime;
	if (AccT < VIS_TrailSegSec)
	{
		return;
	}
	AccT = 0.f;
	const FVector P = GetOwner()->GetActorLocation();
	const FVector D = P - LastP;
	if (D.Size2D() / M2CM < VIS_TrailMinSpeedMps * VIS_TrailSegSec)
	{
		LastP = P;
		return;   // 低速では引かない（動画: 停止機体に軌跡はない）
	}
	const FVector Mid2 = (P + LastP) * 0.5f;
	const float Len = D.Size2D() / M2CM;
	FTransform T(FRotator(0.f, D.Rotation().Yaw, 0.f),
	             FVector(Mid2.X, Mid2.Y, P.Z - 0.35f * 0.5f * M2CM + VIS_TrailZOffsetM * M2CM),
	             FVector(Len * 1.15f, VIS_TrailWidthM, 0.02f));
	if (BornAt.Num() < VIS_TrailMax)
	{
		Ribbon->AddInstance(T, true);
		BornAt.Add(Now);
	}
	else
	{
		Ribbon->UpdateInstanceTransform(Head, T, true, true);
		BornAt[Head] = Now;
		Head = (Head + 1) % VIS_TrailMax;
	}
	LastP = P;
}
