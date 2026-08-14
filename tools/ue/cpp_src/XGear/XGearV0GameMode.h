// XGearV0GameMode — V-0 検証平面 F-0 の Phase 切替（Ric 指示 2026-08-15）
//
// Phase 2 = 整列検品（4×4 グリッド静止 + モデル ID + スケール参照体）
// Phase 3 = 巡回配置（内周 40m×8体 / 外周 80m×12体・決定論等速）
// 切替: コンソール `xgear.V0Phase 2|3` または P キー（どちらでも / Ric 要件「キー1つ」）
// アクタは 04_build_v0_field.py が両セットともレベルに配置済み。ここでは表示/コリジョン/Tick を
// フェーズに応じて有効化するだけ（スポーン/破棄をしない = 切替が瞬時で決定論的）。

#pragma once

#include "CoreMinimal.h"
#include "XGearGameMode.h"
#include "XGearV0GameMode.generated.h"

UCLASS()
class XGEAR5_API AXGearV0GameMode : public AXGearGameMode
{
	GENERATED_BODY()

public:
	AXGearV0GameMode();                  // 🔴 v4.2: Tick の明示有効化（不具合5の根本原因）
	virtual void BeginPlay() override;   // 起動時に「V-0 として起動した」ことをログで宣言 + 初期 Phase 適用
	virtual void Tick(float DeltaSeconds) override;

private:
	void ApplyPhase(int32 Phase, const TCHAR* Source);
	int32 AppliedPhase = -1;
	bool bHeartbeatLogged = false;       // Tick が生きている証拠を1回だけログ（機械判定用）
};
