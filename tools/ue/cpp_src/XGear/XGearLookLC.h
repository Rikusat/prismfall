// XGearLookLC.h — 🔴 L-C 段 C（Ric 2026-11-15・docs/80 §13.14）: 引き算の運用 = 軽くするための描画の設定（全モード）。
//   xgear.LC のビット: 1 = TSR（時間方向の超解像）の質 2（sg.AntiAliasingQuality 3 → 2・履歴 200% → 100%）
//                      2 = モーションブラー無し（r.MotionBlurQuality → 0）
//   -1 = 既定（XGearTuning::LC::DefaultBits = 3）/ 0 = L-C の前（起動のときの値へ戻す）。SSAO と影は残す（L-B の見え）。
//   値を書くのは「xgear.LC が変わったとき」だけ = 途中でコンソールから sg.AntiAliasingQuality / r.MotionBlurQuality を直に書いて比べられる。
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearLookLC
{
	enum EBit : int32
	{
		TsrQ2 = 1,          // TSR の質 2
		NoMotionBlur = 2    // モーションブラー無し
	};
	int32 Bits();
	bool On(int32 Bit);
	void TickWorld(UWorld* W);   // 全モードで毎フレーム呼ぶ（XGearLook::TickWorld）。変わったときだけ書いて、読み戻しの行 [LC] を出す
	FString Describe();
}
