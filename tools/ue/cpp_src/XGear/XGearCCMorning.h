// XGearCCMorning.h — 🔴 「朝」の空と光の 1 組（Ric 2026-11-27・docs/80 §13.22・値の表 = docs/83 §13.17）。
//   紹介映像のテスト撮影で作った見え（淡い青空と白い雲・雲海・明るい石・霞む台地 = assets/preview/CC/P15_1_film_marks_hidden.jpg の右）を、
//   名前の付いた 1 組として残す。🔴 今は記録だけ = 既定は切。試合の既定（夕暮れ → 夜）・ゲート・設定ファイルは変えない。
//   出す = xgear.CCMorning 1 / 戻す = xgear.CCMorning 0（盤面 B だけ・見えだけ = 当たり・運動・bot・規則は読まない / 書かない）。
//   値はここ（下の V）が真実源 = 撮影の台本（tools/film/shots/）を後で直しても、この 1 組は変わらない。
//   順（どれが勝つか）= 明示の口（xgear.CCKit*・xgear.LBParam）> 朝 > L-B / L-A の既定（夕暮れ）。朝の間は夜の係数 0（夜の仕組みは止まる = 朝 → 夕暮れ → 夜の移りは作っていない）。
//   全状態の書き出し = xgear.CCLookDump <札> → Saved/XGearAuto/cclook_<札>.txt（部品と MPC の読み戻し = 表はここから写す）。
#pragma once

#include "CoreMinimal.h"

namespace XGearCCMorning
{
	// ── 朝の 1 組の値（撮影の台本 tools/film/shots/_morning.txt〔旧 _day.txt〕と、撮影の間の部品の読み戻しから写した）
	namespace V
	{
		// 太陽（方位 = 盤面の °・+X〔東〕から反時計・太陽の在る方 / 仰角 °）
		constexpr float SunLux      = 110.f;                                 // lx（夕暮れ = 40）
		constexpr float SunAzDeg    = 110.f;                                 // 北のやや西寄り（夕暮れ = 180 = 西）
		constexpr float SunElDeg    = 38.f;                                  // 夕暮れ = 22
		constexpr float SunR = 1.0f, SunG = 0.90f, SunB = 0.76f;             // 線形（夕暮れ = 1.0, 0.64, 0.42）
		// 空の光（SkyLight）
		constexpr float SkyLight    = 1.25f;                                 // 強さ（夕暮れ = 1.6）
		constexpr float SkyLightR = 1.0f, SkyLightG = 0.80f, SkyLightB = 0.85f;   // 色の掛け（線形・夕暮れ = 建てた色）= 影の青みを抑える
		// 大気（SkyAtmosphere）の空の色の掛け = 絶対値（夕暮れ = 建てた値 1.7 × 0.45 × 0.92, 0.86, 1.10）
		constexpr float SkyLumR = 0.90f, SkyLumG = 0.97f, SkyLumB = 1.30f;
		// 霧（ExponentialHeightFog）: 密度 = 建てた値 × これ（夕暮れ = × 1.5）・色（線形・夕暮れ = 0.62, 0.50, 0.95）
		constexpr float FogDensityK = 0.25f;
		constexpr float FogR = 1.45f, FogG = 1.48f, FogB = 1.85f;
		// 大気のビット（1 = 大気 / 2 = 空の雲〔VolumetricCloud〕）: 3 = 両方 = 空の雲を出す（夕暮れ = 雲は隠す）
		constexpr int32 AtmosBits   = 3;
		// 露出の偏り EV（夕暮れ = −0.75）
		constexpr float ExposureEV  = -1.97f;
		// 結晶の材（結晶 v2）が読む太陽の向き: 🔴 撮影の版は夕暮れの向き（西・22°）のままだった（太陽は撮影の口が直に回し、材の値は配り直されなかった）
		//   = 気に入った画と同じ画素にするため、朝もこの向きを明示で持つ（太陽の実の向き 110°・38° に従わせるなら、ここを SunAzDeg・SunElDeg と同じ値にする）
		constexpr float GemSunAzDeg = 180.f;
		constexpr float GemSunElDeg = 22.f;
	}
	// xgear.CCMorning が 0 でない（盤面 B かどうかは呼ぶ側が見る）
	bool On();
	// 朝の間の L-B の値の層（空の層の尺・高い雲の量・雲海のうねりと色）。名前が朝の表に在れば true
	bool Param(const TCHAR* Name, float& Out);
	FRotator SunRotUE(float AzDeg, float ElDeg);       // 太陽の在る方位・仰角 → 灯の回転（光の進む向き）
	FLinearColor GemSunDirBoard();                     // 結晶の材が読む太陽の向き（盤面の座標・太陽へ向かう単位）
	FString Describe();
	// 書き出しの口 xgear.CCLookDump の札（空 / - = 何もしない）
	const FString& DumpTag();
	void DumpLook(class UWorld* W, const FString& Tag, const TArray<FString>& Extra);
}
