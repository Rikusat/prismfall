// XGearMovementComponent — 反重力浮遊移動（docs/02 §1c / D-2 裁定 = FloatingPawnMovement 拡張）
// 接地摩擦・車輪・転倒は扱わない。減速は hover_drag のみ（§1c.2「ノックバックがよく滑る」の根拠）。
// slope_accel（§1c.1 / 省略不可の項）は平地スパイクでは効かないため未実装 — ステージ導入時に追加する。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/FloatingPawnMovement.h"
#include "XGearMovementComponent.generated.h"

UCLASS()
class XGEAR5_API UXGearMovementComponent : public UFloatingPawnMovement
{
	GENERATED_BODY()

public:
	UXGearMovementComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
	                           FActorComponentTickFunction* ThisTickFunction) override;

	// 🔴 C-2P（PRISMFALL の直し C）: 古い移動の道（bot）の掃引が続けて止められている秒・最後に当たった面の法線。bot の頭（XGearBotBrain）が読む
	float BlockedSec = 0.f;
	float BlockClearSec = 0.f;
	FVector BlockNormal = FVector::ZeroVector;
	// 🔴 C-2P 計測の口: 機体ごとの掃引の費用（xgear.GTProbe 1 のときだけ足す）・最後の掃引の結果（めり込みで始まったか・当たった形・法線・深さ）。
	//   bot の頭の [BOT-STUCK]（進まない bot の証人）が読んで 0 に戻す。動きは変えない
	double GTMoveSec = 0.0;
	int32 GTMoveN = 0;
	bool bLastBlock = false, bLastPen = false;
	FVector LastHitN = FVector::ZeroVector;
	float LastPenDepth = 0.f, LastHitTime = 1.f;
	TWeakObjectPtr<class UPrimitiveComponent> LastHitComp;
	float PenSec = 0.f;
	int32 PenFrames = 0, BlockFrames = 0, MoveFrames = 0;
	// 外部（クラッシュ解決・ダッシュ）からの瞬間速度変化。cm/s
	void AddVelocityCms(const FVector& DeltaVCms) { Velocity += DeltaVCms; }

private:
	float GroundZ() const;   // 真下の地面 Z（cm）。未ヒット時は 0
	float GroundZSloped(const FVector& V) const;   // + 進行方向の前方プローブ（F-2 登坂 docs/25 §6e）
	void TickHandlingV2(class AXGearPawn* P, float Dt);   // docs/18 v2 力学（縦横・ドリフト・壁）
	void ApplyHoverZ(float Dt, FVector& V);               // 高度 PD（v1/v2 共有）
	// v49 §1: 接触した段の天面が乗越え高以内か（XG_WALL・天面不明 = 不可）。OutRiseM = 段高（m）
	// v50.3 §3: OutWhy = 拒否理由（テレメトリ用・nullptr 終端の静的文字列）
	bool CanStepOver(const FHitResult& Hit, float& OutRiseM, const TCHAR** OutWhy = nullptr) const;
	float StepKeepLogT = -10.f;   // [STEP] 接触帳簿のレート制限（プレイヤーのみ・1s）
	float StepFailLogT = -10.f;   // v50.3 [STEP-FAIL] のレート制限（0.5s）

	// 🔴 v62-8 §4 の計器 [STEP-STOP]: Ric の「段差で**必ず停止する**」を**速度で定義して測る**。
	//   接触の瞬間に entry を控え、V62S::StopSampleSec 後の残速度と比べる。
	//   落ち込みが StopLossK 未満 or 残速度が StopAbsMps 未満なら「止まった」と主張する。
	//   これがないと「乗り越えたが遅くなった」「跳ね返された」を区別できない（体感の正体が分からない）。
	void NoteContact(const FHitResult& Hit, float EntryMps, float RiseM, float EntryDeg,
	                 const TCHAR* Action);
	void TickStopWatch(float Dt);
	float   StopWatchT   = -1.f;      // >=0 = 計測中の経過[s]
	float   StopEntryMps = 0.f;
	float   StopRiseM    = 0.f;
	float   StopEntryDeg = 0.f;
	FString StopWhat;
	const TCHAR* StopAction = nullptr;
};
