// XGearMob — docs/19 モンスター AI（v7.0 / bMobAI 系。ShowcaseActor 拡張 = 検品/差し替え互換）
//
// 共通 FSM: IDLE→WANDER→ALERT(0.4s)→CHASE→ATTACK(WINDUP→ACTIVE→RECOVER)→…→RETURN→IDLE / DEAD
// TERA トレース: テレグラフ(赤デカール=Debug形状)・近接/被弾/社会 aggro・リーシュ帰還(無敵+全快)。
// 個体値は XGearTuning::MobSpecs（ModelKey で解決）。寸法/ポイントは manifest が正。
// HOUND: パック側面回り込み（PackIndex 1/2 が ±90°）。SENTRY: 不動・回転追尾レーザー。

#pragma once

#include "CoreMinimal.h"
#include "XGearShowcaseActor.h"
#include "XGearTuning.h"   // FMobSpec/FMobAttack（docs/19 §5 個体表）
#include "XGearMob.generated.h"

class AXGearPawn;

UENUM()
enum class EMobState : uint8
{
	Idle, Wander, Alert, Chase, Windup, Active, Recover, Return, Dead,
};

// ══════ 🔴 v160 §2: **賞の等級**（倍率と見た目を 1 つにする）══════
//   🔴 「×2 なのに金色」「×3 なのに別色」が**書けない**ようにするための型。
//      等級を渡す口は SetPrize() ひとつだけ（§5.30 を構造で保つ）。
// 🔴 v160: UENUM にしない（UHT が .generated.h の文脈で拒否する = v156 と同型）。
//   Blueprint へ出す必要が無いので素の enum class で足りる。
enum class EXGearPrize : uint8
{
	None,
	Silver,   // ×2 / 青白 — 王の刻の**外**（金イベント・冠の欠片）
	Gold,     // ×3 / 金   — 王の刻の**専有**（亜空間）
};

// v62-16 継続4: 契約の保険（既定 OFF = 真因が直ったことの陰性対照）
XGEAR5_API bool XGearCapAirGuard();

