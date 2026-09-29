// XGearWarden — SEN_CRUSHER_WARDEN（縦切り V1 の柱④ / docs/02 §2b.2 FSM）
//
// PATROL → DETECT → CHASE → ATTACK(windup 1.2s) → RECOVER の状態機械。
//  - 巡回は固定リング（§2b.6・解析位置 = NaN なし）
//  - 追跡は操舵の積分（🔴 ここで NaN ゲートが実効化する = docs/04 V-0 項の宿題。
//    D-3 の安定化パターン: dt クランプ・速度上限・NaN/逸脱の検知→リセット+カウンタ）
//  - R-3 テレグラフ: DETECT で索敵ビーム表示 / ATTACK で打撃範囲の予告表示（windup が回避窓）
//  - CORE_EXPOSED 反撃（§2b.3）は縦切りスコープ外（docs/15 §2 に明示記録）
// メッシュは conform 済み SEN_CRUSHER_WARDEN_ai（12.0 m）を 06_build_vslice.py が割り当てる。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearWarden.generated.h"

class UCapsuleComponent;
class UStaticMeshComponent;
class USkeletalMeshComponent;
class UAnimSequence;
class AXGearPawn;

// v11: モーション定義（data/guardian_motions.txt の 1 行 = 1 定義。C++ には名前を持たない）
// v12（docs/26 §7a Q1）: 収束期に管轄半径を線形拡大して中立地帯を消滅させる。
// GameMode が毎 Tick 設定し、Warden の JurisdictionR() に乗る（既定 1.0 = 従来どおり）。
XGEAR5_API void XGearSetJurisdictionMul(float M);
XGEAR5_API float XGearGetJurisdictionMul();
// v31: マスタートグル（F1GameMode.cpp の xgear.V31）と実効管轄半径（90m / 被覆監査で 100 へ昇格可）
XGEAR5_API bool XGearV31Enabled();
XGEAR5_API void XGearSetJurV31R(float R);
XGEAR5_API float XGearGetJurV31R();
// v49 §3b: 巣の統合（GameMode が 4:00 統合完了時に立てる。JurisdictionR の基底が MergedRM になる）
XGEAR5_API void XGearSetNestMerged(bool bMerged);
XGEAR5_API bool XGearNestMerged();

struct FXGearMotionDef
{
	FString MotionId;
	TArray<FString> States;   // "*" = 既定
	bool bLoop = true;
	float Rate = 1.f;
	float Blend = 0.2f;
	int32 Priority = 0;
	bool bSuppressProcedural = true;
	bool bFitStateSec = false;
	// v11.2: 速度連動（列 9〜11 は任意。無指定 = 速度条件なし / 速度比フィットなし）
	float SpeedMin = -1.f;    // この速度未満では選ばれない（m/s）
	float SpeedMax = -1.f;    // この速度超では選ばれない（m/s。-1 = 上限なし）
	float SpeedRef = 0.f;     // > 0 なら 再生レート = 現在速度 ÷ SpeedRef（足の滑りを抑える）
};

UENUM()
enum class EWardenState : uint8
{
	Patrol,
	Detect,
	Chase,
	Attack,
	Recover,
	Gaze,      // v10 捕食（docs/24 §2）: 対象切替時の凝視 1.5s
	Leap,      // 跳躍急襲（屈み → 放物線 → 着地衝撃）
	Charge,    // 突進（溜め → 直線 22m/s）
	Sweep,     // 振り向き薙ぎ（背後を取られたら 180° + 扇 120°）
	Turn,      // v11.2 背後知覚: 振り返り（**まだ気づいていない** = 背面攻撃の窓）
	Sortie,    // v31 遊撃（docs/27 C-2）: 管轄を離れ外周走行線を巡回して帰還（中立地帯への圧）
};

UCLASS()
class XGEAR5_API AXGearWarden : public AActor
{
	GENERATED_BODY()

public:
	AXGearWarden();
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	UPROPERTY(EditAnywhere, Category = "XGear")
	FVector PatrolCenter = FVector::ZeroVector;   // = 巣（F-1 では管轄の中心）

