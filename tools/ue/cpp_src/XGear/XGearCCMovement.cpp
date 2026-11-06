#include "XGearCCMovement.h"
#include "XGearCCTuning.h"
#include "Components/PrimitiveComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

#include "HAL/IConsoleManager.h"

using namespace XGearCC;

// ---- 乗り味のノブ（-1 = XGearCCTuning の値）。確認部屋で Ric が動かす ----
static float GXGearCCGrip = -1.f;
static FAutoConsoleVariableRef CVarXGearCCGrip(TEXT("xgear.CCGrip"), GXGearCCGrip,
	TEXT("CC 舵: 横すべりの収まる速さ 1/s（-1 = 既定 3 / 大きいほど滑らない）"));
static float GXGearCCRudderLag = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRudderLag(TEXT("xgear.CCRudderLag"), GXGearCCRudderLag,
	TEXT("CC 舵: 舵の遅れ s（-1 = 既定 0.25）"));
static float GXGearCCRudderKV = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRudderKV(TEXT("xgear.CCRudderKV"), GXGearCCRudderKV,
	TEXT("CC 舵: 最高速で舵の利きが (1 − これ) 倍（-1 = 既定 0.45）"));
static float GXGearCCRudderVRef = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRudderVRef(TEXT("xgear.CCRudderVRef"), GXGearCCRudderVRef,
	TEXT("CC 舵: これ未満の速さでは舵の利きが速さに比例 m/s（-1 = 既定 3 / 0 = 止まっていても曲がれる = 戦車）"));
static float CCGrip() { return GXGearCCGrip >= 0.f ? GXGearCCGrip : GripPerSec; }
static float CCLag() { return GXGearCCRudderLag >= 0.f ? FMath::Max(GXGearCCRudderLag, 0.01f) : RudderLagSec; }
static float CCKV() { return GXGearCCRudderKV >= 0.f ? GXGearCCRudderKV : RudderKV; }
static float CCVRef() { return GXGearCCRudderVRef >= 0.f ? GXGearCCRudderVRef : RudderVRef; }

UXGearCCMovement::UXGearCCMovement()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UXGearCCMovement::StopNow()
{
	Velocity = FVector::ZeroVector;
	YawRateDeg = 0.f;
	FwdSpeedMps = 0.f;
	SideSpeedMps = 0.f;
	Throttle = 0.f;
	Steer = 0.f;
	bBrake = false;
}

float UXGearCCMovement::GroundZ() const
{
	// 真下の床（cm）。自分の位置から下を見る = 当たらなければいまの高さを保つ
	const FVector From = UpdatedComponent->GetComponentLocation();
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearCCHover), false, GetOwner());
	if (GetWorld()->LineTraceSingleByChannel(Hit, From, From - FVector(0.f, 0.f, 5000.f), ECC_Visibility, Params))
	{
		return Hit.ImpactPoint.Z;
	}
	return From.Z - HalfHeightCm - HoverM * M2Cm;
}

void UXGearCCMovement::TickComponent(float DeltaTime, ELevelTick TickType,
                                     FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!UpdatedComponent || ShouldSkipUpdate(DeltaTime) || DeltaTime <= 0.f)
	{
		return;
	}
	// 長い 1 フレーム（スクリーンショットの取得など）は小さな刻みに割って全部進める。時間を捨てない
	// （捨てると、同じ道のりの所要時間がフレームの長さで変わる = 計測が計器を測る）。上限 0.25 秒ぶん
	const float Total = FMath::Min(DeltaTime, 0.25f);
	const int32 NSub = FMath::Max(1, FMath::CeilToInt(Total / 0.02f));
	const float Dt = Total / float(NSub);
	for (int32 Sub = 0; Sub < NSub; ++Sub)
	{
		StepOnce(Dt);
	}
	UpdateComponentVelocity();
}

