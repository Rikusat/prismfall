// XGearSpringArm.h — 🔴 v201 §0: 位置ラグの前後成分だけを打ち消す SpringArm。
//   部屋 3/4 の静止の見え（カメラの前後距離 = アームどおり）を走行中へ写すための最小の差し替え。
//   上下・左右の遅れはエンジンのまま（段差の乗り越えと旋回がなめらか）。LagCompFwd = 0 ならエンジンと同じ。
//   🔴 自前の一次遅れで遅れを推定する版（v201 初版）は、機体の位置が 1 フレーム古く、ヒッチ（スクリーンショット 400ms）の
//      直後に距離が 1m 跳ねた。エンジンの内部状態（PreviousArmOrigin − PreviousDesiredLoc）を同じフレームで読めば跳ねない。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SpringArmComponent.h"
#include "XGearSpringArm.generated.h"

UCLASS()
class XGEAR5_API UXGearSpringArm : public USpringArmComponent
{
	GENERATED_BODY()

public:
	float LagCompFwd = 0.f;        // 前後の遅れを打ち消す割合（0〜1）
	float LagCompMaxCm = 250.f;    // 打ち消しの上限（テレポート直後の長い遅れは従来どおり滑って追い付く）
	float LastCompCm = 0.f;        // このフレームに打ち消した量（計器）
	float LastLagFwdCm = 0.f;      // このフレームの前後の遅れ（打ち消す前）

protected:
	virtual void UpdateDesiredArmLocation(bool bDoTrace, bool bDoLocationLag, bool bDoRotationLag, float DeltaTime) override;
};