	// ---- F-1 管轄モード（docs/16 §3.2 / 既定 false = VSlice 挙動は完全不変） ----
	// true: 管轄内の非失速者にも aggro し重撃（F1GuardHeavyHitHp）。執行は VULNERABLE のみ（§2b 不変）。
	//       管轄（JurisdictionRadiusM）外へは出ない = 境界 deaggro → 巣へ帰還。
	UPROPERTY(EditAnywhere, Category = "XGear|F1")
	bool bTerritorial = false;

	UPROPERTY(EditAnywhere, Category = "XGear|F1")
	float JurisdictionRadiusM = 0.f;      // 0 = 無制限（VSlice）。F-1 は 70

	UPROPERTY(EditAnywhere, Category = "XGear|F1")
	float PatrolRadiusM = 0.f;            // 0 = XGearTuning::WardenPatrolRadiusM を使用

	UPROPERTY(EditAnywhere, Category = "XGear|F1")
	float AggroRangeM = 0.f;              // 0 = XGearTuning::WardenAggroRangeM を使用

	// v49 §3b: 統合後の位相分担（0/1/2 = 120° ずつ・-1 = 未統合）。見回り先をセクターに限る = 網
	int32 NestPhaseIdx = -1;
	// v49 §2b.2 脱出可能性リグ: 指定機体へ強制 aggro（Target/SetState は private のためリグ入口を公開）
	void RigAggroOn(class AXGearPawn* P);
	// v49 §3b: 統合後の標的重複禁止（網）。fallback = 全機が取られている時だけ重複可
	bool bAllTakenFallback = false;
	class AXGearPawn* FindSlowestPass() const;

	UPROPERTY(VisibleAnywhere, Category = "XGear")
	EWardenState State = EWardenState::Patrol;

	UPROPERTY(VisibleAnywhere) TObjectPtr<UCapsuleComponent> Capsule;
	UPROPERTY(VisibleAnywhere) TObjectPtr<UStaticMeshComponent> Mesh;
	// v11: スケルタル化（存在すればこちらを使い、無ければ静的メッシュ + プロシージャルのまま）
	UPROPERTY(VisibleAnywhere) TObjectPtr<USkeletalMeshComponent> SkelMesh;

	// 10_build_f2.py が設定する個体キー（例 SEN_CRUSHER_WARDEN）。スケルタル資産の在処に使う
	UPROPERTY(EditAnywhere, Category = "XGear|F1")
	FString ModelKey;

	// 不具合14 の検証治具（xgear.ForceAttackSec / F1GameMode から）: 対象を掴んで即 ATTACK に入る。
	// windup→叩きつけ→執行の一連を決定論的に発火させ、スクリーンショットで演出の視認性を確かめる。
	void DebugForceAttack(AXGearPawn* T);

	// v12: 管轄判定を外（GameMode のスコア倍率・経済配置）からも使う
	float JurisdictionR() const;

	// ---- v31 タスク2: 遊撃（docs/27 C-2「Guardian の遠征」）----
	bool ForceSortie();                     // スケジューラの同時遊撃（Patrol 中のみ受理・予告つき）
	bool IsOnSortie() const { return State == EWardenState::Sortie; }
	float SortieBlinkK() const;             // 出発予告の明滅係数（管轄光/自灯に掛ける。通常 1.0）
	const AXGearPawn* CurrentTarget() const { return Target.Get(); }   // 無圧時間率の脅威判定用