void UXGearCCMovement::StepOnce(float Dt)
{
	const FRotator Rot = UpdatedComponent->GetComponentRotation();
	const FVector Fwd = FRotator(0.f, Rot.Yaw, 0.f).Vector();
	const FVector Right(-Fwd.Y, Fwd.X, 0.f);

	// ---- 前後 ----
	float VF = FVector::DotProduct(Velocity, Fwd) / M2Cm;
	float VR = FVector::DotProduct(Velocity, Right) / M2Cm;
	const float T = FMath::Clamp(Throttle, -1.f, 1.f);
	float Target = (T >= 0.f) ? T * VMaxMps : T * VMaxMps * RevRatio;
	float Rate;
	if (bBrake)
	{
		Target = 0.f;
		Rate = BrakeAcc;
	}
	else if (FMath::IsNearlyZero(T))
	{
		Rate = CoastAcc;
	}
	else if (FMath::Abs(Target) > FMath::Abs(VF) && (Target * VF >= 0.f))
	{
		Rate = AccMps2;                     // 同じ向きへ速くする
	}
	else
	{
		Rate = BrakeAcc;                    // 逆向きへ入れた・目標より速い = 止める側
	}
	VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);

	// ---- 横すべり ----
	VR *= FMath::Exp(-CCGrip() * Dt);
	// 合計の速さ（前後 + 横）を最高速で頭打ちにする。横すべりのぶん前後が落ちる = 曲がると少し遅くなる。
	// これが無いと、舵いっぱいの旋回で合計の速さが最高速を 6% 超えた（計測で見つけた = 旋回の点の円の当てはめ ≠ v/ω）
	if (VF > 0.f && VF * VF + VR * VR > VMaxMps * VMaxMps)
	{
		VF = FMath::Sqrt(FMath::Max(0.f, VMaxMps * VMaxMps - VR * VR));
	}

	// ---- 舵 ----
	const float Spd = FMath::Abs(VF);
	const float Auth = (CCVRef() > 0.f ? FMath::Min(1.f, Spd / CCVRef()) : 1.f)
		* (1.f - CCKV() * FMath::Min(1.f, Spd / FMath::Max(VMaxMps, 0.1f)));
	const float WCmd = FMath::Clamp(Steer, -1.f, 1.f) * Omega0Deg * Auth * (VF >= 0.f ? 1.f : -1.f);
	YawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / CCLag()));
	const FRotator NewRot(0.f, Rot.Yaw + YawRateDeg * Dt, 0.f);

	// 速度は世界の中のベクトルとして持つ（向きが先に回る → 次のフレームで横の成分が出る = 横すべり）
	Velocity = (Fwd * VF + Right * VR) * M2Cm;
	FwdSpeedMps = VF;
	SideSpeedMps = VR;

	// ---- 床からの高さ ----
	const float WantZ = GroundZ() + HoverM * M2Cm + HalfHeightCm;
	FVector Delta = Velocity * Dt;
	Delta.Z = WantZ - UpdatedComponent->GetComponentLocation().Z;

	FHitResult Hit;
	SafeMoveUpdatedComponent(Delta, NewRot.Quaternion(), true, Hit);
	if (Hit.IsValidBlockingHit())
	{
		// 壁: 面へ向かう成分を捨て、沿う成分は少し失う（止まり切らない = 擦って進める）
		const FVector N2 = FVector(Hit.Normal.X, Hit.Normal.Y, 0.f).GetSafeNormal();
		if (!N2.IsNearlyZero())
		{
			++WallHits;
			LastHitSpeedMps = Velocity.Size2D() / M2Cm;
			const float Into = FVector::DotProduct(Velocity, N2);
			if (Into < 0.f)
			{
				Velocity -= N2 * Into;
				Velocity *= (1.f - WallScrub * FMath::Clamp(-Into / FMath::Max(LastHitSpeedMps * M2Cm, 1.f), 0.f, 1.f));
			}
		}
		SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
	}
	Velocity.Z = 0.f;
}
