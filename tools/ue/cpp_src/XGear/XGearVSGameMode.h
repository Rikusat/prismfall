// XGearVSGameMode — 縦切り V1 のセッション管理 + [LOOP] 計測（docs/15 §1 / Ric 承認済み）
//
// 300 秒セッション。全ループイベントを機械可読 [LOOP] 行で記録し、60 秒ごとの中間サマリと
// 300 秒の最終サマリ（L-1〜L-8 の判定つき）を Output Log に出す。目視で数える工程を作らない。

#pragma once

#include "CoreMinimal.h"
#include "XGearGameMode.h"
#include "XGearVSGameMode.generated.h"

UCLASS()
class XGEAR5_API AXGearVSGameMode : public AXGearGameMode
{
	GENERATED_BODY()

public:
	AXGearVSGameMode();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	// [LOOP] イベント記録（種別 = CLASH/CRYSTAL/VULN_ENTER/VULN_EXIT/EXECUTION/RESPAWN/DROP_PICKUP）
	void RecordEvent(const FString& Event);
	// VULN_EXIT / EXECUTION 用（dur = VULN_ENTER からの継続秒 — Ric 追加要求 L-7）
	void RecordVulnEnd(bool bExecuted, float DurationSec);

	float SessionTime() const { return SessionT; }
	float SessionRemaining() const;

	// どのワールドからでも安全に取得（VS マップ以外では nullptr → 呼び出し側は no-op）
	static AXGearVSGameMode* Get(UWorld* World);

private:
	void LogSummary(bool bFinal);

	float SessionT = 0.f;
	float NextSummaryT = 0.f;
	bool bFinalized = false;
	TMap<FString, int32> Counts;
	TArray<float> EscapeDurations;   // 逃走成功の VULNERABLE 継続秒
	TArray<float> ExecDurations;     // 執行された場合の継続秒
};
