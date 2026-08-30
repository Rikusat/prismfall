// XGearMovementComponent — 反重力浮遊移動（docs/02 §1c / D-2 裁定 = FloatingPawnMovement 拡張）
// 接地摩擦・車輪・転倒は扱わない。減速は hover_drag のみ（§1c.2「ノックバックがよく滑る」の根拠）。
// slope_accel（§1c.1 / 省略不可の項）は平地スパイクでは効かないため未実装 — ステージ導入時に追加する。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/FloatingPawnMovement.h"
#include "XGearMovementComponent.generated.h"

UCLASS()
class XGEAR5_API UXGearMovementComponent : public UFloatingPawnMovement
{
	GENERATED_BODY()

public:
	UXGearMovementComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
	                           FActorComponentTickFunction* ThisTickFunction) override;

	// 外部（クラッシュ解決・ダッシュ）からの瞬間速度変化。cm/s
	void AddVelocityCms(const FVector& DeltaVCms) { Velocity += DeltaVCms; }

private:
	float GroundZ() const;   // 真下の地面 Z（cm）。未ヒット時は 0
	float GroundZSloped(const FVector& V) const;   // + 進行方向の前方プローブ（F-2 登坂 docs/25 §6e）
	void TickHandlingV2(class AXGearPawn* P, float Dt);   // docs/18 v2 力学（縦横・ドリフト・壁）
	void ApplyHoverZ(float Dt, FVector& V);               // 高度 PD（v1/v2 共有）
	// v49 §1: 接触した段の天面が乗越え高以内か（XG_WALL・天面不明 = 不可）。OutRiseM = 段高（m）
	// v50.3 §3: OutWhy = 拒否理由（テレメトリ用・nullptr 終端の静的文字列）
	bool CanStepOver(const FHitResult& Hit, float& OutRiseM, const TCHAR** OutWhy = nullptr) const;
	float StepKeepLogT = -10.f;   // [STEP] 接触帳簿のレート制限（プレイヤーのみ・1s）
	float StepFailLogT = -10.f;   // v50.3 [STEP-FAIL] のレート制限（0.5s）
};
