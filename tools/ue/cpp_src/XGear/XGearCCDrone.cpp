// XGearCCDrone — 追尾ドローン。設計 = XGearCCDrone.h の頭。
#include "XGearCCDrone.h"
#include "Components/SphereComponent.h"
#include "Net/UnrealNetwork.h"

AXGearCCDrone::AXGearCCDrone()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates = true;
	bAlwaysRelevant = true;
	SetReplicatingMovement(true);
	SetNetUpdateFrequency(30.f);
	Ball = CreateDefaultSubobject<USphereComponent>(TEXT("Ball"));
	Ball->InitSphereRadius(70.f);
	Ball->SetCollisionObjectType(ECC_WorldDynamic);
	Ball->SetCollisionResponseToAllChannels(ECR_Ignore);   // 機体も壁も通り抜ける。弾の線（物の種類で引く線）だけが当たる
	Ball->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Ball->SetCanEverAffectNavigation(false);
	SetRootComponent(Ball);
}

void AXGearCCDrone::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(AXGearCCDrone, Team);
	DOREPLIFETIME(AXGearCCDrone, bAttached);
}
