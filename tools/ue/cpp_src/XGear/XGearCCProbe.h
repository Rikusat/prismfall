#pragma once
// 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-51・§5z-52）: 製品の版でも動く計器（起動の引数 -XGearProbe=<置き場> の時だけ）。中身 = XGearCCProbe.cpp
//   製品の版は UE_LOG も -ExecCmds も持たない = 「何が読めて何が読めなかったか」と「撮るリグへの命令」を、この計器が担う。引数が無ければ何もしない。
//   🔴 ビルドの旗 XGEAR_WITH_PROBE（§5z-52 の Ric の判定 = 配る版は計器ごと外す）:
//       開発の版 = いつも 1 ｜ 製品の版 = 既定 0（= 配る版・計器のコードも引数の字も入らない）/ 測る版だけ UBT へ -ProjectDefine:XGEAR_WITH_PROBE=1
//       （梱包の台本 tools/look/beta/pkg1/scripts/pkg_ship.sh の XGEAR_PROBE=1）。梱包のゲート tools/net/xgear_pkg_check.py が exe の中の字で見分ける。
#include "CoreMinimal.h"

#ifndef XGEAR_WITH_PROBE
#define XGEAR_WITH_PROBE (!UE_BUILD_SHIPPING)
#endif

namespace XGearCCProbe
{
#if XGEAR_WITH_PROBE
	bool On();                                           // 計器が働いているか（引数なし = false）
	void Fact(const TCHAR* Key, const FString& Val);     // 1 行の事実（同じ鍵は上書き）。計器が切 = 何もしない
	void Miss(const TCHAR* Kind, const FString& What);   // 読めなかった物（種類ごとに名前を集める）
	void Hit(const TCHAR* Kind);                         // 読めた数（種類ごと）
	// 撮る口 17 の項目（xgear.CCShotList の 名前@口=値）が置ける口か = 許可表（XGearCCProbe.cpp の GAllow）に在る名前だけ。表の外 = 「退けた」と probe.txt に書く
	bool ShotCvarAllowed(const FString& Name);
#else
	inline bool On() { return false; }
	inline void Fact(const TCHAR*, const FString&) {}
	inline void Miss(const TCHAR*, const FString&) {}
	inline void Hit(const TCHAR*) {}
	inline bool ShotCvarAllowed(const FString&) { return false; }
#endif
}