UCLASS()
class XGEAR5_API AXGearMob : public AXGearShowcaseActor
{
	GENERATED_BODY()

public:
	// ══════ 🔴 v145 §1 / docs/56: **漏斗**（どの環で落ちたかを名指しする）══════
	//   🔴 容疑を 1 つずつ潰す形にしない（v135〜v139 で 5 版を失った方向）。
	//      鎖の**全部の環**で数え、**前の環を分母**にして歩留まりを出す。
	//   cohort: 0=対象外 / 1=幕1（陰性対照）/ 2=王の刻（亜空間）
	// 🔴 v146 §0 裁定: 掃討の対象は「**王の刻が始まる前から居た個体**」。
	//   🔴 可変のタグで除外しない — タグは落ちる（RiftLook と同じ家族 / §5.28）。
	//      誕生時刻は**不変なので偽れない**。全個体が必ず持つ。
	// ══════ 🔴 v159 §2: 散開（蜘蛛の子のように放射状へ）══════
	//   出現 → 散開 → 通常挙動。🔴 遷移を持つ（カットで飛ばない = docs/65 §3.2）。
	// 🔴 v160 §1: 出方は 2 種（這い出る / 噴出）。初速は**噴出の上方のみ**。
	FVector EmergeDir = FVector::ZeroVector;
	float   EmergeT = -1.f;       // >0 = 出現中（残り秒）
	float   EmergeEaseT = 0.f;
	// 🔴 v168 §2: **出現から一定秒後**の口からの距離を 1 回だけ記録する。
	//   終了時の一括スナップショットだと、直前に湧いた個体が混ざって中央値が下がる
	//   （= 問いは「N 秒後にどこに居るか」なのに「今どこに居るか」を測っていた）。
	float   EmergeAgeT = -1.f;
	bool    bDistSampled = false;
	float   EmergeHasteT = 0.f;   // 🔴 v166 §2: >0 = 出現直後の活動速度（見えは変えない）
	float   EmergeVz = 0.f;       // 噴出の鉛直速度[cm/s]
	FVector EmergeVxy = FVector::ZeroVector;   // 噴出の水平速度[cm/s]（弾道の一部）
	int32   EmergeBounces = 0;    // 残りの弾み回数
	bool    bEmergeSpout = false; // true = 噴出 / false = 這い出る
	void BeginEmerge(const FVector& Dir, bool bSpout);
	// 🔴 v161 §3: 出方が終わったら**通常の徘徊**へ渡す（自前で動かさない）。
	void StartWanderOutward(const FVector& Dir);
	// ══════ 🔴 v161 §4: **座標の差分で実速度を測る** ══════
	//   「コード上 VMove を読んでいる」では足りない（在る ≠ 効く）。
	//   1.0s の窓で 2D 変位を取り、母集団（王の刻 / 通常）を分けて出す。
	double  SpdWinT = -1.0;
	FVector SpdWinL = FVector::ZeroVector;
	float   SpdWinMax = 0.f;
	// ══════ 🔴 v161 §1: 空中消失を**消える瞬間に**捕まえる（§5.29）══════
	//   Z を書く全箇所に名札を置き、1 フレームの飛びをその名札ごと報告する。
	//   名札のない飛び = **クラス外の書き手**（列挙では出てこない経路）。
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	void DiagNoteZ(const TCHAR* Who);
	float   DiagPrevZ = -1e9f;
	double  DiagEmergeLogT = -1.0;
	FVector DiagEmergePrevL = FVector::ZeroVector;
	bool    bDiagEmergeEver = false;   // 一度でも出方を踏んだ個体か（分母）
	double BornAtSec = -1.0;
	int32  FunnelTag = 0;
	// 🔴 v148 §1: **最接近距離**（掛け金の名指しに使う）。
	//   漏斗の ③ は NET_RangeM(28m) で数えているが、bot の機会ネットは
	//   V43::BotNetRM(22m) を使う。③100% でも**撃てる距離には来ていない**可能性がある。
	//   → 推測せず、**実際に何 m まで寄られたか**を測る。
	// 🔴 v149 §1/§3: **母集団ごとに**取る。混ぜた環の合格は、どの母集団の合格でもない。
	//   v148 の「③ 48/48・最接近 0.4m」は**自機を含む全機体**で、
	//   bot だけで見ると全部 圏外だった = 合算が像を歪めていた。
	float  FnMinDistM    = 1e9f;   // 全体（従来）
	float  FnMinDistBotM = 1e9f;   // 🔴 bot のみ
	float  FnMinDistOwnM = 1e9f;   // 🔴 自機のみ
	bool   bFnBotInRange = false;  // 🔴 bot の射程(22m)内に**一度でも**入ったか
	double FunnelBornT = 0.0;      // 湧いた時刻（「湧いてから点になるまで」= 前版の宿題）
	double FunnelScoredT = -1.0;   // 点になった時刻
	bool   bFnEmerged = false;     // ② 浮上（出現）を終えた
	bool   bFnNear    = false;     // ③ HuntR 以内に機体が入った
	// 🔴 v165 §1: ③以降を**母集団ごと**に持つ（混ぜた環はどの母集団の合格でもない）。
	//   ①②（湧いた・出現した）は母集団に属さないので分けない。
	bool   bFnNearOwn = false;     // ③ 自機が HuntR 以内へ
	bool   bFnNearBot = false;     // ③ bot が HuntR 以内へ
	bool   bFnCapOwn  = false;     // ⑥ 自機が捕獲
	bool   bFnNetFired= false;     // ④ ネットが自分へ飛んできた
	bool   bFnNetHit  = false;     // ⑤ ネットが当たった
	bool   bFnCaptured= false;     // ⑥ 捕獲成立
	bool   bFnScored  = false;     // ⑦ 得点計上
	FString FnGoneWhy;             // ⑧ 消えた理由（空 = まだ在る）
	void FunnelGone(const TCHAR* Why);

