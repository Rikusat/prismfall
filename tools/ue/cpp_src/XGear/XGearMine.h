// XGearMine — MINE_BURST（v12 / docs/27 E-2「弾ける敵」）
//
// **キル装置ではなく態勢を崩す装置**: ダメージ小 + ノックバック大 + RPMn ショック（失速圧）。
//   死の経路は執行のみ = 不変（爆風で HP0 にはしない = ダメージは HP 下限を割らない）。
// 自爆リスク: 起爆者も距離減衰で爆風を受ける（MINE_SelfMul）→「どの距離で踏むか」が技術になる。
// 対象: 全機体（プレイヤー + 徘徊機体）。**Guardian には無効**（執行者は環境で崩れない）。
// 配置: 固定位置（弦の出入口付近・管轄境界）+ 長め respawn（60s）= 機雷原の地形記憶。
// 見た目: 参考画像2（星型）は後日。それまでエンジン球 + 発光材のプロキシ。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearMine.generated.h"

class UPointLightComponent;
class USphereComponent;
class UStaticMeshComponent;

UCLASS()
class XGEAR5_API AXGearMine : public AActor
{
	GENERATED_BODY()

public:
	AXGearMine();

	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;
	virtual void NotifyActorBeginOverlap(AActor* OtherActor) override;

	UPROPERTY(EditAnywhere, Category = "XGear")
	FString SpawnTag = TEXT("CHORD");    // CHORD / JURBOUND

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<USphereComponent> Sphere;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UPointLightComponent> Glow;

public:
	// v14 C-1 停電: 機雷の発光も場の光（K=0 で消灯 / 1 で通常）。
	//   🔴 機雷は**暗い間も生きている** = 停電中は地形記憶だけが頼りになる（蟲毒的に正しい怖さ）
	void SetEnvLightDim(float K);

protected:

private:
	float RespawnTimer = 0.f;
	float ArmTimer = 0.f;
	float Pulse = 0.f;
	void Detonate(class AXGearPawn* Trigger);
	void SetMineActive(bool bActive);
};
