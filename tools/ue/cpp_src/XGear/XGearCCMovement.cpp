#include "XGearCCMovement.h"
#include "XGearGTProbe.h"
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
// ---- 坂（C-2N-B）----
static int32 GXGearCCGroundFollow = 1;
static FAutoConsoleVariableRef CVarXGearCCGroundFollow(TEXT("xgear.CCGroundFollow"), GXGearCCGroundFollow,
	TEXT("CC 床: 1 = 動いた後の位置で船体の足元 3×3 点を読み、いちばん高い床 + 浮き に置く・床に近い面は壁に数えない（既定）/ 0 = 真下 1 本（C-2 の作り = 陰性対照）"));
static float GXGearCCHover = -1.f;
static FAutoConsoleVariableRef CVarXGearCCHover(TEXT("xgear.CCHover"), GXGearCCHover,
	TEXT("CC 床: 浮きの高さ m（-1 = 既定 0.15）"));
static float GXGearCCStepMax = -1.f;
static FAutoConsoleVariableRef CVarXGearCCStepMax(TEXT("xgear.CCStepMax"), GXGearCCStepMax,
	TEXT("CC 床: 足元の標本を床に数える上限 = 中心の床 + これ m（-1 = 既定 0.6。遮蔽の天板 1.8m・柵は数えない）"));
static float CCStepMaxCm() { return (GXGearCCStepMax >= 0.f ? GXGearCCStepMax : 0.6f) * M2Cm; }
// 🔴 C-2P（Ric 2026-11-15・docs/83 D6 = 落とし口と鎖の筒）: 足元の床が今の高さより CCFallMin m より下 = 1 刻みで置き直さず、重力で落ちる。
//    坂（7.9°）の 1 刻みの下がりは 3.5cm = 掛からない。0 = 前の作り（下 50m の内の床へ 1 刻みで置き直す）
static int32 GXGearCCFall = 1;
static FAutoConsoleVariableRef CVarXGearCCFall(TEXT("xgear.CCFall"), GXGearCCFall,
	TEXT("CC 床: 1 = 足元の床が今より xgear.CCFallMin m 以上 下のとき重力で落ちる（既定・落とし口）/ 0 = 前の作り（1 刻みで下の床へ置き直す）"));
static float GXGearCCFallMin = 1.0f;
// 🔴 C-2P（Ric 2026-11-15・docs/78 §5c.4）: 縁の落下止め（見えない箱 = タグ CC_FENCE）に当たったときの止まり方。
//    条件 =「止まり方が急でないこと（縁に沿って滑る）」。壁（遮蔽・胸壁 = 見える物）は前のまま（擦る = WallScrub）。
//    xgear.CCEdgeScrub = 縁で失う速さの割合（既定 0 = 擦らない / −1 = 壁と同じ 0.35）・xgear.CCEdgeAlign = 機首を縁に沿う向きへ寄せる速さ 1/s（既定 4・0 = 寄せない）
static float GXGearCCEdgeScrub = 0.f;
static FAutoConsoleVariableRef CVarXGearCCEdgeScrub(TEXT("xgear.CCEdgeScrub"), GXGearCCEdgeScrub,
	TEXT("CC 縁の落下止め: 当たったときに失う速さの割合（既定 0 = 擦らない・-1 = 壁と同じ）"));
static float GXGearCCEdgeAlign = 4.f;
static FAutoConsoleVariableRef CVarXGearCCEdgeAlign(TEXT("xgear.CCEdgeAlign"), GXGearCCEdgeAlign,
	TEXT("CC 縁の落下止め: 押し付けている間、機首を縁に沿う向きへ寄せる速さ 1/s（既定 4 = 0.25 秒で 63%・0 = 寄せない）"));
