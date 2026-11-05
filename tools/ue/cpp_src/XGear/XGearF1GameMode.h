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

// v71 docs/62 §1: 下層型つきで前方宣言する（UENUM が uint8 のため。付けないと C3433）
enum class EXGearKsKind : uint8;

UCLASS()
class XGEAR5_API AXGearF1GameMode : public AXGearVSGameMode
{
	GENERATED_BODY()

public:
	// 🔴 v137 / docs/56 §5.13: 亜空間を確認部屋から呼ぶ（王の刻を待たない）
	// 🔴 v140: 「今開いているか」は**瞬間値**なので観測量に向かない
	//   （v140 実測: [RIFT] は開いたのに 3.0s 後の再判定で 0→0 = 窓を外した）。
	//   → **開いた回数**（単調増加）を観測量にする。取りこぼしが原理的に起きない。
	UPROPERTY() TObjectPtr<class UPointLightComponent> PracTestLight = nullptr;  // 🔴 v142 §3 C-58
	int32 RiftOpenedCount = 0;
	float RiftOpenedAtSec = 0.f;      // 🔴 v142: 波数の導出に使う
	int32 RiftWaveCap() const;        // 🔴 v142 §1: 王の刻の長さから導く
	int32 RiftWaveNEff() const;       // 🔴 v143 §0: 1 波あたり（総流量から導く）
	// 🔴 v145 §1: 漏斗
	TArray<TWeakObjectPtr<class AXGearMob>> FunnelAll;
	// 🔴 v161 §1（実測で名指し）: **float だったのが空中消失の原因**。
	//   BornAtSec は double。GetTimeSeconds() の値を float に縮めると**切り上がる**ので、
	//   境界 70.0065 > 誕生 70.0065（同一フレーム）となり、亜空間の第 1 波が
	//   「王の刻より前に生まれた」と判定されて毎回全滅していた（実測 差=-0.0000）。
	//   🔴 誕生時刻と**同じ型**で持つ。ε では直さない（型を揃えれば丸めは起きない）。
	double KingHourBeganAtSec = 1e9;   // 🔴 v146 §0: 掃討の境界（誕生時刻と比べる）
	UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> RiftTipLights;  // 🔴 v156 §1
	bool bSoloApplied = false;   // 🔴 v153 撮影用
	float RiftScrLogT = 0.f;     // 🔴 v150 §3: 框の実測
	bool bFrameOnDone = false;   // 🔴 v149 §4
	float FunnelAccum = 0.f;
	void TickFunnel(float Dt);
	void ReportFunnel(const TCHAR* When);
	// 🔴 v168 §1: 判定コンソールの**発動回数**（単調増加 = 観測の遅延に負けない / §5.39）
	int32 PracJudgeTally[4] = {};
	// 🔴 v173: 候補ボタンごとの**押された回数**（単調増加 / §5.39）。
	//   ボタンを足したら証拠も同じ版で足す（§5.43）。uasset 不在でも「押せた」は測れる。
	TArray<int32> EvoCandTally;
	int32 EvoCandCount(int32 i) const
	{ return EvoCandTally.IsValidIndex(i) ? EvoCandTally[i] : 0; }
	int32 PracJudgeCount(int32 E) const
	{ return (E >= 0 && E < 4) ? PracJudgeTally[E] : 0; }
	FVector GetRiftCenterW() const { return RiftCenterW; }   // 🔴 v159: 捕獲地点の判定用
	void PracticeOpenRift();
	void PracticeSpawnExtra(int32 E, class AXGearPawn* Me);   // 🔴 v140 docs/66 §4
	bool IsRiftOpen() const { return bRiftOpen && RiftOpenK > 0.05f; }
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
	// v53 §1a: 帰属の区間 = 幕名 +「統合」（収斂後の密集は別物として測る = docs/52 §1a
	//   「王の刻・統合期」。6 分平均では統合の重さが前半に薄められて床が見えない）
	virtual FString PerfSectionName() const override
	{
		return NestPhase >= 2 ? (PhaseName() + TEXT("(統合)")) : PhaseName();
	}

	// 🔴 v54 §1: シェルが MATCH に入るまでセッション時計を保留（docs/53 §1 / §0a を守る唯一の作用）
	virtual bool IsSessionHeld() const override;
	virtual bool NotifySessionEndToShell() override;
	class AXGearShell* Shell() const { return ShellActor; }
	bool IsInAnyJurisdiction(const FVector& LocCm) const;   // スコア ×1.5 の判定（管轄拡大にも追従）
	int32 RankOf(const class AXGearPawn* P) const;           // 順位（AI 込み）
	int32 RankTotal() const;
	// v25: スコアは**大きさ**で決まるので PE のキーを受け取る（tier の代理値をやめた）
	// v31: 金の PE（bGold）は ×EVT_GoldScoreMul（タスク3）
	// 🔴 v45 §6: TurfLord = 捕獲成立地点の縄張り主（他人なら得点の 20% を上納 = みかじめ料）
	// 🔴 v46 §3b-1: bStealClaim = 奪取マーク保持者本人の捕獲（得点 ×V46::StealBonusMul・[CONTEST] 帳簿）
	// v52 §2: bActivePE = 活性 PE（級 ×1.5 = 手間の対価。docs/51 §2a）
	void NotifyMobKill(class AXGearPawn* Killer, int32 DropCrystals, bool bThrall = false,
	                   const FString& MobKey = FString(), bool bGold = false,
	                   bool bCapture = false, class AXGearPawn* TurfLord = nullptr,
	                   bool bStealClaim = false, bool bActivePE = false,
	                   bool bSilver = false);   // 🔴 v160 §2: 銀 = ×2（金と排他）
	// v46 §3b-2 空の価値: 得点確定と同じ級表・倍率（thrall/金）で潜在得点を先読み（turf/奪取は含めない）
	float MobPtsPreview(const FString& MobKey, bool bThrall, bool bGold) const;
	int32 V46Steals = 0;   // v46: 奪取成立数（経済シムの新指標）
	// ---- 🔴 v47 §5a 狩場ローテーション / §8 戦況アナウンス（docs/47）----
	int32 V47HuntZone = 0;
	double V47HuntNextRot = 0.0;
	FVector V47ZoneCenters[3] = {FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector};
	bool bV47ZonesCached = false;
	struct FV47Announce { int32 Prio = 0; FString Text; };
	TArray<FV47Announce> AnnounceQ;
	double AnnounceShownAt = -1e9;
	FString AnnounceText;
	float AnnounceT = 0.f;
	void Announce(int32 Prio, const FString& Text);
	FString V47PrevLeader;
	int32 V47TimeMarkDone = 0;
	class AXGearTurfBall* TurfAt(const FVector& LocCm) const;   // v45 §6: 位置を含む縄張り（なければ null）

