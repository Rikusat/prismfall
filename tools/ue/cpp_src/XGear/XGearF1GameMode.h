// XGearF1GameMode — F-1 ソロフィールド（docs/16 / v6.0）
//
// VSGameMode 派生: ダメージ適用・[LOOP] 計測・演出はそのまま生かし、
//   ① セッション無制限（ソロ探索。最終サマリなし・60s 中間サマリは継続 = テレメトリ）
//   ② 追尾機 0（圧は管轄 Guardian 3体が担う）
//   ③ 中立を徘徊するソロモード機体（AI 機体群 = BotBrain 徘徊）を F1RoamBotCount 体スポーン
// レベル側（Guardian/敵/アイテム/スロット）は 07_build_field.py が構築する。

#pragma once

#include "CoreMinimal.h"
#include "XGearVSGameMode.h"
#include "XGearF1GameMode.generated.h"

UCLASS()
class XGEAR5_API AXGearF1GameMode : public AXGearVSGameMode
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;

protected:
	virtual float SessionLimitSec() const override { return 0.f; }   // 無制限
	virtual int32 ChaserCount() const override { return 0; }
};