static FAutoConsoleVariableRef CVarXGearCCFallMin(TEXT("xgear.CCFallMin"), GXGearCCFallMin, TEXT("CC 床: 落下に切り替わる段差 m（既定 1.0）"));
static int32 GXGearCCWallLog = 0;
static FAutoConsoleVariableRef CVarXGearCCWallLog(TEXT("xgear.CCWallLog"), GXGearCCWallLog, TEXT("CC instrument: 1 = log every wall hit (position, what was hit, normal). Default 0"));
static int32 WallLogN = 0;
static int32 GXGearCCDropEdgeHold = 1;
static FAutoConsoleVariableRef CVarXGearCCDropEdgeHold(TEXT("xgear.CCDropEdgeHold"), GXGearCCDropEdgeHold,
	TEXT("CC 床: 落とし口の縁で高さを保つ（既定 1）。足元の標本の一部が 1m 以上 下の床（穴の底）を見ている間、その標本には残りの標本の面の高さを置く。0 = 前の作り（坂の上の穴の縁で 1 刻み沈む = 陰性対照）"));
bool UXGearCCMovement::GroundFollowOn() { return GXGearCCGroundFollow != 0; }
float UXGearCCMovement::HoverCm() const { return (GXGearCCHover >= 0.f ? GXGearCCHover : HoverM) * M2Cm; }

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
	FallVz = 0.f;          // 🔴 C-2P: 置き直し = 落ちている途中の速さも消す（消さないと置いた先で 1 刻み沈む）
	bDropping = false;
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
	return From.Z - HalfHeightCm - HoverCm();
}

