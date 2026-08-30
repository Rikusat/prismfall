// XGearMashProj — v48 §4 マッシュ弾 → 🔴 v51 §1（docs/50）**巨大壁の射出**
//
// 壁（4.0×3.4m = 機体 3×2.5 個分）がカーソル方向へ直進 28m/s・32m。進路上の**全機体**を
// 押しのける（硬直 1.2s + 押出・複数同時 = 面の排除・壁は貫通続行）。HP 不変。
// PE・Guardian・王・ドローン・バルーンはすり抜け（クラス走査の構造保証）。
// 弾体 = ITEM_MASH_02（石像 = §6b）+ エッジ発光バー（夜間視認 = §2b.2）。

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
	TSet<TWeakObjectPtr<AXGearPawn>> Pushed;   // v51 §1: 複数押しのけの一回性（同一機の多重適用防止）
};
