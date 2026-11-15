// XGearBotBrain — D-3 帯域実測用の徘徊 bot（サーバ側のみに付くコンポーネント）
//
// 設計 §2 からの実装変更（理由つき）: AAIController 派生ではなく UActorComponent にした。
// AIController は AIModule への依存を Build.cs に足す手作業が増える（= Ric のビルド失敗リスク）。
// 徘徊 + RPM 揺らしに AI 機能は不要なので、依存ゼロのコンポーネントで同じ挙動を実現する。
//
// 挙動:
//  ・アリーナ半径内のランダム地点へ移動 → 到着で次の地点（等速ではなくランダム = 記録条件「ランダム」）
//  ・通常モード: 1〜3 秒ごとに スピンアップ/ブレーキ/なし をランダム選択（RPMn を揺らす）
//  ・最悪ケース（xgear.BotWorstCase 1）: 全員が常時スピンアップ⇄ブレーキを交互（≈0.7s 周期）。
//    Energy は毎 Tick 満タンに戻す【合成条件】— 経済を無視して RPMn 変化頻度を最大に保つための
//    計測専用チートであり、ゲーム挙動の仕様ではない（報告にもその旨を明記すること）
//  ・乱数はシード固定（xgear.BotSeed + 個体 index）= 同一挙動で同期方式 A/B を比較できる

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "XGearBotBrain.generated.h"

class AXGearPawn;

UCLASS()
class XGEAR5_API UXGearBotBrain : public UActorComponent
{
	GENERATED_BODY()

public:
	UXGearBotBrain();

	void InitBot(int32 BotIndex, int32 Seed, const FVector& InCenter, float RadiusM);

	// 縦切り V1 追尾モード（Ric 要求 2026-08-16 / BotBrain 流用）:
	// 徘徊目標の代わりにプレイヤー機を目標にする。回転アクション（スピン/ブレーキ）は通常どおり。
	UPROPERTY(EditAnywhere, Category = "XGear")
	bool bChasePlayer = false;

	// ---- docs/19 §7 徘徊機体エージェント（v7.0 / bAgentMode = COLLECT/HUNT/FLEE + 性格） ----
	UPROPERTY(EditAnywhere, Category = "XGear|Agent")
	bool bAgentMode = false;

	UPROPERTY(EditAnywhere, Category = "XGear|Agent")
	float Aggression = 0.5f;

	UPROPERTY(EditAnywhere, Category = "XGear|Agent")
	float Greed = 0.5f;

	UPROPERTY(EditAnywhere, Category = "XGear|Agent")
	float Caution = 0.5f;

