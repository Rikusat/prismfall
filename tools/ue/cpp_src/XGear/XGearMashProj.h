// XGearMashProj — 🔴 v48 §4 マッシュ弾（docs/48 / 正典名 MASH / ログ [MASH]）
//
// カーソル方向へ直進（セムテックスの放物線と軌道で差別化）。命中 = 機体のみ
// 硬直 1.2s + 押出 15m 級（HP 不変 = 死の経路不変）。PE・Guardian・王・ドローン無効。
// 弾体 = ITEM_MASH_01 glb（赤/白 = 原色維持・無彩色規約の対象外）/ 無ければ赤白プロキシ。
// §2b.2: 視認可能（赤白の識別色が飛ぶ）・非致死・ダッシュ回避可。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearMashProj.generated.h"

class UStaticMeshComponent;
class AXGearPawn;

UCLASS()
class XGEAR5_API AXGearMashProj : public AActor
{
	GENERATED_BODY()

public:
	AXGearMashProj();
	virtual void Tick(float Dt) override;

	void Init(AXGearPawn* InShooter, const FVector& Dir);

private:
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Body;
	TWeakObjectPtr<AXGearPawn> Shooter;
	FVector Vel = FVector::ZeroVector;
	float LifeT = 0.f;
	float LifeMax = 1.2f;
};
