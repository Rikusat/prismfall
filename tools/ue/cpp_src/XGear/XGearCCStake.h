// 🔴 RI1 段 2b（docs/100 §12.3・DESIGN_ri1.md §15）: スローフィールドの「場の床の上に居るか」= 効きの決まりの 1 か所。
//   サーバーの規則（150・毎秒 40）と運動の刻み（減速・両側）が同じ関数を呼ぶ（N-3・N-4）。
//   読むのは配られた区画の値・機体の中心と箱の高さ・宙に居るか・時刻だけ（cvar・時計・乱数を読まない）。
//   🔴 杭に触れたかは見ない（段 2 の決まり = docs/100 §12.2 は取り消し）。見える杭は演出 = 形を変えても効きは変わらない
#pragma once

#include "CoreMinimal.h"

namespace XGearCCStake
{
	constexpr float EffectSec = 1.40f;   // 効き始め = 置いてからの秒（杭が突き出す真ん中 = 網の飛び出しの時刻の中央値 1.400）。150・減速・毎秒 40 が同じ瞬間から。その前 = 予告（床が広がる）
	constexpr float BelowM = 1.5f;       // 箱の底が床よりこれだけ低い所まで（坂・段差）
	constexpr float AboveM = 2.0f;       // 箱の底が床よりこれだけ高い所まで（浮き・段差）= 上の階の橋・下の階は入らない

	// 場 1 つ（区画 Kind 8 の写し）
	struct FField
	{
		FVector Pos = FVector::ZeroVector;   // 床の真ん中（cm）
		float Rm = 14.f;                     // 半径 m
		float StartTime = 0.f;               // 置いたサーバーの時刻
		float EndTime = 0.f;                 // 終わり（ここで効かなくなる）
	};

	// どこに居るか。On = 効く。ほかは外した理由（計器と台本が読む）
	enum class EAt : uint8 { Time, Out, Air, Height, On };
	EAt Where(const FField& F, const FVector& CenterCm, float HalfHeightCm, bool bAir, float T);
	inline bool OnField(const FField& F, const FVector& CenterCm, float HalfHeightCm, bool bAir, float T) { return Where(F, CenterCm, HalfHeightCm, bAir, T) == EAt::On; }
}