UXGearCCMovement::FFloor UXGearCCMovement::SampleFloor(const FVector& C, float YawDeg) const
{
	// 船体の足元 3 × 3 点（前後 = ±半長・左右 = ±半幅）で真下の床を読む。
	//   中心の床を基準に、基準 + StepMax より高い標本（遮蔽の天板・柵）は床に数えない。基準 − StepMax より低い標本（縁の外の空洞）は面の当てはめに使わない。
	//   いちばん高い床 = 船体の高さ（坂の付け根で前の角が刺さらない）。面 = 前後の列・左右の列の高さの差から。
	FFloor Out;
	const FVector Fwd = FRotator(0.f, YawDeg, 0.f).Vector();
	const FVector Right(-Fwd.Y, Fwd.X, 0.f);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(XGearCCFloor), false, GetOwner());
	const float Top = C.Z + HalfHeightCm + 60.f;   // 船体の上 + 0.6m から下を見る（頭上の水道橋 z 10m には届かない）
	float Z[3][3];
	bool Ok[3][3];
	for (int32 i = 0; i < 3; ++i)
	{
		for (int32 j = 0; j < 3; ++j)
		{
			const FVector P = C + Fwd * (float(i - 1) * HalfLenCm) + Right * (float(j - 1) * HalfWidCm);
			FHitResult H;
			Ok[i][j] = GetWorld()->LineTraceSingleByChannel(H, FVector(P.X, P.Y, Top), FVector(P.X, P.Y, Top - 5000.f),
			                                                 ECC_Visibility, Params) && H.ImpactNormal.Z >= 0.5f;
			Z[i][j] = Ok[i][j] ? float(H.ImpactPoint.Z) : -1e9f;
		}
	}
	const float Step = CCStepMaxCm();
	const float Ref = Ok[1][1] ? Z[1][1] : (C.Z - HalfHeightCm - HoverCm());
	float MaxZ = -1e9f;
	float RowSum[3] = { 0.f, 0.f, 0.f }, ColSum[3] = { 0.f, 0.f, 0.f };
	int32 RowN[3] = { 0, 0, 0 }, ColN[3] = { 0, 0, 0 };
	for (int32 i = 0; i < 3; ++i)
	{
		for (int32 j = 0; j < 3; ++j)
		{
			if (!Ok[i][j] || Z[i][j] > Ref + Step)
			{
				continue;                                   // 床が無い・高すぎる（遮蔽の天板・柵）
			}
			if (Z[i][j] >= Ref - Step)
			{
				MaxZ = FMath::Max(MaxZ, Z[i][j]);
				RowSum[i] += Z[i][j]; ++RowN[i];
				ColSum[j] += Z[i][j]; ++ColN[j];
				++Out.NHit;
			}
		}
	}
	if (Out.NHit == 0)
	{
		return Out;
	}
	Out.Z = MaxZ;
	auto Slope = [](const float* S, const int32* N, float Half) -> float
	{
		// 前（2）− 後（0）。片方が無ければ中（1）との差を半分の距離で
		if (N[2] > 0 && N[0] > 0) { return (S[2] / N[2] - S[0] / N[0]) / (2.f * Half); }
		if (N[2] > 0 && N[1] > 0) { return (S[2] / N[2] - S[1] / N[1]) / Half; }
		if (N[1] > 0 && N[0] > 0) { return (S[1] / N[1] - S[0] / N[0]) / Half; }
		return 0.f;
	};
	const float dL = Slope(RowSum, RowN, FMath::Max(HalfLenCm, 1.f));
	const float dW = Slope(ColSum, ColN, FMath::Max(HalfWidCm, 1.f));
	Out.N = (FVector::UpVector - Fwd * dL - Right * dW).GetSafeNormal();
	// 🔴 C-2P: 落とし口の縁（坂の上）。前の列が穴の上へ出ると「いちばん高い床」が前の列 → 中の列へ替わり、1 刻みで 半長 × 傾き ぶん沈む
	//    （葉の先 3.8° で 10.6cm = 継ぎ目の超過 4.4cm・落ちる直前の 1 刻み = 実走 slope2b）。穴の上の標本（当たりはあるが落下の段差より下）には
	//    残った標本から当てはめた面の高さを置く = 中心が穴に掛かるまで同じ高さで進む
	if (GXGearCCDropEdgeHold != 0 && Ok[1][1])
	{
		const float Deep = FMath::Max(GXGearCCFallMin, 0.2f) * 100.f;
		// 床に数えた標本を通る面 z = a + b·x + c·y の最小二乗（x = 前後 cm・y = 左右 cm・z = 基準からの高さ）。
		//   列の平均の差（dL・dW）は、標本が左右で片寄って欠けるとずれる（穴へ斜めに入るとき = 実走 slope13a の 3.3cm）
		double Sn = 0, Sx = 0, Sy = 0, Sz = 0, Sxx = 0, Syy = 0, Sxy = 0, Sxz = 0, Syz = 0;
		bool bAnyDeep = false;
		for (int32 i = 0; i < 3; ++i)
		{
			for (int32 j = 0; j < 3; ++j)
			{
				if (!Ok[i][j]) { continue; }
				if (Z[i][j] <= Ref + Step && Z[i][j] >= Ref - Step)
				{
					const double X = double(i - 1) * HalfLenCm, Y = double(j - 1) * HalfWidCm, Zr = double(Z[i][j] - Ref);
					Sn += 1; Sx += X; Sy += Y; Sz += Zr; Sxx += X * X; Syy += Y * Y; Sxy += X * Y; Sxz += X * Zr; Syz += Y * Zr;
				}
				else if (Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep) { bAnyDeep = true; }
			}
		}
		if (bAnyDeep)
		{
			const double D = Sn * (Sxx * Syy - Sxy * Sxy) - Sx * (Sx * Syy - Sxy * Sy) + Sy * (Sx * Sxy - Sxx * Sy);
			const bool bFit = (Sn >= 3) && FMath::Abs(D) > 1e-6 * (Sn * Sxx * Syy + 1.0);
			double Pa = 0, Pb = 0, Pc = 0;
			if (bFit)
			{
				Pa = (Sz * (Sxx * Syy - Sxy * Sxy) - Sx * (Sxz * Syy - Sxy * Syz) + Sy * (Sxz * Sxy - Sxx * Syz)) / D;
				Pb = (Sn * (Sxz * Syy - Sxy * Syz) - Sz * (Sx * Syy - Sxy * Sy) + Sy * (Sx * Syz - Sxz * Sy)) / D;
				Pc = (Sn * (Sxx * Syz - Sxz * Sxy) - Sx * (Sx * Syz - Sxz * Sy) + Sz * (Sx * Sxy - Sxx * Sy)) / D;
			}
			for (int32 i = 0; i < 3; ++i)
			{
				for (int32 j = 0; j < 3; ++j)
				{
					if (Ok[i][j] && Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep)
					{
						const float X = float(i - 1) * HalfLenCm, Y = float(j - 1) * HalfWidCm;
						const float Est = bFit ? float(double(Ref) + Pa + Pb * X + Pc * Y) : (Z[1][1] + X * dL + Y * dW);
						if (Est > Out.Z) { Out.Z = Est; ++Out.NHeld; }
					}
				}
			}
		}
	}
	return Out;
}

