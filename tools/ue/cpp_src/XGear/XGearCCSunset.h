// XGearCCSunset.h — 🔴 「夕焼け」の空と光の 1 組（Ric 2026-11-27・docs/80 §13.23・値の表 = docs/83 §13.18）。
//   紹介映像の UE 撮影・第 2 段 v02 で作った見え（紫の空に金から橙の雲・床と石に橙の光 = Downloads/XGEAR_film_F2/out の v02 の静止画・sky_match_v02.jpg）を、
//   朝（XGearCCMorning.h）と同じ形 = 名前の付いた 1 組の定数として試合の側に持つ。撮影の台本（tools/film/shots/_sunset.txt）は消さない・変えない。
//   試合では「空の流れ」（XGearCCSkyFlow.h・口 xgear.CCSkyFlow）が 朝 → 昼 → 夕焼け → 夜 の 3 つ目のキーとして読む。見るだけ = xgear.CCSkyT 220。
//   🔴 撮影の値との違い（試合の側だけ）:
//     - 太陽の方位 = 陣営の鏡映の軸の上（西 = 方位 180°・建てたヨーのまま）。撮影は 169°（西の口からの光の帯を機体の落ちた所へ通すため）= 試合では光の公平を守る（docs/80 §13.5・docs/83 D1）。
//     - 空の雲（VolumetricCloud）は出さない（GPU +3.7 ms）= 空に貼る軽い雲（docs/83 §13.18）。
//     - 撮影の台本の Sat=1.32・MieMul=0.45 は効いていなかった（L-A の値を L-B の口へ渡していた）= ここには持たない（合格した v02 の見え = 彩度と暈は昼のまま）。
//   昼（今の既定 = コードでは「夕暮れ」と呼んでいた空）と同じ欄は持たない = 昼の生きた値（L-A・L-B の定数）をそのまま読む。
#pragma once

#include "CoreMinimal.h"

namespace XGearCCSunset
{
	namespace V
	{
		// 太陽（方位は持たない = 建てたヨー / 仰角 °）
		constexpr float SunLux      = 110.f;                                 // lx（昼 = 40）
		constexpr float SunElDeg    = 16.f;                                  // 昼 = 22（撮影の v02 と同じ高さ）
		constexpr float FilmSunAzDeg = 169.f;                                // 記録だけ = 撮影の v02 の方位（試合では使わない）
		constexpr float SunR = 1.0f, SunG = 0.30f, SunB = 0.08f;             // 線形（昼 = 1.0, 0.64, 0.42）
		// 空の光（SkyLight）
		constexpr float SkyLight    = 0.8f;                                  // 強さ（昼 = 1.6）= 影の埋めを弱めて、日の当たる面の橙を出す
		constexpr float SkyLightR = 0.80f, SkyLightG = 0.70f, SkyLightB = 1.30f;   // 色の掛け（線形・昼 = 建てた色）= 影は紫
		// 大気（SkyAtmosphere）の空の色の掛け = 絶対値（昼 = 0.704, 0.658, 0.842）
		constexpr float SkyLumR = 0.52f, SkyLumG = 0.56f, SkyLumB = 2.50f;
		// 霧（ExponentialHeightFog）: 密度 = 建てた値 × これ（昼 = × 1.5）・色（線形・昼 = 0.62, 0.50, 0.95）。空の見える色はほぼこの色で決まる
		constexpr float FogDensityK = 1.0f;
		constexpr float FogR = 0.46f, FogG = 0.40f, FogB = 1.60f;
		// 露出の偏り EV（昼 = −0.75）
		constexpr float ExposureEV  = -1.1f;
		// 空の層の星（昼 = 1 = まばらな星）
		constexpr float StarK       = 0.f;
		// 雲海（光を受けない材 = 色を直に持つ）: 明るい側・暗い側（色 × 倍率）
		constexpr float CSeaLitR = 1.25f, CSeaLitG = 0.78f, CSeaLitB = 0.52f, CSeaLitK = 1.9f;       // 昼 = 1.02, 0.88, 0.92 × 1.5
		constexpr float CSeaShadeR = 0.52f, CSeaShadeG = 0.36f, CSeaShadeB = 0.80f, CSeaShadeK = 1.1f; // 昼 = 0.50, 0.46, 0.72 × 1.0
	}
}
