// XGearNetGameMode — D-3 帯域実測レベル用（bot を N 体スポーンする GameMode）
// 使い方: XGear_NetSpike レベルの World Settings > GameMode Override にこれを選ぶ。
// 体数はコンソール変数 xgear.NumBots（既定 40）。変更後は PIE を入り直す（スポーンは BeginPlay）。

#pragma once

#include "CoreMinimal.h"
#include "XGearGameMode.h"
#include "XGearNetGameMode.generated.h"

UCLASS()
class XGEAR5_API AXGearNetGameMode : public AXGearGameMode
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
};