	// 🔴 不具合25（v12.1）: 「アクタは居るがメッシュが無い（= 透明な Guardian）」を
	//    起動時に機械判定できるようにする。**透明で稼働させない**ための土台。
	void LogRenderState(const TCHAR* Why) const;
	// 🔴 不具合25 の真因: 254MB/2M 三角形のスキンドメッシュは**まだコンパイル中**でも
	//    LoadObject は成功する。そこで静的メッシュを隠すと**その間ずっと透明**になる。
	//    → 描画可能になるまで静的のまま待ち、準備できてから入れ替える。
	void TrySwapToSkeletal();
	// 🔴 不具合26: 予告姿勢（振りかぶり・屈み・後傾）は**表示中のメッシュ**へ適用する。
	//    旧実装は静的メッシュだけを動かしており、スケルタル化した個体は**予告が出なかった**
	//    （= 予告なき即死。§2b.2 違反）。モーション clip が届いたら suppress 側が引き継ぐ。
	void SetBodyOffset(const FVector& Rel);
	float VisibleTopZCm() const;   // ネームプレート高の安全な算出（bounds 異常に耐える）

private:
	AXGearPawn* FindTarget() const;      // VSlice: VULNERABLE のみ / F-1 territorial: 管轄内の全プレイヤー
	// 🔴 不具合28 要求1: 「なぜ追跡をやめたか」を**数値つきの文字列**で返す（nullptr = 喪失していない）。
	//    真偽値だけでは「どの条件で切れたか」がログに残らず、往復の原因に届かなかった（3 度目の未解決）。
	const TCHAR* TargetLostReason(AXGearPawn* T) const;
	float PatrolR() const;
	float AggroR() const;
	// 🔴 v62-12 §2: 視線ライトの到達[cm]。**判定（AggroR）とは独立の見えの値**
	//   （cvar xgear.GazeReach で上書き・-2 以下で v62-8 の AggroR×1.35 へロールバック）
	float GazeReachCm() const;
	// v62-16 宿題C: 足跡ログの重複抑止（実効値が変わった時だけ出す）
	float LoggedFootPitch = -1.f;
	float LoggedFootReach = -1.f;
	// 🔴 不具合28 要求1: 遷移には**必ず理由を添える**。理由なき遷移ログは往復の解析に使えない。
	void SetState(EWardenState NewState, const TCHAR* Why);
	void MoveTowards(const FVector& TargetLoc, float SpeedMps, float Dt);
	void GuardAgainstNaN();
	// v9 タスク2: ATTACK 突入時に予測着弾点を確定（docs/19 原則「予測は読める予測」）
	void PreparePredict(AXGearPawn* T);
	// v9 タスク4: 接地（地形追従）。戻り = 地面 z（cm）。未ヒットは現在 z を返す
	float GroundZCm(float XCm, float YCm) const;

