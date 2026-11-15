#include "XGearClashDummy.h"
#include "XGearGTProbe.h"

#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"                // SpawnActor（IWYU 明示 — 他ヘッダ経由の偶然に依存しない）
#include "UObject/ConstructorHelpers.h"
#include "XGearPickup.h"
#include "XGearTuning.h"

using namespace XGearTuning;

AXGearClashDummy::AXGearClashDummy()
{
	PrimaryActorTick.bCanEverTick = true;   // 縦切り V1: 再出現タイマーに使用（V-0/D-1 では実質 no-op）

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

void AXGearClashDummy::BeginPlay()
{
	Super::BeginPlay();
	Health = HealthMax;
}

void AXGearClashDummy::TakeVSDamage(float HpAmount)
{
	if (Health <= 0.f)
	{
		return;
	}
	Health -= HpAmount;
	UE_LOG(LogTemp, Log, TEXT("[DMG] 適用 dummy=%s dmg=%.0f Health 残 %.0f"), *GetName(), HpAmount, Health);
	if (Health <= 0.f)
	{
		// 🔴 v45.1（Ric 裁定 案B）: 撃破クリスタル drop を撤去（縦切り時代の回収経路。
		//   フィールド拾得物 = セムテックス + 承認済みアイテム枠のみ）→ 15s 後に再出現のみ
		SetActorHiddenInGame(true);
		SetActorEnableCollision(false);
		RespawnTimer = DummyRespawnSec;
	}
}

void AXGearClashDummy::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("ClashDummy.Tick");
	Super::Tick(DeltaSeconds);
	if (RespawnTimer > 0.f)
	{
		RespawnTimer -= DeltaSeconds;
		if (RespawnTimer <= 0.f)
		{
			Health = HealthMax;
			SetActorHiddenInGame(false);
			SetActorEnableCollision(true);
		}
	}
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