	// ---- 🔴 v49 §3+§3b 狩場の巣と収斂（docs/49）----
	FVector NestHome[3] = {FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector};
	TWeakObjectPtr<class AXGearWarden> NestW[3];
	TWeakObjectPtr<AActor> NestLightA[3];   // 巣リング光（管轄光）— 巣と一緒に這う
	int32 NestPhase = 0;                    // 0=定位置 / 1=這い / 2=統合済み
	float NestLogT = 0.f;
	float NestDistT = 0.f;   // v50.3 §2: NN 距離統計
	int32 NestSpawnN = 0;
	int32 ScatterSpawnN = 0;   // [NEST-SHARE] 70/30→85/15 の実測
	bool bNestShareCut = false;   // 統合の瞬間に集計窓を切る
	// v52 §3: 級別の湧き位置分布（大 = 管轄内に稀 / 小 = 管轄外 の機械証明）
	bool LastSpawnWasNest = false;
	int32 BigInNestN = 0, BigTotalN = 0, SmallInNestN = 0, SmallTotalN = 0;
	void TickNests(float Dt);
	// v52 §1（不具合58）: アイテムの到達可能性・可視性の監査（座標 = 地図の素）
	void ItemReachAudit(const TCHAR* Why);
	// v52 §2: 活性 PE registry（C++ に個体名を持たない = 1 行で登場する構造）
	struct FActivePEDef
	{
		FString Key, Display, ClassStr;
		float SpeedMul = 2.5f, TargetHM = 2.2f, SpanM = 3.0f;
		// 🔴 v58 §2（Ric 定義）: バルーン（沈静の的）は**四足歩行 PE の明示フラグのみ**。
		//   「素早く動き射撃が当てにくい → 的を撃って沈静化させる」UX の対象だけが持つ。
		bool bQuadrupedTarget = false;
	};
	TArray<FActivePEDef> ActivePEDefs;
	bool bActiveRegLoaded = false;
	int32 ActivePickIdx = 0;
	float ActiveCheckT = 0.f;
	void LoadActivePERegistry();
	void TickActivePE(float Dt);
	float ItemMapT = 3.f;
	// v49 §2b.2 脱出可能性リグ（xgear.NestEscapeTest）
	int32 EscState = 0;
	float EscT = 0.f;
	float EscMinD = 1e9f;
	float EscTelT = 0.f;
	FVector EscDir = FVector::ZeroVector;
	int32 EscRound = 0;
	int32 EscOk = 0;
	void TickNestEscape(float Dt);
	// v49 §6 ポッド帳簿リグ（xgear.PodTest）
	bool bStartupFeatDone = false;   // v50.1 意図/v51 適用: 起動時詳細 [FEAT] のワンショット化
	bool bLidGazeDone = false;       // v51 §3: 注視カメラは 1 回のみ
	int32 PodTestPhase = 0;
	float PodTestT = 0.f;
	void TickPodTest(float Dt);
	void TickHoundTest(float Dt);   // v58.1: 活性 PE 沈静の実写
	void LogVisualSlotIdentity();   // v59 §1: 視覚スロットの正体検査（恒久ゲート）
	// v55 §1e: 蓋の実写リグ（裏面検査 3 角度 + タイトル背景 3 案 を **1 ラン**で撮る）
	void TickLidShot(float Dt);
	void TickDebrisShot(float Dt);   // v56 §3: 粒の実写リグ
	// v55 §2a: 粒の接地の機械判定（docs/54 §4「浮遊・埋没 0」）
	void LogDebrisGrounding(const TCHAR* Why);
	void LogTargetSeparation(const TCHAR* Why);   // v56.1: ①地上の的 / ②輸送の的 を別々に数える
	float DebrisAuditT = 0.f;
	int32 LidShotStep = -1;
	float LidShotT = 0.f;

	// ===== 🔴 v43 三幕の生態（docs/43 §2a）: 幕ごとの湧き構成 + ラストゴールド + [ECON] 計測 =====
	// PE の respawn 時に呼ばれ、幕の目標構成（S/M/L/XL 比率）への不足級から次の種を決める。
	// bRelocate = 王の刻の L/XL は**中央バイアス**で湧く（壺の凝縮 = §2 表の「中央寄り」）
	void V43RespawnSpec(class AXGearMob* Mob, FString& OutKey, FVector& OutLocCm, bool& bRelocate);
	void TickV43(float Dt);                 // 幕1 初期化 / 幕境界の再構成 / ラストゴールド / [ECON]
	int32 V43CurrentAct() const;            // 0=開拓 / 1=群雄 / 2=王の刻（preset0 でもフェーズから写像）
	void NoteBotShootdown() { ++V43BotShootdowns; }   // §5 検証: bot の撃ち落とし発生数
	// 🔴 v44 §2b 狩場: 集結窓の照会（PE の Idle/Wander が吸われる先。順位と無関係の中立地点）
	bool GetHuntGround(FVector& OutLocCm) const
	{
		if (HuntUntil > 0.f && SessionTime() < HuntUntil && SessionTime() >= 0.f)
		{
			OutLocCm = HuntLoc;
			return true;
		}
		return false;
	}

	// ===== v35 セムテックス湧き（docs/35 §1 = 同時 2・拾得から 50s 再湧き・決定論スポット）=====
	void SpawnSemtexPickup();
	// 🔴 v44 §6: 加速・ネットのアイテム湧き（統一文法の箱・同スポット方式・同時各 2・再湧き 50s）
	void SpawnItemPickup(bool bBoost);
	void SpawnItemPickupKind(int32 Kind);   // v48 §5: 0=加速 / 1=ネット / 2=マッシュ
	TArray<TPair<double, int32>> ItemRespawnQ;   // v48: (時刻, 種) = 3 種対応の再湧き予約
	TArray<double> ItemRespawnAt;        // (時刻, 種) の予約 — 種は符号で持つ（+ = 加速 / − = ネット）
	int32 ItemSpotIdx = 0;
	TArray<FVector> SmtxSpots;
	int32 SmtxSpotIdx = 0;
	TArray<double> SmtxRespawnAt;

	// ===== v17 UI（docs/16 §9）: HUD が読むための窓口。**HUD 側で状態を再計算しない** =====
	// 🔴 Ric 裁定「Guardian をランキングに含めない」は**構造的に満たされている**:
	//    順位は AXGearPawn の走査で作られ、Guardian は AXGearWarden（Pawn ではない）ので
	//    そもそも母集団に入らない。将来 Guardian を Pawn 化するならここに除外を足すこと。
	struct FRankRow
	{
		const class AXGearPawn* Pawn = nullptr;
		int32 Rank = 0;
		float Score = 0.f;
		bool bSelf = false;
	};
	void GetRanking(TArray<FRankRow>& Out, const class AXGearPawn* Self) const;
	bool ChordClosed(int32 Idx) const { return (Idx >= 0 && Idx < 2) ? bChordClosed[Idx] : false; }
	// 次に起きるセッション事象（弦の封鎖 / 停電 / 収束期）を「名前と残り秒」で 1 つ返す。
	// 時計まわりの予告（Ric 要求）はこれ 1 本で描く。false = 予告するものが無い
	bool NextSessionEvent(FString& OutName, float& OutSec) const;
	float JurMul() const { return JurMulNow; }

