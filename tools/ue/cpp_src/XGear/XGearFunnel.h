// XGearFunnel.h — 🔴 v145 §1: 王の刻の漏斗（どの環で落ちたかを名指しする）
//   🔴 **事象の瞬間に数える**。report 時に生存アクタを走査すると、
//      破棄済みが null になって **⑧消えた が原理的に数えられない**
//      （最初にその形で作り、最も見たい環が落ちる計器になっていた）。
#pragma once
#include "CoreMinimal.h"

namespace XGearFunnel
{
	// Cohort: 1=幕1（陰性対照）/ 2=王の刻（亜空間）
	// K: 0=湧いた 1=出現完了 2=HuntR内 3=ネット発射 4=命中 5=捕獲成立 6=得点 7=消えた
	void Ring(int32 Cohort, int32 K);
	void GoneWhy(int32 Cohort, const FString& Why);
	void Latency(int32 Cohort, double S);
	void MinDist(int32 Cohort, float M);   // 🔴 v148: 最接近距離[m]
}
