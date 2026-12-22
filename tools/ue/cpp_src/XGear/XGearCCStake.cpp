// 🔴 RI1 段 2b（docs/100 §12.3）: スローフィールドの「場の床の上に居るか」。説明は XGearCCStake.h
#include "XGearCCStake.h"

XGearCCStake::EAt XGearCCStake::Where(const FField& F, const FVector& CenterCm, float HalfHeightCm, bool bAir, float T)
{
	if (F.Rm <= 0.f || T - F.StartTime < EffectSec || T >= F.EndTime) { return EAt::Time; }
	const double Dx = CenterCm.X - F.Pos.X, Dy = CenterCm.Y - F.Pos.Y, R = double(F.Rm) * 100.0;
	if (Dx * Dx + Dy * Dy > R * R) { return EAt::Out; }              // 機体の真ん中が円の外
	if (bAir) { return EAt::Air; }                                   // 飛んでいる・降下中 = 床に乗っていない
	const double Bottom = CenterCm.Z - double(HalfHeightCm) - F.Pos.Z;   // 箱の底の、床からの高さ
	if (Bottom < -double(BelowM) * 100.0 || Bottom > double(AboveM) * 100.0) { return EAt::Height; }
	return EAt::On;
}
