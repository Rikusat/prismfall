// XGearCompat — 出荷の構成（エディタなし）でも通る呼び分け（docs/93 P0-6・p195）。動きは変えない。
#pragma once

#include "CoreMinimal.h"
#include "Engine/SkeletalMesh.h"

// 骨格メッシュが Nanite か: エディタ = 設定の欄（前と同じ）/ エディタなし = 判定しない（false）
inline bool XGearSkelNaniteOn(const USkeletalMesh* M)
{
#if WITH_EDITOR
	return M && M->IsNaniteEnabled();
#else
	(void)M;
	return false;   // エディタなし: 読める公開の口が無い = 判定しない（資産の Nanite は content の工程とエディタの版のランで確かめ済み）
#endif
}
