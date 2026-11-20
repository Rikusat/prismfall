// XGearCCBotBrain — bot の頭（完成フェーズ 段 5・docs/89 §10・§10.1）。
//   🔴 このファイルは機体のクラスを知らない: XGearCCPawn.h・世界（UWorld）・アクタの列挙を読み込まない。読むのは目が作った写し（FView）と道の網（FNav）だけ
//      = 人に無い情報（分身の真偽・敵の再使用・壁越しの位置・敵の HP）を読めない形。監査の道具（xgear_net_audit.py の N-17）がこの決まりを見張る。
//   🔴 手元の時計を読まない。時間 = 渡された Dt の積み上げ（FBrainMem::Clock）。乱数 = FBrainMem::Rng（試合の種から）。
//   流れ: 目的を選ぶ（0.5 秒ごと・7 つ）→ 行き先 → 道（網）→ 舵 ｜ 的を選ぶ → 狙う → 撃つ ｜ スキル
#include "XGearCCBot.h"
#include "XGearCCTuning.h"

using namespace XGearCCBot;
using namespace XGearCC;

namespace
{
	float NormDeg(float A) { return FRotator::NormalizeAxis(A); }
	float YawOf(const FVector2D& D) { return FMath::RadiansToDegrees(FMath::Atan2(D.Y, D.X)); }
	float Dist(const FVector2D& A, const FVector2D& B) { return float(FVector2D::Distance(A, B)); }

