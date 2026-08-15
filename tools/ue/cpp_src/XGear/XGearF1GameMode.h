// XGearF1GameMode — F-1 ソロフィールド（docs/16 / v6.1）
//
// VSGameMode 派生。v6.1（不具合9 対応）で計測系を VSlice から分離:
//   [LOOP] 生イベント行は共通のまま、サマリは F-1 専用指標（L-1〜L-8 は出さない）:
//   管轄侵入回数・滞在時間（ゾーン別）/ 重撃の命中・空振り比（回避成立率）/
//   重撃命中のうち複合交戦中の比率（Ric 所見の中核指標）/ 境界 deaggro 回数（釣り出し）/
//   ゾーン別クリスタル獲得 / 中立 vs 管轄の滞在時間比。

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
	virtual void Tick(float DeltaSeconds) override;

	static AXGearF1GameMode* Get(UWorld* World);

	// Warden からの計測フック（不具合9 / F-1 指標）
	void NotifyHeavy(bool bHit, bool bTargetInCombat);
	void NotifyBoundaryDeaggro();

	virtual void RecordEvent(const FString& Event) override;   // CRYSTAL にゾーン帰属を重ねる

protected:
	virtual float SessionLimitSec() const override { return 0.f; }   // 無制限（中間サマリのみ）
	virtual int32 ChaserCount() const override { return 0; }
	virtual void LogSummary(bool bFinal) override;                   // F-1 専用サマリ

private:
	FString CurrentZone() const;         // "A"/"B"/"C"/"N"（プレイヤー位置から分類）

	TMap<FString, float> ZoneTimeSec;    // ゾーン別滞在
	TMap<FString, int32> ZoneEnter;      // 管轄侵入回数
	TMap<FString, int32> ZoneCrystal;    // ゾーン別クリスタル
	FString LastZone = TEXT("N");
	int32 HeavyHit = 0;
	int32 HeavyHitInCombat = 0;
	int32 HeavyMiss = 0;
	int32 BoundaryDeaggro = 0;
	int32 MobKills = 0;          // v7.0 [MOB]: PE 撃破数（RecordEvent MOB_KILL の F-1 側集計）
};
