#include "XGearPickup.h"
#include "XGearGTProbe.h"

#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

AXGearPickup::AXGearPickup()
{
	PrimaryActorTick.bCanEverTick = true;

	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	Sphere->InitSphereRadius(90.f);
	Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sphere->SetCollisionObjectType(ECC_WorldDynamic);
	Sphere->SetCollisionResponseToAllChannels(ECR_Ignore);
	Sphere->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	SetRootComponent(Sphere);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Sphere);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sph(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	if (Sph.Succeeded())
	{
		Mesh->SetStaticMesh(Sph.Object);
	}
	Mesh->SetRelativeScale3D(FVector(0.4f));
}

void AXGearPickup::BeginPlay()
{
	Super::BeginPlay();
	if (bShard)
	{
		LifeTimer = ShardDecaySec;
		Mesh->SetRelativeScale3D(FVector(0.25f));   // シャードは小粒（視覚区別）
	}
}

void AXGearPickup::SetPickupActive(bool bActive)
{
	SetActorHiddenInGame(!bActive);
	SetActorEnableCollision(bActive);
}

void AXGearPickup::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Pickup.Tick");
	Super::Tick(DeltaSeconds);
	if (bShard)
	{
		LifeTimer -= DeltaSeconds;
		if (LifeTimer <= 0.f)
		{
			Destroy();   // blade_decay_sec: 自然消滅（R-4 の「失う」を時間でも表現）
		}
		return;
	}
	if (RespawnTimer > 0.f)
	{
		RespawnTimer -= DeltaSeconds;
		if (RespawnTimer <= 0.f)
		{
			SetPickupActive(true);
		}
	}
}

void AXGearPickup::NotifyActorBeginOverlap(AActor* OtherActor)
{
	Super::NotifyActorBeginOverlap(OtherActor);
	AXGearPawn* P = Cast<AXGearPawn>(OtherActor);
	// v7.0: 徘徊機体（bCanPickup）も拾える = docs/19 §7 COLLECT。VSlice 追尾機は既定 false で不変
	if (!P || (!P->IsPlayerControlled() && !P->bCanPickup))
	{
		return;
	}
	if (bShard)
	{
		P->GrantShard();
		Destroy();
	}
	else
	{
		P->GrantCrystal();
		SetPickupActive(false);
		RespawnTimer = CrystalRespawnSec;
	}
}
