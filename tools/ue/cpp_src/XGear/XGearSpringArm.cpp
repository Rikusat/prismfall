// XGearSpringArm.cpp — 🔴 v201 §0: 位置ラグの前後成分の打ち消し
#include "XGearSpringArm.h"
#include "XGearGTProbe.h"

void UXGearSpringArm::UpdateDesiredArmLocation(bool bDoTrace, bool bDoLocationLag, bool bDoRotationLag, float DeltaTime)
{
	XGEAR_GT_SCOPE("SpringArm.UpdateDesiredArmLocation");
	Super::UpdateDesiredArmLocation(bDoTrace, bDoLocationLag, bDoRotationLag, DeltaTime);
	LastCompCm = 0.f;
	LastLagFwdCm = 0.f;
	if (!bDoLocationLag) { return; }
	// Super の直後: PreviousArmOrigin = このフレームの起点 / PreviousDesiredLoc = 遅れて追う起点
	const FVector Lag = PreviousArmOrigin - PreviousDesiredLoc;
	const FVector FwdH = FRotator(0.f, PreviousDesiredRot.Yaw, 0.f).Vector();   // 回転ラグ後のヨー
	LastLagFwdCm = float(FVector::DotProduct(Lag, FwdH));
	if (LagCompFwd <= 0.f) { return; }
	const float C = FMath::Clamp(LastLagFwdCm, -LagCompMaxCm, LagCompMaxCm) * FMath::Clamp(LagCompFwd, 0.f, 1.f);
	if (FMath::IsNearlyZero(C, 0.01f)) { return; }
	// カメラ（ソケット）を世界の水平前方へ C だけ出す。衝突の掃引は Super が遅れた位置まで済ませている（前へ寄せる向きは安全側）
	RelativeSocketLocation += GetComponentTransform().InverseTransformVectorNoScale(FwdH * C);
	LastCompCm = C;
	UpdateChildTransforms();
}
