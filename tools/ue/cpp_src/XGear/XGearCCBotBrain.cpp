// XGearCCBotBrain — bot の頭（完成フェーズ 段 5・docs/89 §10・§10.1）。
//   🔴 このファイルは機体のクラスを知らない: XGearCCPawn.h・世界（UWorld）・アクタの列挙を読み込まない。読むのは目が作った写し（FView）だけ
//      = 人に無い情報（分身の真偽・敵の再使用・壁越しの位置・敵の HP）を読めない形。監査の道具（xgear_net_audit.py の N-17）がこの決まりを見張る。
//   🔴 手元の時計を読まない。時間 = 渡された Dt の積み上げ（FMemory::Clock）。乱数 = FMemory::Rng（試合の種から）。
#include "XGearCCBot.h"
#include "XGearCCTuning.h"

using namespace XGearCCBot;
using namespace XGearCC;

namespace
{
	float NormDeg(float A) { return FRotator::NormalizeAxis(A); }
	float YawOf(const FVector2D& D) { return FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)); }

	// 道の折れ線を追う（今ある周回の追従と同じ読み = 先の点を狙う）。戻り = 狙う点
	FVector2D PathTarget(const TArray<FVector2D>& Pts, int32& Seg, const FVector2D& Pos, float LookM, bool& bOutEnd)
	{
		bOutEnd = false;
		const int32 N = Pts.Num();
		if (N == 0) { bOutEnd = true; return Pos; }
		if (N == 1) { bOutEnd = FVector2D::Distance(Pos, Pts[0]) < 3.f; return Pts[0]; }
		Seg = FMath::Clamp(Seg, 0, N - 2);
		for (int32 Guard = 0; Guard < N && Seg < N - 1; ++Guard)
		{
			const FVector2D A = Pts[Seg], AB = Pts[Seg + 1] - A;
			if (AB.SizeSquared() < 0.01f) { ++Seg; continue; }
			const float T = FVector2D::DotProduct(Pos - A, AB) / AB.SizeSquared();
			if (T < 1.f) { break; }
			++Seg;
		}
		if (Seg >= N - 1) { bOutEnd = true; return Pts[N - 1]; }
		const FVector2D A = Pts[Seg], AB = Pts[Seg + 1] - A;
		const float T = FMath::Clamp(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f), 0.f, 1.f);
		FVector2D Cur = A + AB * T;
		float Left = LookM;
		for (int32 S = Seg; Left > 0.f && S < N - 1; ++S)
		{
			const FVector2D E = Pts[S + 1];
			const float D = FVector2D::Distance(Cur, E);
			if (D >= Left) { Cur += (E - Cur).GetSafeNormal() * Left; Left = 0.f; }
			else { Left -= D; Cur = E; }
		}
		if (FVector2D::Distance(Pos, Pts[N - 1]) < 3.f) { bOutEnd = true; }
		return Cur;
	}

	// 点へ向かう舵とスロットル（船体は止まっていると曲がれない = 後ろの近い点は後退で向きを作らない・前へ回り込む）
	void DriveTo(const FSelf& Me, const FVector2D& To, float SlowDeg, FCmd& Out, float& OutErrDeg)
	{
		const FVector2D D = To - Me.Pos;
		const float Err = NormDeg(YawOf(D) - Me.YawDeg);
		OutErrDeg = Err;
		Out.Steer = FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f);
		Out.Throttle = FMath::Clamp(1.f - FMath::Abs(Err) / SlowDeg, RigMinThrottle, 1.f);
		Out.bBrake = false;
	}
}

FParams XGearCCBot::MakeParams(int32 Level)
{
	FParams P;
	P.Level = FMath::Clamp(Level, 0, 2);
	P.ReactSec = Bot::ReactSec[P.Level];
	P.AimRateDps = Bot::AimRateDps[P.Level];
	P.AimNoiseDeg = Bot::AimNoiseDeg[P.Level];
	P.LeadK = Bot::LeadK[P.Level];
	return P;
}