	// 🔴 v144 §2 / docs/69 §2: **金色 SENTRY**（Ric の記憶の再現）。
	//   🔴 バグとして実装しない（§2.4）= 半透明 + emissive + **実ライト**で正規に作る。
	void MakeGolden();
	bool IsGolden() const { return bGolden; }
	bool bGolden = false;
	// 🔴 v160 §2: 等級は**ここ 1 箇所**で決める（倍率と見た目が同時に決まる）
	EXGearPrize Prize = EXGearPrize::None;
	void SetPrize(EXGearPrize T, bool bPermanent);
	bool IsSilver() const { return Prize == EXGearPrize::Silver; }
	UPROPERTY() TObjectPtr<class UPointLightComponent> GoldLight = nullptr;

	AXGearMob();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	// HOUND パック（07 が同パックに同値を振る。0 = 正面役 / 1,2 = 側面回り込み）
	UPROPERTY(EditAnywhere, Category = "XGear|Mob")
	int32 PackIndex = 0;

	UPROPERTY(VisibleAnywhere, Category = "XGear|Mob")
	EMobState MobState = EMobState::Idle;

	// 被ダメ（部位倍率つき。pawn の ResolveClashPair から呼ばれる）
	void TakeMobDamage(float HpAmount, const FVector& AttackerLoc);
	// ---- v35（docs/36 §2・§4）: 捕獲 = 収入の動詞 / 寸法 = MobSpanM が単一真実源 ----
	// 捕獲の帰属は**捕獲者へ直接**（hate 遡及が不要 = 不具合33 型の帰属切れが構造的に消える）
	// 🔴 v38 §4: CaptureMob は即時撃破ではなく**浮上開始**へ変わった（下記 StartLevitation を呼ぶ）
	void CaptureMob(AXGearPawn* Capturer);
	// ---- v38 §4 捕獲浮上（docs/38 §4）: 網に包まれ上昇 → 25m で得点 / ショットで撃墜 → 中立 ----
	void StartLevitation(AXGearPawn* Capturer);   // 捕獲成立 = 上昇開始（AI バイパス・捕獲者色に光る）
	void KnockDownLevitation(AXGearPawn* By);      // ショット命中 = 網が裂け落下 → 中立（妨害者に得点なし）
	// v62-16 ■3: 親の再出現タイマーを mob 自身の復帰へ配線する（空中残留の根治）
	virtual void OnShowcaseRespawn() override;
	// v62-16 ■3 第2次: 診断用
	float SecondsSinceDeath() const;
	// 🔴 v62-16 継続3 ■1-②: ルートではなく**全 PrimitiveComponent** を列挙して可視を記録する。
	//   前回の計器はルート（衝突カプセル）を見ており、カプセルは元来描画されないので無意味だった。
	//   生成後に追加される描画物（ActiveSkel = 四足リグ / BleedShell = 大PE の ×1.02 外殻）が
	//   死亡処理で隠れているかを名指しで見る。
	FString DescribePrimitivesForDiag() const;