	// ===== v18 王（THE KING）第1段（正典 docs/30）=====
	// 🔴 触手は「新しい脅威」ではなく **管轄拡大の可視的な身体**。生成規則が設計そのものなので
	//    GameMode 側（盤面を知っている側）に置く。触手アクタは自分の一生だけを持つ。
	void TickKing(float Dt);
	bool IsGazedBy(const class AXGearPawn* P) const;   // HUD: 自分が視線に狙われているか
	FVector GazeLocation() const { return GazeLoc; }
	bool IsGazeActive() const { return bGazeActive; }
	const class AXGearPawn* GazeTargetPawn() const { return GazeTarget.Get(); }
	int32 TendrilCount() const { return LiveTendrils; }
	// 検証用: 現在の触手配置で「本線の最狭通路幅」を返す（8m を下回らないことの機械判定）
	float MinLaneGapM() const { return LastMinGapM; }
	void TickGateKing(float Dt);      // v29 開扉: 現れる(Ajar) → シーム → **開いて目が覗く**（残り続ける）
	void SpawnKingEye();              // v25 王の目を出す（扉の破砕から呼ぶ）
	void TickEye(float Dt);           // v25 王の目: 扉が割れた奥に現れ、1 位を注視する
	void TickPulse(float Dt);         // v20 M-2: 管轄の床が呼吸する
	void TickThrall(float Dt);        // v21 M-3: 終盤に PE/徘徊機体が王に取り込まれる

	// ===== v31 展開の高速化と退屈の殺害（docs/26 §10 / Ric 所見 2026-08-21）=====
	// 割り込み事件スケジューラ（タスク4）。[EVENT] タグで 予定/発火/参加 を機械証明する。
	// 種別は int32 で持つ（0=金PE / 1=オーブ雨 / 2=停電 / 3=同時遊撃）— 名前は EvtTypeName() が単一真実源
	bool IsEventActive() const { return EvtActiveType >= 0; }
	bool SortieAllowed() const;                 // Guardian 遊撃の許可（管轄拡大が始まるまで / タスク2）
	bool GetAttract(FVector& OutLoc) const;     // 徘徊機体の事件吸引（金PE / 執行閃光 / オーブ雨）
	void SetAttract(const FVector& Loc, const TCHAR* Why);
	void NotifyGoldEnd(class AXGearMob* M, bool bKilled);   // 金の PE の終了（撃破 / 時間切れ）
	void RequestBlackout(const TCHAR* Why);     // スケジューラ → 停電（BLK_MaxCount 上限つき）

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
	bool bRoamBotsApplied = false;   // v33: xgear.RoamBots の初回 Tick 適用済みフラグ
	bool bOrbCensusDone = false;     // v34 §5: t=10 実態 census（起動 0 ゲートの是正）発火済み
	bool bRearTestDone = false;      // v11.2: xgear.RearTest（背後接近リグ）の発火済みフラグ
	bool bChaseTestDone = false;     // v11.2: xgear.ChaseTest（走行検証リグ）の発火済みフラグ
	bool bParaTestDone = false;      // v13: xgear.ParaTest（寄生移転リグ）の発火済みフラグ
	float AppliedVolFog = -1.f;      // v11.2: xgear.VolFog の適用済み値（変化時だけ流す）
	float AppliedSunPitch = -999.f;  // v12: xgear.SunPitch / SunLux / ExposureEV の適用済み値
	float AppliedSunLux = -1.f;
	float AppliedEV = -999.f;
	float AppliedSkyLight = -1.f;
	// 🔴 v62-12 §1 ライト漸増（暗い立ち上がりを保ったまま幕の進行で明るさを戻す）
	float LightRampT = 0.f;          // 適用の間引きタイマ
	float RampAppliedSun = -1.f;     // 直近に適用した太陽強度（同値の set を弾く）
	float RampAppliedLm = -1.f;      // 直近に適用した装飾点光の lm
	bool  bRampLogged = false;
	double HoldAtStartReal = -1.0;
	int32 RespawnTestDone = 0;       // v9.1 検収リグ（xgear.RespawnTest）
	float RespawnTestT = 0.f;
	// ===== v12 セッション構造 =====
	ESesPhase CurPhase = ESesPhase::Gather;
	UPROPERTY() TObjectPtr<class AXGearShell> ShellActor = nullptr;   // v54 §1 フロントエンド
	float JurMulNow = 1.f;
	float ConvergeLogT = 0.f;
	bool bChordWarned[2] = {false, false};
	bool bChordClosed[2] = {false, false};
	TArray<TWeakObjectPtr<AActor>> ChordWalls[2];
	bool bChordWallRetireLogged = false;   // v62-8 §3: 撤廃の同定ログを 1 回だけ出す
	// 🔴 v62-8 §3 必須条項の計器: 太陽を消した後も「王・PE・自機が読める」かを**被写体ごと**に測る。
	//   フレーム全体の明るさは証拠にならない（docs/56 類型B: 在る ≠ 見える）。
	//   被写体の**スクリーン投影の占有 px** と、その被写体が**自前の光**を持っているかを併記する。
	float ReadProbeT = 0.f;
	void LogReadability();
	bool bPeNearTestDone = false;   // v62-8 §1 至近リグ（xgear.PeNearTest）の発火済みフラグ
	bool bEconomySpawned = false;
	bool bCenterOrbSpawned = false;
	int32 SeedOrbs = 0;   // v25: 供給の保険（開始時の最小配置数）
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
	bool bFeatAudited = false;            // 🔴 不具合42: v39 §0b 製品パス実在ゲート（[FEAT]）を一度だけ
	float FeatCensusT = 0.f;              // 🔴 不具合43: v40 §0b 定期 census（大球体が「いつ湧くか」を時系列で）
	bool bFeatUiChecked = false;         // 🔴 v42.1 F-2: UI 実在検査（機体選択 UMG）を開始窓で 1 度（条件②）
	// ---- 🔴 v43 三幕の生態（docs/43）----
	bool bV43CompInit = false;           // 幕1 開始時に配置ロスターを開拓構成へ（一度きり）
	int32 V43ActRespecDone = 0;          // 幕境界の再構成を各境界一度だけ（1<<act のビット）
	bool bV43LastGoldDone = false;       // ラストゴールド（300s）を一度だけ
	float V43EconLogT = 0.f;             // [ECON] 10s テレメトリの次回時刻
	int32 V43LPickIdx = 0;               // L 級の種ローテーション（CRAB/SENTRY/BEHEMOTH）
	int32 V43BotShootdowns = 0;          // §5 検証: bot の撃ち落とし数（[ECON] へ）
	// ---- 🔴 v44 §2b 狩場 ----
	FVector HuntLoc = FVector::ZeroVector;
	float HuntNoticeUntil = -1.f;        // 予告の終わり = 集結の開始
	float HuntUntil = -1.f;              // 集結の終わり = 散開
	bool bHuntGathered = false;          // 臨時湧きを一度だけ
	int32 HuntSpotIdx = 0;               // 中立スポットの決定論ローテーション
	TWeakObjectPtr<AActor> HuntPillar;   // 橙の告知柱（散開で消す）
	// ---- 🔴 v45 §1 接近ベクトルゲート（常設）: 40m 内 PE の機体方向速度成分を全マッチ監視 ----
	TMap<TWeakObjectPtr<class AXGearMob>, FVector> V45MobPrevPos;
	double V45MobPrevT = -1.0;
	float V45ApproachSum = 0.f;      // 機体方向成分の累積 [m/s]（サンプル平均で ≈0 が合格）
	int32 V45ApproachN = 0;
	// v46 較正: 除外標本の計数（瞬間移動 = respawn 差分 / 狩場吸引 = 承認済みスポット集結）
	int32 V46ApproachSkipTp = 0;
	int32 V46ApproachSkipHunt = 0;
	void V43Census(int32 OutAlive[4], int32& OutTotal) const;
	// 🔴 v123 / docs/66 §3: 確認部屋の的。**試合と同じレベル・同じ生態ロジック**を使い、
	//   近くへ寄せるだけ（別の「練習用 PE」を作らない = 見えが乖離しない）。
	// 🔴 v134 / docs/67 §3.2-§3.3
	void TickKingRift(float Dt);

