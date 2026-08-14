// XGearClashDummy — 静止ダミー円柱（D-1 スパイクの第1標的）
// 擬似 RPMn / Mass / Edge / SpinDir をエディタで振って ClashPower の値域（0〜2.4）を検証する。
// 動かない・ダメージも受けない。式の相手側パラメータの供給源でしかない。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearPawn.h"   // FXGearClashParty
#include "XGearClashDummy.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;

UCLASS()
class XGEAR5_API AXGearClashDummy : public AActor
{
	GENERATED_BODY()

public:
	AXGearClashDummy();

	// 擬似パラメータ（docs/02 §2.1 の相手側因子）
	UPROPERTY(EditAnywhere, Category = "XGear", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float FakeRPMn = 0.5f;

	UPROPERTY(EditAnywhere, Category = "XGear", meta = (ClampMin = "0.8", ClampMax = "1.4"))
	float MassRel = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear", meta = (ClampMin = "0.8", ClampMax = "1.2"))
	float EdgeSharpness = 1.0f;

	UPROPERTY(EditAnywhere, Category = "XGear")
	int32 SpinDir = 1;

	// 判定半径（m）。既定 = TIER0 のスイープ円 0.78
	UPROPERTY(EditAnywhere, Category = "XGear", meta = (ClampMin = "0.1"))
	float SweepRadiusM = 0.78f;

	// 縦切り: 撃破に必要な累積被ダメ（強ダミーは 06 スクリプトが 400 に設定）
	UPROPERTY(EditAnywhere, Category = "XGear", meta = (ClampMin = "1.0"))
	float HealthMax = 200.f;

	FXGearClashParty MakeParty() const;

	// 縦切り V1（柱②の相手側）: 敗北クラッシュで削れ、撃破でクリスタルを drop して 15s 後に再出現
	void TakeVSDamage(float HpAmount);
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;

private:
	float Health = 0.f;         // BeginPlay で DummyHealth に初期化
	float RespawnTimer = 0.f;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
};