	// 道の折れ線を追う（今ある周回の追従と同じ読み = 先の点を狙う）。戻り = 狙う点
	FVector2D PathTarget(const TArray<FVector2D>& Pts, int32& Seg, const FVector2D& Pos, float LookM, bool& bOutEnd, float& OutLeftM)
	{
		bOutEnd = false;
		OutLeftM = 0.f;
		const int32 N = Pts.Num();
		if (N == 0) { bOutEnd = true; return Pos; }
		if (N == 1) { OutLeftM = Dist(Pos, Pts[0]); bOutEnd = OutLeftM < 3.f; return Pts[0]; }
		Seg = FMath::Clamp(Seg, 0, N - 2);
		for (int32 Guard = 0; Guard < N && Seg < N - 1; ++Guard)
		{
			const FVector2D A = Pts[Seg], AB = Pts[Seg + 1] - A;
			if (AB.SizeSquared() < 0.01f) { ++Seg; continue; }
			const float T = float(FVector2D::DotProduct(Pos - A, AB) / AB.SizeSquared());
			if (T < 1.f) { break; }
			++Seg;
		}
		if (Seg >= N - 1) { bOutEnd = true; OutLeftM = Dist(Pos, Pts[N - 1]); return Pts[N - 1]; }
		const FVector2D A = Pts[Seg], AB = Pts[Seg + 1] - A;
		const float T = FMath::Clamp(float(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4)), 0.f, 1.f);
		FVector2D Cur = A + AB * T;
		for (int32 S = Seg; S < N - 1; ++S) { OutLeftM += Dist((S == Seg) ? Cur : Pts[S], Pts[S + 1]); }
		float Left = LookM;
		for (int32 S = Seg; Left > 0.f && S < N - 1; ++S)
		{
			const FVector2D E = Pts[S + 1];
			const float D = Dist(Cur, E);
			if (D >= Left) { Cur += (E - Cur).GetSafeNormal() * Left; Left = 0.f; }
			else { Left -= D; Cur = E; }
		}
		if (Dist(Pos, Pts[N - 1]) < 3.f) { bOutEnd = true; }
		return Cur;
	}

	// 点へ向かう舵とスロットル
	void DriveTo(const FSelf& Me, const FVector2D& To, FCmd& Out, float& OutErrDeg)
	{
		const float Err = NormDeg(YawOf(To - Me.Pos) - Me.YawDeg);
		OutErrDeg = Err;
		Out.Steer = FMath::Clamp(-Err / RigSteerDeg, -1.f, 1.f);
		Out.Throttle = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
		Out.bBrake = false;
	}

	// 点のまわりを回る（止まらない）: 半径 R の 8 点を順に
	FVector2D OrbitPoint(const FVector2D& Center, float R, int32& Idx, int32 Slot, const FVector2D& Pos)
	{
		FVector2D To = Center;
		for (int32 Guard = 0; Guard < 8; ++Guard)
		{
			const float A = FMath::DegreesToRadians(float(Idx % 8) * 45.f + float(Slot % 4) * 11.f);
			To = Center + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R;
			if (Dist(Pos, To) > FMath::Max(3.f, R * 0.35f)) { break; }
			++Idx;
		}
		return To;
	}

	// 巡回の輪の次の節（着いたら次へ・向きは機体の並びの偶奇）。Idx < 0 = いちばん近い節から。bOutNew = 節が変わった
	FVector2D PatrolGoal(const TArray<FVector2D>& Ring, int32& Idx, int32 Slot, const FVector2D& Pos, bool& bOutNew)
	{
		bOutNew = false;
		const int32 N = Ring.Num();
		if (N == 0) { return Pos; }
		if (Idx < 0 || Idx >= N)
		{
			float BestD = 1e18f;
			for (int32 i = 0; i < N; ++i) { const float D = Dist(Pos, Ring[i]); if (D < BestD) { BestD = D; Idx = i; } }
			bOutNew = true;
		}
		if (Dist(Pos, Ring[Idx]) < 4.5f) { Idx = (Idx + ((Slot & 1) ? 1 : N - 1)) % N; bOutNew = true; }
		return Ring[Idx];
	}

	bool InZone(const FView& V) { return V.Me.Pos.Size() <= V.W.ZoneRM + 1.f && FMath::Abs(V.Me.Z - 1.f - V.W.InteriorZ) < 3.5f; }

	int32 OwnSubIdx(const FWorldV& W)
	{
		if (W.NSub < 2) { return 0; }
		return (FVector2D::DistSquared(W.SubXY[0], W.BaseMine) <= FVector2D::DistSquared(W.SubXY[1], W.BaseMine)) ? 0 : 1;
	}

	// ════ 目的を選ぶ（docs/89 §10.1-3）════
	int32 Decide(const FView& V, FBrainMem& M)
	{
		const FSelf& Me = V.Me;
		const FWorldV& W = V.W;
		const float HpK = (Me.MaxHP > 0.f) ? Me.HP / Me.MaxHP : 1.f;
		// 退く: HP 35% 未満で入り、85% まで戻るか延長に入るまで続ける
		if (M.bRetreating) { if (HpK >= Bot::RetreatUntilK || W.bOvertime) { M.bRetreating = false; } }
		else if (HpK < Bot::RetreatBelowK && !W.bOvertime && !Me.bInOwnBase) { M.bRetreating = true; }
		if (M.bRetreating) { return ORetreat; }

		int32 NClaim[ONum] = { 0, 0, 0, 0, 0, 0, 0 };
		int32 NAllyIn = Me.bInCore ? 1 : 0;
		for (const FAlly& A : V.Allies)
		{
			if (A.bDead) { continue; }
			if (A.bInCore) { ++NAllyIn; }
			const int32 O = (A.Objective >= 0) ? A.Objective : (A.bInCore ? int32(OCore) : -1);
			if (O >= 0 && O < ONum) { ++NClaim[O]; }
		}
		const int32 R = FMath::Clamp(Me.Role, 0, 4);
		const int32 Own = OwnSubIdx(W), Foe = 1 - Own;
		float S[ONum] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };
		// コアへ / コアを守る
		{
			float s = Bot::WCore[R];
			if (W.CoreOwner != 1) { s *= 1.35f; }
			else if (W.bContested) { s *= 1.5f; }
			else if (NAllyIn - (Me.bInCore ? 1 : 0) >= 2) { s *= 0.5f; }   // 味方が 2 機居る = 自分は別の仕事へ
			S[OCore] = s;
		}
		// 自陣のサブ
		if (W.NSub > Own && W.SubOwner[Own] != 1)
		{
			float s = Bot::WOwnSub[R] * ((W.MatchT < 45.f) ? 1.6f : 1.f);
			if (Dist(Me.Pos, W.SubXY[Own]) < 30.f) { s *= 1.6f; }
			if (NClaim[OOwnSub] >= 1 && M.Objective != OOwnSub) { s *= 0.08f; }
			S[OOwnSub] = s;
		}
		// 敵のサブ
		if (W.NSub > Foe && W.NSub >= 2 && W.SubOwner[Foe] != 1 && W.MatchT >= 50.f)
		{
			float s = Bot::WFoeSub[R] * ((W.CoreOwner == 1 && !W.bContested) ? 1.4f : 0.7f);
			if (Dist(Me.Pos, W.SubXY[Foe]) < 30.f) { s *= 1.6f; }
			if (NClaim[OFoeSub] >= 1 && M.Objective != OFoeSub) { s *= 0.08f; }
			S[OFoeSub] = s;
		}
		// 味方に付く（サポート）: 80 m の内で HP が 70% を切った、コアの外の味方
		{
			M.EscortId = -1;
			float BestK = 0.7f;
			for (const FAlly& A : V.Allies)
			{
				if (A.bDead || A.bInCore || A.MaxHP <= 0.f || Dist(A.Pos, Me.Pos) > 80.f) { continue; }
				const float K = A.HP / A.MaxHP;
				if (K < BestK) { BestK = K; M.EscortId = A.Id; }
			}
			if (M.EscortId >= 0) { S[OEscort] = Bot::WEscort[R]; }
		}
		// 橋（終盤）: 渡れるようになったら 1 機（負けていれば 2 機）
		if (W.BridgeDownIn >= 0.f && W.BridgeDownIn <= 4.f && !InZone(V))
		{
			float s = Bot::WBridge[R] * ((W.CoreOwner != 1 || W.bContested) ? 1.2f : 0.6f) * ((W.ScoreMine < W.ScoreFoe) ? 1.3f : 1.f);
			const int32 Cap = (W.ScoreMine < W.ScoreFoe) ? 2 : 1;
			if (NClaim[OBridge] >= Cap && M.Objective != OBridge) { s *= 0.08f; }
			S[OBridge] = s;
		}
		int32 Best = OCore;
		float BestS = -1.f;
		const int32 Cur = (M.Objective == OHold) ? int32(OCore) : M.Objective;
		for (int32 o = 0; o < ONum; ++o)
		{
			if (o == OHold || o == ORetreat) { continue; }
			const float s = S[o] * M.W[o] * ((o == Cur) ? Bot::StickK : 1.f);
			if (s > BestS) { BestS = s; Best = o; }
		}
		if (Best == OCore && Me.bInCore && W.CoreOwner == 1) { Best = OHold; }
		return Best;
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

