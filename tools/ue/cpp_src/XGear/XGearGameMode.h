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

	// D-3 v3: 既定実装は PlayerStart が塞がっているとスポーン失敗して観戦状態になる
	// （実測: "SpawnActor failed because of collision"）。必ずスポーンさせ、位置は自動調整に任せる。
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
	                                                          const FTransform& SpawnTransform) override;
};
