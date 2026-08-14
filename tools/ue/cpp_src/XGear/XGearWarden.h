// XGearWarden — SEN_CRUSHER_WARDEN（縦切り V1 の柱④ / docs/02 §2b.2 FSM）
//
// PATROL → DETECT → CHASE → ATTACK(windup 1.2s) → RECOVER の状態機械。
//  - 巡回は固定リング（§2b.6・解析位置 = NaN なし）
//  - 追跡は操舵の積分（🔴 ここで NaN ゲートが実効化する = docs/04 V-0 項の宿題。
//    D-3 の安定化パターン: dt クランプ・速度上限・NaN/逸脱の検知→リセット+カウンタ）
//  - R-3 テレグラフ: DETECT で索敵ビーム表示 / ATTACK で打撃範囲の予告表示（windup が回避窓）
//  - CORE_EXPOSED 反撃（§2b.3）は縦切りスコープ外（docs/15 §2 に明示記録）
// メッシュは conform 済み SEN_CRUSHER_WARDEN_ai（12.0 m）を 06_build_vslice.py が割り当てる。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearWarden.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;
class AXGearPawn;

UENUM()
enum class EWardenState : uint8
{
	Patrol,
	Detect,
	Chase,
	Attack,
	Recover,
};

UCLASS()
class XGEAR5_API AXGearWarden : public AActor
{
	GENERATED_BODY()

public:
	AXGearWarden();
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	UPROPERTY(EditAnywhere, Category = "XGear")
	FVector PatrolCenter = FVector::ZeroVector;

	UPROPERTY(VisibleAnywhere, Category = "XGear")
	EWardenState State = EWardenState::Patrol;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;

private:
	AXGearPawn* FindTarget() const;      // VULNERABLE かつ免疫なしのプレイヤー機
	void SetState(EWardenState NewState);
	void MoveTowards(const FVector& TargetLoc, float SpeedMps, float Dt);
	void GuardAgainstNaN();

	float PatrolAngleRad = 0.f;
	float StateTimer = 0.f;
	float BaseZ = 0.f;
	TWeakObjectPtr<AXGearPawn> Target;
};
