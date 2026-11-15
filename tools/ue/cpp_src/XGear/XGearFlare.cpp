#include "XGearFlare.h"
#include "XGearGTProbe.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"

using namespace XGearTuning;

AXGearFlare::AXGearFlare()
{
	PrimaryActorTick.bCanEverTick = true;

	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);   // 純粋な光（判定を持たない）
	Mesh->SetCastShadow(false);

	// 機体のアンダーグローと同じ文法の光（= 遠目に「機体が居る」と読める偽の証拠）
	Glow = CreateDefaultSubobject<UPointLightComponent>(TEXT("Glow"));
	Glow->SetupAttachment(Mesh);
	Glow->SetIntensity(VIS_UnderGlowIntensity * 2.f);
	Glow->SetAttenuationRadius(VIS_UnderGlowRadiusM * 2.f * M2CM);
	Glow->SetSourceRadius(40.f);
	Glow->SetCastShadows(false);
}

void AXGearFlare::Init(AXGearPawn* InShooter, const FVector& DirIn, const FLinearColor& Color)
{
	Shooter = InShooter;
	Dir = DirIn.GetSafeNormal2D();
	if (Dir.IsNearlyZero())
	{
		Dir = FVector::ForwardVector;
	}
	if (UStaticMesh* Sph = LoadObject<UStaticMesh>(nullptr,
	                                               TEXT("/Engine/BasicShapes/Sphere.Sphere")))
	{
		Mesh->SetStaticMesh(Sph);
		Mesh->SetWorldScale3D(FVector(0.8f));
	}
	if (UMaterialInstanceDynamic* Mid = XGearMakeGlowMid(this, Color, 3.0f))
	{
		Mesh->SetMaterial(0, Mid);
	}
	Glow->SetLightColor(Color.ToFColor(true));
}

void AXGearFlare::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("Flare.Tick");
	Super::Tick(DeltaSeconds);
	LifeT += DeltaSeconds;
	if (LifeT >= FLARE_Sec)
	{
		UE_LOG(LogTemp, Log, TEXT("[FLARE] %s 消滅（%.1fs 直進）"), *GetName(), FLARE_Sec);
		Destroy();
		return;
	}
	// 直進（高さは射出時のまま = デッキは水平。壁で止まらない = 光は擦り抜ける）
	SetActorLocation(GetActorLocation() + Dir * FLARE_Mps * M2CM * DeltaSeconds);
}