void UXGearCCMovement::TickComponent(float DeltaTime, ELevelTick TickType,
                                     FActorComponentTickFunction* ThisTickFunction)
{
	XGEAR_GT_SCOPE("CCMovement.TickComponent");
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
	const FVector Cur = UpdatedComponent->GetComponentLocation();
	FVector Delta = Velocity * Dt;
	float WantZ;
	if (GroundFollowOn())
	{
		// 🔴 C-2N-B: 動いた後の位置で足元 3 × 3 点を読む（坂の上り口で前の角が坂に刺さらない）
		const FFloor F = SampleFloor(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw);
		FloorSamplesHit = F.NHit;
		if (F.NHeld > 0) { ++DropEdgeHoldTicks; }
		if (F.NHit > 0)
		{
			const float TargetZ = F.Z + HoverCm() + HalfHeightCm;
			FloorNormalW = F.N;
			FloorZCm = F.Z;
			if (GXGearCCFall != 0 && TargetZ < Cur.Z - FMath::Max(GXGearCCFallMin, 0.2f) * M2Cm)
			{
				// 🔴 C-2P: 床が大きく下 = 重力で落ちる（水平の速さはそのまま = 鎖の筒の壁が止める）。着地 = 床 + 浮き に届いた刻み
				if (!bDropping) { bDropping = true; DropStartZCm = Cur.Z; DropT = 0.f; }
				DropT += Dt;
				FallVz -= 980.f * Dt;
				WantZ = FMath::Max(Cur.Z + FallVz * Dt, TargetZ);
				FloorNormalW = FVector::UpVector;
			}
			else
			{
				if (bDropping)
				{
					bDropping = false;
					++DropCount;
					LastDropM = (DropStartZCm - TargetZ) / M2Cm;
					LastDropSec = DropT;
				}
				WantZ = TargetZ;
				FallVz = 0.f;
			}
		}
		else
		{
			// 床が無い（縁の外）= 落ちる。柵が止めるので、ここへ来るのは柵の無い所だけ（陰性対照で数える）
			FallVz -= 980.f * Dt;
			WantZ = Cur.Z + FallVz * Dt;
			FloorNormalW = FVector::UpVector;
		}
	}
	else
	{
		WantZ = GroundZ() + HoverCm() + HalfHeightCm;
		FloorNormalW = FVector::UpVector;
		FloorZCm = WantZ - HoverCm() - HalfHeightCm;
		FloorSamplesHit = 1;
	}
	FloorTiltDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FloorNormalW.Z, -1.f, 1.f)));
	Delta.Z = WantZ - Cur.Z;

	FHitResult Hit;
	SafeMoveUpdatedComponent(Delta, NewRot.Quaternion(), true, Hit);
	if (Hit.IsValidBlockingHit() && GroundFollowOn() && Hit.Normal.Z >= 0.7f)
	{
		// 床に近い面（坂・継ぎ目の角）= 壁に数えない。面に沿って進む（速さは捨てない）
		++FloorHits;
		SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
	}
	else if (Hit.IsValidBlockingHit())
	{
		// 壁: 面へ向かう成分を捨て、沿う成分は少し失う（止まり切らない = 擦って進める）
		const FVector N2 = FVector(Hit.Normal.X, Hit.Normal.Y, 0.f).GetSafeNormal();
		// 🔴 C-2P: 当たった物が縁の落下止め（見えない箱）か = 止まり方を分ける
		// Ric: the exception ("no wall, but you do not fall") is the OUTER RING fall-stop only -> the gentle edge response applies to the outer tall boxes only.
		//   Inner fences (ramps, plaza edges, islands, aprons) and the waist boxes keep the wall response (as before C-2P).
		static const FName NameFence(TEXT("CCK_FENCE_TALL_OUTER"));
		const bool bEdge = Hit.GetActor() && Hit.GetActor()->ActorHasTag(NameFence);
		float AlignYaw = 0.f;
		if (!N2.IsNearlyZero())
		{
			++WallHits;
			if (bEdge) { ++EdgeHits; }
			if (GXGearCCWallLog != 0 && WallLogN < 400)
			{
				// C-2P instrument: where a wall hit happened and against what (xgear.CCWallLog 1)
				++WallLogN;
				FString HitCls;
				if (const AActor* HA = Hit.GetActor())
				{
					for (const FName& TagN : HA->Tags) { const FString TS = TagN.ToString(); if (TS.StartsWith(TEXT("CCK_CLS_")) || TS.StartsWith(TEXT("CCK_AKEY_")) || TS == TEXT("CC_FENCE")) { HitCls = TS; break; } }
					if (HitCls.IsEmpty()) { HitCls = HA->GetName(); }
				}
				const FVector L = UpdatedComponent->GetComponentLocation();
				UE_LOG(LogTemp, Warning, TEXT("[CC-WALL] %s at (%.1f, %.1f, %.2f)m vs %s normal (%.2f, %.2f, %.2f) speed %.1f m/s"),
				       GetOwner() ? *GetOwner()->GetName() : TEXT("?"), L.X / M2Cm, -L.Y / M2Cm, L.Z / M2Cm, *HitCls, Hit.Normal.X, -Hit.Normal.Y, Hit.Normal.Z, Velocity.Size2D() / M2Cm);
			}
			LastHitSpeedMps = Velocity.Size2D() / M2Cm;
			const float Into = FVector::DotProduct(Velocity, N2);
			if (Into < 0.f)
			{
				const float Scrub = bEdge ? (GXGearCCEdgeScrub >= 0.f ? GXGearCCEdgeScrub : WallScrub) : WallScrub;
				Velocity -= N2 * Into;
				Velocity *= (1.f - Scrub * FMath::Clamp(-Into / FMath::Max(LastHitSpeedMps * M2Cm, 1.f), 0.f, 1.f));
			}
			if (bEdge && GXGearCCEdgeAlign > 0.f)
			{
				// 縁に沿う 2 つの向きのうち、今の機首に近い方へ寄せる（機首が縁へ向いている間だけ・離れる向きの舵は邪魔しない）
				const FVector FwdNow = FRotator(0.f, NewRot.Yaw, 0.f).Vector();
				if (FVector::DotProduct(FwdNow, N2) < -0.01f)
				{
					FVector Tan(-N2.Y, N2.X, 0.f);
					if (FVector::DotProduct(Tan, FwdNow) < 0.f) { Tan = -Tan; }
					const float Want = FMath::RadiansToDegrees(FMath::Atan2(Tan.Y, Tan.X));
					const float Diff = FRotator::NormalizeAxis(Want - NewRot.Yaw);
					AlignYaw = Diff * (1.f - FMath::Exp(-GXGearCCEdgeAlign * Dt));
				}
			}
		}
		SlideAlongSurface(Delta, 1.f - Hit.Time, Hit.Normal, Hit, true);
		if (!FMath::IsNearlyZero(AlignYaw))
		{
			UpdatedComponent->SetWorldRotation(FRotator(0.f, NewRot.Yaw + AlignYaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
			EdgeAlignDegSum += FMath::Abs(AlignYaw);
		}
	}
	Velocity.Z = 0.f;
}
