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
	virtual void RecordEvent(const FString& Event);   // v6.1: F-1 がゾーン帰属を重ねるため virtual
	// VULN_EXIT / EXECUTION 用（dur = VULN_ENTER からの継続秒 — Ric 追加要求 L-7）
	void RecordVulnEnd(bool bExecuted, float DurationSec);

	float SessionTime() const { return SessionT; }
	// 不具合16: 無制限モードでは -1 を返す（旧実装は VSSessionSec 直参照で、F-1 無制限でも
	// 300s からの偽カウントダウンを HUD に出し「SESSION 0s で何も起きない」を生んでいた）
	float SessionRemaining() const;
	bool IsSessionEnded() const { return bSessionEnded; }

	// どのワールドからでも安全に取得（VS マップ以外では nullptr → 呼び出し側は no-op）
	static AXGearVSGameMode* Get(UWorld* World);

protected:
	// v6.0: F-1 派生用の可変点（実装は cpp = XGearTuning 参照。VSlice の既定挙動は不変）
	virtual float SessionLimitSec() const;   // ≤0 = セッション無制限（最終サマリなし・中間サマリは継続）
	virtual int32 ChaserCount() const;       // BeginPlay でスポーンする追尾機数

	virtual void LogSummary(bool bFinal);   // v6.1: F-1 は VSlice の L-1〜L-8 でなく F-1 指標を出す（ログ分離）

	// 不具合16: 終了画面に出す成績行（派生が自分の指標で上書き。ログの LogSummary とは別系 = 画面用に短く）
	virtual void AppendScreenSummary(TArray<FString>& Out) const;

	// v7.0 A-3: スモーク終了時に最終サマリを必ず出す（セッション無制限の F-1 でも成績が残る）
	virtual void OnSmokeEnd() override;

	int32 CountOf(const FString& Event) const { return Counts.FindRef(Event); }   // 派生の画面サマリ用

	bool bSessionEnded = false;      // 不具合16: 終了画面表示中（派生の Tick が集計を止める判定に使う）

	// 🔴 v54 §1: シェル（フロントエンド）が MATCH に入るまでセッション時計を止める。
	//   メニューを見ている間に 6:00 が焼けないようにするための**唯一の**試合側フック。
	//   既定 false = 従来どおり（シェル無効時・VSlice/V0 では何も変わらない）。
	virtual bool IsSessionHeld() const { return false; }

	// v54 §1: 試合終了をシェルへ通知（true = シェルが RESULT を出したので旧終了画面は出さない）。
	//   既定 false = 従来どおり（VSlice/V0 は影響なし）。
	virtual bool NotifySessionEndToShell() { return false; }

private:
	void EnterSessionEnd();          // 凍結 + 終了画面へ
	void TickSessionEnd(float Dt);   // 終了画面の描画 + Enter/Esc 待ち

	float SessionT = 0.f;

protected:
	bool bShellOwnsEnd = false;   // v54: RESULT をシェルが持っている（旧終了画面を抑止）
private:
	float NextSummaryT = 0.f;
	bool bFinalized = false;
	TMap<FString, int32> Counts;
	TArray<float> EscapeDurations;   // 逃走成功の VULNERABLE 継続秒
	TArray<float> ExecDurations;     // 執行された場合の継続秒
};
