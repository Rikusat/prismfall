// 🔴 RI1 段 2（DESIGN_ri1.md §14.4）: スローフィールドの杭に触れたかの判定 = 網 SM_X2_IceSpikes3 と同じ杭（表 = XGearCCStakeTable.h・生成 = tools/vfx/x2_stake_table.py）
//   1 つの関数をサーバーの規則（ダメージ）と運動の刻み（減速・両側）が呼ぶ。読むのは配られた区画の値と機体の箱だけ（cvar・時計・乱数を読まない = N-3）
#pragma once

#include "CoreMinimal.h"

namespace XGearCCStake
{
	constexpr float BurstSec = 0.26f;    // 飛び出し（te から背 28 % → 100 %）の長さ = 材 IceSpike4 の bk の 0.26 秒。150 はこの間に触れた敵へ
	constexpr float FirstTe = 1.15f;     // いちばん早い杭の te の下限（表の実の最小は 1.239 秒）= これより前は表を見ない

	// 杭の場 1 つ（区画 Kind 8 の写し）。Pos = 床（網は床 + 4 cm に置く = DrawX3Field と同じ）
	struct FField
	{
		FVector Pos = FVector::ZeroVector;
		float Rm = 14.f;          // 区画の半径 m（網は 半径 / 14 で縮める）
		float YawDeg = 0.f;       // 網の回し
		float StartTime = 0.f;    // 置いたサーバーの時刻
		float EndTime = 0.f;      // 終わり（ここで砕け始める = 効かない）
	};

	// 機体の当たりの箱（運動の HalfLenCm・HalfWidCm・HalfHeightCm と同じ）
	struct FBodyBox
	{
		FVector Center = FVector::ZeroVector;
		float YawDeg = 0.f;
		float HalfLen = 160.f, HalfWid = 100.f, HalfHeight = 42.f;
	};

	// 時刻 T（サーバーの時刻）に、箱が出ている杭に触れているか。bBurstOnly = 飛び出し中（te 〜 te + BurstSec）の杭だけ数える。
	//   OutStake = 触れた最初の杭の番号 / OutPos = その杭の触れた高さの軸の点（世界・当たりの源）
	bool Touch(const FField& F, const FBodyBox& B, float T, bool bBurstOnly, int32* OutStake = nullptr, FVector* OutPos = nullptr);

	// 杭の今の背・太さの割合（材 IceSpike4 の ICE_SPIKE3_WPO と同じ式・te の前の予告は効かない = 背 0 を返す）
	float HeightK(float Age, float Te);
	float RadK(float Age, float Te);

	// 表の杭の数と、網の外枠（実機で網の資産と突き合わせる = 見た目 = 判定の証人）
	int32 Num();
	FBox MeshBounds();
}
