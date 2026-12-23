// XGearCCVfxCap — 見えの連写の口（開発の版だけ・XGearCCVfxCap.cpp）
#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace XGearCCVfxCap
{
	void Tick(UWorld* W, float Dt);   // 描く側の Tick の終わりから呼ぶ（出荷の版 = 何もしない）
}