	int32 GetAgentState() const { return AgentState; }   // 0=COLLECT 1=HUNT 2=FLEE（F1 サマリ用）

private:
	void TickAgent(class AXGearPawn* P, float Dt);
	// v14 好敵手化: 性格を archetype に畳んで固定する（読める相手にするための決定論化）
	const TCHAR* ArchetypeName() const;
	class AXGearPawn* PickRival(class AXGearPawn* Me, float& OutDistM) const;
	int32 AgentState = 0;        // 0=COLLECT 1=HUNT 2=FLEE
	float DecideT = 0.f;
	// 🔴 v49 §5 人間化（docs/49）: 操舵フィルタ + 目標ヒステリシス + 偏差（物理は不変・入力のみ）
	float HumHeadingRad = 0.f;      // 現在コマンド方位（フィルタ出力）
	float HumTurnVel = 0.f;         // 方位角速度（rad/s・スプリング駆動 = 過操舵と揺り戻し）
	bool bHumInit = false;
	TWeakObjectPtr<class AXGearPawn> HumRival;   // ロック中の相手（執着）
	float HumRivalUntil = 0.f;
	FVector HumGoal = FVector::ZeroVector;       // COLLECT 目標のキャッシュ（再計算間隔つき）
	float HumGoalT = 0.f;
	// 計測（before/after 分布 = 生の要求方位 vs フィルタ後の実測角速度）
	float HumRawPrevRad = 0.f;
	double HumRawSpikeN = 0, HumRawN = 0, HumOutSpikeN = 0, HumOutN = 0;
	double HumOutAbsSum = 0.0;
	int32 HumSwitchN = 0;
	// 🔴 C-2P（PRISMFALL の直し C）: bot は動きで避ける = 同じ物に押し付けられ続けたら、面に沿う向きへ切り替える（入力の向きだけ・物理は不変）
	FVector AvoidDir(class AXGearPawn* P, const FVector& Want, float Dt);
	FVector AvoidVec = FVector::ZeroVector;
	float AvoidT = 0.f;
	bool bAvoidFlip = false;
	int32 AvoidN = 0;            // 避けた回数
	double AvoidPressSec = 0.0;  // 避ける前に押し付けられていた秒の合計
	float AvoidLogT = 0.f;       // 60 秒ごとの証人の行
	// 2 版: 先に見て離れる（0.1 秒ごとに 3 本の線・重い形だけ）
	float WhiskT = 0.f, WhiskHold = 0.f;
	FVector WhiskVec = FVector::ZeroVector;
	int32 WhiskN = 0, WhiskProbeN = 0;
	double PressedSec = 0.0;     // 掃引が止められていた秒の合計（避けている間も含む = 押し付けられていた総量）
	// 🔴 C-2P: 進まない bot の証人（[BOT-STUCK]）= 10 秒で 3m 進まなければ、位置・周りの 8 方位の形・入力の向き・掃引の結果と費用を 1 行
	FVector StuckRef = FVector::ZeroVector, StuckStart = FVector::ZeroVector;
	float StuckT = 0.f;
	bool bStuckInit = false;
	int32 StuckWhisk0 = 0, StuckAvoid0 = 0, StuckN = 0;
	FVector DbgWant = FVector::ZeroVector, DbgWantA = FVector::ZeroVector;
	bool bHumSummaryDone = false;
	FVector HumanizeDir(class AXGearPawn* P, const FVector& Want, float Dt);
	FVector JitterAim(const FVector& Aim);
	bool bArchLogged = false;
	bool bMarkSeekLogged = false;   // v57 §4: 標的時の寄りログ（一度きり）
	bool bParaPushLogged = false;
	bool bOrbSeekLogged = false;
	bool bEvtReactLogged = false;   // v31: 事件吸引の一度きりログ（吸引が切れたらリセット）
	bool bFlareFooledLogged = false;   // v32 §6: 「偽の光を追った」の一度きりログ
	// ---- 🔴 v43 §5 AI 対称性（docs/43 §5。bot 同士 Clash・ブレード・セムテックスは**保留のまま**）----
	float BotShootCd = 0.f;
	float BotKsCd = 0.f;   // v77: ツリー発射の間引き（連打の抑制でなく log 抑制）         // §5-1 撃ち落としの試行間隔（射撃 pt に比例で短縮）
	float BotNetCd = 0.f;
	float GateLogT = 0.f;
	TSet<TWeakObjectPtr<class AXGearMob>> GateSeen;   // 🔴 v158 §3
	int32 NetNoTgtN = 0;
	int32 NetFiredN = 0;                              // 🔴 v158 §3                              // 🔴 v158 §3   // 🔴 v148 §1: 門のログ間引き           // §5-2 ネット射出の間引き（CD 中の連打で CdRefusals を汚さない）
	bool bShootLogged = false;      // 撃ち落としの一度きりログ
	bool bPreyLogged = false;       // 級選択の一度きりログ
	// ---- 🔴 v62-8 §6: bot の保持アイテム / 近接の使用（docs/43 §5 で「保留」としていた分の解禁）----
	//   使用間隔は 1 本にまとめる（同時に複数を撃たない = 体感が壊れない）。
	float BotItemCd = 0.f;
	// 🔴 v62-9 [Q]6: シールドポッドは**防御**なので攻撃 3 種とは別枠の間隔で判断する
	//   （攻撃の CD に守りが引きずられると「守りたいのに撃てない」が起きる）
	float BotPodCd = 0.f;
	bool bItemSeekLogged = false;   // 「拾いに向かう」の一度きりログ
	bool bAirItemShotLogged = false;   // v62-12 §4: 空中アイテム狙撃の一度きりログ
	bool bRelicSeekLogged = false;     // v198 §1: RELIC へ向かうの一度きりログ
	// ---- 🔴 v62-11 C-19/C-20 の根治（Ric 裁定 [Q]2 / [Q]3）----
	//   [Q]2: 保持アイテムの走査結果。**枝の条件が「実在するか」になった**ので、
	//     走査は目標決定の**前**で済ませる（枝に入ってから探すと、無かった時に
	//     既定の目標〔前方 5m〕のまま止まって COLLECT に落ちない = C-19）。
	TWeakObjectPtr<AActor> ItemWantCache;
	float ItemScanT = 0.f;
	//   [Q]3: 事件吸引の「消化済み」を**個体ごとに**持つ（吸引自体は GameMode の共有状態）。
	//     到達（≤EvtArriveRM）したらこの事件への吸引を打ち切り、狩りへ戻る。
	bool bEvtDone = false;
	bool bEvtDoneLogged = false;
	FVector EvtDoneLoc = FVector::ZeroVector;
	//   帳簿は**種別ごと**に数える（合算しない = docs/56 類型C）。
	//   🔴 0 件は ✅ にしない（類型D）— 集計は XGearF1GameMode の [BOT-ITEM] 総括が 0 件を 🔴 と言う。
	void LogBotItem(class AXGearPawn* P, const TCHAR* Item, class AXGearPawn* Tgt, float DistM);

