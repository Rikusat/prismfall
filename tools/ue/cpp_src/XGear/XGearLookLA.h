// XGearLookLA.h — 🔴 L-A（docs/80 = X-GEAR 憲法・参照動画の見え）の一斉適用の置き場。
//   部品ごとに xgear.LA のビットで切れる（切る = 上書きしない = L-A の前の見え。戻す = xgear.LA 0）。
//   値 = XGearTuning.h の LA 名前空間（モード別: CC = 盤面 B / PF = PRISMFALL）。測る・振るときは xgear.LAParam "名前=値:名前=値"。
//   盤面 A と PRISMFALL の TITLE（凍結 §24）には掛けない。
#pragma once

#include "CoreMinimal.h"

struct FPostProcessSettings;
class UWorld;

namespace XGearLookLA
{
	enum EBit : int32
	{
		Post = 1,     // 後処理（露出・トーンカーブ・グレーディング・ブルーム・周辺減光・色収差・動きのぼけ・反射）
		Lut = 2,      // LUT（色の最後の仕上げ）
		Floor = 4,    // 床 = 濡れた鏡面
		Mat = 8,      // マスター材（金属 / 結晶 / 機体）
		Motion = 16,  // 機体の挙動（浮遊・揺れ・傾き・機首・エンジンの光・加速の画面効果）
		Vfx = 32,     // 光の尾・床の筋
		Far = 64,     // 遠景と霧
		Sky = 128,    // 空と太陽（夕暮れ）
		Core = 256    // コアの見え
	};
	enum class EMode : uint8 { None, CC, PF };

	int32 Bits();
	bool On(int32 Bit);
	// この世界に L-A を掛けるモード（None = 掛けない: 盤面 A・TITLE・その他）
	EMode Mode(const UWorld* W);
	bool OnFor(const UWorld* W, int32 Bit);
	// xgear.LAParam の上書き（無ければ Default）
	float P(const TCHAR* Name, float Default);
	// xgear.LA / xgear.LAParam が変わるたびに +1（モードの側が「変わったら配り直す」に使う）
	int32 Generation();
	// カメラのポストプロセスに L-A を重ねる（XGearLook::ApplyCameraPP の最後）。項目ごとに毎回「上書きする / しない」を書く
	bool WantsPP();
	void ApplyCameraPP(FPostProcessSettings& S, UWorld* W);
	// v201 が掛からないカメラ（CC の框のカメラ = 空撮の框）: 共有の項目も含めて先に外してから L-A だけを掛ける（LA 0 = 建てた PPV のまま）
	void ApplyCameraPPStandalone(FPostProcessSettings& S, UWorld* W);
	// 毎フレーム（XGearLook::TickWorld から）: 世代の更新・読み戻しの行・光の尾
	void TickWorld(UWorld* W, float Dt);
	FString Describe();
	// 挙動（ビット 16）: 自機の速さの割合 0〜1（CC の機体が毎フレーム書く）= 動きのぼけを 0.3 → 0.6 へ
	void NoteTurbo(float T01);
	float Turbo();
}
