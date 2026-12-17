#pragma once
// 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-51）: 製品の版でも動く計器（起動の引数 -XGearProbe=<置き場> の時だけ）。中身 = XGearCCProbe.cpp
//   製品の版は UE_LOG も -ExecCmds も持たない = 「何が読めて何が読めなかったか」と「撮るリグへの命令」を、この計器が担う。引数が無ければ何もしない。
#include "CoreMinimal.h"

namespace XGearCCProbe
{
	bool On();                                           // 計器が働いているか（引数なし = false）
	void Fact(const TCHAR* Key, const FString& Val);     // 1 行の事実（同じ鍵は上書き）。計器が切 = 何もしない
	void Miss(const TCHAR* Kind, const FString& What);   // 読めなかった物（種類ごとに名前を集める）
	void Hit(const TCHAR* Kind);                         // 読めた数（種類ごと）
}