	// ================= 🔴 v62-10 C-16 観測: [BOT-HUNT] テレメトリ =================
	//   docs/59 C-16「bot の狩りが中盤で止まる」の**同定用**。本版は観測のみ —
	//   🔴 ここで作る値は**一切、判断に使わない**（観測が被写体を動かさない）。
	//
	//   測る対象は「決めたはずの枝」ではなく「**その tick に実際に目標を決めた枝**」である。
	//   TickAgent には早期 return が 3 本ある（なすりつけ / 逃走 / フレア）ので、
	//   本体を TickAgentInner に分け、**どの経路で抜けても必ず**テレメトリが走る形にした
	//   （フラグの置き忘れで「測っていない tick」が生まれるのを構造で防ぐ = docs/56 類型D）。
public:
	enum class EGoalSrc : uint8
	{
		None = 0,
		MarkSeek,        // なすりつけ（標的）— 早期 return
		MarkFlee,        // 標的から距離を取る — 早期 return
		Flare,           // 偽の光を追う — 早期 return
		Para,            // 寄生の押し付け
		Event,           // 事件吸引（金PE / 執行閃光 / オーブ雨）
		Hunt,            // HUNT = 対人（側面接近）
		ItemSeek,        // 保持アイテムを拾いに行く（実際にアイテムが在った）
		ItemSeekBlind,   // 🔴 同じ枝に入ったが**アイテムが無く**目標が既定（前方 5m）のまま
		RelicSeek,       // 🔴 v198 §1: RELIC を取りに行く（段 3 未満・実在するときだけ）
		GoalCache,       // v49 目標キャッシュ
		CollectPe,       // COLLECT: PE（獲物）を目標にした
		CollectPickup,   // COLLECT: 拾得物
		CollectOrb,      // COLLECT: 粒（オーブ）
		CollectKing,     // COLLECT: ボス戦の王の囲み
		CollectNone,     // 🔴 COLLECT 枝に入ったが候補が 1 つも無く既定のまま
		Max,
	};
	static const TCHAR* GoalSrcName(EGoalSrc S);

