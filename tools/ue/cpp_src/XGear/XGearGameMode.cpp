#include "XGearGameMode.h"

#include "Engine/World.h"
#include "XGearPawn.h"

AXGearGameMode::AXGearGameMode()
{
	DefaultPawnClass = AXGearPawn::StaticClass();
}

APawn* AXGearGameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
                                                                  const FTransform& SpawnTransform)
{
	FActorSpawnParameters SpawnInfo;
	SpawnInfo.Instigator = GetInstigator();
	SpawnInfo.ObjectFlags |= RF_Transient;
	SpawnInfo.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	return GetWorld()->SpawnActor<APawn>(GetDefaultPawnClassForController(NewPlayer),
	                                     SpawnTransform, SpawnInfo);
}