	bool bPracRift = false;           // 部屋から開いたか
	FVector RiftCenterW = FVector::ZeroVector;
	void TickKingOnslaught(float Dt);
	bool  bRiftOpen = false;
	float RiftWaveT = 0.f;
	int32 RiftWaveN = 0;
	float OnslaughtT = 0.f;
	int32 OnslaughtHits = 0;
	float KingDoneAtSec = 0.f;
	UPROPERTY() TObjectPtr<class UPointLightComponent> RiftEdgeLight = nullptr;
	// 🔴 v135 / docs/67 §3.2: 裂け目の意匠
	UPROPERTY() TObjectPtr<class UProceduralMeshComponent> RiftTear = nullptr;
	UPROPERTY() TObjectPtr<class UProceduralMeshComponent> RiftRim = nullptr;
	UPROPERTY() TObjectPtr<class USpotLightComponent> RiftGroundLight = nullptr;
	float RiftOpenK = 0.f;     // 0=閉 1=開（開閉の補間。カットしない）
	float RiftPhaseT = 0.f;    // 開→保持→閉 の経過
	int32 RiftPhase = 0;       // 0=閉じている 1=開く 2=保持 3=閉じる
	float RiftJagT = 0.f;
	int32 RiftDiagLogN = 0;      // 縁のゆらぎの位相
	void BuildRiftTear(float OpenK, float JagPhase);
	// ══════ 🔴 v189 §1（docs/72 §4）: 口を**1 箇所で作り、1 箇所で形を作る** ══════
	//   開始演出は「各機体が自分の亜空間から出る」= 口が**機体数ぶん同時に**要る。
	//   旧実装は王の口 1 つを前提にした**単数**（部品も中心も状態も 1 組）だった。
	//   🔴 開始用に別クラス・別マテリアルを作らない（§5.28）。
	//      部品の生成と形の生成を**引数つきの 1 本**へ括り出し、王も開始も同じものを呼ぶ。
	struct FXGearRiftSet                      // 口 1 つぶんの部品（王も開始も同じ構成）
	{
		class UProceduralMeshComponent* Tear = nullptr;
		class UProceduralMeshComponent* Rim = nullptr;
		class UPointLightComponent* Edge = nullptr;
		class USpotLightComponent* Ground = nullptr;
		TArray<class UPointLightComponent*> Tips;
		class UMaterialInstanceDynamic* TearMid = nullptr;
		class UMaterialInstanceDynamic* RimMid = nullptr;
	};
	FXGearRiftSet MakeRiftSet(const TCHAR* Tag);                  // 部品を作る（唯一の入口）
	void PlaceRiftSet(const FXGearRiftSet& S, const FVector& At); // 地面へ据える（唯一の入口）
	void BuildRiftTearInto(class UProceduralMeshComponent* TearC,
	                       class UProceduralMeshComponent* RimC,
	                       float OpenK, float JagPhase);          // 形を作る（唯一の入口）
	float RiftGroundZ(const FVector& At) const;                   // 接地の探り（唯一の入口）
	// ---- 開始演出（docs/72 §4）。同時に開くので**位相は 1 つ**で足りる ----
	void TickStartRifts(float Dt);
	// 🔴 v192 §1: 金の配置が落ち着いてから並べる（PE を動かさない）
	void TickGoldPair(float Dt);
	TWeakObjectPtr<class AXGearMob> GoldPairMob;
	float GoldPairPendingT = 0.f;
	FString GoldPairKey;
public:
	// 撮影の瞬間に、開始の口の投影矩形を出す（v188 §2 の被写体矩形と同じ書式）。
	//   撮影側（XGearGameMode）から呼ぶので public。
	void LogStartRiftRects(class APlayerController* PC, const FString& File, int32 VX, int32 VY);
private:
	UPROPERTY() TArray<TObjectPtr<class UProceduralMeshComponent>> StartRiftTear;
	UPROPERTY() TArray<TObjectPtr<class UProceduralMeshComponent>> StartRiftRim;
	UPROPERTY() TArray<TObjectPtr<class UPointLightComponent>> StartRiftLights;
	TArray<FVector> StartRiftCenter;
	float StartRiftOpenK = 0.f;
	float StartRiftPhaseT = 0.f;
	float StartRiftJagT = 0.f;
	int32 StartRiftPhase = 0;    // 0=未 1=開く 2=保持 3=閉じる 4=終了
	int32 StartRiftN = 0;        // 開いた口の数（= 出場機体数。べた書きしない）
	bool bStartRiftDone = false;
	// 🔴 v195 §2: 自機の口の添字（開いた瞬間に固定。標本ごとの最近傍では本試合で乗り換える）
	int32 StartRiftMine = -1;
public:
	int32 StartRiftPlayCount = 0;
	int32 GoldPairCount = 0;        // 🔴 v191 §1: 金と並べた回数（観測量）
	int32 RelicPracCount = 0;       // 🔴 v198 §1: 確認部屋で RELIC を出した回数（観測量・単調増加）
	// 🔴 v191 §1: 金と並べた「tempest を着た機体」。被写体矩形に出すため外から読む。
	TWeakObjectPtr<class AXGearPawn> GoldPairStand;
	class AXGearPawn* GoldPairStandPawn() const { return GoldPairStand.Get(); }
	// 🔴 v192 §1: **並べた当の金**（最初に見つかった金ではない）
	class AXGearMob* GoldPairMobActor() const { return GoldPairMob.Get(); }   // 🔴 v189: 確認部屋から再生した回数（単調増加 / §5.39）
private:
	float StartRiftScrT = 0.f;
	float StartRiftWorstDt = 0.f;   // 🔴 v191 §3③: 演出窓だけの最悪フレーム
	int32 StartRiftFrameN = 0;
	int32 StartRiftArtifactN = 0;   // >200ms = スクショ等の計器由来
	float StartRiftFloorT = 0.f;    // 床を測る窓の経過
	bool bStartRiftFloorDone = false;
	// ══════ 🔴 v161 §5: 距離×画素のリグ（xgear.RiftPixel <実秒>）══════
	//   口あり / 口なし を**同じカメラ姿勢で**撮り、距離ごとの画素比を出す。
	void TickRiftPixel(float Dt);
	// 🔴 v164 §3: MARKED を**画素で**確かめるリグ（描画関数が走った ≠ 画素がある / §5.31）
	void ReportFunnelSplit(const TCHAR* When);   // 🔴 v165 §1: PE 漏斗を母集団で分ける
	void TickMarkShot(float Dt);
	double MarkShotT0 = -1.0;
	int32  MarkShotPhase = 0;
	// 🔴 v175 §1: 入力なしの実速度（座標で測る）
	float IdleSpdT = 0.f;
	TMap<uint32, float> IdlePrevZ;
	TMap<uint32, FVector> IdlePrevLoc;
	bool bProbeAudited = false;   // 🔴 v174: probe 監査を 1 回
	bool bRosterChecked = false;   // 🔴 v166 §1: 名簿の両側（同一性 / 識別）
	bool bFeatAxisTreeChecked = false;   // 🔴 v164 §2: 円盤軸 / ツリーの証拠を 1 回出す
	bool bItemsRestoreDone = false;   // 🔴 v162 §2a: CFG で戻すときの一度きりの配置
	double RiftPxT0 = -1.0;
	int32  RiftPxStep = -1;
	bool   bRiftPxShot = false;
	int32  RiftPxPhase = 0;   // 0=待機 1=口ありを撮った（次フレームで対照）2=済
	// ══════ 🔴 v180 §1: 暗所で識別色が読めるかの実写リグ（xgear.ColorRead <実秒>）══════
	//   世界を止めて 9 機を一列に置き、各機の**バルーン**と**胴体**の画面座標を出す。
	//   画素は Python（tools/xgear_color_read.py）が測る。
	//   🔴 陰性対照 = `xgear.ColorReadCtl 1` で既知の 2 体を同じ profile にする
	//      → 最小の色距離が 0 になること（0 にならなければ計器が壊れている）。
	void   TickColorRead(float Dt);
	double ColorReadT0 = -1.0;
	int32  ColorReadStep = -1;
	TArray<TWeakObjectPtr<class AXGearCaptureDrone>> ColorRigDrones;
	FVector ColorReadBase = FVector::ZeroVector;   // 🔴 カメラを留める錨（工程間で動かさない）
	TArray<FVector> ColorPlaced;                   // 🔴 置いた直後の座標（撮る工程でのズレを測る）
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> RiftTearMid = nullptr;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> RiftRimMid = nullptr;