	float PatrolAngleRad = 0.f;
	float StateTimer = 0.f;
	float BaseZ = 0.f;               // スポーン時の基準（トレース失敗時のフォールバック）
	float DebugLogTimer = 0.f;       // 不具合12: 2秒ごとの距離デバッグ出力
	FVector PredictLoc = FVector::ZeroVector;   // v9: windup デカール = ここに表示・命中判定もここ基準
	float WalkPhase = 0.f;           // v9: 歩行 bob/sway の位相（移動距離で進む）
	int32 LastStepCount = 0;         // 足音（衝撃輪）の発火検知
	TWeakObjectPtr<AXGearPawn> Target;
	// ---- v26 音（docs/29 §4 / 裁定 S3 = Guardian から）----
	// 🔴 鳴らすのは「**その Guardian が自分を Target にしたとき**」だけ（§4a）。
	//    3 体が常時鳴らすと情報にならない = 音が「状態」を伝えなくなる（S1 の役割分担が崩れる）。
	UPROPERTY(Transient)
	TObjectPtr<class UXGearPulseSynth> Synth = nullptr;
	bool bPulseOn = false;           // 脈動の開始/終了を 1 回だけログする辺検出
	float PulseHoldT = 0.f;          // Target 喪失後の保持（明滅を防ぐヒステリシス）
	bool bWindupWindow = false;      // 予告の静寂を**窓で**測る（立ち下がりでは観測できない）
	bool bWindupAllowed = false;     // 窓の入口で Gate に問うた結果（通常 false = 静寂）
	void UpdateAudio(float Dt);      // Tick から呼ぶ。**鳴らす/鳴らさないの判断はここ 1 箇所**
	// ---- v10 捕食機動（docs/24。bTerritorial のみ = VSlice 不変） ----
	AXGearPawn* FindSlowestInJurisdiction() const;   // 群れで最も遅い個体（§1）
	void ApplyHeavyTo(AXGearPawn* T, const TCHAR* Why);  // 重撃適用（一撃執行/フォールバック共通）
	float SelectT = 0.f;             // 再選定タイマ
	float MoveCd = 0.f;              // 特殊機動クールダウン（緩急）
	float BehindT = 0.f;             // 背後に取られている時間
	FVector LeapFrom = FVector::ZeroVector;
	FVector LeapTo = FVector::ZeroVector;
	FVector ChargeDir = FVector::ForwardVector;
	float ChargeDistM = 0.f;
	float RecoverOverrideSec = 0.f;  // 0 = 既定（薙ぎは 2.0 等の技別の隙）
	float CurSpeedMps = 0.f;         // v10.1 歩行: 加減速カーブの現在速度
	FVector AppliedShift = FVector::ZeroVector;   // 不具合28: 重心移動は「差分で当てる」（累積させない）
	// ---- v11 モーション再生（データ駆動 / docs/24 §7） ----
	void SetupSkeletal();                        // 資産があればスケルタルへ差し替え
	void LoadMotionTable();                      // data/guardian_motions.txt を読む（静的キャッシュ）
	void PlayMotionForState(EWardenState S);     // ステート遷移時に呼ぶ
	void UpdateMotionTick(float Dt);             // v11.2: 速度連動の再評価（歩き↔走り）
	bool IsInRearSector(const AActor* A) const;  // v11.2: 背後扇の判定
	float FrozenSecFor(EWardenState S) const;    // 凍結値（fit_state=1 のときの目標尺）
	bool bSkeletal = false;
	bool bPhxSwapped = false;                    // v67b C-34 対照: SK_PHX_01 へ 1 度だけ差し替え
	float PhxDiagT = 0.f;                        // v67b: 幾何ログの間引き
	bool bMotionSuppress = false;                // 再生中モーションがプロシージャル演出を抑制するか
	FString CurMotionId;
	// v11.1（不具合23）: 再生の機械証明 — ボーンの実移動量を定期ログ（見た目の主張をしない）
	void ProveMotionTick(float Dt);
	FName   ProofBone = NAME_None;
	FVector ProofPrev = FVector::ZeroVector;
	float   ProofT = 0.f;
	float   ProofMaxMm = 0.f;
	int32   ProofCount = 0;
	// v11.2: 速度連動の再評価タイマと現在レート（同一モーションなら再生し直さずレートだけ更新）
	float   MotionEvalT = 0.f;
	float   CurMotionRate = 0.f;
	// 🔴 v11.2 実測: Guardian は SetActorLocation で動く（移動コンポーネント無し）ため
	//    `GetVelocity()` が常に 0 → 速度条件が成立しない。**自前で実測速度を積む**
	FVector PrevLoc = FVector::ZeroVector;
	float   MeasuredMps = 0.f;
	EWardenState LoggedState = EWardenState::Patrol;
	TWeakObjectPtr<USkeletalMesh> PendingSkel;   // コンパイル待ちのスケルタル資産
	float SkelWaitSec = 0.f;                     // 待機の累計（ログ用）
	float LastTellSize = 0.f;                    // 予告姿勢のログ抑制（変化した時だけ出す）   // [ANIM] を出した最後のステート
	// v11.2: **モーション単位**で「実際に動いた」を 1 回ずつ証明する
	//（切替が速い walk/run/turn は 2 秒間隔の定期ログでは証明が残らなかった = 実測）
	TSet<FString> ProvenMotions;

