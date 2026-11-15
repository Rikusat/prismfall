// XGearGTProbe.h — 🔴 L-C 段 C（Ric 2026-11-15・docs/80 §13.14）: ゲームスレッドの計測の口。
//   「誰の処理が何 ms か」を、tick の入口と主な関数の入口に置いた口（XGEAR_GT_SCOPE）で数える。
//   ・起動 = xgear.GTProbe 1 の明示だけ（既定 0 = 口は分岐 1 つで素通り = 見えと遊びは変わらない）。
//   ・[PERFW] と同じ 30 秒の窓で [GTPROBE] / [GTPROBE-ROW] を出す（窓の平均・1 フレームあたりの ms）。
//   ・自分の中だけ（excl）= 入れ子の口の分を引いた時間。入れ子込み（incl）も出す。再帰は excl だけが正しい。
//   ・ゲームスレッドの外から呼ばれた口は数えない。
//   読む道具 = tools/xgear_gtprobe.py。
#pragma once

#include "CoreMinimal.h"
#include "HAL/PlatformTime.h"

class UWorld;

namespace XGearGT
{
	struct FScope;
	XGEAR5_API extern int32 GOn;                        // xgear.GTProbe
	XGEAR5_API int32 Register(const TCHAR* Name);       // 名前 → 番号（口ごとに 1 回）
	XGEAR5_API void Begin(FScope& S);
	XGEAR5_API void End(FScope& S);
	// [PERFW] の窓が閉じるときに呼ぶ（AXGearGameMode::Tick）。Frames = 窓のフレーム数・GameMs = 窓の平均のゲームスレッド ms
	XGEAR5_API void FlushWindow(UWorld* W, double ElapsedSec, int32 Frames, double GameMs);
	// 移動の掃引が止められた相手を数える（xgear.GTProbe 1 のときだけ呼ぶ）。Key = 相手の類（置いた形は名前も）・bPen = 掃引の始まりで既にめり込んでいた
	XGEAR5_API void NoteHit(const TCHAR* Who, const struct FHitResult& Hit);

	struct FScope
	{
		int32 Id = -1;
		uint64 T0 = 0;
		uint64 Child = 0;
		FScope* Parent = nullptr;
		FORCEINLINE explicit FScope(int32 InId) { if (GOn != 0) { Id = InId; Begin(*this); } }
		FORCEINLINE ~FScope() { if (Id >= 0) { End(*this); } }
		FScope(const FScope&) = delete;
		FScope& operator=(const FScope&) = delete;
	};
}

#define XGEAR_GT_CAT2(a, b) a##b
#define XGEAR_GT_CAT(a, b) XGEAR_GT_CAT2(a, b)
// 関数の先頭（か、測りたい塊の先頭の { } の中）に 1 行置く。名前は "類.関数"（例 "Pawn.UpdateCameraV2"）
#define XGEAR_GT_SCOPE(NameLiteral) \
	static const int32 XGEAR_GT_CAT(XGGTId_, __LINE__) = XGearGT::Register(TEXT(NameLiteral)); \
	XGearGT::FScope XGEAR_GT_CAT(XGGTScope_, __LINE__)(XGEAR_GT_CAT(XGGTId_, __LINE__))
