#include "XGearParasite.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

AXGearParasite::AXGearParasite()
{
	PrimaryActorTick.bCanEverTick = true;
	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	SetRootComponent(Sphere);
	Sphere->SetSphereRadius(PARA_PickupRM * M2CM);
	Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sphere->SetCollisionResponseToAllChannels(ECR_Overlap);
	Sphere->SetGenerateOverlapEvents(true);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Sphere);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Sphere);
	Glow->SetIntensity(2600.f);
	Glow->SetAttenuationRadius(16.f * M2CM);
	// 呪いの色 = 病んだ黄緑（紫主導の世界で「異物」として読める / 光の言語 = docs/16 §8k の系譜）
	Glow->SetLightColor(FLinearColor(0.62f, 1.0f, 0.18f).ToFColor(true));
	Glow->SetCastShadows(false);
	// v13 施策A: 描画スレッド律速（実測 render 21.0ms）への対処 = **動的ライトの距離カリング**。
	//   経済アクタが増えて常時ライトが 24 個増えていた（オーブ 7 + 機雷 13 + 寄生 4）。
	Glow->SetMaxDrawDistance(VIS_LightCullM * M2CM);
	Glow->SetMaxDistanceFadeRange(40.f * M2CM);
}

void AXGearParasite::BeginPlay()
{
	Super::BeginPlay();
	HomeLoc = GetActorLocation();
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Mesh->SetStaticMesh(Sph);
		Mesh->SetWorldScale3D(FVector(PARA_PickupRM * 2.f * 0.55f));
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_ParaGlow.M_XG_ParaGlow")))
	{
		Mesh->SetMaterial(0, M);
	}
	UE_LOG(LogTemp, Log, TEXT("[PARA] 設置 %s（%s / %.0f, %.0fm）"),
	       *GetName(), *SpawnTag, HomeLoc.X / M2CM, HomeLoc.Y / M2CM);
}

void AXGearParasite::SetParasiteActive(bool bActive)
{
	Mesh->SetVisibility(bActive);
	Glow->SetVisibility(bActive);
	Sphere->SetGenerateOverlapEvents(bActive);
}

void AXGearParasite::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (RespawnTimer > 0.f)
	{
		RespawnTimer -= DeltaSeconds;
		if (RespawnTimer <= 0.f)
		{
			SetParasiteActive(true);
			UE_LOG(LogTemp, Warning, TEXT("[PARA] 再出現 %s（%s）"), *GetName(), *SpawnTag);
		}
		return;
	}
	// 徘徊: 湧き点のまわりを漂う（「そこに居る」ことが読めて、避けるか拾うかを選べる）
	Phase += DeltaSeconds * PARA_DriftSpeed;
	const FVector P = HomeLoc + FVector(FMath::Cos(Phase) * PARA_DriftRM * M2CM,
	                                    FMath::Sin(Phase * 1.3f) * PARA_DriftRM * M2CM,
	                                    FMath::Sin(Phase * 2.1f) * 60.f);
	SetActorLocation(P);
	Glow->SetIntensity(2200.f + 900.f * FMath::Sin(Phase * 3.f));
}

void AXGearParasite::NotifyActorBeginOverlap(AActor* OtherActor)
{
	Super::NotifyActorBeginOverlap(OtherActor);
	if (RespawnTimer > 0.f)
	{
		return;
	}
	AXGearPawn* P = Cast<AXGearPawn>(OtherActor);
	if (!P || P->IsDying() || P->IsImmune())
	{
		return;   // Mob（PE）は Pawn ではないので構造的に対象外 = docs/27 の見解どおり
	}
	if (P->HasParasite())
	{
		return;   // 既に憑いている個体には重ねない
	}
	P->AttachParasite(TEXT("拾得"));
	RespawnTimer = PARA_RespawnSec;
	SetParasiteActive(false);
	UE_LOG(LogTemp, Warning, TEXT("[PARA] %s が %s に付着（%s）→ respawn %.0fs"),
	       *GetName(), *P->GetName(), *SpawnTag, PARA_RespawnSec);
}
