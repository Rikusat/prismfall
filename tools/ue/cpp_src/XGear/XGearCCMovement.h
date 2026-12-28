// XGearCCMovement — CORE CONQUEST の機体の動き = 舵（REPORT_C1 §3.6 案 A / Ric 裁定 2026-11-06）。
//
//   🔴 PRISMFALL の UXGearMovementComponent（TickHandlingV2）は使わない。あの式には回転（RPM）の項とジャイロが入っている
//      （XGearMovementComponent.cpp:393-403・XGearTuning::HND_GyroBias）= 回転体の規則。CC の機体は回らない。
//   式:
//     前後  目標の速さ = スロットル × 最高速（後退は × RevRatio）。加速 / 惰行 / ブレーキの率で寄せる。
//     舵    ω = 舵 × ω0 × min(1, |v| / RudderVRef) × (1 − RudderKV × |v| / 最高速)。1 次遅れ RudderLagSec。
//           = 止まっていると曲がれない。最高速の旋回半径 = v / ω は機動 % に依らない。
//     横    横すべりの速さは GripPerSec で収まる（向きが先に回り、速度が遅れて付いてくる）。
//     床    真下の床から HoverM 浮く（盤面 A は平坦）。壁は掃引で止まり、面に沿って滑る。
//     🔴 C-2N-B（坂・Ric 承認 2026-11-07）: 床は「動いた後の位置」で船体の足元 3 × 3 点を読み、いちばん高い床 + 浮き に船体を置く
//        （真下 1 本だと 8° の坂で前の角が坂に刺さる = v197 の stall と同じ形）。床に近い面（法線の上向き ≥ 0.7）は壁に数えず沿って進む。
//        高すぎる標本（中心の床 + StepMax を超える = 遮蔽の天板・柵）は床に数えない。見た目の傾きは機体が FloorNormalW から作る。
//        xgear.CCGroundFollow 0 = C-2 の作り（真下 1 本）= 陰性対照。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PawnMovementComponent.h"
#include "XGearCCMovement.generated.h"

struct FXGearCCNetState;

// 🔴 完成フェーズ 段 1（docs/86 §3-3）: 運動の状態の欄の一覧（74 個 + 位置・向き・速度。🔴 tune9 段 2 監査 s2 L4 = ProtoBounces を足した・🔴 RI1 段 2 = StakeSlowClk・StakeSlowPct を足した = 76 個・🔴 RI1 段 5b = PanStock・bPrevPanV を足した = 78 個）。出し入れ・比べはこの一覧から作る = 欄を足したらここに足す
//   （足し忘れ = 自己試験 xgear.CCStateTest が不一致で名指しする）。数える欄（WallHits など）も入れてある = 踏み直した後に数が狂わない
#define XGEAR_CC_MOVE_FIELDS(X) \
	X(float, FireYawDeg) X(float, FirePitchDeg) X(float, SpeedK) X(float, FlyBaseZCm) X(float, FlyEN) X(float, FlyIdleT) X(float, FlyGraceT) X(float, LandXCm) X(float, LandYCm) X(float, FlyStuckT) X(float, ExtVX) X(float, ExtVY) X(float, ExtT) X(float, ExtT0) X(float, DashT) X(float, DashCdT) X(float, DashDirX) X(float, DashDirY) X(float, FlyAutoT) X(float, PanT) X(float, PanCdT) X(float, PanOwnT) X(float, PanOwnX) X(float, PanOwnY) X(float, PanOwnYaw) X(float, PanPrevT) X(float, Throttle) X(float, Steer) X(float, AimWorldYawDeg) X(float, AimSteerFullDeg) X(float, SteerOut) X(float, YawRateDeg) X(float, EnvMps) X(float, FwdSpeedMps) X(float, SideSpeedMps) X(float, BoostMeter) X(float, BoostIdleT) X(float, BoostUsedSec) X(float, DropT) X(float, DropStartZCm) X(float, LastDropM) X(float, LastDropSec) X(float, LastHitSpeedMps) X(float, EdgeAlignDegSum) X(float, FloorTiltDeg) X(float, FloorZCm) X(float, FallStartYawDeg) X(float, LandFloorZCm) X(float, LastLipM) X(float, FallBlockNz) X(float, FallBlockFloorZCm) X(float, FallBlockZCm) X(float, WedgeT) X(float, WedgeSlideZ0) X(float, FallVz) X(float, PrevSimYaw) X(float, OwnStopT0) \
	X(int32, BoostStarts) X(int32, WallHits) X(int32, EdgeHits) X(int32, DropCount) X(int32, FloorHits) X(int32, FloorSamplesHit) X(int32, DropEdgeHoldTicks) X(int32, FallStarts) X(int32, FallWallHits) X(int32, LipReturns) X(int32, FallBlockedSub) X(int32, FallBlockSamples) X(int32, FallTipSub) X(int32, LastNRim) X(int32, FallUnwedges) X(int32, FallSlides) X(int32, ClkStep) X(int32, OwnStopClk) X(int32, ProtoBounceN) X(int32, ProtoReturnN) X(int32, ProtoBounces) X(int32, StakeSlowClk) X(int32, StakeSlowPct) X(int32, PanStock) \
	X(int64, EvSeq) X(int64, FallStartSeq) X(int64, LipReturnSeq) X(int64, SimSteps) \
	X(bool, bBrake) X(bool, bBoost) X(bool, bHeadingLock) X(bool, bAimSteer) X(bool, bBoosting) X(bool, bBoostLock) X(bool, bDropping) X(bool, bFallSupported) X(bool, bFallTipping) X(bool, bFallHatchKnown) X(bool, bWedgeSlide) X(bool, bSimPrevValid) X(bool, bFrozen) X(bool, bFire) X(bool, bSkillQ) X(bool, bSkillE) X(bool, bSkillF) X(bool, bSkillAlt) X(bool, bStun) X(bool, bNoBoost) X(bool, bPrevSkQ) X(bool, bPrevSkE) X(bool, bPrevSkF) X(bool, bPrevSkAlt) X(bool, bSkOptV) X(bool, bFlying) X(bool, bAutoLand) X(bool, bFlyDesc) X(bool, bSilence) X(bool, bFlyGraced) X(bool, bProtoPrevLock) X(bool, bPrevPanV) \
	X(FVector, FloorNormalW) X(FVector, FallStartPosCm) X(FVector, FallStartVelCm) X(FVector, LandPosCm) X(FVector, LandVelCm) X(FVector, LastRimDirW) X(FVector, WedgeRefPos) X(FVector, FallHatchCenterW) X(FVector, PrevSimPos) \
	X(FString, FallWallWhat) X(FString, FallBlockWhat)