void XGearCCBot::Think(const FView& V, const FNav* Nav, const FParams& P, FBrainMem& M, float Dt, FCmd& Out)
{
	Out = FCmd();
	const FSelf& Me = V.Me;
	const FWorldV& W = V.W;
	M.Clock += Dt;
	if (!M.bInit)
	{
		M.bInit = true;
		for (int32 o = 0; o < ONum; ++o) { M.W[o] = 1.f + M.Rng.FRandRange(-Bot::PersonaK, Bot::PersonaK); }
		M.DecideT = M.Rng.FRandRange(0.f, 0.5f);
	}
	if (!M.bAimInit) { M.bAimInit = true; M.AimYawDeg = Me.YawDeg; M.AimPitchDeg = 0.f; }
	Out.AimYawDeg = M.AimYawDeg;
	Out.AimPitchDeg = M.AimPitchDeg;
	if (Me.bDead || Me.bFrozen || !W.bInPlay)
	{
		// 倒れている・秒読み・終了: 何も押さない。復帰したら道を取り直す
		if (Me.bDead) { M.bWasDead = true; }
		Out.bBrake = true;
		M.TargetId = -1; M.TargetSeenT = 0.f; M.StuckT = 0.f; M.ReverseT = 0.f;
		return;
	}
	if (M.bWasDead) { M.bWasDead = false; M.bHasGoal = false; M.bRetreating = false; M.OrbitIdx = -1; M.AimYawDeg = Me.YawDeg; M.AimPitchDeg = 0.f; M.DecideT = 0.f; }
	M.AliveSec += Dt;

	// ---- 目的 ----
	M.DecideT -= Dt;
	if (M.DecideT <= 0.f)
	{
		M.DecideT = Bot::DecideSec;
		const int32 NewObj = Decide(V, M);
		const bool bSameTrip = (NewObj == M.Objective) || (NewObj == OHold && M.Objective == OCore) || (NewObj == OCore && M.Objective == OHold);
		if (!bSameTrip) { M.bHasGoal = false; M.OrbitIdx = -1; }
		M.Objective = NewObj;
	}
	if (M.Objective >= 0 && M.Objective < ONum) { M.ObjSec[M.Objective] += Dt; }

	// ---- 行き先 ----
	const bool bZone = InZone(V);
	const bool bBridgeOpen = (W.BridgeDownIn >= 0.f && W.BridgeDownIn <= 0.01f);
	FVector2D Goal = FVector2D::ZeroVector;
	float GoalZ = 0.f;
	bool bLocal = false;      // 道を使わず、その場の動き（巡回）
	bool bHold = false;       // 着いた = わざと止まる（動けないに数えない）
	FVector2D LocalTo = Me.Pos;
	const int32 Own = OwnSubIdx(W), Foe = 1 - Own;
	switch (M.Objective)
	{
	case OOwnSub:
	case OFoeSub:
	{
		const int32 Si = (M.Objective == OOwnSub) ? Own : Foe;
		const FVector2D Sx = W.SubXY[Si];
		Goal = Sx; GoalZ = Me.Z;
		if (Nav && Nav->SubRing[Si].Num() > 0)
		{
			// 区画（r 18）の中の輪を回る（台座と遮蔽の間 = 道の網の確かめた辺だけを走る）
			if (Dist(Me.Pos, Sx) > 24.f) { M.OrbitIdx = -1; }
			bool bNew = false;
			Goal = PatrolGoal(Nav->SubRing[Si], M.OrbitIdx, Me.Slot, Me.Pos, bNew);
			if (bNew) { M.bHasGoal = false; }
		}
		else if (Dist(Me.Pos, Sx) <= 13.f) { bLocal = true; LocalTo = OrbitPoint(Sx, 8.f, M.OrbitIdx, Me.Slot, Me.Pos); }
		break;
	}
	case OEscort:
	{
		const FAlly* A = V.Allies.FindByPredicate([&M](const FAlly& X) { return X.Id == M.EscortId; });
		if (A)
		{
			Goal = A->Pos; GoalZ = A->Z;
			if (Dist(Me.Pos, A->Pos) <= 10.f && A->bLos) { bHold = true; }   // 付いた = 近くで止まる（付いて行く相手が動けば、また道を取る）
		}
		else { Goal = FVector2D::ZeroVector; GoalZ = W.InteriorZ + 1.f; }
		break;
	}
	case ORetreat:
	{
		// いちばん近い修理点か自陣の拠点
		Goal = W.BaseMine; GoalZ = Me.Z;
		float BestD = Dist(Me.Pos, W.BaseMine) * 1.15f;
		for (int32 i = 0; i < W.NRes; ++i) { const float D = Dist(Me.Pos, W.ResXY[i]); if (D < BestD) { BestD = D; Goal = W.ResXY[i]; } }
		if (Dist(Me.Pos, Goal) <= 6.f) { bHold = true; }   // 着いた = 止まって直す（撃つのは続ける）
		break;
	}
	default:   // コアへ / 守る / 橋
		if (bZone && Nav && Nav->CoreRingOut.Num() > 0)
		{
			// 内部の輪を回る（遮蔽に当たらない事を確かめた節の並び）。ディフェンダーとジャマーは内側の輪
			const bool bIn = (Me.Role == 1 || Me.Role == 4) && Nav->CoreRingIn.Num() > 0;
			bool bNew = false;
			Goal = PatrolGoal(bIn ? Nav->CoreRingIn : Nav->CoreRingOut, M.OrbitIdx, Me.Slot, Me.Pos, bNew);
			GoalZ = W.InteriorZ + 1.f;
			if (bNew) { M.bHasGoal = false; }
		}
		else if (bZone)
		{
			bLocal = true;
			LocalTo = OrbitPoint(FVector2D::ZeroVector, Bot::OrbitRM[FMath::Clamp(Me.Role, 0, 4)], M.OrbitIdx, Me.Slot, Me.Pos);
		}
		else
		{
			M.OrbitIdx = -1;
			// 内部の、自分の側の点へ（橋を使う機体は落とし口の側 = 東）
			const FVector2D Side = (M.Objective == OBridge) ? FVector2D(1.f, 0.f) : Me.Pos.GetSafeNormal();
			Goal = Side * 22.f; GoalZ = W.InteriorZ + 1.f;
		}
		break;
	}

	// ---- 道 ----
	float Err = 0.f;
	float LeftM = 0.f;
	if (bHold)
	{
		Out.Throttle = 0.f; Out.Steer = 0.f; Out.bBrake = true;
	}
	else if (bLocal)
	{
		DriveTo(Me, LocalTo, Out, Err);
		Out.Throttle = FMath::Min(Out.Throttle, 0.85f);
		M.bHasGoal = false;
	}
	else
	{
		M.RepathT -= Dt;
		const bool bGoalMoved = !M.bHasGoal || Dist(Goal, M.Goal) > 8.f;
		const bool bNeedBridge = (M.Objective == OBridge);
		if (Nav && (bGoalMoved || M.RepathT <= 0.f || bNeedBridge != M.bPathBridge))
		{
			TArray<FVector2D> NewPath;
			float Len = 0.f;
			if (Nav->Path(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, bNeedBridge, W.Walls, NewPath, Len))
			{
				M.Path = MoveTemp(NewPath);
				M.PathSeg = 0;
				M.Goal = Goal; M.GoalZ = GoalZ; M.bHasGoal = true; M.bPathBridge = bNeedBridge;
			}
			else { ++M.NoPathN; M.bHasGoal = false; M.Path.Reset(); }
			// 取り直す間隔: 壁が生えている・味方を追っている = 短く
			M.RepathT = (W.Walls.Num() > 0 || M.Objective == OEscort) ? 1.0f : 4.0f;
		}
		bool bEnd = false;
		const float Look = FMath::Clamp(Me.SpeedMps * 0.55f, 6.f, 14.f);
		FVector2D To = (M.Path.Num() > 0) ? PathTarget(M.Path, M.PathSeg, Me.Pos, Look, bEnd, LeftM) : Goal;
		if (bEnd) { To = Goal; }
		DriveTo(Me, To, Out, Err);
		Out.bBoost = !bEnd && LeftM > 35.f && FMath::Abs(Err) < 12.f && Me.BoostMeter > 0.35f && !Me.bStun;
	}

	// ---- 動けない: 進みたいのに 2 秒 1 m/s 未満 = 1 秒 後退して舵を逆へ → 道を取り直す ----
	if (M.ReverseT > 0.f)
	{
		M.ReverseT -= Dt;
		Out.Throttle = -1.f;
		Out.Steer = -Out.Steer;
		Out.bBoost = false;
		if (M.ReverseT <= 0.f) { M.bHasGoal = false; }
	}
	else if (Me.SpeedMps < 1.f && !Me.bStun && !Me.bDropping && !bHold)
	{
		M.StuckT += Dt;
		M.IdleSec += Dt;
		if (M.StuckT >= Bot::StuckSec) { M.StuckT = 0.f; M.ReverseT = Bot::ReverseSec; ++M.StuckN; M.LastStuckXY = Me.Pos; }
	}
	else { M.StuckT = 0.f; }

	// ---- 撃つ: 見通しの通る敵のうち、いちばん近い的（影分身も本物と同じに数える）----
	const FWeapon& Wp = Weapons[FMath::Clamp(Me.Role, 0, RoleCount() - 1)];
	const FFoe* Best = nullptr;
	float BestD = Wp.RangeM;
	for (const FFoe& F : V.Foes)
	{
		if (!F.bLos || F.bCheatDecoy) { continue; }
		const float D = Dist(F.Pos, Me.Pos);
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
		const float D0 = Dist(Best->Pos, Me.Pos);
		const float Tof = D0 / FMath::Max(Wp.SpeedMps, 1.f);
		const FVector2D Lead = Best->Pos + Best->Vel * (Tof * P.LeadK);
		const FVector2D D2 = Lead - Me.Pos;
		const float WantYaw = YawOf(D2) + M.NoiseYaw;
		const float WantPitch = FMath::RadiansToDegrees(FMath::Atan2(Best->Z - Me.Z, FMath::Max(float(D2.Size()), 1.f))) + M.NoisePitch;
		const float StepA = P.AimRateDps * Dt;
		const float dY = NormDeg(WantYaw - M.AimYawDeg);
		M.AimYawDeg = NormDeg(M.AimYawDeg + FMath::Clamp(dY, -StepA, StepA));
		M.AimPitchDeg += FMath::Clamp(WantPitch - M.AimPitchDeg, -StepA, StepA);
		// 反応の遅れが過ぎていて、狙いが的に乗っている間だけ撃つ
		const float Off = FMath::Abs(NormDeg(YawOf(D2) - M.AimYawDeg));
		const float Tol = FMath::Max(2.5f, FMath::RadiansToDegrees(FMath::Atan2(2.2f, FMath::Max(D0, 1.f))) + P.AimNoiseDeg);
		Out.bFire = (M.TargetSeenT >= P.ReactSec) && (Off <= Tol);
	}
	Out.AimYawDeg = M.AimYawDeg;
	Out.AimPitchDeg = M.AimPitchDeg;
}