	// ---- 🔴 不具合28（v15.2）: 「動いて元の場所に戻る」の時系列トラッキング ----------------
	// 設計: 症状は**アクタ層（座標）とメッシュ層（ボーン）のどちらで起きているか**を分離して測る。
	//   不具合25/26 は両方ともアクタ層だけを見て外した。往復は片方にしか現れないことがある。
	void TrackRoundTrip(float Dt);       // 毎フレーム計測 + 毎秒 1 行 + 往復（スナップバック）検知
	FString LastWhy;                     // 直近の遷移理由（毎秒ログに載せる）
	FVector MoveGoal = FVector::ZeroVector;   // 移動目標点（c: 目標点の振動を測る）
	float CmdSpeedMps = 0.f;             // 指令速度（実測速度と並べて出す）
	float TraceT = 0.f;                  // 毎秒トレースのタイマ
	float TraceSessionT = 0.f;           // 起動からの経過（往復の周期を読むための時間軸）
	// メッシュ層: ボーンのアクタ相対オフセット（= 画面上のズレ。スケール込みの実メートル）
	FName DriftBone = NAME_None;         // 腰（Hip/Pelvis）= 全身の並進を代表するボーン
	FVector2D MeshOffPrev = FVector2D::ZeroVector;
	FVector2D MeshRefOff = FVector2D::ZeroVector;   // 参照ポーズでの定常オフセット（差し引く）
	float MeshOffMaxM = 0.f;             // 直近 1 秒の最大前進
	float MeshOffMinM = 1e9f;            // 直近 1 秒の最小（定常オフセットとの区別）
	float MeshSnapAmpM = 0.f;            // 最後に観測したスナップバックの振幅
	float MeshSnapPeriodS = 0.f;         // スナップバック間隔 = 往復の周期
	float MeshSnapT = 0.f;               // 前回スナップバックからの経過
	float MeshPeakM = 0.f;               // 折り返し前に到達した山（= 往復の真の振幅）
	// 🔴 不具合29: footskate の機械判定（接地足の world 速度 ≈ 0 が較正済みの条件）
	TArray<FName> SkateFeet;
	TArray<FVector> SkatePrev;
	int32 LowLast = -1;
	bool bSkateInit = false;
	float SkateMps = 0.f;                // 接地足の world 水平速度（平滑化 / 負値 = 計測不能）
	FVector SkateLocalPrev = FVector::ZeroVector;   // ポーズが実際に更新されたかの判定用
	int32 MeshSnapCount = 0;             // 往復回数
	bool bMeshOffInit = false;
	// アクタ層: 巣距離の往復（b/c の切り分け用に 1 秒窓の最小/最大を出す）
	float NestMinM = 1e9f, NestMaxM = -1e9f;
	FVector GoalPrev = FVector::ZeroVector;
	float GoalFlipDeg = 0.f;             // 目標点方位の 1 秒あたり最大変化（c: 振動の指標）
	// 要求3 巡回 v2（xgear.GuardianPatrolV2）: 目的地つきの見回り
	FVector PatrolGoal = FVector::ZeroVector;
	float PatrolPauseT = 0.f;            // 立ち止まって見渡している残り秒
	// ---- v31 タスク2: 遊撃の内部状態 ----
	FRandomStream SortieRand;            // 巣座標 seed = 決定論（3 基が同時に出ない自然なずれ）
	float SortieNextT = -1.f;            // 次の出発までの残り秒（-1 = 未初期化）
	float SortieBlinkT = 0.f;            // 出発予告（管轄光の明滅）の残り秒
	float SortieDur = 25.f;              // 今回の巡回秒数（20〜30）
	float SortieT = 0.f;                 // 巡回の経過
	float SortieS = 0.f;                 // 走路中心線の弧長パラメータ [m]
	int32 SortieDir = 1;                 // 周回方向（±1）
	int32 SortiePhase = 0;               // 0 = 走路へ向かう / 1 = 走路を巡回
	FVector SortieAnchor = FVector::ZeroVector;   // 遊撃チェイスのリーシュ中心（発見地点）
	bool bSortieChase = false;           // 遊撃起点の追跡中（リーシュを巣ではなく anchor で取る）
	float SortieForcePendingT = 0.f;     // 同時遊撃の保留窓（交戦中でも手が空き次第 12s 以内に出発）
	UPROPERTY(Transient) TObjectPtr<class UPointLightComponent> GuardGlow;   // v31: 明滅の適用先
	// v49 §4 視線ライト（docs/49）: 前方視野コーン = 捕食判定の実効値（±GRD_RearHalfDeg × AggroR）
	// v50.1: 既定 = **デカール**（スポット 3 灯は [PERFW] の主犯 → xgear.GuardianEye 2 = 旧スポット A/B）
	UPROPERTY(Transient) TObjectPtr<class USpotLightComponent> GazeSpot;
	UPROPERTY(Transient) TObjectPtr<class UDecalComponent> GazeDecal;
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> GazeMid;
	// 🔴 v62-8 §3「絶対監視者」: 眼から伸びる**光条コーン**（= どこから照らされているかが読める）。
	//   デカールは光源を持てないので原理的にそれを語れず、かつ地面に貼る平面 = docs/13 §25 に抵触する。
	UPROPERTY(Transient) TObjectPtr<class UStaticMeshComponent> GazeBeam;
	UPROPERTY(Transient) TObjectPtr<class UMaterialInstanceDynamic> BeamMid;
	bool bGazeRed = false;   // 捕捉（Gaze/Chase/Attack + Target）= 赤 / 通常 = 紫
};
