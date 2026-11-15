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

	// 計器（読むだけ）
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

	void StopNow();                // 速度と舵を 0 に（置き直しのとき）
	static bool GroundFollowOn();  // xgear.CCGroundFollow（1 = 足元 3 × 3 点 / 0 = 真下 1 本）
	float HoverCm() const;         // 浮きの高さ cm（xgear.CCHover）

	struct FFloor { float Z = 0.f; FVector N = FVector::UpVector; int32 NHit = 0; int32 NHeld = 0; };   // NHeld = 落とし口の縁で面の高さを置いた標本の数
	FFloor SampleFloor(const FVector& Center, float YawDeg) const;   // 船体の足元 3 × 3 点の床（機体の置き直しも使う）

private:
	float GroundZ() const;
	void StepOnce(float Dt);       // 1 刻みぶん進める（TickComponent が長いフレームを割って呼ぶ）
	float FallVz = 0.f;            // 床が無いときの落下の速さ cm/s
};
