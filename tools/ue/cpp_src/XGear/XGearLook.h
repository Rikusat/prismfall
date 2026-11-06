// XGearLook.h — 🔴 v201: 質感（UE 感の軽減 = docs/77 §2.4）の置き場を 1 つに。
//   順序（Ric 指示）: ① ライト側（specular・反射・露出）→ ② カラーグレーディング → ③ マテリアルの roughness は最後・足りない分だけ。
//   🔴 発光は情報なので落とさない（家族色・PE・ルナ・RELIC）。
//   戻す = `xgear.LookV 0`（変更前）。真実源 = XGearTuning.h の V201 名前空間。
#pragma once

#include "CoreMinimal.h"

struct FPostProcessSettings;
class UWorld;
class ULightComponent;
class AXGearF1GameMode;

namespace XGearLook
{
	// 質感の版（0 = 変更前 / 1 = v201）
	int32 Version();
	// 光源の類: 0 前照灯 / 1 Guardian の視線 / 2 機体の光 / 3 PE の光 / 4 レベルの灯（道標）/ 5 太陽 / 6 その他
	constexpr int32 NumLightClasses = 7;
	int32 LightClass(const ULightComponent* L);
	const TCHAR* LightClassName(int32 C);
	// 毎フレーム（GameMode）: 類ごとの SpecularScale を流す + 起動 census
	void TickWorld(UWorld* W, float Dt);
	// カメラのポストプロセス（トーンカーブ・グレーディング・反射）。true = 何か上書きした
	bool WantsCameraPP();
	void ApplyCameraPP(FPostProcessSettings& S, UWorld* W);
	// 機体本体の発光の基準に掛ける倍率（C-74 の白飛び）。1 = 変更前
	float GearEmissiveMul();
	// 🔴 C-2R: 灯の今の SpecularScale を「触る前の値」（控え）にする。モードの側が実行中に灯の値を変えたら呼ぶ
	//   （呼ばないと TickWorld が 0.1 秒ごとに控え × 類の倍率へ黙って戻す = 変えたつもりになる）
	void RebaseLight(ULightComponent* L);
	// 🔴 v201 §1 の切り分けリグ（xgear.LookProbe）: 同じ資産を同じ框に置き、光の寄与ごとに連続で撮る
	void TickProbe(AXGearF1GameMode* GM, float Dt);
}
