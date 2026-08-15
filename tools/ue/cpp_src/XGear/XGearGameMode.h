// XGearGameMode — D-1 スパイク用（DefaultPawn を XGearPawn にするだけ）
// 使い方: レベルの World Settings > GameMode Override にこれを選ぶ。
//
// v7.0 A-3: 無人スモーク自動終了を基底に実装（全 GameMode 派生で有効）。
//   xgear.SmokeSec N（>0）で N 実秒後に [SMOKE] end を出してプロセスを終了する。
//   -game -nullrhi -unattended と組み合わせ、CC が Ric なしで自己検証するための仕組み。
//   実時間で数える（ヒットストップの time dilation に影響されない）。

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

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	// D-3 v3: 既定実装は PlayerStart が塞がっているとスポーン失敗して観戦状態になる
	// （実測: "SpawnActor failed because of collision"）。必ずスポーンさせ、位置は自動調整に任せる。
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
	                                                          const FTransform& SpawnTransform) override;

protected:
	// スモーク終了直前のフック（VS/F1 は最終サマリをここで出す）
	virtual void OnSmokeEnd() {}

private:
	double SmokeStartReal = -1.0;
	bool bSmokeDone = false;
};
