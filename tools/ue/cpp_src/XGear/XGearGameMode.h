// XGearGameMode — D-1 スパイク用（DefaultPawn を XGearPawn にするだけ）
// 使い方: レベルの World Settings > GameMode Override にこれを選ぶ。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "XGearGameMode.generated.h"

UCLASS()
class XGEAR5_API AXGearGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AXGearGameMode();
};