	// 🔴 v62-16 継続4 ■1: **逆向きに取る**。解除地点に印を付ける方式では印のない経路が出ないので、
	//   AActor の virtual をここで受けて「Dead なのに false で呼ばれた」瞬間に**呼び出し元を記録**する。
	virtual void SetActorHiddenInGame(bool bNewHidden) override;
	static int32 DiagUnhideDumps;   // スタック採取の回数上限（ログ爆発の抑止）
	double DeadAtT = -1.0;
	bool bDiagWasHiddenAtDeath = false;   // v62-16 継続3: 死亡時に hidden が立ったか
	float PhxFrustT = 0.f;         // v67: 框判定の間引き
	bool bPhxSwapped = false;      // v67: アクタ種別の対照（1 回だけ差し替える）
	bool bPhxPark = false;         // v67b: 差替個体を自機前方に固定（框を構造で保証）
	bool bDiagReportedUnhide = false;     // 同: 解除ログの重複抑止
	bool bDiagPEHideApplied = false;      // v62-16 継続4: xgear.PEHide の遷移検出
	bool IsLevitating() const { return bLevitating; }
	// v62-16 ■3: 空中残留 census 用（落下中と接地基準 Z）
	bool IsFallingCapture() const { return bFalling; }
	// 🔴 v62-16 仕上げ ■3a: 基準を **実接地トレース**へ。
	//   旧実装は SpawnLoc.Z（=「湧いた地点の地面」）だったので、
	//   高い地形へ移動した**生きた PE** が「空中に居る」と数えられていた（census の偽陽性）。
	float GetCaptureGroundZ() const;
	// ゲームプレイ寸法[m]（捕獲判定・スコアの分子。リグの境界 A/B 用オーバーライド対応）
	float GameplaySpanM() const;
	// 🔴 v62 §1b: 捕獲/命中の判定球 = **描画実体**（活性 PE は ActiveSkel 実バウンズ・
	//   それ以外は Mesh 実バウンズ）。GetActorLocation + SimpleCollisionRadius だと rig 適用後に
	//   隠した静的 Mesh の小さいプロキシを測って網が当たらない（v60 §2 の浮遊と同根）。
	void GetCaptureSphere(FVector& OutCenterW, float& OutRadiusCm) const;
	int32 ClassIdx() const;   // v47 §5b/§5c: 級 0=S..3=XL（V43 境界）
	// リグ専用: 境界 A/B（2.19 vs 2.21 級）のために寸法を強制する（0 = 無効・製品挙動不変）
	void RigSetSpanOverride(float SpanM);

	// ======== 🔴 v132 / docs/67 §4: PE のモーション ==========================
	//   🔴 手続き的（UE 側）。位相は**進んだ距離**で進めるので原理的に滑らない。
	//      待機だけは移動ではないので時間で進める（呼吸は歩幅を持たない）。
	void TickMobMotion(float Dt);
	float MotionDistM = 0.f;      // 進んだ距離[m]（蟹歩きの位相の分母）
	float MotionIdleT = 0.f;      // 待機の経過[s]
	float MotionPhase = 0.f;      // 蟹歩きの位相 0..1（= frac(距離/歩幅)）
	float MotionAmp = 0.f;        // 現在の振幅係数（体の大きさ比・検査が読む量）
	bool  bMotionMoving = false;  // 蟹歩き中か（= 待機の陰性対照）
	FVector MotionPrevLoc = FVector::ZeroVector;
	bool  bMotionInit = false;
	float MotionLogT = 0.f;
	float MotionDev = 0.f;   // 素の姿勢からのずれ（三検査が読む量）
	FVector MotionBaseScale = FVector::OneVector;   // 素のスケール（戻す先）
	FRotator MotionBaseRot = FRotator::ZeroRotator;
	FVector MotionBaseLoc = FVector::ZeroVector;
	// リグ専用: **巣ごと**移送（SpawnLoc も移す = リーシュ超過 → Return（無敵）を作らない。
	// V1g の教訓の API 化 — R-B4 で teleport のみの的が Return に入り素通りした実測から）
	void RigMoveHome(const FVector& LocCm);
	// ---- v21 M-3 取り込まれた者（docs/30 §15.2 / 裁定 K-9c）----
	// 🔴 終盤、PE は王に取り込まれる。**逃げない・自機へ向かう・しかし攻撃はしない**
	//    （設計変更3「PE 攻撃凍結」を維持。死の経路は執行のみ = K-0.1）。
	void MakeThrall();
	bool IsThrall() const { return bThrall; }
	void AddHate(AXGearPawn* From, float Amount);