UCLASS()
class XGEAR5_API UXGearCCMovement : public UPawnMovementComponent
{
	GENERATED_BODY()

public:
	UXGearCCMovement();
	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
	                           FActorComponentTickFunction* ThisTickFunction) override;

	// 役割から決まる上限（機体が書く）
	float VMaxMps = 10.f;
	float AccMps2 = 4.f;
	float Omega0Deg = 90.f;
	float HalfHeightCm = 42.f;     // 当たりの箱の半高（床からの高さの計算に使う）
	float HalfLenCm = 160.f;       // 当たりの箱の半長（足元の標本の前後の位置）
	float HalfWidCm = 100.f;       // 当たりの箱の半幅（足元の標本の左右の位置）

	// 入力（機体が毎フレーム書く。-1〜1）
	float Throttle = 0.f;
	float Steer = 0.f;
	bool bBrake = false;
	bool bBoost = false;           // 🔴 C-4H: ブーストの入力（段 2 から Space・リグ）
	// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画（機体が盤面の表とチームから入れる = 設定・両側で同じ）。試合のときだけ効く
	bool bZonesOn = false;
	int32 NEnemyBase = 0;
	FVector2D EnemyBaseCm[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };
	float EnemyBaseRCm = 2600.f;
	int32 ZoneHits = 0;            // 区画の縁で押し戻された刻み（累計・証人）
	// 🔴 段 4（docs/86 N-9）: 他機との押し合い。機体が毎フレーム入れる（サーバー = 本当の位置 / クライアント = 届いた姿）。掃きは他機で止まらない
	bool bPushOn = false;
	int32 NOthers = 0;
	FVector2D OtherCm[8];
	float OtherRCm[8] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
	float PushRCm = 150.f;         // 自分の半径（船体の箱の半分の長さと幅の平均）
	int32 PushSteps = 0;           // 押された刻み（累計・証人）
	// 🔴 段 4 波 2: 敵のアンカーフィールド（機体が毎フレーム入れる = 配られた区画）。刻みの中で位置と比べる = 両側で同じ判定
	int32 NSlow = 0;
	FVector2D SlowCm[4];
	float SlowZCm[4] = { 0.f, 0.f, 0.f, 0.f };   // 区画の高さ（上下 6 m の内だけ効く）
	float SlowRCm[4] = { 0.f, 0.f, 0.f, 0.f };
	bool bInSlowField = false;     // 最後の刻みで区画の中だった
	// 🔴 docs/78 §5t: 追い風の道（サポートの右クリック = 長方形）。機体が毎フレーム入れる（配られた区画・効き始め〜終わりの内の物だけ）= 刻みの中で両側が同じ判定。
	//    RoadK = 速さの頭打ちの倍率（区画に載って配られた値: 味方の道 > 1 = 向きに関わらず加速 / 敵の道 < 1 = 減速）
	int32 NRoad = 0;
	FVector2D RoadCm[4];           // 始まりの端の真ん中（世界 cm）
	FVector2D RoadDirW[4];         // 向き（単位）
	float RoadLenCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float RoadHalfWCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float RoadZCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float RoadK[4] = { 1.f, 1.f, 1.f, 1.f };
	float RoadStartS[4] = { 0.f, 0.f, 0.f, 0.f };   // 🔴 監査 β §5t 判-4: 効き始めと終わり（配られた値）= 刻みの時計で刻みごとに判定（フレームで決めると踏み直しの全刻みに当たる）
	float RoadEndS[4] = { 0.f, 0.f, 0.f, 0.f };
	float RoadKStep = 1.f;         // 最後の刻みの道の倍率（計器）
	int64 RoadSteps = 0;           // 道の上に居た刻み（証人）
	// 🔴 docs/78 §5z-17（ビット 128）: 加速パネル = 刻みの中で決める（手元の先読み）。設定と区画は機体が毎フレーム入れる（配られた値 = 両側で同じ）
	bool bPanTune = false, bPanRole = false;   // ビット 128 かつ 32 / 置ける役（サポート）
	// 🔴 RI1 段 5b A-1（DESIGN_ri1.md §16.20・J）: 品の加速パネル（V）の先読み。bPanVOn = 機体が書く（ビット 128 と 32・口 16 と 32・サポート・Q が加速パネルでない〔口 2 が入〕）。
	//    PanStock = ポーチの加速パネルの数（サーバーの規則が回りの終わりに書く・手元は正解から写す）・bPrevPanV = 前の刻みの V = どちらも状態の欄（踏み直しで巻き戻る）。
	//    PanVStarts = 刻みが V を受けた回数（サーバーの規則がこれを見て確かめる・証人）。bStepFill = サーバーが抜けを埋めた・当て推量で踏んだ刻み（その刻みは V を見ない・状態の一覧の外 = 刻みごとの使い捨て）
	bool bPanVOn = false;
	int32 PanStock = 0;
	bool bPrevPanV = false;
	int32 PanVStarts = 0;
	bool bStepFill = false;
	static inline uint8 PanVBug = 0;   // 壊す口 25（規則が書く・開発の版だけ 0 でない）: 1 = 先読みを切る（前の道 = 規則が回りの位置に置く）
	void PanVStep();
	static constexpr int32 PanSlots = 8;   // 🔴 Rb 2026-12-28 23:27: 4 → 8 = 両チームの物が入る（チームで 3 枚 × 2 = 最大 6）
	int32 NPan = 0;
	FVector2D PanCm[PanSlots];     // パネルの真ん中（世界 cm）
	FVector2D PanDirW[PanSlots];
	float PanHalfLenCm[PanSlots] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
	float PanHalfWCm[PanSlots] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
	float PanZCm[PanSlots] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
	float PanStartS[PanSlots] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };   // 置いた時刻（配られた値）+ PanArmS の後から踏める（刻みの時計で読む）
	float PanEndS[PanSlots] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };     // 🔴 Rb 2026-12-28 23:27: 終わりの時刻（配られた値）= この刻みから踏めない（4 枚目で消える板を、手元とサーバーが同じ刻みで終える。形 A で最大 598 cm の戻しだった）
	// 🔴 Rb 2026-12-28 23:27（口 xgear.CCPanelAll）: 相手チームが置いた物の印。踏む判定・強さ・長さ・向きはこの印を読まない（だれの物でも同じ式）= 読むのは計器 PanNoteFoe だけ
	bool PanFoe[PanSlots] = { false, false, false, false, false, false, false, false };
	int32 NPanFoe = 0;                          // そのうち相手チームの物の数（0 = 前の規則と同じ道 = PanNoteFoe を呼ばない）
	int32 PanFoeEnters = 0, PanFoeRefills = 0;  // 計器: 相手の物を踏んで加速が始まった / 残りが半分を切ってから満へ戻った（クライアントは踏み直しの刻みも数える = 数はサーバーの物を使う）
	int32 PanFoeNoted[2] = { 0, 0 };            // サーバーの規則の記録（TickPanelFoe）が読んだ所まで
	void PanNoteFoe(const FVector& L0, double Tc);
	float PanKIn = 2.f, PanSecIn = 3.f, PanKickCms = 1400.f, PanKickS = 0.35f, PanCdIn = 120.f, PanArmS = 0.3f, PanOwnHoldS = 0.5f, PanTopCm = 250.f, PanOwnHalfLenCm = 300.f, PanOwnHalfWCm = 300.f;
	float PanT = 0.f, PanCdT = 0.f, PanOwnT = 0.f, PanOwnX = 0.f, PanOwnY = 0.f, PanOwnYaw = 0.f;   // 状態の欄
	// 🔴 tune3（docs/78 §5z-20）: 加速の新しい形（機体が設定の表から書く・状態の欄は増やさない = 残り PanT と長さ PanSecIn から決まる）
	bool bPanShort = false;            // 新しい形（踏んだ瞬間が最大・減速の形で戻る）
	float PanBleedIn = 40.f;           // 頭打ちに付いて行く速さ m/s²
	bool bPanEnterStep = false;        // この刻みで踏んだ（刻みの中だけの印・状態ではない = 踏み直しでも同じ刻みで立つ）
	int32 PanSnaps = 0;                // 踏んだ刻みに速さを頭打ちまで上げた回数（証人）
	// 🔴 監査 tune3_b 破-1: 踏んだ刻みに上げる前の速さと頭打ち（控え）。規則が退けた時に PanRejectUndo が戻す。状態の一覧には入れない = サーバーの規則が同じ回りに読むだけ（手元は読まない・踏み直しで狂っても使われない）
	float PanUndoVF = 0.f, PanUndoEnv = 0.f;
	int64 PanUndoStep = -1;            // 控えた時の刻みの数（SimSteps）。-1 = 控えなし
	int32 PanUndos = 0;                // 戻した回数（証人）
	int32 PanUndoStartsSeen = 0;       // 🔴 監査 tune3_c 破-1b・tune3_d 破-1c: 控えを取った時の「自分で置いた回数」= 変わった刻み = Q を受けた刻み = その刻みの前の速さと頭打ちを必ず控える（状態の一覧には入れない = サーバーの規則だけが読む・次の Q の刻みか置けた時まで残る）
	void PanRejectUndo();              // 規則（サーバー）が呼ぶ: この押しが上げた速さと頭打ちを、上げる前へ戻す
	float PanPrevT = 0.f;         // 状態の欄: 最後の「自分で置く」の直前の加速の残り = 規則が退けた時にこの値へ戻す（0 = この押しが加速を始めた = 蹴りも消す）
	float PanKStep = 1.f;          // 最後の刻みのパネルの倍率（計器）
	int32 PanStarts = 0;           // 自分で置いた回数（サーバーの規則がこれを見て区画を置く・証人）
	int32 PanSnapN = 0;            // 計器（監査 6）: 再使用の途中で跳んだ回数
	int32 PanEnters = 0;           // 加速が始まった回数（証人）
	int64 PanSteps = 0;            // 加速していた刻み（証人）
	int64 RoadUpSteps = 0, RoadDnSteps = 0;   // そのうち 速くなった（味方の道）/ 遅くなった（敵の道）刻み
	// 🔴 docs/78 §5t: 進む壁（ディフェンダーの Q）。機体が毎フレーム入れる（配られた始点・向き・速さ・入れた時刻の進み）。
	//    刻みの中で、壁の厚み（+ 自分の半径）の中に入った分を、前の側なら進む向きへ・後ろの側なら逆へ出す = 押し出し（落とさない = 押した先は下の掃きと床の読みのまま）
	int32 NWave = 0;
	FVector2D WaveOrgCm[4], WaveDirW[4];
	float WaveT0S[4] = { 0.f, 0.f, 0.f, 0.f };          // 進み始めたサーバーの時刻（配られた値）。🔴 監査 β §5t 破-1: 進みは刻みの時計（ClkStep）で読む = 同じ番号に両側が同じ位置
	float WaveEndS[4] = { 0.f, 0.f, 0.f, 0.f };
	bool WaveMine[4] = { false, false, false, false };      // 🔴 監査 β §5t 破-A: 自分が出した壁（壁のアクタの持ち主 = 配られる）
	bool WaveStopped[4] = { false, false, false, false };   // 止まった事が届いた（WaveStopCm ≥ 0）
	// 🔴 監査 β §5t 破-A: 自分の壁を「もう一度 Q」で止めた刻みの時計（状態 = 持ち主だけの正解にも入る）。手元も同じ刻みから止めて読む（止まった知らせを待たない）
	int32 OwnStopClk = 0;
	float OwnStopT0 = -1.f;        // どの壁か（始めた時刻で結ぶ）
	int32 SkillEdgeQClk = 0;       // 規則へ: 最後の Q の押した瞬間の刻みの時計（もう一度 Q の止まる所をその刻みで決める）
	int32 OwnStopPreds = 0;        // 計器: 手元で止めを予測した回数
	void NoteOwnWaveQ();         // 🔴 形 A f8: 崩れる時刻（配られた値）= 押しは固まった後も崩れるまで刻みの時計で続ける（押す → 固い壁の切り替えをフレームで決めると、同じ番号に違う方が当たった = 止まる瞬間に 4.8 m の戻し）
	// 🔴 監査 β §5t 判-3（CC の推し）: 自陣の拠点の区画の中は進む壁に押されない = 刻みごとに両側で同じ判定（機体が盤面の表とチームから入れる・フレームで決めると縁で食い違った = 形 A f7）
	bool bWaveBaseImmune = true;
	int32 NOwnBase = 0;
	FVector2D OwnBaseCm[2] = { FVector2D::ZeroVector, FVector2D::ZeroVector };
	float OwnBaseRCm = 2600.f;
	float WaveExtentCm(const FVector2D& N) const;   // 当たりの箱の、向き N への張り出し（押す位置 = 固い壁に当たる位置と同じにする）
	float WaveSpeedCms[4] = { 0.f, 0.f, 0.f, 0.f };     // 進む速さ
	float WaveLimitCm[4] = { 0.f, 0.f, 0.f, 0.f };      // 進める距離（止まった所 か 最大）
	float WaveHalfSpanCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float WaveHalfThickCm[4] = { 0.f, 0.f, 0.f, 0.f };
	float WaveZCm[4] = { 0.f, 0.f, 0.f, 0.f };          // 壁の床
	float WaveTopCm[4] = { 0.f, 0.f, 0.f, 0.f };        // これより高い機体は押さない（床から）
	// 🔴 RI1 段 1d（docs/96 §6.13「横幅に異常・壊した後も通れない」）: 押し出しは生きている節の並びごとの四角で見る（前 = 左右対称の半幅 1 つ = 割った所・無い側にも見えない壁が残った）
	bool bWaveRuns = false;                             // 機体が毎フレーム入れる（配られた規則のビット 64 が無い = 新しい形）
	uint8 WaveMask[4] = { 0, 0, 0, 0 };                 // 節の生死（配られた値）
	bool WaveCrest[4] = { false, false, false, false }; // 🔴 RI1 段 1d: 新しい形（頂が波打つ）= 箱の底の高さで切った並びで押す（配られた値）
	int32 WaveStepBack = 0;        // この刻みが、入れた時刻より何刻み前か（1 フレームの何刻みめ）= 刻みの時計を合わせ直す時の「本当の時刻」に使う
	// 🔴 監査 β §5t 破-1（N-4）: 刻みの時計（状態 = 照合の正解 NetOwn にも入る）。値 × FixedDt = その刻みのサーバーの時刻（秒）。進む壁の押しはこれで読む
	//    サーバー・手元の機体 = 1 刻みに 1 進め、本当の時刻（ClkNowS − 刻みの戻り）から ClkReanchorSteps より離れた時だけ合わせ直す（溜めの増減で離れる = まれ）
	//    クライアントの自機 = 1 刻みに 1 進め、正解の値を照合で受け取る（位置が合っていれば控えごとずらすだけ = 踏み直さない）
	int32 ClkStep = 0;
	float ClkNowS = -1.f;          // 機体が毎フレーム入れる（サーバー = GameState の時刻 / クライアントの自機 = それ + 先行分 = 正解が来る前の最初の値だけに使う）
	int32 ClkReanchors = 0;        // 合わせ直した回数（計器）
	int32 ClkDriftRun = 0;         // 4 刻みより離れたままの刻みの数（サーバー・手元だけ = 状態でない）
	int32 ClkJumpMax = 0;          // 合わせ直した時の跳びの最大（刻み・計器）
	float ClkLastNowS = -1.f;      // 前の刻みの時刻の手掛かり（刻まなかった間の後 = 黙って合わせる）
	float ClkFrameDt = 0.f;        // このフレームの長さ（刻みの本当の時刻 = 手掛かり + これ − 刻みの戻り）
	int32 ClkAdopts = 0;           // クライアント: 正解の時計を受け取ってずらした回数（計器）
	void AdvanceClk(int32 StepBack);
	int64 WavePushSteps = 0;       // 押し出された刻み（証人）
	int64 WaveTightSteps = 0;      // 🔴 RI1 段 1d: 割った所に入りきらなかった刻み（計器）
	float SpeedKStep = 1.f;        // この刻みの速さの倍率（SpeedK × 区画）
	bool bFrozen = false;          // 🔴 段 3: 動けない（出撃の秒読み・撃破・終了）= 規則が書く・刻みの中で入力を捨ててブレーキ（状態の欄 = 配る）
	// 🔴 段 3: 射撃の入力（刻みが運ぶだけ = 運動には効かない。サーバーの規則が読む）
	bool bFire = false;
	float FireYawDeg = 0.f, FirePitchDeg = 0.f;   // 撃つ向き（世界のヨー・ピッチ。砲口から照準の先へ）
	bool bSkillQ = false, bSkillE = false, bSkillF = false, bSkillAlt = false;   // 🔴 段 4: スキルの入力（Q・E・F・右クリック）= 刻みが運ぶ・サーバーの規則が読む
	// 🔴 段 4: スキルが運動に効かせる物（サーバーの規則が書く = 状態の欄・持ち主へ配る）
	float SpeedK = 1.f;            // 速さの倍率（減速・バフ・0.01 刻み）
	bool bStun = false;            // 麻痺 = 舵・ブースト・照準へ舵が止まる（前後は効く）
	bool bNoBoost = false;         // ブースト不可
	bool bPrevSkQ = false, bPrevSkE = false, bPrevSkF = false, bPrevSkAlt = false;   // 前の刻みの押し（状態の欄）
	uint8 SkillEdge = 0;           // 押した瞬間の留め（1 Q / 2 E / 4 F / 8 右クリック）・離した瞬間（16 Q / 32 E / 64 F / 128 右クリック）= 刻みが立てる・サーバーの規則が読んで消す
	// 🔴 RI1 段 4（DESIGN_ri1.md §16.17 D・DESIGN_redeem §6.1b）: ストアの入力（刻みが運ぶ）と長押しの数え。運動の式は読まない。数える欄はサーバーの値だけを規則が読む
	//    （クライアントの同じ欄は踏み直しで増えすぎる = だれも読まない）。運動の状態（FCCMoveState）にも持ち主の正解にも入れない
	bool bRdmUse = false, bRdmBuy = false; uint8 RdmItem = 0;
	int32 RdmHoldN = 0;            // 「買う長押し + 同じ品の番号」が続いた本物の入力の刻みの数（96 に届いた刻みで留める = RdmFullItem・規則は留めを読む）
	int32 RdmHoldGuessN = 0;       // その間に数えなかった刻み（抜けの埋め・当て推量）= 計器
	uint8 RdmHoldItem = 0;         // 数えている品の番号 + 1
	bool bRdmNeedRel = false;      // 決めた後 = 買う長押しのビットが 0 になるまで数えない。🔴 段 4b（§16.18 H の F-3）: 本物の刻みで品の番号が替わった時にも解く（同じ品の番号を送り続ける間は解かない）
	uint8 RdmRelItem = 0;          // 🔴 段 4b: 決めた時の品の番号 + 1（0 でない時だけ: これと違う番号が本物の刻みで届いたら「離すまで数えない」を解く。留めを消す口 RdmReset の後は 0 = 離すまで解かない = 実装の監査 1 巡目 3-3）
	int32 RdmRelItemN = 0;         // 計器: 品の番号が替わって解いた回数
	// 🔴 網の監査 段 4 の 2 巡目 破り 1: 「満ちた」の留め。刻みが 96 に届いた瞬間に留め（品の番号 + 1）、規則が回りごとに 1 つ読んで 0 に戻す。
	//    前 = 規則が回りごとに RdmHoldN >= 96 を読む形 = 96 に届いた刻みと離した刻みが同じ回りに入ると、読む前に 0 に戻って買えも退けもしなかった（再現 net_s4n_win2 = 届いた 2 回・満ちた 0 回）
	uint8 RdmFullItem = 0; int32 RdmFullN = 0, RdmFullGuessN = 0;
	uint8 RdmUseEdge = 0;          // V の押した瞬間の数（規則が読んで 0 に戻す）
	// 計器（網の監査 段 4 の 2 巡目 破り 1・3 巡目 気づき 3）: 留めた回数 = 規則が読んだ「満ちた」+ 捨てた留め（RdmReset・撃破と復帰の回り）のはず。埋まっていて足さなかった回数は別に数える。出撃の瞬間に規則が 0 に
	int32 RdmReachN = 0, RdmFullDropN = 0, RdmFullBusyN = 0;
	void RdmMeterZero() { RdmReachN = 0; RdmFullDropN = 0; RdmFullBusyN = 0; RdmInBuyN = 0; RdmInHeldN = 0; RdmInUseN = 0; }
	// 3 巡目 気づき 1: 撃破・復帰の回りに届いていた留めを捨てる（規則が呼ぶ）= 設計の c「0.8 秒は 1 つの状態の中で数える」。留めが在った時は「離すまで数えない」も解く = 押したままなら新しい状態で 0 から数え直す（留めがもう読まれた後 = 買えた後に押したまま倒された時は解かない = 押し直しが要る・実装の監査 2 巡目 W-7）
	void RdmDropFull() { if (RdmFullItem != 0) { ++RdmFullDropN; RdmFullItem = 0; RdmFullN = 0; RdmFullGuessN = 0; bRdmNeedRel = false; } }
	bool bPrevRdmUse = false;
	// 🔴 段 5a D: 計器（サーバーの本物の刻みだけ数える・運動の式は読まない）= 買うビットが届いた刻み・そのうち「離すまで数えない」で数えなかった刻み・V が届いた刻み。規則が [CC-RDM-IN] に出す（開発の版）
	int32 RdmInBuyN = 0, RdmInHeldN = 0, RdmInUseN = 0, RdmResetCnt = 0;   // RdmResetCnt = 数え直しが呼ばれた回数（試合の始めに 0 へ戻さない = 証人）
	static inline uint8 RdmResetBug = 0;   // 🔴 類に 1 つ（機体ごとだと、途中で入った人の機体は回りが写す前に数え直しを通る = 対照が空振りした・net_d2_bug22） // 壊す口（規則が書く・開発の版だけ 0 でない）: 1 = 数え直しが「離すまで数えない」を立てない（22）/ 2 = 数え直しが V の「押している」を忘れる（24 = 前の形 = 押したままで 1 つ使われる）
	bool bStepReal = false;        // この刻みの入力は持ち主が送った本物（設計の監査 F-2: 既定 偽。立てるのは 2 か所 = サーバーが本物の入力を使った枝・入力の列を通らない自機の枝。刻みの終わりに偽へ戻す = 固定の刻みでない道・自己試験・踏み直しは数えない）
	void RdmCountStep();           // 刻みの中の数え（StepOnce が呼ぶ・別の関数 = 前の式の並びを変えない）
	void RdmReset() { ++RdmResetCnt; if (RdmFullItem != 0) { ++RdmFullDropN; } RdmHoldN = 0; RdmHoldGuessN = 0; RdmHoldItem = 0; RdmFullItem = 0; RdmFullN = 0; RdmFullGuessN = 0; RdmUseEdge = 0; bPrevRdmUse = (RdmResetBug & 2) == 0; bRdmNeedRel = (RdmResetBug & 1) == 0; RdmRelItem = 0; bStepReal = false; }   /* 🔴 段 5a D: 数え直しの後の V = 押していた事にする（離してから押し直すまで使わない。前 = 押したままで 1 つ使われた）*/   // 設計の監査 F-3・F-4: 役の替わり・網の置き直し・出撃の瞬間（押したままなら 1 度 離すまで数えない）
	// 🔴 段 4 波 4: 外からの押し（サーバーの規則が書く = 突進が触れた・ゲートインパクト・倒れる橋）。ExtT0 秒で直線に 0 へ
	float ExtVX = 0.f, ExtVY = 0.f, ExtT = 0.f, ExtT0 = 0.f;
	void AddPush(const FVector2D& DirW, float V0Cm, float Sec) { const FVector2D D = DirW.GetSafeNormal(); ExtVX = float(D.X) * V0Cm; ExtVY = float(D.Y) * V0Cm; ExtT = Sec; ExtT0 = Sec; ++PushesIn; }
	int32 PushesIn = 0;            // 受けた押しの数（証人）
	// 🔴 段 4 波 4: 突進（アサルト・自機が予測する）と封印（規則が書く・持ち主へ配る）
	bool bDashRole = false;        // 設定: 突進できる役（機体が入れる）
	float DashT = 0.f, DashCdT = 0.f, DashDirX = 1.f, DashDirY = 0.f;   // 状態の欄
	bool bSilence = false;         // 封印 = スキルが使えない（状態の欄）
	int32 DashStarts = 0;          // 証人
	// 🔴 段 4 波 3: 飛行（オペレーター）。設定 = 機体が毎フレーム入れる（ロール・試合の有無・コアの位置 = 両側で同じ）
	bool bFlightRole = false;
	bool bNoFlyOn = false;
	FVector2D NoFlyCm = FVector2D::ZeroVector;
	float NoFlyRCm = 4500.f;
	bool bBoundsOn = false;                    // 設定: 盤面の境界（飛んでいる間だけ効く・世界の座標 cm）
	FVector2D BoundsMinCm = FVector2D::ZeroVector, BoundsMaxCm = FVector2D::ZeroVector;
	bool bFlying = false, bAutoLand = false;   // 状態の欄
	bool bFlyDesc = false;                     // 降下している（飛行のまま高さを下げる = 床を確かめながら）
	bool bFlyGraced = false;                   // この飛行で猶予を使った（猶予は 1 回の飛行に 1 度）
	float FlyAutoT = 0.f;                      // 自動着地へ向かっている秒（8 秒で やめて探し直す）
	int32 FlyAutoGiveUps = 0;                  // 証人
	bool FlyPointAllowed(const FVector2D& P) const;   // 降りに行ってよい点（コアの円・境界・敵の拠点の区画）
	float FlyBaseZCm = 0.f, FlyEN = 100.f, FlyIdleT = 0.f, FlyGraceT = 0.f, LandXCm = 0.f, LandYCm = 0.f;
	bool bFlyFloor = false;                    // 最後の刻みで下に床が在った（計器）
	float FlyStuckT = 0.f;                     // 飛んでいないのに「落下中・支えられている」が続いた秒（状態の欄）
	int32 FlyUnstucks = 0;                     // 引っ掛かりから飛行へ戻した数（証人）
	// 🔴 docs/78 §5z-15・§5z-16（xgear.CCTune のビット 4）: 低空飛行と着地の直し。機体が配られたビットから入れる（運動は cvar を読まない）
	bool bFlyTune = false;
	float FlyLowRCm = 8500.f, FlyLowBlendCm = 1200.f, FlyLowHCm = 400.f;   // コアからこの内 = 低空・この幅で高空へ・低空の高さ
	float FlyRingInCm = 3050.f, FlyRingOutCm = 4150.f, FlyRingHalfDeg = 12.f;   // 結晶の輪の帯と入口の半角
	float FlyGiveUpSec = 3.f;
	int32 FlyRingStops = 0;                    // 証人: 輪の帯で止めた刻み
	float FlyHeightAtCm(const FVector& P) const;                                   // その位置の飛ぶ高さ（床から）
	bool FlyRingBlocked(const FVector2D& P) const;                                // 輪の帯の中で、入口の外
	bool FlyRingOnPath(const FVector2D& A, const FVector2D& B) const;            // A → B の水平の道が輪の帯（入口の外）を横切る（ビット 4 の間だけ）
	bool FlyWalkFloor(const FVector& P, float YawDeg, int32 MinHit, float& OutZ) const;   // 足元 3 × 3 点のうち「走れる面」の数が MinHit 以上
	bool FlyColumnBlocked(const FVector& P, float InFloorZCm, float MarginCm) const;      // 降りる柱に、走れる面でない物
	bool FlyClearAt(const FVector& P, float YawDeg, float& OutZ) const;   // 余白の在る床（縁と柵から離れた、降りてよい所）
	int32 FlyStarts = 0, FlyLands = 0, FlyDesignates = 0, FlyAutoFinds = 0, FlyNoFlyHits = 0;   // 証人（累計）
	bool FlyFloorBelow(const FVector& P, float YawDeg, float& OutZ) const;   // 真下の「降りられる床」= 地上の運動と同じ読み（足元 3 × 3 点のうち 5 点以上）
	bool FlyDesignate(const FVector& From, FVector2D& Out) const;   // 照準の先の着地の点（40 m・床が在る・コアの円の外）
	bool FlyFindLanding(const FVector& From, FVector2D& Out) const; // いちばん近い足場
	// 🔴 β F3 の続き（監査役 J-2 の残り）: 降りる柱の梁の確かめの余白 cm（機体の足跡の対角に足す）= 自動の着地の到着の許し（点の 1 m 手前で降り始める）と同じ長さ。直す前 = 10
	static constexpr float FlyBeamMarginCm = 110.f;   // 到着の許し 100 cm + 降り始めの確かめの余白 10 cm（降り始める位置の箱が、確かめた箱の内に収まる）
	bool FlyBeamColumn(const FVector& P, float InFloorZCm, float MarginCm) const;   // 計器（台本 22）
	bool FlyBeamPath(const FVector& From, const FVector2D& To) const;               // 計器（台本 22）: 今の高さの水平の道に梁の箱
	bool bSkOptV = false;          // 🔴 壁の下見の向き（縦）= 刻みが数える（状態の欄）。Q を押した刻み = 横・下見の間の右クリック = 90° 回す
	float SkAimYawDeg = 0.f, SkAimPitchDeg = 0.f;   // 🔴 スキルのビットが立っていた最後の刻みの撃つ向き（規則はここを読む = フレームの最後の入力を読まない）
	bool bTestNoSkillCmp = false;  // 試し（陰性対照）: スキルの欄（麻痺・速さの倍率・ブースト不可）の照合を外す
	bool bHeadingLock = false;     // 🔴 C-4H 段 2: 自由アングル（Shift）= 進行方向を固定（舵の入力を全部 無視し、回っていた分もその場で止める）
	// 🔴 完成フェーズ 段 1（docs/86 §3-2）: 照準へ舵 = 入力は「狙う向き（世界のヨー）」。舵への変換は刻みの中（今の船体の向きとの差 ÷ 舵いっぱいの角）
	bool bAimSteer = false;
	float AimWorldYawDeg = 0.f;
	float AimSteerFullDeg = 30.f;  // 舵いっぱいになる角（エイムの組の SteerDeg）
	float SteerOut = 0.f;          // 直近の刻みで実際に効いた舵（キー + 照準）= 表示と記録

	// 🔴 C-4H（Ric 2026-11-16・docs/84）: 挙動の組から決まる数（機体が ApplyRole で書く。初期値 = 組 0 = C-4H の前）
	bool bLegacy = true;           // 組 0 = 前の式そのもの（StopK・ブースト・ブレーキ旋回・戻りの率を使わない）
	float BrakeAccMps2 = 6.f, CoastAccMps2 = 2.f, OverBleedMps2 = 6.f, RevRatioK = 0.35f;
	float RudderVRefMps = 3.f, StopK = 0.f, RudderKVK = 0.45f, RudderLagS = 0.25f, GripK = 3.f, BrakeTurnK = 1.f;
	float BoostVMaxMps = 10.f, BoostAccK = 1.f, BoostTurnK = 1.f;
	float BoostSec = 0.f, BoostRegenSec = 1.f, BoostRegenDelay = 0.f, BoostMinStart = 1.f;
	bool bBoostInfinite = false;   // 計測リグ: 計器を減らさない（xgear.CCBoostInf）

	// 計器（読むだけ）
	bool bBoosting = false;        // いまブーストが効いている
	float BoostMeter = 1.f;        // ブーストの計器 0〜1
	float BoostIdleT = 0.f;        // ブーストを切ってからの秒（回復の待ち）
	bool bBoostLock = false;       // 空にした = Shift を離すまで再点火しない
	int32 BoostStarts = 0;         // 点火した回数（累計）
	float BoostUsedSec = 0.f;      // ブーストが効いていた秒（累計）
	float EnvMps = 0.f;            // 合計の速さの頭打ち（最高速 〜 ブーストの最高速。ブーストの後は OverBleed で最高速へ戻る）
	float DesignYawRateDeg(float SpeedMps, bool bBrakeHeld = false) const;   // 舵いっぱいの舵の利き °/s（式・動きもこの関数を使う）
	float DesignTurnRadiusM(float SpeedMps, float CapMps, float* OutYawRateDeg = nullptr) const;   // 舵いっぱいの定常の旋回の軌跡の半径（横すべり込み）
	float BoostFrac() const;       // 0〜1 = 最高速を超えた分 ÷（ブーストの最高速 − 最高速）
	bool HasBoost() const { return !bLegacy && BoostSec > 0.f && BoostVMaxMps > VMaxMps + 0.01f; }
	float YawRateDeg = 0.f;        // いまの舵の利き °/s
	float FwdSpeedMps = 0.f;       // 前後の速さ（後退は負）
	float SideSpeedMps = 0.f;      // 横すべりの速さ
	int32 WallHits = 0;            // 壁に当たった回数（累計）
	int32 EdgeHits = 0;            // 🔴 C-2P: うち縁の落下止め（見えない箱）に当たった回数
	float EdgeAlignDegSum = 0.f;   // 縁で機首を寄せた角の合計°
	// 🔴 C-2P（可動橋の落とし口）: 床が 1 刻みで大きく下がる所 = 重力で落ちる（xgear.CCFall 1）。落ち始めから着地までを 1 回の「降下」に数える
	bool bDropping = false;        // いま降下の途中
	int32 DropCount = 0;           // 降下した回数（着地で 1）
	float DropStartZCm = 0.f;      // 降下を始めた高さ
	float LastDropM = 0.f;         // 直近の降下の高さ m
	float LastDropSec = 0.f;       // 直近の降下の秒
	float DropT = 0.f;
	float LastHitSpeedMps = 0.f;   // 直近に壁へ当たったときの速さ
	int32 FloorHits = 0;           // 床に近い面（坂・継ぎ目）に当たった回数（壁に数えない・C-2N-B）
	FVector FloorNormalW = FVector::UpVector;   // 足元の床の面（見た目の傾き）
	float FloorTiltDeg = 0.f;      // 足元の床の傾き °
	float FloorZCm = 0.f;          // 足元の床の高さ（いちばん高い標本）cm
	int32 FloorSamplesHit = 0;     // 直近の足元の標本で床に数えた数（0〜9）
	int32 DropEdgeHoldTicks = 0;   // 🔴 C-2P: 落とし口の縁で高さを保った刻みの数（証人 = [CC-DROP] の行）
	// 🔴 C-4H 段 3: 降下の記録（[CC-FALL] の元 = 機体が出す）。落ち始め / 落ちている間の壁 / 着地
	int32 FallStarts = 0;
	// 🔴 完成フェーズ 段 1: 出来事の通し番号（刻みの順）。1 フレームに 2 刻み入ると「縁へ戻った」と次の「落ち始め」が同じフレームに起きる = 機体は番号の順に出す
	int64 EvSeq = 0, FallStartSeq = 0, LipReturnSeq = 0;
	FVector FallStartPosCm = FVector::ZeroVector, FallStartVelCm = FVector::ZeroVector;   // 落ち始めの位置・水平の速度（UE）
	float FallStartYawDeg = 0.f;
	int32 FallWallHits = 0;        // 落ちている間に壁へ当たった回数
	FString FallWallWhat;          // 落ちている間に最初に当たった物（類のタグ）
	FVector LandPosCm = FVector::ZeroVector, LandVelCm = FVector::ZeroVector;   // 着地の位置（高さ = 着地の目標）・速度（縦 = 着く前の落ちる速さ）
	float LandFloorZCm = 0.f;      // 着地した床の高さ（足元の標本）
	int32 LipReturns = 0;          // 縁へ戻った回数（落差 < CCFallMin = 降下に数えない）
	float LastLipM = 0.f;
	int32 FallBlockedSub = 0;      // 降下の途中なのに下へ進めなかった刻み（この降下の中の数）
	FString FallBlockWhat;         // 最初に支えた物
	float FallBlockNz = 0.f, FallBlockFloorZCm = 0.f, FallBlockZCm = 0.f;
	int32 FallBlockSamples = 0;
	bool bFallSupported = false;   // 直前の刻みで支えられていた（xgear.CCAirSupport 1 = この間は宙ではない）
	bool bFallTipping = false;     // 🔴 段 3: 中心が穴の上なのに縁に支えられている = 縁から穴へ滑り落ちている
	int32 FallTipSub = 0;          // この降下の中で縁から押した刻み
	FVector LastRimDirW = FVector::ZeroVector;
	int32 LastNRim = 0;
	FVector WedgeRefPos = FVector::ZeroVector;   // 🔴 段 3: 挟まりの見張り（降下の途中で 0.25 秒 2cm 未満）
	float WedgeT = 0.f;
	int32 FallUnwedges = 0;        // 累計（機体が [CC-FALL] に出す）
	// 🔴 段 3 の追い（2026-11-17）: 挟まったら口の中心へ当たりを掃かずに滑らせる（xgear.CCWedgeSlide）
	FVector FallHatchCenterW = FVector::ZeroVector;   // 降下している落とし口の中心（世界・機体が落ち始めの行で入れる）
	bool bFallHatchKnown = false;
	bool bWedgeSlide = false;      // いま滑らせている
	float WedgeSlideZ0 = 0.f;      // 滑らせ始めの高さ（1m 下へ落ちたら終わり）
	int32 FallSlides = 0;          // 累計（機体が [CC-FALL] に出す）
	static float WedgeSlideMps();  // xgear.CCWedgeSlide
	float FallVzPublic() const { return FallVz; }
	static int32 AirSupport();     // xgear.CCAirSupport（1 = 支えられている間は宙ではない）
	static int32 AirRule();        // xgear.CCAirRule（0 = 宙でも地上の式 / 1 = 自由落下 = 宙では推さない・曲がらない・ブーストしない）
	void BeginFall(const FVector& Cur, float YawDeg);

	void StopNow();                // 速度と舵を 0 に（置き直しのとき）
	// 🔴 完成フェーズ 段 1（docs/86 §3-2・§3-3）: 入力と状態の構造体（予測の土台）。docs の FCCInput / FCCMoveState
	struct FCCInput
	{
		float Throttle = 0.f, Steer = 0.f;
		bool bBrake = false, bBoost = false, bHeadingLock = false, bAimSteer = false;
		float AimWorldYawDeg = 0.f, AimSteerFullDeg = 30.f;
		bool bFire = false;
		float FireYawDeg = 0.f, FirePitchDeg = 0.f;
		bool bSkillQ = false, bSkillE = false, bSkillF = false, bSkillAlt = false;
		bool bRdmUse = false, bRdmBuy = false; uint8 RdmItem = 0;   // 🔴 RI1 段 4: V・買う長押し・品の番号 + 1
		uint32 Seq = 0;
	};
	struct FCCMoveState
	{
		FVector Pos = FVector::ZeroVector, Vel = FVector::ZeroVector;
		FQuat Quat = FQuat::Identity;            // 比べる用（世界の向き）
		FRotator RelRot = FRotator::ZeroRotator;   // 戻す用 = 部品が持っている相対の向きそのもの（直に書き戻す）
#define XGEAR_CC_X(T, N) T N{};
		XGEAR_CC_MOVE_FIELDS(XGEAR_CC_X)
#undef XGEAR_CC_X
	};
	FCCInput MakeInput() const;                 // 今の入力の欄 → 構造体
	void ApplyInput(const FCCInput& In);        // 構造体 → 入力の欄
	// 🔴 段 5（docs/86 N-6）: bot の入力の口。回す役（UXGearCCBots）が置く → 刻みの頭で当てる（人の入力と同じ構造体・サーバーだけ）
	bool bBotIn = false;
	FCCInput BotIn;
	void CaptureState(FCCMoveState& Out) const;
	void RestoreState(const FCCMoveState& In);
	static bool StateEqual(const FCCMoveState& A, const FCCMoveState& B, FString& OutWhy);   // 離散の欄は完全に一致・連続の欄は許す幅の内
	void SimulateSteps(const TArray<FCCInput>& Ins);   // 刻みを直に踏む（予測のやり直し・自己試験）。余り（SimAccum）は触らない
	void RunStateTest(int32 N, bool bNegControl);      // 控える → N 刻み → 戻す → もう一度 → 比べる → 元へ戻す（xgear.CCStateTest）
	// 台本（xgear.CCScript）: 入力を刻みの番号だけで決める = フレームの切れ方・時間の倍率に依らず同じ結果になるはず
	bool bScript = false;
	int64 ScriptStep0 = 0;
	void BeginScript();
	static FCCInput ScriptInput(int64 RelStep);

	// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網の役。Local = スタンドアロン・親の自機・仮配置・リグ（今までどおり）════
	enum class ECCNetMode : uint8 { Local, ServerRemote, ClientOwn, ClientProxy };
	ECCNetMode NetMode = ECCNetMode::Local;   // 機体が毎フレーム決める（ServerRemote = サーバーの、遠くの持ち主の機体 / ClientOwn = 予測 / ClientProxy = 刻まない）
	static FCCInput Quantized(const FCCInput& In);   // 網で送る形に丸めた入力（手元の予測もこの値で踏む = 丸める前で踏むと照合がずれる）
	// --- クライアントの自機（予測）---
	struct FCCSaved { uint32 Seq = 0; FCCInput In; FCCMoveState After; uint8 bPush = 0; };   // p229: bPush = この刻みで他機に押された（診断だけ・運動は読まない）
	TArray<FCCSaved> History;      // 番号ごとの入力と、踏んだ後の状態（3 秒分）
	TArray<FCCInput> Outbox;       // まだ送っていない入力（機体が口へ流す）
	uint32 InSeq = 0;
	bool Reconcile(const FXGearCCNetState& S, float& OutErrCm, float& OutShiftCm, int32& OutReplayed);   // true = 戻した
	void SnapToNet(const FXGearCCNetState& S);   // 正解へ跳ぶ（控えを捨てる）
	void AdoptNetFall(bool bMineDropping, const FXGearCCNetState& S);   // 正解だけが降下中 = 連れの欄を正解の位置から作り直す（監査 B-2）
	void ResetNet();
	// --- サーバーの、遠くの持ち主の機体 ---
	TArray<FCCInput> InQueue;      // 届いた入力の列（1 刻みに 1 つ使う）
	FCCInput LastIn;
	FCCInput StepIn;               // 🔴 tune9 段 2 監査 s2b Lb1: この刻みに使った入力（ApplyInput の最後の 1 つ）= 規則の分身が読む遠くの本体の意図（入力が 0.25 秒を越えて途切れた間 = 空の入力 = 牛歩）。運動は読まない
	uint32 AckSeq = 0, LastQueuedSeq = 0;
	int32 RepSince = 0;            // 最後に本物の入力を使ってから、くり返した刻み
	bool bRebuffer = true;         // 列が空になった → 溜め直す（溜めの数に届くまで前の入力をくり返す）
	uint8 PlaceSerial = 0;         // 置き直しのたびに進む（StopNow）
	void QueueServerInput(const FCCInput& In);
	// --- 計器（[CC-NET]・累計）---
	int64 NetUsed = 0, NetStarve = 0, NetDropOver = 0, NetRebuffers = 0, NetDup = 0;
	int64 NetGapFill = 0;                             // 番号の抜けを当て推量で埋めた刻み
	int64 NetSkip = 0, NetCatchUp = 0, NetLate = 0;   // 待った刻み・追い付いた刻み・遅れて届いて捨てた入力
	int32 ClockRegen = 0, ClockAllow = 0;             // 遅い時計の許し: 1 秒に 1 つ（上限 2）= 待った貸しとは別
	int32 RebufferWait = 0;                           // 始まりの溜めを待った刻み（120 = 1 秒で打ち切り）
	bool bExtraStep = false;                          // この刻みの枠で追い付きを 1 つ使った（続けて使わない）
	int64 NetGapJump = 0;                             // 30 刻みを越える抜けを飛ばした回数
	// 🔴 p248（docs/59 C-352 の計器）: 診断だけ。運動は読まない・複製しない・口を足さない。窓 = 機体が [CC-NETQ] の行を出すたびに 0 へ戻す
	int64 QwN = 0, QwSum = 0, QwEmpty = 0, QwGuess = 0, QwSkip = 0, QwLate = 0, QwLateSum = 0;   // 列の深さを見た回数・深さの和・空だった回数・当て推量の刻み・待った刻み・遅れて捨てた数・その遅れの和（刻み）
	int32 QwMin = 9999, QwMax = 0, QwLateMax = 0, QwGuessRunMax = 0;
	int32 GuessRun = 0;                               // 続けて当て推量で踏んだ刻み（列に入力が戻ったら 0）
	int64 NetGuessRuns = 0;                           // 当て推量の区間の数（累計）
	int64 NetWaitAllow = 0;                           // p250: 貸しが上限のとき、遅い時計の許しで待った刻み（累計）
	bool bNetWaitAllow = true;                        // p250c: 許しで待つ（設定の表 xgear.CCNetWaitAllow を、サーバーの機体が書く。運動は cvar を読まない = 監査 β P3b B-2）
	bool bFirstInSeen = false;                        // 最初の入力が届いた（その時の進みを 1 行出す）
	int32 CliFrameOver50 = 0, CliHitchDone = 0;       // 自機: 50 ms を越えたフレーム（窓）・わざと止めた回数
	// 🔴 tune2（docs/78 §5z-19・引き戻しの原因）: 診断だけ。運動は読まない・複製しない。時計 = フレームの長さの和（壁の時計は読まない = N-3）
	double CliDiagClock = 0.0;                        // 自機: 予測を刻んだフレームの長さの和 秒
	double CliLastHitchAt = -100.0;                   // 自機: 最後に 50 ms を越えたフレームの時刻（CliDiagClock）
	float CliLastHitchMs = 0.f;                       // 自機: その長さ ms
	int32 CliHitchLogged = 0;                         // 自機: 長いフレームの行を出した数（上限 80）
	int64 CliDropAtLastCorr = 0;                      // 自機: 前の戻しの時の「作らなかった入力」の累計
	bool bNetFirstHold = true;                        // 🔴 tune2 の直し（設定の表 xgear.CCNetFirstHold を、サーバーの機体が書く）: 最初の入力が届くまで番号を進めない・溜めの待ちも始めない
	int64 NetFirstHold = 0;                           // サーバー: 最初の入力を待って入力なしで踏んだ刻み（証人）
	float CliFrameMaxMs = 0.f;                        // 自機: いちばん長いフレーム（窓）
	void ResetNetQWindow() { QwN = QwSum = QwEmpty = QwGuess = QwSkip = QwLate = QwLateSum = 0; QwMin = 9999; QwMax = QwLateMax = QwGuessRunMax = 0; CliFrameOver50 = 0; CliFrameMaxMs = 0.f; }
	int32 SkipRun = 0, SkipDebt = 0;                  // 続けて待った刻み・待った貸し（追い付ける数）
	bool bGuess = false;                              // この刻みは当て推量（前の入力）で踏む
	int64 NetAcks = 0, NetAckMiss = 0, NetCorr = 0, NetCorrBig = 0, NetReplayed = 0, NetOwnSteps = 0;
	double NetCorrSumCm = 0.0;
	float NetCorrMaxCm = 0.f, NetErrMaxCm = 0.f;
	float NetCorrLastCm = 0.f;           // 最後の戻しの大きさ
	int64 NetStepCapped = 0;             // 自機: 1 フレームの上限（12）を越えて捨てた刻みの数
	int64 NetCorrSwitch = 0;             // 戻しのうち、サーバーが決めた切り替え（動けない・降下・麻痺・速さの倍率）が控えと違っていた物
	float NetCorrSwitchMaxCm = 0.f, NetCorrOtherMaxCm = 0.f;
	float NetCorrWinMaxCm = 0.f, NetErrWinMaxCm = 0.f;   // この窓（機体が行を出すたびに 0 へ戻す）
	// 🔴 p229（宿題 = 形 A の戻しの原因の札）: 手元の診断だけ。運動を変えない・複製しない・口を足さない。読む道具 = tools/net/xgear_corr_cause.py
	//    札の順（上が勝つ）: 0 切り替え（旗・スキルの欄が控えと違う = NetCorrSwitch と同じ条件）/ 1 入力の欠け（S.Rep > 0）/ 2 接触 / 3 外力（押しの残り秒 > 0）/ 4 その他
	struct FCCCorrCause
	{
		uint32 Seq = 0;
		uint8 Cause = 4, Rep = 0;
		uint16 Sw = 0;       // 切り替えの中身: 1 動けない・降下・麻痺の旗 / 2 速さの倍率 / 4 ブースト不可 / 8 飛行の欄 / 16 封印 / 32 押しの残り秒 / 64 突進 / 128 加速パネル / 256 杭の減速（RI1 段 2・監査 穴 d）
		uint8 Ev = 0;        // 証拠: 1 切り替え / 2 入力の欠け / 4 照合の番号までの控えの刻みで押された / 8 その後の控えの刻みで押された / 16 踏み直しの刻みで押された / 32 今の位置で他機が近い / 64 正解の位置で他機が近い / 128 外力
		int32 PushPre = 0, PushPost = 0, PushReplay = 0, Replayed = 0, Others = 0;
		float ErrCm = 0.f, YawErrDeg = 0.f, ShiftCm = 0.f, ExtMine = 0.f, ExtSrv = 0.f, VelMps = 0.f;
		float GapNowCm = 99999.f, GapAckCm = 99999.f;   // いちばん近い他機の船体までのすき間 cm（半径の和を引いた値・負 = 重なり・99999 = 相手の一覧が空）
		float HitchMs = 0.f, HitchAgeS = 99.f;   // 🔴 tune2: 直前の長いフレーム（ms・何秒前か）= 手元の止まりの証拠
		int32 DropIn = 0;                       // 前の戻しからの「作らなかった入力」
		float SpdMine = 1.f, SpdSrv = 1.f;      // 速さの倍率（控え / 正解）
		float ErrZCm = 0.f;                     // 高さの差（控え − 正解）
		uint32 PrevSeq = 0;                     // 前に合った番号
		float ClockS = 0.f;                     // 予測の時計（CliDiagClock）
		int32 WavePush = 0;                     // 🔴 tune2: 踏み直しの中で進む壁に押し出された刻み（相手か味方の壁が届いた = サーバーが決めた動き）
	};
	FCCCorrCause LastCause;              // 最後の戻しの札と証拠（機体が [CC-NETCAUSE] に出す）
	int64 NetCauseN[5] = { 0, 0, 0, 0, 0 };              // 札ごとの回数（和 = NetCorr）
	double NetCauseCm[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 };  // 札ごとの戻しの合計 cm
	int32 NetCauseLogged = 0;            // 1 回ごとの行を出した数（上限 = xgear.CCNetCauseMax・機体が数える）
	// 🔴 完成フェーズ 段 1（docs/86 §3-1）: 固定の刻み。描画は直前の 2 つの刻みの間を補間する（機体が VisRoot に掛ける）
	float FixedDt = 0.f;           // 0 = 前のまま（フレームを最大 20 ms に等分）
	float SimAccum = 0.f;          // 刻みに満たない余り 秒
	FVector PrevSimPos = FVector::ZeroVector;   // 最後の刻みの前の位置
	float PrevSimYaw = 0.f;
	bool bSimPrevValid = false;
	int64 SimSteps = 0;            // 累計の刻み（証人）
	float SimAlpha() const { return (FixedDt > 0.f) ? FMath::Clamp(SimAccum / FixedDt, 0.f, 1.f) : 1.f; }
	static float SimHz();          // xgear.CCSimHz（−1 = XGearCC::SimHzDefault / 0 = 前のまま）
	static bool GroundFollowOn();  // xgear.CCGroundFollow（1 = 足元 3 × 3 点 / 0 = 真下 1 本）
	float HoverCm() const;         // 浮きの高さ cm（xgear.CCHover）

	// ════ 🔴 tune7 段 B（Ric 2026-12-11 16:37）: 操作の試作（xgear.CCProto・既定 切）。人が乗る手元の自機だけ = 機体が毎フレーム bProto と数を書く（運動は cvar を読まない）。
	//    🔴 tune9 段 1（監査 s1 L7）: 型 1（MoveKind）では刻む機体は全部この式。次の刻みへ持ち越す欄（ProtoBounceN・ProtoReturnN・bProtoPrevLock）は状態の一覧・NetOwn・CCApplyNet に在る。ほかの欄は刻みの中だけ / 型 1 の組が使わない（補助 8・周期・見えの出し方 2）
	bool bProto = false;
	// 🔴 tune9 段 1（docs/78 §5z-34・案 B）: 走行の型（機体が毎フレーム GameState::MoveKind から写す = 世界に 1 つ・状態の欄ではない = bFlyTune と同じ）。
	//    1 = 新しい走行 = 刻む機体は全部（人・bot・分身・台本・リグ・網の役を問わず）試作の式で踏む。組 = 機体がコードの表から書く（運動は cvar を読まない）
	uint8 MoveKind = 0;
	struct FProtoCfg
	{
		float IdleMps = 1.5f;      // 無操作の牛歩の速さ m/s
		float NormK = 0.70f;       // 通常（W）の最高速 = 役の最高速 × これ
		float AccK = 1.f;          // W の加速 = 役の加速 × これ
		float ThrustMps2 = 16.f;   // ブースト（Space）= 後ろから押す力 m/s²（船体の向きへ）
		float BoostK = 1.15f;      // ブーストの行き着く速さ = 役の最高速 × これ（抗力 = 押す力 ÷ これ）
		float SlideGrip = 1.2f;    // ブーストの間の横すべりの収まり /s（小さい = よく滑る・地上は役の組の値のまま）
		float BrakeK = 1.f;        // ブレーキ（Ctrl）= 組のブレーキ × これ
		float CoastMps2 = 8.f;     // 目標より速い時に落ちる率 m/s²（Space を離した後・W を離した後）
		float Bounce = 0.55f;      // 壁の跳ね返り（面へ向かう速さの何倍で戻るか・Space の間だけ）
		float BounceMinMps = 4.f;   // これより遅い当たりは跳ね返らない（前の壁の応答 = 沿って滑る。1.5 では押し付けたまま小さく跳ね続けた）
		float BounceCutS = 0.45f;  // 補助 1・4 の窓 秒
		float ReturnK = 1.f;       // Shift を離した後 0.6 秒の舵の利きの倍率（向き直りの速さ）
		float TurnK = 1.f;         // 舵の利きの倍率（試作の間ずっと）
		float SlideCapK = 0.85f;   // 補助 2: 横すべりがブーストの速さ × これ を超えたら収まりを 4 倍に
		int32 Assist = 15;         // 補助のビット: 1 跳ね返った直後は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5 / 8 続けて跳ね返るほど下限を上げる（押し付けたまま跳ね続けない）
		bool bBoostFx = true;      // Space の間 bBoosting を立てる = 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）をそのまま出す
		// 🔴 tune8（Ric 2026-12-12 00:34「加速ターボ力を機体がその時出しているスピードに応じて強くなるようにしてください。早ければもっと早くという循環です。」）
		int32 BoostMode = 0;       // 0 = tune7（一定の押す力 − 速さに比例の抗力）/ 1 = tune8（押す力が速さに応じて強くなる + 速さの上限）
		float FbBaseK = 1.f;       // tune8: 押す力 m/s² = 役の加速 × (FbBaseK + FbGain × 速さ ÷ 役の最高速)
		float FbGain = 0.5f;       // tune8: 速さに応じて強くなる分（0 = 一定の押す力）
		float CapK = 1.8f;         // tune8: 速さの上限 = 役の最高速 × これ（手前 15% で押す力をなめらかに 0 へ）。≤ 0 = 上限なし = 技術の天井 CeilMps
		float CeilMps = 60.f;      // tune8: 上限なしの時の技術の天井 m/s（盤面の差し渡し 467 m を 8 秒・当たりは連続の掃引 = 抜けないが、それより上は試していない）
		float BounceMaxMps = -1.f; // tune8: 跳ね返りで戻る速さの上限 m/s（< 0 = 無し）
		// 🔴 tune8 3 回目（Ric 2026-12-12「スペースキーは以前と変わらず一定加速、押し続けで定期的に加速周期あり」）= BoostMode 2
		float BaseAccK = 0.16f;    // Space の一定の押す力 = 役の加速 × これ（どの速さでも同じ・巡航の速さまで）
		float PulseSec = 0.25f;    // 周期の加速の長さ 秒（押した瞬間と、その後 PeriodSec ごと）
		float PeriodSec = 2.4f;    // 周期 秒
		float PulseK = 1.f;        // 周期の加速の強さ = 今の操作のブーストの加速（役の加速 × BoostAccK）× これ
		float CruiseK = 0.88f;     // 一定の押す力が届く速さ = 上限 × これ（周期の加速が上限まで持ち上げる）
		float OverDecK = 0.08f;    // 巡航より速い間に落ちる率 = 役の加速 × これ
		int32 BoostFxMode = 1;     // 今のブーストの見え（画角 +8° ほか）: 1 = Space の間ずっと / 2 = 周期の加速の間だけ
		bool bBounceAlways = false; // Space を押していなくても跳ね返る
		bool bZoneBounce = false;   // 敵の拠点の手前の見えない壁でも跳ね返る
		// 🔴 tune8 4 回目（Ric 2026-12-12「全てのロールはブースト後 2.0 秒で最高速度に至る」「ブースト後の段階的な加速は走行において不要」）
		float RampSec = 0.f;       // > 0 = Space の一定の押す力 = (上限 − 牛歩の速さ) ÷ これ = 止まった所（牛歩）から これ 秒で上限 / 0 = 3 回目（役の加速 × BaseAccK）
		bool bPulseOn = true;      // 周期の加速を入れるか（4 回目の組 = 切）
	};
	FProtoCfg Proto;
	bool bProtoBoost = false, bProtoPrevLock = false;   // Space で浮いている・前の刻みの Shift
	int32 ProtoBounceN = 0, ProtoReturnN = 0;           // 跳ね返りの後の窓・Shift を離した後の窓（残りの刻みの数）。🔴 tune9 段 1: 秒から刻みの数へ（状態の一覧と持ち主へ配る欄 = 丸めの食い違いが出ない = 監査 c）
	float ProtoBounceHeat = 0.f;                         // 補助 8: 続けて跳ね返った熱（跳ね返るたびに +1・1.5 秒で 1 減る）
	float ProtoLastPushMps2 = 0.f, ProtoCapMps = 0.f;   // 計器（tune8）: 最後の刻みの押す力・今の速さの上限
	// 🔴 tune8 3 回目: 周期の時計（Space を押してからの秒・離すと 0）・今 周期の加速の中か
	float ProtoPulseClk = 0.f;
	bool bProtoPulse = false;
	bool bProtoRampDone = false;   // 🔴 tune8 4 回目: その時の行き着く速さ（周期の加速の間 = 上限・ほか = 巡航）に着いた印（見えの出し方 2 = 着くまでだけ）。Space を離す / その 90% を切る / 前の刻みを試作の式で踏んでいない時に外れる
	int64 ProtoStepMark = -1;   // この刻みを試作の式で踏んだ時の刻みの番号（SimSteps）。跳ね返りの側が「今の刻みと同じか」を見る = 宙・飛行の刻みで古い値が効かない
	int32 ProtoPulses = 0, ProtoZoneBounces = 0;        // 計器: 周期の加速の回数・見えない壁で跳ね返った回数
	// 計器: 最後の当たり（面へ 1 m/s より速い当たりだけ数える）= 通し番号・種類（0 壁 / 2 見えない壁）・当たる前の速さ・面へ向かう速さ・跳ね返ったか・Space を押していたか
	int32 ProtoHitSerial = 0, ProtoHitKind = 0;
	float ProtoHitInMps = 0.f, ProtoHitIntoMps = 0.f;
	bool bProtoHitBounced = false, bProtoHitSpace = false;
	bool bProtoHitRim = false; int32 ProtoRimSlides = 0, ProtoWaveBounces = 0;   // 🔴 tune9 段 2（診断だけ）: 最後の当たりが落とし口の縁（滑った）か・縁で滑った回数・進む壁で跳ね返った回数
	float ProtoLastBounceMps = 0.f, ProtoPeakSideMps = 0.f;   // 計器: 最後の跳ね返りで戻った速さ・横すべりの最大
	int32 ProtoBounces = 0;                              // 計器: 跳ね返った回数
	int64 ProtoSteps = 0, ProtoBoostSteps = 0;           // 計器: 試作の式で踏んだ刻み・そのうち Space の刻み
	bool ProtoEnter();                                   // この刻みを試作の式で踏むか（踏まない場面 = 動けない・自動着地・飛行・降下・突進・組 0・bot・台本・Local でない）
	void ProtoGround(float Dt, float YawDeg, const FVector& Fwd, const FVector& Right, FRotator& NewRot);
	void ProtoBoostFb(float Dt, float T, bool bBounceWin, float& VF, float& VR);   // tune8: 押す力が速さに応じて強くなるブースト（BoostMode 1）
	void ProtoBoostPulse(float Dt, float T, bool bBounceWin, float& VF, float& VR);   // tune8 3 回目: 一定の押す力 + 周期の加速（BoostMode 2）
	bool ProtoZoneBounce(float Nx, float Ny, float Vn);   // tune8 3 回目: 敵の拠点の手前の見えない壁で跳ね返す（true = 跳ね返した = 前の「内向きの速度を消す」を通らない）
	bool ProtoBounce(const FVector& N2, float Into, bool bRimSlide = false);     // 🔴 tune9 段 2: bRimSlide = 落とし口の縁（跳ね返さず前の「滑る」）/ 壁: 跳ね返す（組 0〜5 = Space の間だけ・組 6〜8 = Space なしでも。true = 跳ね返した = 前の壁の応答を通らない）
	// 🔴 tune9 段 1 の測る道具（診断だけ = 状態の欄ではない・運動の式は読まない）
	int32 SpdLogEvery = 0;                               // ② > 0 = その刻みごとに [CC-SPD] を出す（機体が書く = サーバーの遠くの機体・自機の予測・台本の機体だけ・踏み直しの刻みは出さない）
	void LogSpdStep(uint32 Seq);
	FVector ProtoLastBouncePos = FVector::ZeroVector;    // 最後の跳ね返りの位置（船体の中心・世界 cm）と面の向き（自由な側へ）= 他機の見えの測り
	FVector2D ProtoLastBounceNrm = FVector2D::ZeroVector;
	int64 NetV0N = 0, NetV0Over = 0;                    // ④ 照合（Rep = 0 = 番号のときの姿）の回数・速さの差が 0.05 m/s を越えた回数
	double NetV0Sum = 0.0;
	float NetV0Max = 0.f, NetV0WinMax = 0.f;             // 速さの差の最大 m/s（累計・窓）
	struct FFloor { float Z = 0.f; FVector N = FVector::UpVector; int32 NHit = 0; int32 NHeld = 0; FVector RimDirW = FVector::ZeroVector; int32 NRim = 0; };   // NHeld = 落とし口の縁で面の高さを置いた標本の数・🔴 段 3: RimDirW = 縁（中心より高い床板の標本）から中心への向き
	FFloor SampleFloor(const FVector& Center, float YawDeg) const;   // 船体の足元 3 × 3 点の床（機体の置き直しも使う）
	// 🔴 RI1 段 2（DESIGN_ri1.md §14.4・§14.14 破-2）: スローフィールドの杭（区画の種類 8）。機体が毎フレーム入れる（配られた区画・本人の場は除く・始め − 0.5 〜 終わり + 0.5 秒の内 = 広く入れ、決めは刻みの中）。
	//    🔴 段 2b（docs/100 §12.3）: 刻みの中で、刻みの時計の時刻で XGearCCStake::OnField（場の床の上に居るか）= 両側で同じ判定。乗っている刻み = 状態 StakeSlowClk を「この刻み + 出た後の秒ぶん」・StakeSlowPct = 倍率 %。
	//    自陣の拠点の区画の中は効かない（進む壁と同じ表 OwnBaseCm）。🔴 運動は口（xgear.CCRi）を読まない = 区画が在る時だけ別の関数（/fp:fast = 前の式の並びを変えない）
	int32 NStake = 0;
	FVector StakePosCm[4];
	float StakeRm[4] = { 0.f, 0.f, 0.f, 0.f };
	float StakeT0S[4] = { 0.f, 0.f, 0.f, 0.f };     // 置いたサーバーの時刻（効き始め = ここから XGearCCStake::EffectSec 秒）
	float StakeEndS[4] = { 0.f, 0.f, 0.f, 0.f };    // 終わり（ここで効かなくなる）
	float StakeHoldS[4] = { 0.f, 0.f, 0.f, 0.f };   // 出た後も遅い秒（配られた値 = 区画の Len）
	int32 StakePctIn[4] = { 100, 100, 100, 100 };  // 倍率 %（自チームの場 = AllyPct / 相手の場 = FoePct）
	int32 StakeSlowClk = 0;        // 状態の欄: この刻みの時計より前の刻みは遅い（0 = 遅くない）
	int32 StakeSlowPct = 0;        // 状態の欄: 遅い間の倍率 %
	float StakeKStep = 1.f;        // 計器: 最後の刻みの杭の倍率
	int32 StakeGeoDiag(float& OutDistM) const;   // 🔴 RI1 段 2b の計器（読むだけ）: 場の円の内に居るか（場ごとのビット・置いてから終わりまで）と、いちばん近い場の中心までの m（場が無い = −1）
	bool bStakeTouchStep = false;  // 最後の刻みで場の床の上に居た（刻みの中だけ・状態ではない）= HUD の字「スローフィールドの上」/「あと x 秒」
	int64 StakeTouchSteps = 0, StakeSlowSteps = 0;   // 証人: 乗っていた刻み・遅かった刻み
	int32 StakeAdopts = 0;         // 計器（照合）: 終わりの刻みの差が許しの内 = 正解の値を写した回数
	bool StakeSlowNow() const { return StakeSlowClk > 0 && StakeSlowPct > 0 && ClkStep < StakeSlowClk; }   // 最後の刻みで遅いか（規則の旗 128 が読む）
	bool StakeSlowShown() const { return StakeSlowNow() && StakeKStep < 1.f; }   // 🔴 RI1 段 2（実装の監査の気づき）: 最後の刻みで杭の減速が効いた（自陣の拠点の中 = 効かない = 立てない）= 旗 128・bot の「遅い」= 見え = 判定
	float StakeSlowLeftSec() const { return (StakeSlowNow() && FixedDt > 0.f) ? float(StakeSlowClk - ClkStep) * FixedDt : 0.f; }   // 🔴 RI1 段 2: 場の減速の残り（秒・乗っている間は出た後の 2 秒のまま）
