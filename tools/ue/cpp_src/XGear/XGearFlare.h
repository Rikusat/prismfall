// XGearFlare — v32 §6 フレア（docs/32 / docs/27 A-2「偽の光」）
//
// 光の経済に**偽通貨**を導入する。消灯（隠す）と対になる「騙す」。
// 自機色の光デコイを前方へ射出し、直進 FLARE_Sec で消滅する。
//  - 騙せる   = 徘徊機体の HUNT 判定 / turf ball のターゲティング（世界の側の光）
//  - 騙せない = **王の視線**（王は光ではなく順位を見る = docs/30 の格を守る）/
//               HUD・レーダー（計器は嘘をつかない = §2.1。騙されるのは目だけ）
// HP を削らない・kill しない（死の経路 = 執行のみ）。当たり判定なし = 純粋な光。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearFlare.generated.h"

UCLASS()
class XGEAR5_API AXGearFlare : public AActor
{
	GENERATED_BODY()

public:
	AXGearFlare();
	virtual void Tick(float DeltaSeconds) override;

	void Init(class AXGearPawn* InShooter, const FVector& DirIn, const FLinearColor& Color);
	class AXGearPawn* GetShooter() const { return Shooter.Get(); }

protected:
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UStaticMeshComponent> Mesh;
	UPROPERTY(VisibleAnywhere) TObjectPtr<class UPointLightComponent> Glow;

private:
	TWeakObjectPtr<class AXGearPawn> Shooter;
	FVector Dir = FVector::ForwardVector;
	float LifeT = 0.f;
};