	// ---- 🔴 v52 §2 活性 PE（docs/51 §2 / docs/19 §12）----------------------------------
	// 第二幕から登場する「活発な PE」。**上部の的をショットで破裂 → 沈静（8s・移動 ×0.25）**。
	// 捕獲は活発なままでも可（難度が高いだけ）。価値 = 級 ×1.5。沈静させた者に優先権 8s
	// （v46 の奪取マークを流用 = 「撃った者に付く」文法の再利用）。
	void MakeActivePE(const FString& ActKey, float SpeedMul, float TargetHM, float SpanM);
	bool IsActivePE() const { return bActivePE; }
	bool IsSedated() const { return SedateT > 0.f; }
	FVector GetActiveTargetLoc() const;      // 的の world 位置（ショットの判定点）
	bool IsActiveTargetLive() const { return bActivePE && !bTargetPopped; }
	bool HasActiveRig() const { return ActiveSkel != nullptr; }   // v58 §2: 二足バルーン census 用
	void PopActiveTarget(class AXGearPawn* By);   // 的破裂 → 沈静 + 優先権
	FString ActivePEKey;                     // registry の KEY（ログ・資産解決）
	bool bActivePE = false;
	bool bTargetPopped = false;
	float ActiveSpeedMul = 1.f;
	float SedateT = 0.f;
	float ActiveMoveDiagT = 0.f;
	FVector ActiveMoveDiagPrev = FVector::ZeroVector;   // v59 §2: 活性移動診断
	float ActiveStuckT = 0.f;                           // v59 §2: 詰まり脱出タイマ
	FVector ActiveStuckPrev = FVector::ZeroVector;      // v59 §2: 詰まり判定の基準位置
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> ActiveTargetComp;
	UPROPERTY() TObjectPtr<class USkeletalMeshComponent> ActiveSkel;   // rig（あれば差し替え）

	// ---- v31 タスク3: 群れの反撃形質（docs/19 社会 aggro の転用 / docs/26 §10）----
	// 同種が撃破されると 20s だけ加速して撃破者へ収束する。thrall と同じ FSM バイパス構造 =
	// 攻撃経路（Windup/Active）に入らないことが機械的に保証される（設計変更3 維持）。
	void StartAvenge(AXGearPawn* Killer, const TCHAR* DeadKey);
	bool IsAvenging() const;
	AXGearPawn* AvengeTargetPawn() const { return AvengeTarget.Get(); }
	// ---- v31 タスク3/4: 金の PE（材変え + 光 + 追従光柱。スコア ×EVT_GoldScoreMul）----
	void MakeGold();
	bool IsGold() const { return bGold; }
	// 🔴 v43 §2b ラストゴールド: 期限なしの金（捕獲されるまで金のまま = 逆転の一手が消えない）
	void MakeGoldPermanent();
	// 🔴 v43 §2a 生態: 種の入れ替え（幕構成へ。メッシュ/スペック/HP/寸法を新種へ焼き直す）。
	//   NewLocCm 指定時は**巣ごと**移送 = SpawnLoc も移す（RigMoveHome と同じ流儀 = Return 素通りを作らない）
	void RespecModel(const FString& NewKey, const FVector* NewLocCm);
	// 🔴 v44 §3-2（不具合47）: 実バウンズから接地オフセット（actor 原点 − メッシュ底面）を返す。
	//   固定 +100cm はサイズ/ピボット無視で小 PE を埋めていた。湧き・移動・入替の全経路がこれを使う
	float GroundOffsetCm() const;
	void SnapToGround(const TCHAR* Why);   // 下方トレースで底面を接地（ジオイド対応）