	bool     HuntIsHuntingNow() const { return bDbgHuntingNow; }
	float    HuntNoHuntSec() const { return DbgNoHuntSec; }
	float    HuntNoHuntMaxSec() const { return DbgNoHuntMaxSec; }
	const TArray<float>& HuntNoHuntRuns() const { return DbgNoHuntRuns; }
	EGoalSrc HuntGoalSrc() const { return DbgGoalSrc; }
	// 集計は静的帳簿を持たず、各 brain の実測を GameMode が足す（リセット忘れの嘘を構造で断つ）
	void AppendHuntTotals(double& OutHuntSec, double& OutNoHuntSec,
	                      double* OutSrcSec, float& OutMaxStreak) const;
	void AppendNoHuntRuns(TArray<float>& Out) const;   // v129 §3: 区間の分布

private:
	void TickAgentInner(class AXGearPawn* P, float Dt);
	void TickHuntTelemetry(class AXGearPawn* P, float Dt);

	EGoalSrc DbgGoalSrc = EGoalSrc::None;
	EGoalSrc DbgGoalSrcPrev = EGoalSrc::None;
	// 🔴 CACHE は「COLLECT が選んだ目標へ向かい続けている」状態であって、別の目的ではない。
	//   CACHE を独立の枝として数えると、**PE へ向かっている秒が「狩っていない」に落ちる**
	//   （選定は 0.6〜1.2s に 1 回しか走らないので、その 1 tick 以外は全部 CACHE になる）。
	//   → キャッシュは**その目標を選んだ枝を継承**して数える。
	EGoalSrc DbgCacheSrc = EGoalSrc::None;
	int32    DbgStatePrev = -1;
	FString  DbgTarget;                  // 「種別:名前@距離」= 標的の同定（種別を落とさない）
	FString  DbgRival;
	float    DbgRivalD = -1.f;
	double   DbgNetAtPeT = -1.0e9;       // 直近に PE へネットを射出した時刻（観測用の刻印）
	FVector  DbgPrevLoc = FVector::ZeroVector;
	bool     bDbgLocInit = false;
	float    DbgMovedWinM = 0.f;         // 直近 1s の移動距離
	float    DbgMovedTotalM = 0.f;
	float    DbgHuntLogT = 0.f;
	bool     bDbgHuntingNow = false;
	float    DbgNoHuntSec = 0.f;         // 「狩っていない」の連続秒（docs/56 §1b = 持続状態の在庫）
	float    DbgNoHuntMaxSec = 0.f;
	// 🔴 v129 §3: 無狩り**区間の長さを全部**控える。
	//   最大値は本質的に暴れる統計で、床がしきい値の 57% を占めてしまった（v128 実測）。
	//   中央値・分位数を採れるよう、閉じた区間の長さを貯める。
	TArray<float> DbgNoHuntRuns;
	double   DbgSrcSec[int32(EGoalSrc::Max)] = {};   // 枝ごとの占有秒（試合全体のヒストグラム）
	double   DbgHuntSecTotal = 0.0, DbgNoHuntSecTotal = 0.0;
	// 🔴 **実選定コードが吐いた数**（テレメトリ側で門を書き写さない = 別駆動源を作らない）。
	//   bDbgPreyScanRan=false の秒は「選定そのものが走っていない」= それ自体が所見である。
	bool     bDbgPreyScanRan = false;
	bool     bDbgCollectRan = false;   // COLLECT 枝そのものが走ったか（FLEE 除外と区別する）
	int32    DbgPreyPass = 0;
	int32    DbgRejDead = 0, DbgRejLev = 0, DbgRejApex = 0, DbgRejFar = 0;
	float    DbgPreyBestDM = -1.f;

public:
	// BotBrain が PE へネットを撃った瞬間にだけ刻む（別駆動源と混ざらない = docs/56 類型A）
	void NoteNetAtPe();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
	                           FActorComponentTickFunction* ThisTickFunction) override;

private:
	FRandomStream Rand;
	FVector Center = FVector::ZeroVector;
	float RadiusCm = 1500.f;
	FVector Target = FVector::ZeroVector;

	float ActionTimer = 0.f;
	bool bSpin = false;
	bool bBrake = false;

	void PickNextTarget();
	void PickNextAction(bool bWorstCase);
};
