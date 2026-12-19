#pragma once
// 🔴 LOAD1（Ric 2026-12-17）: フレームの時間の計器（製品の版でも動く・起動の引数 -XGearFrameRec=<ファイル> の時だけ）。中身 = XGearCCFrameRec.cpp
// 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60 の 3d）: 配る版（ビルドの旗 XGEAR_WITH_PROBE = 0）では計器ごと外す = 下の 3 つは何もしない（字も入らない）。
//    -XGearJoin=<行き先>（製品の版のクライアントがサーバーへ入る口）だけは配る版にも残す（XGearCCFrameRec.cpp の後半）。
#include "XGearCCProbe.h"

namespace XGearCCFrameRec
{
#if XGEAR_WITH_PROBE
	bool On();                                           // 計器が働いているか（引数なし = false）
	void Mark(const TCHAR* Name, bool bOnce = true);     // 印を 1 行（bOnce = 同じ名前は起動の間に 1 回だけ）
	// 区間の時間（2 ms 以上の時だけ S の行を書く）。計器が切 = 何もしない
	struct FScope
	{
		const TCHAR* Name;
		double T0;
		explicit FScope(const TCHAR* InName);
		~FScope();
	};
#else
	inline bool On() { return false; }
	inline void Mark(const TCHAR*, bool = true) {}
	struct FScope
	{
		explicit FScope(const TCHAR*) {}
	};
#endif
}
