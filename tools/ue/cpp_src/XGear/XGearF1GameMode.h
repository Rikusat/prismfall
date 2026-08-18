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

	// v9 タスク5: リスポーンごとの機体ローテーション（v9.2: GM_PRISM_01 を先頭に 7 キー巡回）
	FString NextGearKey();
	// v9.2 不具合18-2: 中立リングのオブジェクト非干渉スポーン点（複数候補から空き判定で選択）
	FVector PickSpawnPoint();
	// v9: スポーン時に ×1.5（V9-3）+ ロースター初号機を適用
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
	                                                          const FTransform& SpawnTransform) override;

	// Warden からの計測フック（不具合9 / F-1 指標。v7.1: 一撃執行も「命中」として計上 + 専用カウンタ）
	void NotifyHeavy(bool bHit, bool bTargetInCombat, bool bOneShotKill = false);
	void NotifyBoundaryDeaggro();

	virtual void RecordEvent(const FString& Event) override;   // CRYSTAL にゾーン帰属を重ねる

	// ===== v12 進行・経済層（正典 = docs/26 §7a）=====
	enum class ESesPhase : uint8 { Gather, Compress, Converge };
	ESesPhase SesPhase() const { return CurPhase; }
	bool IsConvergePhase() const { return CurPhase == ESesPhase::Converge; }
	FString PhaseName() const;
	bool IsInAnyJurisdiction(const FVector& LocCm) const;   // スコア ×1.5 の判定（管轄拡大にも追従）
	int32 RankOf(const class AXGearPawn* P) const;           // 順位（AI 込み）
	int32 RankTotal() const;
	void NotifyMobKill(class AXGearPawn* Killer, int32 DropCrystals);   // PE 撃破のスコア

protected:
	// 不具合16: HUD の SESSION 表示と実挙動を一致させる（300s で終了画面へ）。旧 v6〜v7.0 は無制限だった
	virtual float SessionLimitSec() const override;
	virtual int32 ChaserCount() const override { return 0; }
	virtual void LogSummary(bool bFinal) override;                   // F-1 専用サマリ
	virtual void AppendScreenSummary(TArray<FString>& Out) const override;   // 終了画面（不具合16）

private:
	FString CurrentZone() const;         // "A"/"B"/"C"/"N"（プレイヤー位置から分類）

	TMap<FString, float> ZoneTimeSec;    // ゾーン別滞在
	TMap<FString, int32> ZoneEnter;      // 管轄侵入回数
	TMap<FString, int32> ZoneCrystal;    // ゾーン別クリスタル
	FString LastZone = TEXT("N");
	int32 HeavyHit = 0;
	int32 HeavyHitInCombat = 0;
	int32 HeavyMiss = 0;
	int32 OneShotKills = 0;      // v7.1 設計変更2: 重撃一撃執行の回数（F1-3 に併記）
	int32 BoundaryDeaggro = 0;
	int32 MobKills = 0;          // v7.0 [MOB]: PE 撃破数（RecordEvent MOB_KILL の F-1 側集計）
	int32 RosterIdx = 0;             // v9 タスク5: 機体ローテーションの巡回位置
	bool bForceAttackDone = false;   // xgear.ForceAttackSec（不具合14 検証治具）の発火済みフラグ
	double ForceStartReal = -1.0;    // 同上・実秒計時（xgear.ShotSec と同じ時計に揃える —
	                                 // セッション秒はロードヒッチで実秒から遅れ、撮影が噛み合わない実測）
	bool bHoldAtDone = false;        // xgear.HoldAt（配置検品ホールド）の発火済みフラグ
	bool bRearTestDone = false;      // v11.2: xgear.RearTest（背後接近リグ）の発火済みフラグ
	bool bChaseTestDone = false;     // v11.2: xgear.ChaseTest（走行検証リグ）の発火済みフラグ
	bool bParaTestDone = false;      // v13: xgear.ParaTest（寄生移転リグ）の発火済みフラグ
	float AppliedVolFog = -1.f;      // v11.2: xgear.VolFog の適用済み値（変化時だけ流す）
	float AppliedSunPitch = -999.f;  // v12: xgear.SunPitch / SunLux / ExposureEV の適用済み値
	float AppliedSunLux = -1.f;
	float AppliedEV = -999.f;
	float AppliedSkyLight = -1.f;
	double HoldAtStartReal = -1.0;
	int32 RespawnTestDone = 0;       // v9.1 検収リグ（xgear.RespawnTest）
	float RespawnTestT = 0.f;
	// ===== v12 セッション構造 =====
	ESesPhase CurPhase = ESesPhase::Gather;
	float JurMulNow = 1.f;
	float ConvergeLogT = 0.f;
	bool bChordWarned[2] = {false, false};
	bool bChordClosed[2] = {false, false};
	TArray<TWeakObjectPtr<AActor>> ChordWalls[2];
	bool bEconomySpawned = false;
	bool bCenterOrbSpawned = false;
	TMap<TWeakObjectPtr<AXGearPawn>, float> LapAngle;   // ラップ検知（角度の累積）
	void TickSessionV12(float Dt);
	// ---- v14 C-1 停電（docs/27 §C-1 = 光の経済の純化）----
	void TickBlackout(float Dt);
	void ApplyBlackout(float K);     // K=0 消灯 / 1 通常（間の値は復帰の点滅）
	int32 BlackoutIdx = 0;           // 次に発火する停電（0/1）
	float BlackoutT = -1.f;          // 進行中の残り秒（<0 = 非発生）
	float BlackoutRecT = 0.f;        // 復帰の点滅の残り
	float AppliedBlkK = 1.f;         // 直近に適用した減光係数
	int32 BlackoutCount = 0;         // 実施回数（検証用）

public:
	// ===== v15 検収支援（🔴 計測のみ = 挙動には一切影響しない） =====
	bool IsBlackout() const { return BlackoutT >= 0.f; }
	// 徘徊機体が HUNT に入ったとき BotBrain から呼ばれる（archetype 別の遭遇回数）
	void NoteAgentHunt(const TCHAR* Arch, bool bVsPlayer);
	void AppendAcceptanceReport(TArray<FString>& Out) const;   // 終了画面 + ログの検収ブロック

private:
	TMap<FString, int32> HuntByArch;      // archetype → HUNT 回数
	TMap<FString, int32> HuntVsPlayerByArch;
	float BlkScore0 = -1.f;               // 停電開始時の自機スコア
	int32 BlkStealth0 = 0;                // 停電開始時の消灯回数
	float PhaseScore0 = 0.f;              // 直前フェーズ開始時の自機スコア
	bool bProxyAudited = false;           // 不具合27: 起動時の退行監査を一度だけ
	TMap<TObjectPtr<AActor>, float> BlkBaseLux;   // 停電前の素の強度（戻す時の真値）
	float BlkSunLux = -1.f;
	float BlkSkyLux = -1.f;
	bool bUpsetTestDone = false;
	void SpawnChordWalls(int32 Idx, bool bBlocking);
	void CloseChord(int32 Idx);
	void SpawnEconomy();            // オーブ / 機雷の初期配置
	void SpawnOrbAt(const FVector& Loc, const FString& Tag);
	void SpawnMineAt(const FVector& Loc, const FString& Tag);
	void TickLaps(float Dt);
};