#if !UE_BUILD_SHIPPING
	bool DebugWavePushAt(const FVector& At, FVector& OutDelta);      // 計器（台本 62・63 = RI1 段 1d）: その位置に居たら進む壁の押し出しが動かす量（WavePush をそのまま呼ぶ・速さと数えは戻す）
#endif

private:
	float GroundZ() const;
	void StepOnce(float Dt);       // 1 刻みぶん進める（TickComponent が長いフレームを割って呼ぶ）
	float RoadFactor();            // 🔴 docs/78 §5t: 追い風の道の倍率（StepOnce の外）
	float PanelFactor(float Dt);  // 🔴 docs/78 §5z-17: 加速パネル（自分で置く・踏む・蹴り・残り）を 1 刻み進めて倍率を返す
	float StakeFactor();           // 🔴 RI1 段 2: スローフィールド（床の上か・遅い間か）を 1 刻み進めて倍率を返す（StepOnce の外）
	void StakeBite(float T, float VF, float VNorm, float& Target, float& Rate) const;   // 🔴 段 2b: 型 1 の地上（ブーストなし）へ場の減速を確かに効かせる
	float StakeBiteCap(float Sp2, float VCap, float Want, float Dt) const;              // 🔴 段 2b: 型 1 のブースト（ProtoBoostPulse）の上限の食いつき
	float StakeBiteRate(float Rate) const;                                             // 🔴 段 2b: 型 0 の速さの戻り
	void StakeBiteEnv(float Dt);                                                       // 🔴 段 2b: 型 0 の頭打ち
	void PanShortApply(float& VF, float Target, float ThrK, float Dt);   // 🔴 tune3: 新しい形の速さ（StepOnce の外 = 前の式の並びを変えない）
	void WavePushRuns(const FVector& Cur, FVector& Delta);         // 🔴 RI1 段 1d: 節の並びごとの四角の押し出し（WavePush の頭から分かれる）
	void WavePush(const FVector& Cur, FVector& Delta, float Dt);   // 🔴 docs/78 §5t: 進む壁の押し出し（StepOnce の外 = /fp:fast で前の式の並びを変えない）
	void ConsumeServerInput();     // 🔴 段 2: サーバーが 1 刻みに入力を 1 つだけ使う
	int32 ServerPlan();            // 0 = この刻みは踏まない（待つ）/ 1 = 踏む / 2 = 踏んで、もう 1 つ追い付く
	float FallVz = 0.f;            // 床が無いときの落下の速さ cm/s
	float Grip() const;
	float Lag() const;
	float KV() const;
	float VRef() const;
};