void XGearCCBot::Think(const FView& V, const FNav* Nav, const FParams& P, FMemory& M, float Dt, FCmd& Out)
{
	Out = FCmd();
	const FSelf& Me = V.Me;
	M.Clock += Dt;
	if (!M.bAimInit) { M.bAimInit = true; M.AimYawDeg = Me.YawDeg; M.AimPitchDeg = 0.f; }
	Out.AimYawDeg = M.AimYawDeg;
	Out.AimPitchDeg = M.AimPitchDeg;
	if (Me.bDead || Me.bFrozen || !V.W.bInPlay)
	{
		// 倒れている・秒読み・終了: 何も押さない。復帰したら道の頭から
		if (Me.bDead) { M.bWasDead = true; }
		Out.bBrake = true;
		M.TargetId = -1; M.TargetSeenT = 0.f; M.StuckT = 0.f; M.ReverseT = 0.f;
		return;
	}
	if (M.bWasDead) { M.bWasDead = false; M.PathSeg = 0; M.OrbitIdx = 0; M.AimYawDeg = Me.YawDeg; M.AimPitchDeg = 0.f; }
	M.AliveSec += Dt;

	// ---- 動く: 道 → コアの内部の巡回 ----
	bool bEnd = false;
	const float Look = FMath::Clamp(Me.SpeedMps * 0.55f, 6.f, 14.f);
	FVector2D To = PathTarget(M.Path, M.PathSeg, Me.Pos, Look, bEnd);
	const bool bInZone = Me.Pos.Size() <= V.W.ZoneRM + 2.f;
	if (bEnd || bInZone)
	{
		// コアの内部: 半径 14 m の 8 点を順に回る（止まらない = 的にならない・制圧に数えられ続ける）
		const float R = Bot::OrbitRM;
		for (int32 Guard = 0; Guard < 8; ++Guard)
		{
			const float A = float(M.OrbitIdx % 8) * 45.f + float(Me.Slot % 4) * 11.f;
			To = FVector2D(FMath::Cos(FMath::DegreesToRadians(A)), FMath::Sin(FMath::DegreesToRadians(A))) * R;
			if (FVector2D::Distance(Me.Pos, To) > 5.f) { break; }
			++M.OrbitIdx;
		}
	}
	float Err = 0.f;
	DriveTo(Me, To, RigSlowDeg, Out, Err);
	Out.bBoost = !bInZone && !bEnd && FMath::Abs(Err) < 12.f && Me.BoostMeter > 0.35f;

	// ---- 動けない: 進みたいのに 2 秒 1 m/s 未満 = 1 秒 後退して舵を逆へ ----
	if (M.ReverseT > 0.f)
	{
		M.ReverseT -= Dt;
		Out.Throttle = -1.f;
		Out.Steer = -Out.Steer;
		Out.bBoost = false;
	}
	else if (Me.SpeedMps < 1.f && !Me.bStun && !Me.bDropping)
	{
		M.StuckT += Dt;
		M.IdleSec += Dt;
		if (M.StuckT >= Bot::StuckSec) { M.StuckT = 0.f; M.ReverseT = Bot::ReverseSec; ++M.StuckN; }
	}
	else { M.StuckT = 0.f; }

	// ---- 撃つ: 見通しの通る敵のうち、いちばん近い的（影分身も本物と同じに数える）----
	const FWeapon& Wp = Weapons[FMath::Clamp(Me.Role, 0, RoleCount() - 1)];
	const FFoe* Best = nullptr;
	float BestD = Wp.RangeM;
	for (const FFoe& F : V.Foes)
	{
		if (!F.bLos || F.bCheatDecoy) { continue; }
		const float D = FVector2D::Distance(F.Pos, Me.Pos);
		const float Stick = (F.Id == M.TargetId) ? 0.85f : 1.f;   // 今の的に粘る
		if (D * Stick < BestD) { BestD = D * Stick; Best = &F; }
	}
	if (!Best || Me.bInOwnBase)
	{
		M.TargetId = -1; M.TargetSeenT = 0.f;
		// 的が無い = 狙いを進む向きへ戻す
		const float dY = NormDeg(Me.YawDeg - M.AimYawDeg);
		const float StepY = P.AimRateDps * Dt;
		M.AimYawDeg = NormDeg(M.AimYawDeg + FMath::Clamp(dY, -StepY, StepY));
		M.AimPitchDeg = FMath::FInterpConstantTo(M.AimPitchDeg, 0.f, Dt, P.AimRateDps);
	}
	else
	{
		if (Best->Id != M.TargetId) { M.TargetId = Best->Id; M.TargetSeenT = 0.f; }
		M.TargetSeenT += Dt;
		// 狙いの揺れ = ゆっくり動くずれ（強さで大きさが変わる）
		const float Tau = 0.6f;
		M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		// 偏差: 見えている速度 × 弾が届くまでの秒
		const float Dist = FVector2D::Distance(Best->Pos, Me.Pos);
		const float Tof = Dist / FMath::Max(Wp.SpeedMps, 1.f);
		const FVector2D Lead = Best->Pos + (Best->Vel - Me.Vel * 0.f) * (Tof * P.LeadK);
		const FVector2D D2 = Lead - Me.Pos;
		const float WantYaw = YawOf(D2) + M.NoiseYaw;
		const float WantPitch = FMath::RadiansToDegrees(FMath::Atan2(Best->Z - Me.Z, FMath::Max(float(D2.Size()), 1.f))) + M.NoisePitch;
		const float StepA = P.AimRateDps * Dt;
		const float dY = NormDeg(WantYaw - M.AimYawDeg);
		M.AimYawDeg = NormDeg(M.AimYawDeg + FMath::Clamp(dY, -StepA, StepA));
		M.AimPitchDeg += FMath::Clamp(WantPitch - M.AimPitchDeg, -StepA, StepA);
		// 反応の遅れが過ぎていて、狙いが的に乗っている間だけ撃つ
		const float Off = FMath::Abs(NormDeg(YawOf(D2) - M.AimYawDeg));
		const float Tol = FMath::Max(2.5f, FMath::RadiansToDegrees(FMath::Atan2(2.2f, FMath::Max(Dist, 1.f))) + P.AimNoiseDeg);
		Out.bFire = (M.TargetSeenT >= P.ReactSec) && (Off <= Tol);
	}
	Out.AimYawDeg = M.AimYawDeg;
	Out.AimPitchDeg = M.AimPitchDeg;
}
