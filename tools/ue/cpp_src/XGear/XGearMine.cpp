#include "XGearMine.h"
#include "XGearGTProbe.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "EngineUtils.h"
#include "Materials/MaterialInterface.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

AXGearMine::AXGearMine()
{
	PrimaryActorTick.bCanEverTick = true;
	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	SetRootComponent(Sphere);
	Sphere->SetSphereRadius(MINE_RadiusM * M2CM);
	Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sphere->SetCollisionResponseToAllChannels(ECR_Overlap);
	Sphere->SetGenerateOverlapEvents(true);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Sphere);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Sphere);
	Glow->SetIntensity(3500.f);
	Glow->SetAttenuationRadius(14.f * M2CM);
	Glow->SetLightColor(FLinearColor(1.0f, 0.35f, 0.10f).ToFColor(true));
	Glow->SetCastShadows(false);
	// v13 施策A: 描画スレッド律速（実測 render 21.0ms）への対処 = **動的ライトの距離カリング**。
	//   経済アクタが増えて常時ライトが 24 個増えていた（オーブ 7 + 機雷 13 + 寄生 4）。
	Glow->SetMaxDrawDistance(VIS_LightCullM * M2CM);
	Glow->SetMaxDistanceFadeRange(40.f * M2CM);
}

void AXGearMine::BeginPlay()
{
	Super::BeginPlay();
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Mesh->SetStaticMesh(Sph);
		Mesh->SetWorldScale3D(FVector(MINE_RadiusM * 2.f * 0.75f));
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_MineGlow.M_XG_MineGlow")))
	{
		Mesh->SetMaterial(0, M);
	}
	ArmTimer = MINE_ArmSec;
	UE_LOG(LogTemp, Log, TEXT("[MINE] 設置 %s（%s / %.0f, %.0fm）"),
	       *GetName(), *SpawnTag, GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM);
}

void AXGearMine::SetMineActive(bool bActive)
{
	Mesh->SetVisibility(bActive);
	Glow->SetVisibility(bActive);
	Sphere->SetGenerateOverlapEvents(bActive);
}

void AXGearMine::SetEnvLightDim(float K)
{
	if (Glow)
	{
		Glow->SetVisibility(K > 0.02f);
	}
}

void AXGearMine::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Mine.Tick");
	Super::Tick(DeltaSeconds);
	if (RespawnTimer > 0.f)
	{
		RespawnTimer -= DeltaSeconds;
		if (RespawnTimer <= 0.f)
		{
			SetMineActive(true);
			ArmTimer = MINE_ArmSec;
			UE_LOG(LogTemp, Log, TEXT("[MINE] 再出現 %s（%s）"), *GetName(), *SpawnTag);
		}
		return;
	}
	if (ArmTimer > 0.f)
	{
		ArmTimer -= DeltaSeconds;
	}
	// 「そこに在る」ことが読めるよう脈動（R-3 = 危険は可視化する）
	Pulse += DeltaSeconds * 3.4f;
	Glow->SetIntensity(2600.f + 1400.f * FMath::Sin(Pulse));
}

void AXGearMine::NotifyActorBeginOverlap(AActor* OtherActor)
{
	Super::NotifyActorBeginOverlap(OtherActor);
	if (RespawnTimer > 0.f || ArmTimer > 0.f)
	{
		return;
	}
	AXGearPawn* P = Cast<AXGearPawn>(OtherActor);
	if (!P || P->IsDying())
	{
		return;   // Guardian / Mob は Pawn ではないので自然に無効（docs/27 E-2 の設計どおり）
	}
	Detonate(P);
}

void AXGearMine::Detonate(AXGearPawn* Trigger)
{
	const FVector C = GetActorLocation();
	int32 NHit = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* P = *It;
		if (!P || P->IsDying() || P->IsImmune())
		{
			continue;
		}
		const float DistM = FVector::Dist(P->GetActorLocation(), C) / M2CM;
		if (DistM > MINE_BlastRM)
		{
			continue;
		}
		// 距離減衰（中心 1.0 → 縁 0.15）。起爆者はさらに MINE_SelfMul（自爆リスク）
		float K = FMath::Lerp(1.0f, 0.15f, FMath::Clamp(DistM / MINE_BlastRM, 0.f, 1.f));
		const bool bSelf = (P == Trigger);
		if (bSelf)
		{
			K *= MINE_SelfMul;
		}
		FVector Away = P->GetActorLocation() - C;
		Away.Z = 0.f;
		Away = Away.GetSafeNormal();
		if (Away.IsNearlyZero())
		{
			Away = P->GetActorForwardVector() * -1.f;
		}
		// 🔴 死の経路は執行のみ = 不変。HP は 1 を下限にして「崩す」だけに留める
		P->ApplyClashKnockback(Away, MINE_KnockMps * K);
		P->ApplyRpmShock(MINE_RpmShock * K);
		const float Before = P->HP;
		P->HP = FMath::Max(1.f, P->HP - MINE_Damage * K);
		++NHit;
		UE_LOG(LogTemp, Warning,
		       TEXT("[MINE] 爆風 %s → %s%s 距離%.1fm k=%.2f HP %.0f→%.0f ノック%.1fm/s RPMショック%.2f"),
		       *GetName(), *P->GetName(), bSelf ? TEXT("（起爆者=自爆）") : TEXT(""),
		       DistM, K, Before, P->HP, MINE_KnockMps * K, MINE_RpmShock * K);
	}
	AXGearShardBurst::SpawnBurst(GetWorld(), C, FLinearColor(1.0f, 0.42f, 0.12f), 1.6f);
	UE_LOG(LogTemp, Warning, TEXT("[MINE] 起爆 %s（%s）命中 %d 体 → respawn %.0fs"),
	       *GetName(), *SpawnTag, NHit, MINE_RespawnSec);
	RespawnTimer = MINE_RespawnSec;
	SetMineActive(false);
}
