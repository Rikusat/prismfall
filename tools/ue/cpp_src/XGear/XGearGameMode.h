// XGearGameMode — D-1 スパイク用（DefaultPawn を XGearPawn にするだけ）
// 使い方: レベルの World Settings > GameMode Override にこれを選ぶ。
//
// v7.0 A-3: 無人スモーク自動終了を基底に実装（全 GameMode 派生で有効）。
//   xgear.SmokeSec N（>0）で N 実秒後に [SMOKE] end を出してプロセスを終了する。
//   -game -nullrhi -unattended と組み合わせ、CC が Ric なしで自己検証するための仕組み。
//   実時間で数える（ヒットストップの time dilation に影響されない）。
// v7.1（不具合14）:
//   - xgear.ShotSec "8;20;35" … 実 RHI の無人ランで指定秒に自動スクリーンショット
//     （Saved/Screenshots/XGearAuto/）。CC が画像を実見して明度・演出の視認性を判定する経路。
//   - F2 = ゲーム内コンソール（-game でも開ける。JIS キーボードに ` が無い問題の回避）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "XGearGameMode.generated.h"

UCLASS()
class XGEAR5_API AXGearGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AXGearGameMode();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	// v53 §1a: 手動実走（スモークでない）でも帰属レポートを出し、計測が触った可視性を必ず戻す
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	// v8（docs/21）: 動画準拠ビジュアルのマスターゲート。
	//   xgear.VisualV8 = -1(既定: XGear_F1 / XGear_Handling のみ ON) / 0 = OFF / 1 = ON。
	//   VSlice/V0 は auto で OFF = 挙動・見た目とも不変の保証。
	static bool VisualV8Enabled(const UWorld* World);
	// v8 G-8: デバッグ HUD トグル（VisualV8 中の既定 = 極小 HUD。F1 キー / xgear.DebugHud 1 で復帰）
	static bool DebugHudEnabled();
	static void ToggleDebugHud();

	// D-3 v3: 既定実装は PlayerStart が塞がっているとスポーン失敗して観戦状態になる
	// （実測: "SpawnActor failed because of collision"）。必ずスポーンさせ、位置は自動調整に任せる。
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
	                                                          const FTransform& SpawnTransform) override;

	// v53 §1a: 性能の帰属を**区間別**に切る名前（F-1/F-2 = 幕名 開拓/群雄/王の刻）。
	//   「6 分の平均」では収斂後の重さが薄まる。区間で切ると床がどこで生まれるかが 1 ランで出る。
	virtual FString PerfSectionName() const { return TEXT("-"); }

protected:
	// スモーク終了直前のフック（VS/F1 は最終サマリをここで出す）
	virtual void OnSmokeEnd() {}
	// 🔴 C-2: スモーク末尾の「規則の検証行」（音・ターフ・ショット・ネット・セムテックス・PE の跳ね返り）。
	//   既定 = 従来どおり全部出す（PRISMFALL は不変）。CORE CONQUEST の GameMode は上書きして出さない
	//   （CC はそのクラスを実体化しない = CC のログに PRISMFALL のタグを混ぜない）。
	virtual void LogRuleVerification(float SmokeSec);

private:
	// 🔴 C-2: モードの保証の計器（全モード共通 = CC が「PRISMFALL のクラスが 0 体」と言うとき、
	//   同じ計器が PRISMFALL のマップで 0 でないことが証人になる = docs/56 の陰性対照）。
	//   [CLASS-CENSUS] = クラス名が XGear で始まるアクタをクラスごとに数える（名前の表を持たない = 増加耐性）。
	//   [SPIN-CHK]    = 6〜11 秒の窓で、各機体の「Body」という名の StaticMesh が箱に対して回った量。
	void TickClassCensus(float DeltaSeconds);
	double CensusT0 = -1.0, CensusNext = 5.0;
	int32 SpinPhase = 0;
	struct FSpinAcc { float PrevBody = 0.f, AccBody = 0.f, PrevYaw = 0.f, AccYaw = 0.f; bool bInit = false; };
	TMap<TWeakObjectPtr<APawn>, FSpinAcc> SpinAcc;

	double SmokeStartReal = -1.0;
	bool bSmokeDone = false;

	// 不具合14: 自動スクリーンショット（xgear.ShotSec）。スモークと同じく初見 Tick で武装
	double ShotStartReal = -1.0;
	TArray<float> ShotTimes;
	int32 NextShotIdx = 0;
	int32 ShotCount = 0;
	// 🔴 v195 §1: HUD あり/なし の連続撮影（xgear.HudPixel）。差分 = HUD の画素
	int32 HudPxPhase = 0;
	double HudPxArmT = -1.0;
	int32 HudPxAASaved = -1, HudPxEyeSaved = -1;   // 撮影の間だけ切る AA / 自動露出の元の値
	// v9: [PERF] 平均フレーム時間（60fps 検証 = field.glb 1.84M tris の実測報告）
	double FrameAccumSec = 0.0;
	double PerfGameMs = 0.0, PerfRenderMs = 0.0, PerfGpuMs = 0.0;   // v13: CPU/GPU 律速の切り分け
	int64 FrameCount = 0;
	// v30 不具合32: [PERFW] 30s 窓の常設ログ（実 RHI のみ・スモーク非依存 = 手動実走にも出る）。
	// 🔴 なぜ要るか: 全ラン平均は起動ヒッチと後半の重さを混ぜる（v25 の「残差 16.6ms」が
	// 切り分け不能だった真因）。窓ごとの時系列にすれば「どのフェーズから重いか」が 1 ランで出る。
	double PerfStartReal = -1.0;
	double WinAccumSec = 0.0, WinGameMs = 0.0, WinRenderMs = 0.0, WinGpuMs = 0.0;
	int64 WinCount = 0;
	int32 WinHitch33 = 0, WinHitch100 = 0;       // 窓内ヒッチ（>33ms / >100ms）
	int32 TotalHitch33 = 0, TotalHitch100 = 0;   // 累計（体感「カクつき」の実数）
	// steady 平均 = t>=60s（起動ヒッチ・PSO/シェーダー温めを除外した「定常」の代表値。
	// 版間比較は avg でなくこちらで行う = 窓を揃える問題の構造的解消）
	double StdyAccumSec = 0.0;
	int64 StdyCount = 0;
};
