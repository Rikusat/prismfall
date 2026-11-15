#include "XGearParasite.h"
#include "XGearGTProbe.h"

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
	// 🔴 v46.1 球体禁止法（docs/13 §20）: 発光球プロキシ →「**トゲ玉（イガ）**」へ再設計。
	//   Ric スクショ右の「白緑球」の正体はこの寄生だった（v46.1 同定）。E-1 の機構（避けるか担ぐか）は
	//   不変 — 球として読めない形へ: 暗い小さな芯 + 放射状のトゲ 14 本（発光はトゲ先端寄りのみ・
	//   輪郭がギザギザ = --spheres の充填率判定でも球にならない）。「拾ってしまう」嫌悪感はむしろ増す。
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Mesh->SetStaticMesh(Sph);
		Mesh->SetWorldScale3D(FVector(PARA_PickupRM * 2.f * 0.18f));   // 芯は小さく（旧 0.55 = 白球の正体）
	}
	UMaterialInterface* M = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/XGear/Materials/M_XG_ParaGlow.M_XG_ParaGlow"));
	if (M)
	{
		Mesh->SetMaterial(0, M);
	}
	if (UStaticMesh* Cone = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone")))
	{
		const float R = PARA_PickupRM * 0.9f;
		for (int32 i = 0; i < 14; ++i)
		{
			// 決定論の疑似乱数方位（フィボナッチ球面 = 均等放射・Date/Rand 不使用）
			const float ZK = 1.f - 2.f * (i + 0.5f) / 14.f;
			const float Rad = FMath::Sqrt(FMath::Max(0.f, 1.f - ZK * ZK));
			const float Ang = 2.399963f * i;   // 黄金角
			const FVector Dir(FMath::Cos(Ang) * Rad, FMath::Sin(Ang) * Rad, ZK);
			UStaticMeshComponent* Spk = NewObject<UStaticMeshComponent>(
				this, *FString::Printf(TEXT("Spike%d"), i));
			Spk->SetupAttachment(Sphere);
			Spk->RegisterComponent();
			Spk->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Spk->SetCastShadow(false);
			Spk->SetStaticMesh(Cone);
			Spk->SetRelativeLocation(Dir * R * 0.45f * M2CM);
			Spk->SetRelativeRotation(FRotationMatrix::MakeFromZ(Dir).Rotator());
			Spk->SetRelativeScale3D(FVector(0.16f, 0.16f, R * 0.9f));
			if (M) { Spk->SetMaterial(0, M); }
			Spikes.Add(Spk);
		}
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[PARA] 設置 %s（%s / %.0f, %.0fm / v46.1 トゲ玉 = 球体禁止法適合・E-1 機構不変）"),
	       *GetName(), *SpawnTag, HomeLoc.X / M2CM, HomeLoc.Y / M2CM);
}

void AXGearParasite::SetParasiteActive(bool bActive)
{
	Mesh->SetVisibility(bActive);
	Glow->SetVisibility(bActive);
	Sphere->SetGenerateOverlapEvents(bActive);
	for (UStaticMeshComponent* S : Spikes)
	{
		if (S) { S->SetVisibility(bActive); }
	}
}

void AXGearParasite::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Parasite.Tick");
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
