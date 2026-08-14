#include "XGearClashDummy.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "UObject/ConstructorHelpers.h"
#include "XGearTuning.h"

using namespace XGearTuning;

AXGearClashDummy::AXGearClashDummy()
{
	PrimaryActorTick.bCanEverTick = false;

	Capsule = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Capsule"));
	// Pawn のスイープ（ECC_Pawn / ECC_WorldDynamic 検索）に載るようダミーも Pawn 型にする
	Capsule->SetCollisionProfileName(TEXT("Pawn"));
	SetRootComponent(Capsule);

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Capsule);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cyl(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	if (Cyl.Succeeded())
	{
		Body->SetStaticMesh(Cyl.Object);
	}
}

void AXGearClashDummy::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	const float RadiusCm = SweepRadiusM * M2CM;
	Capsule->SetCapsuleSize(RadiusCm, RadiusCm);
	Body->SetRelativeScale3D(FVector(SweepRadiusM * 2.f, SweepRadiusM * 2.f, 0.35f));
	Body->SetRelativeLocation(FVector(0, 0, -RadiusCm + 17.5f));
}

FXGearClashParty AXGearClashDummy::MakeParty() const
{
	FXGearClashParty P;
	P.RPMn = FakeRPMn;
	P.MassRel = MassRel;
	P.EdgeSharpness = EdgeSharpness;
	P.SpinDir = SpinDir;
	P.Location = GetActorLocation();
	P.Forward = GetActorForwardVector();
	return P;
}