	void SetupPracticeRoom();
	void TickPracticeRoom(float Dt);
	int32 PracRespawned = 0;
	float PracLogT = 0.f;
	void LogF1Grid();           // 🔴 v197 §1b census: F-1 の走行面を実トレースで格子標本（[F1-GRID]）
	float StallSumT = 5.f;      // 🔴 v197 §1b: [STALL] 集計（30s ごと）
	float EvoSumT = 10.f;       // 🔴 v197 §2: [EVO-GAUGE] 集計（30s ごと）
	bool bEvoKillDone = false;  // 🔴 v197 §2 リグ: xgear.EvoKillTest（1 回だけ）
	// ══════ 🔴 v198 §1: RELIC（docs/74 §2.1）= 1 個ずつ・取られたら CFG 秒後に別の場所 ══════
	TWeakObjectPtr<class AXGearRelic> RelicLive;
	double RelicRespawnAt = -1.0;
	int32 RelicSpawnN = 0;
	int32 RelicLastSpot = -1;
	float RelicSumT = 15.f;
	bool bRelicMapChecked = false, bRelicMapOk = false;
	void TickRelic(float Dt);
	void SpawnRelic(const TCHAR* Why);
	void PracticeSpawnRelic(AXGearPawn* Me);   // 確認部屋 #13「RELIC を出す」
	// 🔴 v198 §2: F-1 の尖塔の頂上に飾りの RELIC（data/f1_landmarks.txt の行数ぶん）
	void PlaceF1Towers();
	int32 F1TowersPlaced = 0;
	void LogF1Routes();         // 🔴 v199 §3: 環の開口の実トレース census（[F1-ROUTE]・glb 解析と独立な 2 本目）
	// 🔴 v199 §3: 尖塔 RELIC の静止の実測（配置直後と 5s 後の姿勢を外から比べる）
	void TickTowerMotion();
	TArray<TWeakObjectPtr<class AXGearRelic>> TowerRelics;
	TArray<FTransform> TowerPose0;
	float TowerMotionT0 = -1.f;
	bool bTowerMotionDone = false;
	void LogF1TowerLOS();       // 🔴 v199 §3 census: 全尖塔の見通し（xgear.F1TowerLOS）
	void TickTowerShot();       // 🔴 v199 §3 リグ: RELIC の見えを撮る（xgear.F1TowerShot）
	int32 TowerShotIdx = -1;
	bool bTowerShotDone = false;
	TWeakObjectPtr<class ACameraActor> TowerCam;
	// 🔴 v199 §3: 実機で経路を走らせる（xgear.F1RouteWalk / data/f1_cc_routes.txt）
	struct FRouteWalk { FString Name; bool bExpectPass = true; bool bProbe = false; TArray<FVector2D> Pts; };
	void TickRouteWalk(float Dt);
	TArray<FRouteWalk> RouteWalks;
	int32 RouteState = 0, RouteIdx = 0, RouteWp = 1, RouteOkPass = 0, RouteNPass = 0, RouteOkStop = 0, RouteNStop = 0;
	float RouteT = 0.f, RouteWait = 0.f, RouteDist = 0.f, RouteSlowT = 0.f, RouteMaxZ = -1e9f, RouteMinZ = 1e9f, RouteStillT = 0.f, RouteWaitLogT = -100.f;
	FVector RouteLast = FVector::ZeroVector, RouteStillAt = FVector::ZeroVector;
	// 🔴 v199 §1 リグ: 同一条件の衝突（段 1/2/3 生存/3 RELIC）+ 壁際 + 縁 + 自機が被弾（人間の経路）
	static constexpr int32 KnockTrials = 9;
	void TickKnockRig(float Dt);
	int32 KnockTrial = -1, KnockPhase = 0;
	float KnockTrialT = 0.f, KnockStartT = 0.f, KnockWaitLogT = -100.f;
	TWeakObjectPtr<class AXGearPawn> KnockBot;      // 敗者役 / 打撃役の bot（全試行で同じ）
	TWeakObjectPtr<class AXGearPawn> KnockHit, KnockVic;
	bool bKnockSpotReady = false;
	FVector KnockSpot = FVector::ZeroVector, KnockSpotDir = FVector::ForwardVector;
	FVector KnockPos0 = FVector::ZeroVector, KnockDir = FVector::ForwardVector;
	float KnockFaceYaw = 0.f;
	int32 KnockSetupStep = 0;
	bool bKnockHumanVic = false;
	FVector KnockVicAt = FVector::ZeroVector, KnockHitAt = FVector::ZeroVector;
	float KnockGiven[KnockTrials] = {}, KnockBase[KnockTrials] = {}, KnockWallAt[KnockTrials] = {}, KnockDisp[KnockTrials] = {};
	float KnockV[KnockTrials][5] = {};              // 直後 / 0.5s / 1s / 2s / 3s の |v|
	float KnockBelow1[KnockTrials] = {};            // |v| < 1m/s になるまでの秒（-1 = 3s では届かず）
	int32 KnockStage[KnockTrials] = {}, KnockGuard[KnockTrials] = {}, KnockBoard[KnockTrials] = {}, KnockDone[KnockTrials] = {};
	int32 KnockSample = 0, KnockFell0 = 0;
	// 🔴 v199 §2 リグ: Shift ブーストを満タンから枯渇まで計時（段 1 / 2 / 3 自機 + 段 3 bot）
	void TickBoostRig(float Dt);
	int32 BoostTrial = -1;
	float BoostT0 = -1.f, BoostWaitT = 0.f;
	float BoostDur[4] = {-1.f, -1.f, -1.f, -1.f};
	TWeakObjectPtr<class AXGearPawn> BoostPawn;
	bool  bPracSetupDone = false;
	float PracGaitT = 0.f;
	float PracPrevYaw = 0.f;
	float ImpactRigT = 0.f;
	int32 ImpactRigStep = -1;   // 級別の生存数（APEX 除外）
	FString V43PickSpecies(int32 Cls);   // 級 → 種（L はローテーション）
	TMap<TObjectPtr<AActor>, float> BlkBaseLux;   // 停電前の素の強度（戻す時の真値）
	float BlkSunLux = -1.f;
	float BlkSkyLux = -1.f;
	bool bUpsetTestDone = false;
	// ---- v18 王: 触手の生成と視線 ----
	float KingSpawnT = 0.f;
	int32 LiveTendrils = 0;
	int32 KingSpawned = 0, KingRejectNear = 0, KingRejectLane = 0;
	float LastMinGapM = 999.f;
	float KingLogT = 0.f;
	TWeakObjectPtr<class AXGearPawn> GazeTarget;
	// ---- 🔴 v57 §1（docs/57）: 視線の状態機械（巡回 → 捕捉 → 猶予）----
	//   GazeCand/GazeCandT は旧・1 位追尾のヒステリシス（v57 で廃止・残置は互換のため）
	FVector GazeAim = FVector::ZeroVector;   // 巡回の目標点（走路上）
	float GazePatrolHold = 0.f;              // 次の巡回先を決めるまでの間
	float MarkRecatchT = 0.f;                // 執行/なすりつけ後の再捕捉間隔
	float GazePatrolS = 0.f;                 // 巡回の弧長位置[m]（走路に沿って舐める）
	float GazePatrolDir = 1.f;               // 巡回の向き（±1）
	float GazeDiagT = 0.f;                   // 5s 診断
	TWeakObjectPtr<class AXGearPawn> GazePick;  // 王が目を留めた相手（光条が向かっている）
	float GazePickT = 0.f;                   // 次に目を留めるまで / 追跡の経過
	// 🔴 v58 §1（不具合62 の切断点）: 種を**固定にしてはいけなかった**。
	//   固定種 = 毎試合同じ犠牲者列。実測列 5,3,3,6,6,5,4,0,… で**プレイヤー(0)は 8 番目**、
	//   1 試合の捕捉エピソードは 3〜6 回 → プレイヤーは**数学的に一度も選ばれない**。
	//   「乱択」と主張しながら固定順列を配っていた（docs/56 類型 A の変種）。
	//   既定 = 起動ごとに異なる種（BeginPlay で混ぜる）。リグ = xgear.KingSeed で固定可。
	FRandomStream KingRand = FRandomStream(20260903);   // BeginPlay で再初期化される
	// §1e: その試合で一度でも MARKED になった機体（未捕捉優先の重み付けに使う）
	TSet<TWeakObjectPtr<class AXGearPawn>> MarkedOnce;
	bool bPlayerMarkedOnce = false;   // v59 §4: 第1回プレイヤー確定を消費したか
	TWeakObjectPtr<class AStaticMeshActor> MarkPillar;  // 標的の頭上の光柱（他者への可読）
	TWeakObjectPtr<class AXGearPawn> XferCand;          // §2 条件A: 8m 圏の相手（0.8s の追尾）
	float XferHoldT = 0.f;
	TWeakObjectPtr<class AXGearLunaMater> Luna;         // §3: 執行の実体
	void SetMarked(class AXGearPawn* P, const TCHAR* Why);
	void ClearMarked(class AXGearPawn* P, const TCHAR* Why);   // なすりつけ/執行の後始末
	void ExecuteMarked(class AXGearPawn* P);
	void TickMarkPillar(float Dt);           // 光柱を標的へ追従させる
	void TickMarkedLife(float Dt);           // v58: マークの生涯（開始ゲートから独立）
	// ══════ 🔴 v188 §1（docs/72 §3）: ルナ = スコア 1 位の標識 ══════
	void TickLunaLeader(float Dt);           // 1 位に付く（捕捉・猶予・執行を通さない）
	void LunaDeathCensus(const TCHAR* Tag);  // 死の経路の全数（由来ごと・ルナ由来 0 件の証明）
	// 読める距離（距離 × 占有 px）。間引きは呼ばれた側の冒頭で引く（early-return の後ろに置かない）
	void TickLunaRead(float Dt, class AXGearLunaMater* L, class AXGearPawn* Lead);
	void LunaReadTable(const TCHAR* Tag);    // 距離帯ごとの分母つき集計
	int32 LunaReadN[6] = { 0, 0, 0, 0, 0, 0 };      // 距離帯の標本数
	int32 LunaReadOnN[6] = { 0, 0, 0, 0, 0, 0 };    // うち画面内（= 占有を測れた）
	float LunaReadPxSum[6] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
	float LunaReadPxMin[6] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
	int32 LunaOffHoriz = 0;                  // 画角外の内訳: 横に外れた（向いていない）
	int32 LunaOffVert = 0;                   // 画角外の内訳: 縦に外れた（見上げられない疑い）
	int32 LunaFollowN = 0;                   // 不変条件の標本数（ルナの標的 == 1 位）
	int32 LunaFollowMiss = 0;                // そのうち破れた数（0 が条件）
	TWeakObjectPtr<class AXGearPawn> LunaLeader;   // いま 1 位として付いている相手
	float LunaLeaderT = 0.f;                 // 1 位の再評価の間引き
	float LunaReadT = 0.f;                   // 読める距離（距離×画素）の間引き
	int32 LunaSwapCount = 0;                 // 1 位が入れ替わってルナが移った回数
	bool bLunaMarkOffLogged = false;         // 「捕捉を通さない」は 1 回だけ出す
	bool bDeathCensusDone = false;           // 試合終了の census は 1 回だけ
	float DeathCensusT = 0.f;                // 通時の census（終了に届かないランでも出す）
	int32 PracLunaPress = 0;                 // 確認部屋: 奇数回目で 1 位を入れ替える
	// §2 なすりつけ（XGearPawn の Clash 側からも呼ばれる）
public:
	// v57 §2: XGearPawn の Clash 解決からも呼ばれる（条件B）ため public
	void TryMarkTransfer(class AXGearPawn* From, class AXGearPawn* To, const TCHAR* Route);
	int32 MarkXferCount = 0;    // なすりつけ成立数（経済シムが読む）
private:

	TWeakObjectPtr<class AXGearPawn> GazeCand;
	float GazeCandT = 0.f;
	FVector GazeLoc = FVector::ZeroVector;
	bool bGazeActive = false;
	bool bGazeLogged = false;
	bool bGateTestDone = false;
	TWeakObjectPtr<AActor> GateActor;      // 左半分（マスク MaskDir −1）
	TWeakObjectPtr<AActor> GateActorR;
	// 🔴 v55 §1（docs/54）: 立体 3 層の王の蓋。旧・一枚絵の扉（GateActor/GateActorR）を置換する。
	//    schedule は一切触らない — 本アクタは「見え」だけを持ち、開閉も開眼も**既存の段階機械**が命じる。
	TWeakObjectPtr<class AXGearKingLid> LidActor;     // v29: 右半分（+1）。退避時は非表示
	// 🔴 v62 §4（docs/58）: ラスボス「王の降臨」。5:00 = ラストゴールド置換 → 降臨 → ボス戦 → 6:00 帰還。
	TWeakObjectPtr<class AXGearKing> KingBoss;
	bool bV62KingDone = false;             // 王降臨を一度だけ
	bool bKingReign = false;               // 王の治世（PE/Guardian/Luna 退去・新規湧き停止）
	bool bV62KingReturned = false;         // 帰還を一度だけ
	float KingReignCensusT = 0.f;          // v62-4: 治世中の在庫 census 間隔
	// 🔴 v62-16 ■3: 捕獲 PE の空中残留の census（推測せず症状そのものを測る）。
	//   測るもの = ①浮上でも落下でもないのに空中に居る可視 PE ②吊り先を失った捕獲ドローン。
	bool bLookBrightOn = false;    // v64b: 検証専用の明るさ（既定 OFF）
	float LookBrightSaved = 1.f;
	float CapAirCensusT = 0.f;
	// 🔴 v63（docs/60 §1.2）: 執行報酬の帳簿。**種別を分けて数える**（合算しない = docs/56 §1f）。
	int32 KsExecCount = 0;   // 執行の回数（= 落下すべき個数）
	int32 KsDrop4Way = 0;
	int32 KsDropFox = 0;
	int32 KsDropPhx = 0;   // v71: 不死鳥枠（種別を分けて計上）
	float PopShotT = 0.f;          // v62-16 ■4: 遅延スクショ
	FString PopShotName;
	int32 CapAirWorst = 0;                 // 1 試合の最悪同時残留数
	float ReignFrameAccum = 0.f;           // v62-5: 王の刻の frame 時間積算（[PERFW-KING] の分子）
	int32 ReignFrameN = 0;
	float ReignWorstMs = 0.f;
	void TickKingBoss(float Dt);           // 降臨/帰還の駆動 + 退去
	void KingBanish();
	// 🔴 v73 docs/62 §3: 中ボス 冠持ち
	void TickCrownbearer(float Dt);
	void CrownBanish();                 // 雑魚 PE のみ退去（Guardian・Luna は残す）
	TWeakObjectPtr<class AXGearCrownbearer> CrownBoss;
	bool bCrownDone = false;
	float CrownAttractT = 0.f;   // v74: 在場中の誘引の間引き                     // PE/Guardian/Luna をフィールドから退去（毎 tick 掃討）
	// 🔴 v62 §3（docs/58）: 終盤の外縁封鎖（4:00 出現 → 3 段縮小 → 5:00 最小固定 → 降臨）。
	TWeakObjectPtr<AActor> RingWall;       // 光の壁（外縁・紫）
	TWeakObjectPtr<class UMaterialInstanceDynamic> RingWallMid;
	float RingRadiusM = -1.f;              // 現在の封鎖半径[m]（-1 = 未出現）
	bool bRingActive = false;
	int32 RingStageLogged = -1;            // 段の予告ログを一度ずつ
	void TickRingClosure(float Dt);
	float RingRadiusAt(float T) const;     // 時刻 → 封鎖半径（3 段・予告つき）
	bool bGateMasked = false;              // v29: マスク成立か（不成立 = 片開き退避）
	int32 GateStage = 0;        // 0 未出現 / 1 出現(Ajar) / 2 シーム / 3 開扉中 / 4 開扉完了（維持）
	// ---- v25 王の目（扉の破砕から出現し、1 位を注視する）----
	TWeakObjectPtr<AActor> EyeActor;
	TWeakObjectPtr<class UPointLightComponent> EyeGlow;
	float EyeT = 0.f;
	bool bEyeSpawned = false;
	bool bEyeLogged = false;
	float GateT = 0.f;
	TArray<TWeakObjectPtr<class UPointLightComponent>> ZoneLights;
	TArray<float> ZoneLightBase;
	TArray<TWeakObjectPtr<class AXGearWarden>> ZoneWardens;   // v31: 遊撃の出発明滅を管轄光に映す
	bool bPulseInit = false;
	// v30 不具合32: 個別 OFF トグルの状態（xgear.KingGateFx / xgear.KingPulse。応急 + 二分探索）
	bool bKingFxHidden = false;
	bool bPulseOff = false;
	// v30 不具合32: 可通行走査の分割スイープ状態（-1 = 休止。柱が増える後半の 5 秒ごと
	// >33ms ヒッチの根治 = 120 断面を 8 フレームへ分割）
	int32 KingSweepIdx = -1;
	TArray<FVector> KingSwLethal;
	int32 KingSwFree = 0, KingSwTotal = 0, KingSwNarrow = 0, KingSwForced = 0, KingSwConstrained = 0;
	float KingSwDetourSum = 0.f, KingSwMaxDetour = 0.f, KingSwWorstGap = 999.f;
	bool bThrallFired = false;
	int32 ThrallCount = 0;
	float ThrallLogT = 0.f;
	TMap<TWeakObjectPtr<class AXGearMob>, FVector> ThrallPrevLoc;   // 移動方向の計測
	// 走行面（角丸正方形）の中心線までの距離。通路保証の判定に使う
	float LaneOffsetM(const FVector& LocCm) const;
	// 候補位置での本線横断の最大自由幅（m）。KING_LaneMinM を下回る配置は棄却する
	float LaneFreeGapM(const FVector& CandCm, const class AXGearTendril* Ignore) const;
	bool TrySpawnTendril();

