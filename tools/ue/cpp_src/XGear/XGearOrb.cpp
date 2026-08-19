#include "XGearOrb.h"

#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

AXGearOrb::AXGearOrb()
{
	PrimaryActorTick.bCanEverTick = true;
	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	SetRootComponent(Sphere);
	Sphere->SetSphereRadius(ORB_RadiusM * M2CM);
	Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sphere->SetCollisionResponseToAllChannels(ECR_Overlap);
	Sphere->SetGenerateOverlapEvents(true);

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	Mesh->SetupAttachment(Sphere);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);

	Pillar = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Pillar"));
	Pillar->SetupAttachment(Sphere);
	Pillar->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Pillar->SetVisibility(false);

	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Sphere);
	Glow->SetIntensity(9000.f);
	Glow->SetAttenuationRadius(26.f * M2CM);
	Glow->SetLightColor(FLinearColor(0.30f, 0.95f, 1.0f).ToFColor(true));
	Glow->SetCastShadows(false);
	// v13 施策A: 描画スレッド律速（実測 render 21.0ms）への対処 = **動的ライトの距離カリング**。
	//   経済アクタが増えて常時ライトが 24 個増えていた（オーブ 7 + 機雷 13 + 寄生 4）。
	Glow->SetMaxDrawDistance(VIS_LightCullM * M2CM);
	Glow->SetMaxDistanceFadeRange(40.f * M2CM);
}

void AXGearOrb::BeginPlay()
{
	Super::BeginPlay();
	// プロキシ見た目（参考画像3 が来たらメッシュ差し替えのみ = スロット方式）
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Mesh->SetStaticMesh(Sph);
		Mesh->SetWorldScale3D(FVector(ORB_RadiusM * 2.f * 0.9f));   // 直径 ≈ 判定
	}
	if (UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder")))
	{
		Pillar->SetStaticMesh(Cyl);
		Pillar->SetWorldScale3D(FVector(0.9f, 0.9f, ORB_PillarHM));
		Pillar->SetRelativeLocation(FVector(0.f, 0.f, ORB_PillarHM * 0.5f * M2CM));
	}
	if (UMaterialInterface* M = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_OrbGlow.M_XG_OrbGlow")))
	{
		Mesh->SetMaterial(0, M);
	}
	if (UMaterialInterface* MP = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_Pillar.M_XG_Pillar")))
	{
		Pillar->SetMaterial(0, MP);
	}
	Announce();
}

void AXGearOrb::Announce()
{
	// 「壺に餌を落とす」= 出現を全体に知らせる。光の柱 + 一時的な増光
	PillarTimer = ORB_PillarSec;
	Pillar->SetVisibility(true);
	Glow->SetIntensity(26000.f);
	UE_LOG(LogTemp, Warning, TEXT("[ORB] 出現告知 %s（%s / %.0f, %.0f, %.0fm）光の柱 %.0fs"),
	       *GetName(), *SpawnTag, GetActorLocation().X / M2CM, GetActorLocation().Y / M2CM,
	       GetActorLocation().Z / M2CM, ORB_PillarSec);
}

// v14 C-1 停電: オーブの光柱と発光を落とす（K=0 で消灯 / 1 で通常）。
//   オーブ自体は残る = 「取れる」ことは変わらない。**位置を教える光だけが消える**。
void AXGearOrb::SetEnvLightDim(float K)
{
	EnvDimK = FMath::Clamp(K, 0.f, 1.f);
	if (Pillar)
	{
		Pillar->SetHiddenInGame(EnvDimK <= 0.02f);
	}
	if (Glow)
	{
		Glow->SetVisibility(EnvDimK > 0.02f);
	}
}

void AXGearOrb::SetOrbActive(bool bActive)
{
	Mesh->SetVisibility(bActive);
	Glow->SetVisibility(bActive);
	Sphere->SetGenerateOverlapEvents(bActive);
	if (!bActive)
	{
		Pillar->SetVisibility(false);
		PillarTimer = 0.f;
	}
}

void AXGearOrb::Tick(float DeltaSeconds)
{
	// v25: 執行ドロップの寿命（拾われなければ消える）
	if (LifeSec > 0.f)
	{
		LifeSec -= DeltaSeconds;
		if (LifeSec <= 0.f)
		{
			UE_LOG(LogTemp, Log, TEXT("[ORB] ドロップ消滅 tag=%s（拾われなかった）"), *SpawnTag);
			Destroy();
			return;
		}
	}
	Super::Tick(DeltaSeconds);
	if (RespawnTimer > 0.f)
	{
		RespawnTimer -= DeltaSeconds;
		if (RespawnTimer <= 0.f)
		{
			SetOrbActive(true);
			Announce();
		}
		return;
	}
	Spin += DeltaSeconds * 90.f;
	Mesh->SetRelativeRotation(FRotator(0.f, Spin, 22.f));
	if (PillarTimer > 0.f)
	{
		PillarTimer -= DeltaSeconds;
		const float K = FMath::Clamp(PillarTimer / ORB_PillarSec, 0.f, 1.f);
		Pillar->SetWorldScale3D(FVector(0.55f * K + 0.15f, 0.55f * K + 0.15f, ORB_PillarHM));
		Glow->SetIntensity(9000.f + 17000.f * K);
		// 🔴 不具合25 の追加所見（Ric 録画 t≈20s / 24.6s）: 柱が至近距離で**視界を塞ぐ**。
		//    柱は「遠くの誰かに知らせる」機能なので、近い者には不要 → 近距離では消す
		bool bNear = false;
		if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			if (const APawn* P = PC->GetPawn())
			{
				bNear = FVector::Dist2D(P->GetActorLocation(), GetActorLocation())
					< ORB_PillarNearM * M2CM;
			}
		}
		Pillar->SetVisibility(!bNear);
		if (PillarTimer <= 0.f)
		{
			Pillar->SetVisibility(false);
			Glow->SetIntensity(9000.f);
		}
	}
}

void AXGearOrb::NotifyActorBeginOverlap(AActor* OtherActor)
{
	Super::NotifyActorBeginOverlap(OtherActor);
	if (RespawnTimer > 0.f)
	{
		return;
	}
	AXGearPawn* P = Cast<AXGearPawn>(OtherActor);
	if (!P || P->IsDying())
	{
		return;
	}
	P->GrantOrb();
	// 🔴 v25: 執行ドロップ / 初期配置は **拾われたら消える**（復活しない）。
	//    復活すると「オーブは執行のドロップのみ」が裏口から崩れる（実測で 30s 復活していた）。
	if (bOneShot)
	{
		UE_LOG(LogTemp, Warning, TEXT("[ORB] %s が %s を取得（%s）→ **消滅**（復活しない）"),
		       *P->GetName(), *GetName(), *SpawnTag);
		Destroy();
		return;
	}
	RespawnTimer = ORB_RespawnSec;
	SetOrbActive(false);
	UE_LOG(LogTemp, Warning, TEXT("[ORB] %s が %s を取得（%s）→ respawn %.0fs"),
	       *P->GetName(), *GetName(), *SpawnTag, ORB_RespawnSec);
}