	// ===== v27 打ち上げ球（docs/31 §2: PE も対象 = Ric 指示）=====
	// SLOW = 移動速度 ×mul / BLIND = 知覚（近接 aggro 半径）×mul。HP には触れない。
	void ApplyTurfSlow(float Mul, float Sec);
	void ApplyTurfBlind(float Mul, float Sec);
	float TurfSpeedMulNow() const;
	float TurfHp() const { return MobHealth; }   // HP 不変の機械証明用（読み取りのみ）
	float TurfBlindMulNow() const;
	float MobTurfSlowMul = 1.f;  double MobTurfSlowUntil = 0.0;
	float MobTurfBlindMul = 1.f; double MobTurfBlindUntil = 0.0;

	// v8 HUD（docs/21 G-6 ネームプレートの HP バー用）
	float MobHpFrac() const
	{
		return (Spec && Spec->Hp > 0.f) ? FMath::Clamp(MobHealth / Spec->Hp, 0.f, 1.f) : 1.f;
	}

private:
	const XGearTuning::FMobSpec* Spec = nullptr;
	FVector SpawnLoc = FVector::ZeroVector;
	FVector WanderTarget = FVector::ZeroVector;
	float StateT = 0.f;
	float WanderWait = 0.f;
	float LoseT = 0.f;
	int32 AttackIdx = 0;
	float AttackCDT[2] = {0.f, 0.f};
	FVector AimDir = FVector::ForwardVector;   // ACTIVE 判定方向（SENTRY は WINDUP 中に追尾回転）
	float MobHealth = 0.f;
	bool bThrall = false;
	// v30 不具合32: 旧 ThrallFx（追加ライト +2600lm/16m ×20 体 = 実測 −1.8ms）は廃止。
	// 取り込みの印 = **既存機体灯の紫塗り替え**（ライトの数 ±0）。下の 2 つがその塗り替え先。
	UPROPERTY() TObjectPtr<class UPointLightComponent> MobGlow = nullptr;
	UPROPERTY() TObjectPtr<class USpotLightComponent> MobHeadlight = nullptr;
	TMap<TWeakObjectPtr<AXGearPawn>, float> Hate;
	// ---- v31 タスク3: 群れの反撃 ----
	double AvengeUntil = -1.0;
	TWeakObjectPtr<AXGearPawn> AvengeTarget;
	// ---- v31 タスク3/4: 金の PE ----
	bool bGold = false;
	double GoldUntil = -1.0;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> GoldPillar = nullptr;   // 個体に追従する金の柱
	void EndGold(bool bKilled);
	// 🔴 v62 §2b（docs/58）→ **v62-8 §1 改訂**（docs/13 §25 円盤禁止法）: 大 PE の存在感。
	//   旧 = 足元の薄い光の環（地面に敷く円盤 = 違法・退役）。
	//   新 = **メッシュ自身に被せる薄い外殻**（内側から滲む発光 = 体積と階調）+ 結晶のゆっくりした回転。
	//   級による脈動振幅の拡大は維持。唸りは音（未実装 = docs/59 C-4）。
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> BleedShell = nullptr;
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> BleedMid = nullptr;
	UPROPERTY() TObjectPtr<class UStaticMeshComponent> FootRing = nullptr;      // 退役（ロールバック用）
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> FootRingMid = nullptr;
	float PresenceT = 0.f;
	void SetupPresence();      // 大 PE のみ存在感の表現を構築
	void TickPresence(float Dt);
public:
	// [FEAT] 円盤 census 用（docs/13 §25）: この個体が今「地面の円盤」を出しているか
	bool HasFootRingDisc() const { return FootRing != nullptr && FootRing->IsVisible(); }
	bool HasBleedShell() const { return BleedShell != nullptr && BleedShell->IsVisible(); }
private:
	// ---- v32 タスク0: PE 光球の是正（docs/32 §1）----
	float MobGlowBaseLm() const;   // 現在の身分（通常/thrall/金）の基準強度
	float NearDimK() const;        // 近距離の強度上限（観測者が近いほど絞る = 光暈が本体を食わない）
	void UpdateMobLights();        // 毎 Tick の一元更新（thrall 脈動もここに統合）