	// ---- v31 タスク4: 割り込み事件スケジューラ（決定論 seed / 袋方式 = 全種の発火を構造保証）----
	struct FEvtSlot
	{
		float At = 0.f;
		int32 Type = 0;      // 0=金PE / 1=オーブ雨 / 2=停電 / 3=同時遊撃
		bool bFired = false;
	};
	TArray<FEvtSlot> EvtSlots;
	bool bEvtScheduled = false;
	void BuildEventSchedule();
	void TickEvents(float Dt);
	void FireEvent(int32 Type, int32 Idx);
	int32 EvtActiveType = -1;            // 進行中の事件（-1 = なし）
	int32 EvtActiveIdx = -1;
	float EvtActiveUntil = -1.f;
	FVector EvtActiveLoc = FVector::ZeroVector;
	bool bEvtHasLoc = false;             // 位置を持つ事件（金PE / オーブ雨）のみ参加率を測る
	TSet<TWeakObjectPtr<AXGearPawn>> EvtFarAtFire;   // 発火時に遠かった機体 = 参加の母集団
	TSet<TWeakObjectPtr<AXGearPawn>> EvtArrived;     // 計測窓内に接近した機体
	float EvtPartWinT = -1.f;
	int32 EvtFiredCount = 0;
	int32 EvtFiredByType[4] = {0, 0, 0, 0};
	int32 EvtPartSum = 0, EvtPartEvents = 0, EvtZeroPart = 0;
	bool bEvtSummaryLogged = false;      // 一度きり（🔴 関数 static は PIE 再起動を跨いで残る）
	bool bPrsSummaryLogged = false;
	TWeakObjectPtr<class AXGearMob> GoldMob;
	FVector AttractLoc = FVector::ZeroVector;
	float AttractUntil = -1.f;
	// ---- v31 タスク5: 無圧時間率（🔴 計測のみ = 挙動には一切影響しない）----
	void TickPressure(float Dt);
	bool IsPressured(const AXGearPawn* P) const;
	float PrsTotal[2] = {0.f, 0.f};      // [0]=前半 0〜240s / [1]=後半
	float PrsPressed[2] = {0.f, 0.f};
	float PrsWinTotal = 0.f, PrsWinPressed = 0.f, PrsLogT = 0.f;
	// ---- v31 タスク2: 管轄被覆監査（起動時 1 回 / 安全線が残るなら半径を 100 へ自動昇格）----
	bool bJurAudited = false;
	void AuditJurCoverage();
	// ---- v31: 停電の要求（スケジューラから）と一元的な開始 ----
	bool bBlackoutReq = false;
	FString BlackoutReqWhy;
	void StartBlackout(const TCHAR* Why);
	bool bTimetableLogged = false;       // v31 時間割 + 衝突監査の一度きりログ
	bool bConvergeStarted = false;       // 管轄拡大 開始の一度きりログ
	// ---- v32 §2: スティール検証リグ（xgear.StealTest = 発火秒。無人で
	//      「A 吸収中 → B 体当たり → 弾き → B 確保」の連鎖を決定論的に作る）----
	bool bStealTestDone = false;
	int32 StealTestPhase = -1;           // -1 休止 / 0 A→オーブ / 1 B 突撃 / 2 B→オーブ / 3 完了
	float StealTestT = 0.f;
	TWeakObjectPtr<AXGearPawn> StealA, StealB;
	TWeakObjectPtr<class AXGearOrb> StealOrb;
	bool bStealBPlaced = false;   // phase1 の正面衝突配置を一度だけ
	// ---- v32 §5: リベンジ連鎖リグ（xgear.RevengeTest = 発火秒。実コード経路で
	//      B が私を失速→執行→復帰マーク→私が B を失速 = 復讐成立 まで強制する）----
	bool bRevTestDone = false;
	int32 RevTestPhase = -1;
	float RevTestT = 0.f;
	TWeakObjectPtr<AXGearPawn> RevB;
	void TickRevengeTest(float Dt);
	void TickStealTest(float Dt);
	void TickCaptureLevTest(float Dt);   // v38 §4: 捕獲浮上の連鎖リグ（[CAPLEV]）
	void TickDroneShowTest(float Dt);    // v40 §4: 複数ドローン同時浮上（遠景の色可読 + PERFW worst / [NET]）
	// ---- v32 §3: 賞金首（1位 60s 連続 → 成立 / 陥落で解除・再カウント）----
	void TickBounty(float Dt);
	TWeakObjectPtr<AXGearPawn> BountyCand;    // いま 1 位を保持している候補
	float BountyHoldT = 0.f;
	TWeakObjectPtr<AXGearPawn> BountyPawnW;   // 成立中の賞金首（HUD レーダーが読む）
public:
	const AXGearPawn* BountyPawn() const { return BountyPawnW.Get(); }
private:
	// ---- v32 §5: リベンジマークの製品テレグラフ（自分にしか見えない赤い細環）----
	void TickRevengeRing();
	// ---- v32 §7-2: 相互作用マトリクスの最悪重なりリグ（賞金首×過食×取り込み×群れ反撃の同時）----
	//      xgear.WorstTest = 発火秒。24s 窓で 生存/HP floor/移動維持 を機械計測（[WORST]）
	bool bWorstTestDone = false;
	float WorstT = -1.f;
	float WorstLogT = 0.f;
	float WorstHpMin = 1e9f;
	float WorstSpeedSum = 0.f;
	int32 WorstSpeedN = 0;
	float WorstNearMin = 1e9f;
	void TickWorstTest(float Dt);

	void SpawnChordWalls(int32 Idx, bool bBlocking);
	void CloseChord(int32 Idx);
	void SpawnEconomy();            // オーブ / 機雷の初期配置
	// v56 §3: SizeM = 粒の見かけの大きさ[m]（0 = 既定）。執行元の evo で決まる。
	class AXGearOrb* SpawnOrbAt(const FVector& Loc, const FString& Tag, float LifeSec = 0.f,
	                            float SizeM = 0.f);
public:
	// 🔴 v25「ミイラ取りがミイラになる」: 執行地点にオーブを落とす。
	//    強化したければ**誰かが執行された現場**へ行くしかない = 漁夫の利に物理的な危険を伴わせる
	// 🔴 v71 / docs/62 §1.1: 落ちる種別は**執行者の装備**（抽選を廃止）
	void DropOrbsAt(const FVector& Loc, int32 EvoStage, const TCHAR* Why,
	                EXGearKsKind KsDropKind = static_cast<EXGearKsKind>(0));
private:
	void SpawnMineAt(const FVector& Loc, const FString& Tag);
	void TickLaps(float Dt);
};
