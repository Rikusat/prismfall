// XGearCCVfx — CORE CONQUEST の効果の層（Niagara）。完成フェーズ 段 6 c・docs/92 §6。
//
//   🔴 見えだけ（N-7）: 当たり・ダメージ・状態は決めない。試合の結果（[CC-DIGEST]）を変えない。
//   🔴 専用サーバーでは出さない（描かない所では null が返る = 必ず確かめる）。
//   🔴 切り替え = xgear.CCFxLook（2 = Niagara の効果 / 1 = 面と筋だけ / 0 = 最初）。
//   出どころ = XGearCCCombatView（見せ弾の出る所・止まる所）と機体（倒れた所）。色 = 撃った側のチームの相対色。
#pragma once

#include "CoreMinimal.h"

namespace XGearCCVfx
{
	bool On(const class UWorld* W);   // Niagara の効果を出すか（xgear.CCFxLook 2・描く所だけ）
	void Muzzle(class UWorld* W, const FVector& Pos, const FVector& Dir, int32 Team, int32 LocalTeam, int32 Weapon, float DistToCamCm);
	void Hit(class UWorld* W, const FVector& Pos, const FVector& Normal, int32 Team, int32 LocalTeam, int32 Weapon, bool bOnPawn, float SplashRM);
	void Kill(class UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam);
	void Status(class UWorld* W, const FVector& Pos, int32 Kind);   // 0 麻痺 / 1 減速 / 2 封印 / 3 破甲（色は docs/92 §2）
	void Field(class UWorld* W, const FVector& Pos, int32 Kind, float RadiusM, int32 Team, int32 LocalTeam);   // 1 回復 / 2 アンカー / 3 天蓋
	void Cast(class UWorld* W, const FVector& Pos, int32 Team, int32 LocalTeam);
	void StageTick(class UWorld* W, float Dt);   // 見本の台（xgear.CCVfxStage）
	void LogStat(const class UWorld* W, float EveryS);   // [CC-VFX] 出した数・出せなかった数・生きている部品の数
}
