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

	// 入力（機体が毎フレーム書く。-1〜1）
	float Throttle = 0.f;
	float Steer = 0.f;
	bool bBrake = false;

	// 計器（読むだけ）
	float YawRateDeg = 0.f;        // いまの舵の利き °/s
	float FwdSpeedMps = 0.f;       // 前後の速さ（後退は負）
	float SideSpeedMps = 0.f;      // 横すべりの速さ
	int32 WallHits = 0;            // 壁に当たった回数（累計）
	float LastHitSpeedMps = 0.f;   // 直近に壁へ当たったときの速さ

	void StopNow();                // 速度と舵を 0 に（置き直しのとき）

private:
	float GroundZ() const;
	void StepOnce(float Dt);       // 1 刻みぶん進める（TickComponent が長いフレームを割って呼ぶ）
};
