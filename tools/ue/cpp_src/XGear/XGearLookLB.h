// XGearLookLB.h — 🔴 L-B（docs/82 = X-GEAR 全体の描画と質感の再設計）の一斉適用の置き場。
//   部品ごとに xgear.LB のビットで切れる（切る = 上書きしない = L-B の前の見え。xgear.LB 0 = C-2N-G の見え）。
//   値 = XGearTuning.h の LB 名前空間（モード別: CC = 盤面 B / PF = PRISMFALL〔段 3〕）。測る・振るときは xgear.LBParam "名前=値:名前=値"。
//   L-A（xgear.LA）の上に重ねる（L-A のビットは変えない）。盤面 A と PRISMFALL の TITLE（凍結 §24）には掛けない。
#pragma once

#include "CoreMinimal.h"

namespace XGearLookLB
{
	enum EBit : int32
	{
		Light = 1,     // 光の釣り合い（太陽・空の光・露出・鍵の光の色）
		Shadow = 2,    // 影（影の届く距離・接地の陰）
		Atmos = 4,     // 大気（雲海 v2・霧の距離の段・光芒）
		Sky = 8,       // 空の層（高い雲・霞・星・太陽の暈）
		Floor = 16,    // 床 v2（磨いた石畳 + 水たまり + 発光の象嵌）
		Emis = 32,     // 発光（芯と減衰・染める灯）
		Crystal = 64   // 結晶 v2（形・材・光）
	};
	int32 Bits();
	bool On(int32 Bit);
	// xgear.LBParam の上書き（無ければ Default）
	float P(const TCHAR* Name, float Default);
	bool Has(const TCHAR* Name);
	// xgear.LB / xgear.LBParam が変わっていたら世代を +1 して返す（モードの Tick が毎フレーム呼ぶ）
	int32 Poll();
	int32 Generation();
	// 🔴 Ric 2026-11-13 22:43: 機体（全モード・自機と bot）は影を落とさない（重くなるため）。盤面・結晶・資産・台地の影はそのまま。
	//    各機体の Tick から呼ぶ。xgear.GearShadow 1 = 落とす（前 = 前後の計測の対照）。機体の部品が入れ替わっても 0.5 秒ごとに拾い直す
	void TickGearShadow(class AActor* Pawn);
	void TickWorld(class UWorld* W);   // 段 3 の前半: PRISMFALL（F-2）の走路の材の値（MPC_XGearLook）+ xgear.LBSeq（交互の撮影）。全モードで毎フレーム呼ぶ（XGearLook）
	FString Describe();
}