	void SetMobState(EMobState S);
	// 🔴 v62-12 §3: KING_DROP（割れた宝珠の着地点）の「舞い散る」演出。
	//   既存 ShardBurst を上向き円錐で小刻みに撒くだけ = **新規ライト 0・新規描画物 0**。
	void TickKingDropAura(float Dt);
	AXGearPawn* TopHate() const;
	// v8.1 不具合17: StopDistM = 接触維持距離（この距離で停止・向きだけ追従。0 = 従来）
	void MoveGround(const FVector& To, float MoveMps, float Dt, float StopDistM = 0.f);
	float GroundZ(float X, float Y, FVector* OutNormal = nullptr) const;
	void DrawTelegraph(const XGearTuning::FMobAttack& A, float Alpha) const;
	bool ShapeHit(const XGearTuning::FMobAttack& A, const FVector& TargetLoc) const;
	void DoActiveHit(const XGearTuning::FMobAttack& A);
	void SocialCall(AXGearPawn* Target);
	void DieMob();
	// v35: 捕獲の直接帰属（DieMob が TopHate より優先して読む）/ リグの寸法強制（0 = 無効）
	TWeakObjectPtr<AXGearPawn> CaptureBy;
	float RigSpanOverrideM = 0.f;
	// ---- v38 §4 捕獲浮上の状態 ----
	bool bLevitating = false;
	bool bFalling = false;              // 撃墜後の落下中（接地で中立 Idle へ）
	TWeakObjectPtr<AXGearPawn> LevitateBy;
	float LevitateStartZ = 0.f;
	float LevitateRiseMps = 3.f;        // v39 §1: 捕獲者のネット Lv 由来の基準浮上速度（span で補正）
	// 🔴 v43 §3: 級×ネット Lv の浮上所要表（25m 線）。**表の値と実測の一致**を [ECON-RISE] で機械証明
	double LevitateT0 = 0.0;            // 浮上開始時刻（実測所要 = 完了時刻 − これ）
	float LevitateExpectSec = 0.f;      // 表から引いた期待所要（v43 のみ・preset0 は 0 = 検査対象外）
	bool bV43FlatRise = false;          // v43 = 級表の定速（span 除算しない）/ preset0 = 従来式
	TWeakObjectPtr<AXGearPawn> TurfLordAtCapture;   // v45 §6: 捕獲成立地点の縄張り主（完了時 80/20）
	FLinearColor LevitateTint = FLinearColor(0.3f, 0.7f, 1.f);
	void UpdateLevitateFx();           // 網の自機色に光る（MobGlow を捕獲者色へ）
	void RestoreMobGlowColor();        // 通常橙へ戻す（撃墜/落下完了時）

public:
	// 🔴 v62-4: 王の宝珠が割れて落ちた金 XL 捕獲 Mob。王の治世の退去掃討はこれを**残す**（獲物）。
	bool bKingOrbReward = false;
	// ---- 🔴 v46 §3b 奪い合いの注入（docs/46）----
	// §3b-1 奪取マーク: バルーンを撃墜した者の 8s 優先権。窓内に自分が捕獲（網成立）= 得点 +25%。
	//   妨害への直接得点は依然なし（撃墜そのものは 0 点 = 既裁定）。権利は「撃った者」に付く。
	TWeakObjectPtr<AXGearPawn> StealMarkBy;
	float DropAuraT = 0.f;          // v62-12 §3: 舞い散りの間引きタイマ
	bool  bDropAuraLogged = false;
	double StealMarkUntil = 0.0;
	bool bStealClaimCapture = false;   // 捕獲成立時にマーク一致だったか（得点確定時に ×1.25）
	float CargoPts = 0.f;              // §3b-2 空の価値 = 浮上中の潜在得点（全員に見せる）
	FLinearColor CargoTint() const { return LevitateTint; }   // HUD 用（誰の獲物かの色）
};
