// 🔴 RI1 段 2（DESIGN_ri1.md §14.4）: スローフィールドの杭に触れたかの判定。説明は XGearCCStake.h
#include "XGearCCStake.h"
#include "XGearCCStakeTable.h"

namespace
{
	// 材の緩急 eo（x2_shaders.py の F.eo = 1 − (1 − s)³）
	float StakeEo(float t)
	{
		const float s = FMath::Clamp(t, 0.f, 1.f);
		const float u = 1.f - s;
		return 1.f - u * u * u;
	}

	// 軸に沿った長さ Y（cm・縮める前）での太さ（cm・六角の頂点の平均）= 肩までは先細り・肩から先は先端へ 0（x2_stake_table.py の prof_r と同じ）
	float StakeProfR(const XGearCCStakeTable::FStake& S, float Y)
	{
		if (Y <= S.YSh) { return S.R0 * (1.f - S.Taper * FMath::Max(Y, 0.f) / FMath::Max(S.YSh, 1.e-3f)); }
		return S.R0 * (1.f - S.Taper) * FMath::Max(S.HH - Y, 0.f) / FMath::Max(S.HH - S.YSh, 1.e-3f);
	}

	constexpr float StakeFieldReachCm = 1300.f;   // 表の杭が届く所の外（網の外枠 ±1250 cm + 余り）= 場の外の機体を先に外す
}

float XGearCCStake::HeightK(float Age, float Te)
{
	return (Age < Te) ? 0.f : 0.28f + 0.72f * StakeEo((Age - Te) / BurstSec);
}

float XGearCCStake::RadK(float Age, float Te)
{
	return 0.55f + 0.45f * StakeEo((Age - Te) / 0.34f);
}

int32 XGearCCStake::Num()
{
	return XGearCCStakeTable::Num;
}

FBox XGearCCStake::MeshBounds()
{
	return FBox(FVector(XGearCCStakeTable::MeshMin[0], XGearCCStakeTable::MeshMin[1], XGearCCStakeTable::MeshMin[2]),
	            FVector(XGearCCStakeTable::MeshMax[0], XGearCCStakeTable::MeshMax[1], XGearCCStakeTable::MeshMax[2]));
}

bool XGearCCStake::Touch(const FField& F, const FBodyBox& B, float T, bool bBurstOnly, int32* OutStake, FVector* OutPos)
{
	const float Age = T - F.StartTime;
	if (Age < FirstTe || T >= F.EndTime || F.Rm <= 0.f) { return false; }
	const float Sc = F.Rm / XGearCCStakeTable::BaseRm;
	const float InvSc = 1.f / Sc;
	const float Yr = FMath::DegreesToRadians(F.YawDeg);
	const float Cy = FMath::Cos(Yr), Sy = FMath::Sin(Yr);
	const FVector Org(F.Pos.X, F.Pos.Y, F.Pos.Z + 4.f);   // 網の置き方 = 床 + 4 cm（DrawX3Field の Ct）
	const FVector D = B.Center - Org;
	// 場の局所（網の回す前・縮める前の cm）
	const float Lx = (Cy * float(D.X) + Sy * float(D.Y)) * InvSc;
	const float Ly = (-Sy * float(D.X) + Cy * float(D.Y)) * InvSc;
	const float Lz = float(D.Z) * InvSc;
	const float Hl = B.HalfLen * InvSc, Hw = B.HalfWid * InvSc, Hh = B.HalfHeight * InvSc;
	const float Rb = FMath::Sqrt(Hl * Hl + Hw * Hw);
	if (Lx * Lx + Ly * Ly > FMath::Square(StakeFieldReachCm + Rb)) { return false; }
	const float Zb0 = Lz - Hh, Zb1 = Lz + Hh;
	if (Zb1 < 0.f) { return false; }
	const float Byr = FMath::DegreesToRadians(B.YawDeg - F.YawDeg);   // 箱の向き（場の局所）
	const float Bc = FMath::Cos(Byr), Bs = FMath::Sin(Byr);
	const float Zs[3] = { Zb0 + 5.f * InvSc, Lz, Zb1 - 5.f * InvSc };  // 箱の底 + 5 cm・真ん中・上 − 5 cm
	for (int32 i = 0; i < XGearCCStakeTable::Num; ++i)
	{
		const XGearCCStakeTable::FStake& S = XGearCCStakeTable::Stakes[i];
		if (Age < S.Te) { continue; }                                   // 予告の間は効かない
		if (bBurstOnly && Age >= S.Te + BurstSec) { continue; }
		const float Hk = HeightK(Age, S.Te), Rk = RadK(Age, S.Te);
		const float Top = S.HH * Hk * S.Az;                              // 杭の今の背（局所の高さ・先端のずれは見ない）
		if (Zb0 > Top) { continue; }
		const float Lean = S.HH * Hk * FMath::Sqrt(FMath::Max(0.f, 1.f - S.Az * S.Az));   // 軸の水平の伸び
		const float Reach = Rb + Lean + S.R0 * Rk * 1.3f;
		const float Dx0 = Lx - S.X, Dy0 = Ly - S.Y;
		if (Dx0 * Dx0 + Dy0 * Dy0 > Reach * Reach) { continue; }
		for (const float Z : Zs)
		{
			if (Z < 0.f || Z > Top) { continue; }
			const float Ys = Z / FMath::Max(S.Az, 0.05f);                  // 縮んだ後の軸に沿った長さ
			const float Y0 = Ys / FMath::Max(Hk, 0.01f);                   // 縮める前の長さ（材は軸に沿って k 倍に縮める）
			const float R = StakeProfR(S, Y0) * Rk;                        // その高さの太さ（材は軸から k_r 倍に縮める）
			if (R <= 0.f) { continue; }
			const float Cx = S.X + S.Ax * Ys, Cyl = S.Y + S.Ay * Ys;       // その高さの軸の点（局所）
			const float Qx = Cx - Lx, Qy = Cyl - Ly;
			const float Ux = Bc * Qx + Bs * Qy, Uy = -Bs * Qx + Bc * Qy;  // 箱の局所
			const float Nx = FMath::Clamp(Ux, -Hl, Hl), Ny = FMath::Clamp(Uy, -Hw, Hw);
			if (FMath::Square(Ux - Nx) + FMath::Square(Uy - Ny) <= R * R)
			{
				if (OutStake) { *OutStake = i; }
				if (OutPos) { *OutPos = Org + FVector(Sc * (Cy * Cx - Sy * Cyl), Sc * (Sy * Cx + Cy * Cyl), Sc * Z); }
				return true;
			}
		}
	}
	return false;
}
