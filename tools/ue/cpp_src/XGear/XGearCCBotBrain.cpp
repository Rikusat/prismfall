// XGearCCBotBrain — bot の頭（完成フェーズ 段 5・docs/89 §10・§10.1）。
//   🔴 このファイルは機体のクラスを知らない: XGearCCPawn.h・世界（UWorld）・アクタの列挙を読み込まない。読むのは目が作った写し（FView）と道の網（FNav）だけ
//      = 人に無い情報（分身の真偽・敵の再使用・壁越しの位置・敵の HP）を読めない形。監査の道具（xgear_net_audit.py の N-17）がこの決まりを見張る。
//   🔴 手元の時計を読まない。時間 = 渡された Dt の積み上げ（FBrainMem::Clock）。乱数 = FBrainMem::Rng（試合の種から）。
//   流れ: 目的を選ぶ（0.5 秒ごと・7 つ）→ 行き先 → 道（網）→ 舵 ｜ 的を選ぶ → スキル（役ごとの決まり）→ 狙う → 撃つ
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

	// 🔴 tune9 段 2（Ric 2026-12-13 17:45・docs/78 §5z-36 の 3 (d)）: 型 1 の壁は跳ね返す = 型 0 の「擦って進む」が無い（同じ種の試合で、コアの中の遮蔽の斜めの面の前を
	//    行ったり来たりする詰まり 18 回 / 490 秒）。跳ね返った後 1.5 秒か跳ね返った所から 5 m 離れるまでは、行きたい向きから壁へ向かう成分を除いた向き（壁に沿う）へ舵を切り、速さ 3.5 m/s 以下（7 m/s 超はブレーキ）・ブーストしない（監査 s2 L6 = 文を今の作りへ）。
	//    同じ所（前の跳ね返りから 5 m の内・6 秒の内）で 3 回目の跳ね返り = 詰まり → 0.6 秒後退して道を取り直す（前の「動けない」と同じ逃げ方）。型 0 は呼ばない
	FORCENOINLINE void K1Guide(const FSelf& Me, FBrainMem& M, float Dt, const FVector2D& To, FCmd& Out)
	{
		if (Me.Bounces != M.K1BounceSeen)
		{
			const bool bFirst = M.K1BounceSeen < 0;
			M.K1BounceSeen = Me.Bounces;
			if (!bFirst)
			{
				M.K1GuideT = 1.5f; M.K1GuideN2 = Me.BounceN.GetSafeNormal(); ++M.K1GuideN;   // 🔴 段 2 の 2 回目: 0.9 → 1.5 秒（5 m 離れたら終わる = 下）
				const bool bSame = (M.Clock - M.K1LastBounceClk) <= 6.f && FVector2D::Distance(Me.Pos, M.K1LastBounceXY) <= 5.f;
				M.K1JamRun = bSame ? M.K1JamRun + 1 : 1;
				M.K1LastBounceClk = M.Clock; M.K1LastBounceXY = Me.Pos;
				if (M.K1JamRun >= 3) { M.K1JamRun = 0; ++M.K1JamN; M.ReverseT = 0.6f; M.bHasGoal = false; M.K1GuideT = 0.f; }
			}
		}
		if (M.K1GuideT <= 0.f || M.ReverseT > 0.f) { return; }
		M.K1GuideT -= Dt;
		if (FVector2D::Distance(Me.Pos, M.K1LastBounceXY) > 5.f) { M.K1GuideT = 0.f; return; }   // 跳ね返った所から 5 m 離れた = 終わり
		FVector2D Dir = To - Me.Pos;
		if (Dir.SizeSquared() < 0.01f || M.K1GuideN2.IsNearlyZero()) { return; }
		Dir.Normalize();
		const float In = float(FVector2D::DotProduct(Dir, M.K1GuideN2));
		if (In < 0.f) { Dir -= M.K1GuideN2 * In; }
		if (Dir.SizeSquared() < 0.04f) { Dir = FVector2D(-M.K1GuideN2.Y, M.K1GuideN2.X); }   // まっすぐ壁へ = 面に沿う向き
		float ErrG = 0.f;
		DriveTo(Me, Me.Pos + Dir.GetSafeNormal() * 8.f, Out, ErrG);
		// 🔴 段 2 の 2 回目: 速さ 3.5 m/s 以下（面へ 4 m/s 未満 = 跳ね返らず前の「滑る」応答 = 型 0 の擦りと同じ）。速い間はスロットル 0（牛歩へ落ちる）・7 m/s 超はブレーキ
		Out.Throttle = (Me.SpeedMps > 3.5f) ? 0.f : FMath::Min(Out.Throttle, 0.5f);
		Out.bBrake = Me.SpeedMps > 7.f;
		Out.bBoost = false;
	}

	// 点のまわりを回る（輪の節が無い盤面の予備）
	FVector2D OrbitPoint(const FVector2D& Center, float R, int32& Idx, int32 Slot, const FVector2D& Pos)
	{
		FVector2D To = Center;
		if (Idx < 0) { Idx = 0; }
		for (int32 Guard = 0; Guard < 8; ++Guard)
		{
			const float A = FMath::DegreesToRadians(float(Idx % 8) * 45.f + float(Slot % 4) * 11.f);
			To = Center + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R;
			if (Dist(Pos, To) > FMath::Max(3.f, R * 0.35f)) { break; }
			++Idx;
		}
		return To;
	}

	// 巡回の輪の次の節（着いたら次へ）。Idx < 0 = いちばん近い節から。bOutNew = 節が変わった
	//   Prefer: 0 = 向きは機体の並びの偶奇 / −1 = Ref に近い方の隣へ（寄る）/ +1 = Ref から遠い方の隣へ（離れる）
	FVector2D PatrolGoal(const TArray<FVector2D>& Ring, int32& Idx, int32 Slot, const FVector2D& Pos, int32 Prefer, const FVector2D& Ref, bool& bOutNew)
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
		if (Dist(Pos, Ring[Idx]) < 4.5f)
		{
			const int32 Up = (Idx + 1) % N, Dn = (Idx + N - 1) % N;
			if (Prefer == 0) { Idx = (Slot & 1) ? Up : Dn; }
			else
			{
				const bool bUpNear = Dist(Ring[Up], Ref) < Dist(Ring[Dn], Ref);
				Idx = ((Prefer < 0) == bUpNear) ? Up : Dn;
			}
			bOutNew = true;
		}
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
		if (M.bDummy) { return (Me.bInCore && W.CoreOwn == 1) ? int32(OHold) : int32(OCore); }   // 頭の無い的 = 内部を回るだけ
		const float HpK = (Me.HpMax > 0.f) ? Me.Hp / Me.HpMax : 1.f;
		// 退く: HP が線を切ったら入り、戻るか延長に入るまで続ける。近くに味方のサポートが居れば、線を下げる（直してもらえる）
		bool bHealerNear = false;
		for (const FAlly& A : V.Allies) { if (!A.bDown && A.Role == 2 && Dist(A.Pos, Me.Pos) <= 30.f) { bHealerNear = true; } }
		const float Below = bHealerNear ? Bot::RetreatBelowK * 0.6f : Bot::RetreatBelowK;
		if (M.bRetreating) { if (HpK >= Bot::RetreatUntilK || W.bOvertime) { M.bRetreating = false; } }
		else if (HpK < Below && !W.bOvertime && !Me.bInOwnBase) { M.bRetreating = true; }
		if (M.bRetreating) { return ORetreat; }

		int32 NClaim[ONum] = { 0, 0, 0, 0, 0, 0, 0 };
		int32 NAllyIn = Me.bInCore ? 1 : 0;
		for (const FAlly& A : V.Allies)
		{
			if (A.bDown) { continue; }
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
			if (W.CoreOwn != 1) { s *= 1.35f; }
			else if (W.bContested) { s *= 1.5f; }
			else if (NAllyIn - (Me.bInCore ? 1 : 0) >= 2) { s *= 0.5f; }   // 味方が 2 機居る = 自分は別の仕事へ
			S[OCore] = s;
		}
		// 自陣のサブ
		if (W.NSub > Own && W.SubOwn[Own] != 1)
		{
			float s = Bot::WOwnSub[R] * ((W.MatchT < 45.f) ? 1.6f : 1.f);
			if (Dist(Me.Pos, W.SubXY[Own]) < 30.f) { s *= 1.6f; }
			if (NClaim[OOwnSub] >= 1 && M.Objective != OOwnSub) { s *= 0.08f; }
			S[OOwnSub] = s;
		}
		// 敵のサブ
		if (W.NSub > Foe && W.NSub >= 2 && W.SubOwn[Foe] != 1 && W.MatchT >= 50.f)
		{
			float s = Bot::WFoeSub[R] * ((W.CoreOwn == 1 && !W.bContested) ? 1.4f : 0.7f);
			if (Dist(Me.Pos, W.SubXY[Foe]) < 30.f) { s *= 1.6f; }
			if (M.Objective == OFoeSub && (Dist(Me.Pos, W.SubXY[Foe]) < 150.f || Me.Pos.Size() > 80.f)) { s *= 3.f; }   // 向かい始めたら、着くまで目的を変えにくく（1 回目の 20 試合 = 敵のサブへ着いた試合 0）
			if (NClaim[OFoeSub] >= 1 && M.Objective != OFoeSub) { s *= 0.08f; }
			S[OFoeSub] = s;
		}
		// 味方に付く（サポート）: 80 m の内で HP が 70% を切った、コアの外の味方
		{
			M.EscortId = -1;
			float BestK = 0.7f;
			for (const FAlly& A : V.Allies)
			{
				if (A.bDown || A.bInCore || A.HpMax <= 0.f || Dist(A.Pos, Me.Pos) > 80.f) { continue; }
				const float K = A.Hp / A.HpMax;
				if (K < BestK) { BestK = K; M.EscortId = A.Id; }
			}
			if (M.EscortId >= 0) { S[OEscort] = Bot::WEscort[R]; }
		}
		// 橋（終盤）: 渡れるようになったら 1 機（負けていれば 2 機）
		if (W.BridgeDownIn >= 0.f && W.BridgeDownIn <= 4.f && !InZone(V))
		{
			float s = Bot::WBridge[R] * ((W.CoreOwn != 1 || W.bContested) ? 1.2f : 0.6f) * ((W.ScoreMine < W.ScoreFoe) ? 1.3f : 1.f);
			const int32 Cap = (W.ScoreMine < W.ScoreFoe) ? 2 : 1;
			if (NClaim[OBridge] >= Cap && M.Objective != OBridge) { s *= 0.08f; }
			if (M.Objective != OBridge && Dist(Me.Pos, W.BaseMine) > 60.f) { s *= 0.25f; }   // 橋へ向かうのは出撃点の近くから（前線から引き返さない）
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
		if (Best == OCore && Me.bInCore && W.CoreOwn == 1) { Best = OHold; }
		return Best;
	}

	// ════ 的を選ぶ: 見通しの通る敵のうち、距離と分かっている HP で（影分身も本物と同じに数える = docs/89 §4.7）════
	const FFoe* PickTarget(const FView& V, const FParams& P, FBrainMem& M, float RangeM, float Dt)
	{
		const FSelf& Me = V.Me;
		if (M.IgnoreT > 0.f) { M.IgnoreT -= Dt; if (M.IgnoreT <= 0.f) { M.IgnoreId = -1; } }
		const FFoe* Best = nullptr;
		float BestS = 1e18f;
		for (const FFoe& F : V.Foes)
		{
			if (!F.bLos || F.bCheatDecoy) { continue; }
			if (F.bScanCovered && !F.bMarked) { continue; }   // 味方のスキャンの円の内で印が付かない = 分身と分かる（人の画面でも同じ）
			if (F.Id == M.IgnoreId) { continue; }              // 強い bot: 2 秒見続けて 1 発も撃たない的を 50% で分身と見なした
			const float D = Dist(F.Pos, Me.Pos);
			if (D > RangeM) { continue; }
			float s = D * ((F.Id == M.TargetId) ? 0.85f : 1.f);
			if (F.HPKnown >= 0.f && F.HpMax > 0.f) { s *= 0.6f + 0.4f * (F.HPKnown / F.HpMax); }   // 削れている的を先に
			if (F.Role == 2) { s *= 0.9f; }                                                          // サポートを先に倒す（§4.6）
			if (s < BestS) { BestS = s; Best = &F; }
		}
		if (!Best) { M.TargetId = -1; M.TargetSeenT = 0.f; M.bIgnoreRolled = false; return nullptr; }
		if (Best->Id != M.TargetId) { M.TargetId = Best->Id; M.TargetSeenT = 0.f; M.bIgnoreRolled = false; }
		M.TargetSeenT += Dt;
		if (P.Level >= 2 && !M.bIgnoreRolled && M.TargetSeenT >= 2.f && Best->FireAgo >= 2.f && (V.W.Bits5t & 2) == 0)   // 🔴 §5t: 分身も撃つ = 「撃たない = 分身」の読みは外れる（使わない）
		{
			M.bIgnoreRolled = true;
			if (M.Rng.FRand() < 0.5f) { M.IgnoreId = Best->Id; M.IgnoreT = 4.f; }
		}
		return Best;
	}

	// 押す（0.15 秒 押してから離す = 押した瞬間が刻みに 1 回立つ）。次のスキルの押しまで 0.45 秒 空ける
	bool Press(float& T, FBrainMem& M) { if (M.GapT > 0.f || T > 0.f) { return false; } T = 0.15f; M.GapT = 0.45f; return true; }

	// ════ スキル（役ごとの決まり = docs/89 §10 の表）。狙いを借りる技は bOutAim / OutYaw / OutPitch を返す ════
	void Skills(const FView& V, const FParams& P, FBrainMem& M, float Dt, const FFoe* Tg, float TgDist, float AimOffDeg, bool bZone,
	            bool& bOutAim, float& OutYaw, float& OutPitch, bool& bOutNoFire)
	{
		const FSelf& Me = V.Me;
		const FWorldV& W = V.W;
		bOutAim = false; bOutNoFire = false;
		M.GapT = FMath::Max(0.f, M.GapT - Dt);
		M.PQ = FMath::Max(0.f, M.PQ - Dt); M.PE = FMath::Max(0.f, M.PE - Dt); M.PF = FMath::Max(0.f, M.PF - Dt); M.PAlt = FMath::Max(0.f, M.PAlt - Dt);
		M.WallCdT = FMath::Max(0.f, M.WallCdT - Dt); M.StunCdT = FMath::Max(0.f, M.StunCdT - Dt); M.FlyCdT = FMath::Max(0.f, M.FlyCdT - Dt);
		M.AltCdT = FMath::Max(0.f, M.AltCdT - Dt);
		M.RiHealCdT = FMath::Max(0.f, M.RiHealCdT - Dt);   // 🔴 RI1 段 2
		if (Me.bSilence || Me.bStunned) { M.bHoldQ = false; M.bHoldE = false; M.StunHoldT = 0.f; M.WallPhase = 0; M.RayPhase = 0; M.bHoldAlt = false; M.AltPhase = 0; M.AltDropT = 0.f; return; }
		const bool bAltB = (W.Bits5t & 9) == 9;   // 🔴 §5t: 右クリックの技が在る + bot が使う
		const bool bT32 = (W.BitsTune & 32) != 0;   // 🔴 docs/78 §5z-15: サポート = 右クリック リペアビーム・Q 加速パネル（鍵の付け替えは bot のビット 64 に依らない = 回復が止まらない）
		const float HpK = (Me.HpMax > 0.f) ? Me.Hp / Me.HpMax : 1.f;
		int32 NNear13 = 0, NNear16 = 0;
		for (const FFoe& F : V.Foes) { const float D = Dist(F.Pos, Me.Pos); if (FMath::Abs(F.Z - Me.Z) < 5.f) { NNear13 += (D <= 13.f) ? 1 : 0; NNear16 += (D <= 15.f) ? 1 : 0; } }
		const bool bSimple = (P.Level == 0);   // 弱い = 再使用ごとの単純な決まり（壁の縦・レイの先読み・飛行は使わない）
		switch (Me.Role)
		{
		case 0:   // ---- アサルト ----
		{
			// Q ブレードラッシュ: 見えている敵へ（8〜20 m・狙いが乗っている・コアのまわり = 落ちる縁から遠い所だけ）
			if (Tg && Me.CdQ <= 0.f && TgDist >= 8.f && TgDist <= 20.f && AimOffDeg < 6.f && Me.Pos.Size() < 46.f && !Me.bSlow) { Press(M.PQ, M); }
			// E アーマーブレイク: 撃ち始めるとき
			else if (Tg && Me.CdE <= 0.f && TgDist <= 70.f && AimOffDeg < 6.f) { Press(M.PE, M); }
			// F ゲートインパクト: まわり 13 m に敵 2 機・または内部の争奪で 1 機
			else if (Me.Ult >= 100.f && (NNear13 >= 2 || (NNear13 >= 1 && bZone && (W.bContested || W.CoreOwn != 1)))) { Press(M.PF, M); }
			// 🔴 §5t: 右クリック = スコープ（22〜100 m の的に狙いが乗っている間。bot の効き = 狙いの揺れ × ScopeBotNoiseK・射程は変わらない）
			if (bAltB) { M.bHoldAlt = Tg && TgDist >= 22.f && TgDist <= 100.f && AimOffDeg < 12.f && Me.EN > (M.bHoldAlt ? 2.f : 20.f) && !Me.bSlow; }
			break;
		}
		case 1:   // ---- ディフェンダー ----
		{
			// E 結晶の天蓋: 撃たれ始め（HP が減っているか、内部を守っている間）
			if (Me.CdE <= 0.f && Me.HurtAgo < 0.6f && (HpK < 0.75f || bZone)) { Press(M.PE, M); }
			// F アンカーフィールド: まわり 15 m に敵 2 機
			else if (Me.Ult >= 100.f && NNear16 >= 2 && !((W.BitsRi & 4) != 0 && (Me.bAir || Me.bDropping || Me.bInOwnBase || [&]() { int32 Na = 0; for (const FAlly& A : V.Allies) { if (!A.bDown && Dist(A.Pos, Me.Pos) <= 14.f && FMath::Abs(A.Z - Me.Z) < 5.f) { ++Na; } } return Na >= 2; }()))) { Press(M.PF, M); }   // 🔴 RI1 段 2（§14.6）: 口 4 = スローフィールド（味方も遅くなる）
			// 🔴 §5t: 右クリック = バリア（撃たれ始め・まわりに敵 2 機）= 照準の向き（的へ向いている）の前
			if (bAltB) { M.bHoldAlt = ((Tg && TgDist <= 70.f && Me.HurtAgo < 1.5f) || NNear16 >= 2) && Me.EN > (M.bHoldAlt ? 3.f : 20.f); }
			// 🔴 §5t: Q = 進む壁（内部の敵を押し出す・寄って来る敵を押し返して立つ）= 的へ向けて押す（進む向き = 押したときの照準の向き）
			if ((W.Bits5t & 12) == 12)
			{
				if (M.WallPhase == 0 && Me.Charges > 0 && M.WallCdT <= 0.f && M.GapT <= 0.f && !Me.bInOwnBase && !Me.bWaveMoving)
				{
					for (const FFoe& F : V.Foes)
					{
						if (!F.bLos) { continue; }
						const float D = Dist(F.Pos, Me.Pos);
						const FVector2D ToMe = (Me.Pos - F.Pos).GetSafeNormal();
						const float Closing = float(FVector2D::DotProduct(F.Vel, ToMe));
						const bool bOut = D >= 5.f && D <= 22.f && F.Pos.Size() <= W.ZoneRM && (W.CoreOwn == 1 || W.bContested || bZone);   // 内部の敵を外へ
						const bool bBack = D >= 7.f && D <= 20.f && Closing > 4.f;                                                          // 寄って来る敵を押し返す
						if (bOut || bBack) { M.WallPhase = 2; M.WallT = 0.f; M.WallAt = F.Pos; break; }
					}
				}
				if (M.WallPhase == 2)
				{
					M.WallT += Dt;
					bOutAim = true; bOutNoFire = true;
					OutYaw = YawOf(M.WallAt - Me.Pos);
					OutPitch = 0.f;
					const float Off = FMath::Abs(NormDeg(OutYaw - M.AimYawDeg));
					if (Off <= 5.f && M.WallT >= 0.12f && Press(M.PQ, M)) { M.WallPhase = 0; M.WallCdT = 4.f; }
					else if (M.WallT > 1.2f) { M.WallPhase = 0; M.WallCdT = 1.f; }
				}
				break;
			}
			// Q 結晶の壁: 寄って来る敵の前に横 / 逃げる敵の先に縦。押している間 = 下見・離すと生える
			if (M.WallPhase == 0 && Me.Charges > 0 && M.WallCdT <= 0.f && M.GapT <= 0.f && !Me.bInOwnBase)
			{
				for (const FFoe& F : V.Foes)
				{
					if (!F.bLos) { continue; }
					const float D = Dist(F.Pos, Me.Pos);
					const FVector2D ToMe = (Me.Pos - F.Pos).GetSafeNormal();
					const float Closing = float(FVector2D::DotProduct(F.Vel, ToMe));
					if (D >= 16.f && D <= 42.f && Closing > 5.f)
					{
						// 進む先をふさぐ: 敵の手前 9 m に横
						M.WallPhase = 1; M.WallT = 0.f; M.bWallVert = false; M.bWallAlt = false;
						M.WallAt = Me.Pos + (F.Pos - Me.Pos).GetSafeNormal() * FMath::Clamp(D - 9.f, 10.f, 32.f);
						break;
					}
					if (!bSimple && D >= 10.f && D <= 28.f && Closing < -6.f && F.HPKnown >= 0.f && F.HpMax > 0.f && F.HPKnown / F.HpMax < 0.45f)
					{
						// 逃げ道を切る: 逃げる先 1 秒ぶんに縦
						M.WallPhase = 1; M.WallT = 0.f; M.bWallVert = true; M.bWallAlt = false;
						M.WallAt = F.Pos + F.Vel * 1.0f;
						break;
					}
				}
			}
			if (M.WallPhase == 1)
			{
				M.WallT += Dt;
				const FVector2D D2 = M.WallAt - Me.Pos;
				const float D = FMath::Clamp(float(D2.Size()), 8.f, 35.f);
				bOutAim = true; bOutNoFire = true;
				OutYaw = YawOf(D2);
				OutPitch = -FMath::RadiansToDegrees(FMath::Atan2(1.3f, D));
				M.bHoldQ = true;
				if (M.bWallVert && !M.bWallAlt && M.WallT >= 0.2f) { M.bWallAlt = true; M.PAlt = 0.15f; }
				const float Off = FMath::Abs(NormDeg(OutYaw - M.AimYawDeg));
				if ((M.WallT >= 0.5f && Off <= 3.f && M.PAlt <= 0.f) || M.WallT >= 1.6f) { M.WallPhase = 0; M.bHoldQ = false; M.WallCdT = 3.f; M.GapT = 0.3f; }
			}
			else { M.bHoldQ = false; }
			break;
		}
		case 2:   // ---- サポート ----
		{
			// 直す相手: 30 m の内・見通しの通る、HP の割合がいちばん低い味方
			float NeedK = 0.92f;
			bool bNeed = false;
			int32 NHurtNear = (HpK < 0.6f) ? 1 : 0;
			for (const FAlly& A : V.Allies)
			{
				if (A.bDown || A.HpMax <= 0.f) { continue; }
				const float D = Dist(A.Pos, Me.Pos);
				const float K = A.Hp / A.HpMax;
				if (D <= 13.f && K < 0.6f) { ++NHurtNear; }
				if (D <= 30.f && A.bLos && K < NeedK) { NeedK = K; bNeed = true; }
			}
			// F リカバリーフィールド: まわり 13 m に削れた味方が 2 機（自分を含む）
			if (Me.Ult >= 100.f && NHurtNear >= 2) { Press(M.PF, M); }
			// E スタンビーム: 25 m の内の敵に 2.4 秒 当て続ける（照準を合わせ続ける）。味方が危ないときは直す方が先
			if (M.StunHoldT <= 0.f && M.StunCdT <= 0.f && Tg && TgDist <= 25.f && AimOffDeg < 8.f && Me.EN >= 50.f && !(bNeed && NeedK < 0.5f) && !(Tg->Status & 1) && M.RiHealPhase == 0)
			{
				M.StunHoldT = 2.4f;
			}
			if (M.StunHoldT > 0.f)
			{
				M.StunHoldT -= Dt;
				M.bHoldE = true; M.bHoldQ = false;
				if (bT32) { M.bHoldAlt = false; }
				if (!Tg || TgDist > 28.f || Me.EN <= 2.f || M.StunHoldT <= 0.f) { M.StunHoldT = 0.f; M.bHoldE = false; M.StunCdT = 6.f; }
			}
			else
			{
				M.bHoldE = false;
				// Q リペアビーム: 押している間 繋がったまま（狙いは敵へ向けてよい）
				if (bT32) { M.bHoldQ = false; M.bHoldAlt = (bNeed && Me.EN > (M.bHoldAlt ? 2.f : 25.f)); }   // 🔴 docs/78 §5z-15: リペアビーム = 右クリックを押し続ける
				else
				if (bNeed && Me.EN > (M.bHoldQ ? 2.f : 25.f)) { M.bHoldQ = true; } else { M.bHoldQ = false; }
			}
			// 🔴 RI1 段 2（DESIGN_ri1.md §14.6）: 口 2 = Q は回復の弾。60 m の内で HP が 6 割を切った味方（いちばん割合の低い・見えていなくてもよい）へ照準を向け、
			//    Q を 0.3 秒押して離す（押している間は撃たない・再使用の間は押さない）。乱数を引かない
			if (bT32 && (W.BitsRi & 2) != 0)
			{
				const FAlly* HealTg = nullptr;
				if (M.RiHealPhase != 0) { for (const FAlly& A : V.Allies) { if (A.Id == M.RiHealId && !A.bDown && A.HpMax > 0.f) { HealTg = &A; break; } } }
				else if (Me.CdQ <= 0.f && M.RiHealCdT <= 0.f && M.StunHoldT <= 0.f && M.GapT <= 0.f)
				{
					float BestK = 0.6f;
					for (const FAlly& A : V.Allies)
					{
						if (A.bDown || A.HpMax <= 0.f || Dist(A.Pos, Me.Pos) > 58.f) { continue; }   // 60 m の内（高さの差の分 2 m 残す）
						const float K = A.Hp / A.HpMax;
						if (K < BestK) { BestK = K; HealTg = &A; }
					}
					if (HealTg) { M.RiHealPhase = 1; M.RiHealT = 0.f; M.RiHealId = HealTg->Id; }
				}
				if (M.RiHealPhase != 0)
				{
					M.RiHealT += Dt;
					if (!HealTg) { M.RiHealPhase = 0; M.bHoldQ = false; M.RiHealCdT = 1.f; }   // 相手が倒れた・見失った = やめる（押していたら離す = ロックが無ければ出ない）
					else
					{
						bOutAim = true; bOutNoFire = true;
						const float Dh = FMath::Max(Dist(HealTg->Pos, Me.Pos), 0.5f);
						OutYaw = YawOf(HealTg->Pos - Me.Pos);
						OutPitch = FMath::RadiansToDegrees(FMath::Atan2(HealTg->Z - Me.Z, Dh));
						const float Off = FMath::Abs(NormDeg(OutYaw - M.AimYawDeg));
						if (M.RiHealPhase == 1)
						{
							M.bHoldQ = false;
							if (Off <= 6.f) { M.RiHealPhase = 2; M.RiHealT = 0.f; }
							else if (M.RiHealT > 1.2f) { M.RiHealPhase = 0; M.RiHealCdT = 1.f; }
						}
						else
						{
							M.bHoldQ = true;
							if (M.RiHealT >= 0.3f) { M.RiHealPhase = 0; M.bHoldQ = false; M.RiHealCdT = 1.f; }
						}
					}
				}
			}
			// 🔴 §5t: 右クリック = マジックディメンション（追い風の道）。退いていて追われている = 追ってくる敵へ（敵は減速）/ 目的へ向かう途中で味方が近い = 進む先へ（味方は加速）
			// 🔴 docs/78 §5z-15: Q = 加速パネル（bot が使うビット 64）。段 1 の最小 = 自陣の拠点から 30〜140 m・コアの内部の外で、再使用が明けていれば置く（置き場の決まりは段 4）
			if (bT32 && (W.BitsRi & 2) == 0 && (W.BitsTune & 64) != 0 && Me.CdQ <= 0.f && !Me.bInOwnBase && ((W.BitsTune & 128) != 0 || Me.Pos.Size() > W.ZoneRM + 6.f) && Dist(Me.Pos, W.BaseMine) >= 30.f && Dist(Me.Pos, W.BaseMine) <= 140.f && M.GapT <= 0.f && !M.bHoldE) { Press(M.PQ, M); }
			if (!bT32 && bAltB && M.AltPhase == 0 && M.AltCdT <= 0.f && Me.RoadReadyIn <= 0.f && Me.EN >= 70.f && !bNeed && !M.bHoldQ && !M.bHoldE && M.StunHoldT <= 0.f && M.GapT <= 0.f)   // on1: 味方が削れている間は直す方へ EN を残す
			{
				const FFoe* Chaser = nullptr;
				if (M.Objective == ORetreat) { for (const FFoe& F : V.Foes) { if (F.bLos && Dist(F.Pos, Me.Pos) <= 25.f) { Chaser = &F; break; } } }
				const FVector2D Dg = M.LastTo - Me.Pos;
				bool bAllyNear = false;
				for (const FAlly& A : V.Allies) { if (!A.bDown && Dist(A.Pos, Me.Pos) <= 18.f && FVector2D::DotProduct(A.Vel, Dg) > 0.f) { bAllyNear = true; break; } }
				if (Chaser) { M.AltPhase = 1; M.AltT = 0.f; M.AltYaw = YawOf(Chaser->Pos - Me.Pos); }
				else if (bAllyNear && Dg.Size() > 12.f && M.Objective != OHold && !bZone) { M.AltPhase = 1; M.AltT = 0.f; M.AltYaw = YawOf(Dg); }
			}
			if (M.AltPhase == 1)
			{
				M.AltT += Dt;
				bOutAim = true; bOutNoFire = true;
				OutYaw = M.AltYaw; OutPitch = 0.f;
				const float Off = FMath::Abs(NormDeg(OutYaw - M.AimYawDeg));
				if (Off <= 6.f && Press(M.PAlt, M)) { M.AltPhase = 0; M.AltCdT = 7.f; }
				else if (M.AltT > 1.f) { M.AltPhase = 0; M.AltCdT = 2.f; }
			}
			break;
		}
		case 3:   // ---- オペレーター ----
		{
			// Q リコンスキャン: 再使用ごと（コアの近く・または敵が見えている）
			if (Me.CdQ <= 0.f && W.MatchT > 6.f && (Me.Pos.Size() < 80.f || V.Foes.Num() > 0)) { Press(M.PQ, M); }
			// E 追尾ドローン: 58 m の内の、狙いに乗っている敵
			else if (Tg && Me.CdE <= 0.f && TgDist <= 58.f && AimOffDeg < 8.f) { Press(M.PE, M); }
			// F サテライトレイ: 見えている敵の足元（1.5 秒の前触れの分、動く先を読む）
			// 🔴 docs/78 §5z-15: 衛星攻撃（ビット 8）= 対象はサーバーが決める（印の付いた敵・ドローンが追う敵）。bot は狙わない = 印の付いた敵が見えていれば押す
			const bool bT8 = (W.BitsTune & 8) != 0;
			if (bT8)
			{
				M.RayPhase = 0;
				bool bMk = false;
				for (const FFoe& F : V.Foes) { if (F.bMarked) { bMk = true; break; } }
				if (Me.Ult >= 100.f && bMk && M.GapT <= 0.f && !Me.bInOwnBase) { Press(M.PF, M); }
			}
			if (!bT8 && M.RayPhase == 0 && (Me.Ult >= 100.f || Me.bRayFree) && M.GapT <= 0.f && !Me.bInOwnBase)
			{
				const FFoe* Bst = nullptr;
				float BstS = 1e18f;
				for (const FFoe& F : V.Foes)
				{
					if (!F.bLos) { continue; }
					const float D = Dist(F.Pos, Me.Pos);
					if (D > 76.f || D < 12.f) { continue; }
					const float s = float(F.Vel.Size()) + ((F.Pos.Size() <= W.ZoneRM) ? -6.f : 0.f);   // 遅い的・内部に居る的
					if (s < BstS) { BstS = s; Bst = &F; }
				}
				if (Bst) { M.RayPhase = 1; M.RayT = 0.f; M.RayId = Bst->Id; }
			}
			if (M.RayPhase == 1)
			{
				M.RayT += Dt;
				const FFoe* F = V.Foes.FindByPredicate([&M](const FFoe& X) { return X.Id == M.RayId; });
				if (!F || M.RayT > 1.5f) { M.RayPhase = 0; }
				else
				{
					const FVector2D At = F->Pos + F->Vel * (bSimple ? 0.f : 0.9f);
					const FVector2D D2 = At - Me.Pos;
					bOutAim = true; bOutNoFire = true;
					OutYaw = YawOf(D2);
					OutPitch = FMath::RadiansToDegrees(FMath::Atan2((F->Z - 1.f) - (Me.Z + 0.3f), FMath::Max(float(D2.Size()), 1.f)));
					const float Off = FMath::Abs(NormDeg(OutYaw - M.AimYawDeg));
					if (M.RayT >= 0.3f && Off <= 2.5f) { M.PF = 0.15f; M.GapT = 0.45f; M.RayPhase = 0; }
				}
			}
			// 右クリック 飛行: 退いている間に撃たれている・または行く先 20 m の内に壁（飛び越える）。コアの中心から 52 m の内では使わない
			if (!bSimple)
			{
				bool bWallAhead = false;
				const FVector2D Fwd(FMath::Cos(FMath::DegreesToRadians(Me.YawDeg)), FMath::Sin(FMath::DegreesToRadians(Me.YawDeg)));
				for (const FWallSeg& Wl : W.Walls)
				{
					const FVector2D To = (Wl.A + Wl.B) * 0.5f - Me.Pos;
					if (To.Size() <= 20.f && FVector2D::DotProduct(To.GetSafeNormal(), Fwd) > 0.7f) { bWallAhead = true; }
				}
				const bool bT4 = (W.BitsTune & 4) != 0;   // 🔴 docs/78 §5z-15: 低空飛行（コアの近くでも飛べる・低空の区域では壁を越えられない）
				const bool bWant = !Me.bInOwnBase && Me.Pos.Size() > (bT4 ? (((W.BitsTune & 192) == 192) ? 85.f : 0.f) : 52.f) && ((M.Objective == ORetreat && Me.HurtAgo < 2.f) || (bWallAhead && (!bT4 || Me.Pos.Size() > 97.f)));
				if (!Me.bAir && bWant && Me.FlyEn >= 60.f && M.FlyCdT <= 0.f) { if (Press(M.PAlt, M)) { M.FlyT = 0.f; } }
				else if (Me.bAir)
				{
					M.FlyT += Dt;
					// 降りる: 用が済んだ（2 秒 飛んだ後）・EN が 25 を切る・コアへ近づいた
					if ((!bWant && M.FlyT >= 2.f) || Me.FlyEn < 25.f || (!bT4 && Me.Pos.Size() < 50.f) || (bT4 && (W.BitsTune & 192) == 192 && Me.Pos.Size() < 80.f && M.FlyT >= 1.f)) {   /* 🔴 段 4: 低空の区域（85 m の内）へ飛んだまま入らない = 床 + 4 m は的になるだけ */ if (Press(M.PAlt, M)) { M.FlyCdT = 6.f; } }
				}
			}
			break;
		}
		default:   // ---- ジャマー ----
		{
			int32 NAllyNear = 0;
			for (const FAlly& A : V.Allies) { if (!A.bDown && Dist(A.Pos, Me.Pos) <= 28.f) { ++NAllyNear; } }
			// Q 影分身: 撃たれ始め・敵が見えている・または内部へ突入する前
			const bool bKeepHid = (W.Bits5t & 32) != 0 && bAltB && Me.bAltOn && HpK < 0.45f;   // 🔴 docs/78 §5z-4 ③: 逃げの透明の間は E を控える
			if (bKeepHid && Me.CdE <= 0.f && NNear13 >= 1) { ++M.NPulseHeld; if (Me.Ult >= 100.f) { ++M.NPulseHeldUlt; } }
			if (Me.CdQ <= 0.f && !Me.bInOwnBase && (Me.HurtAgo < 0.6f || (Tg && TgDist <= 60.f) || (Me.Pos.Size() < 55.f && Me.Pos.Size() > W.ZoneRM && V.Foes.Num() > 0))) { Press(M.PQ, M); }
			// E ジャミングパルス: まわり 13 m に敵
			// 🔴 docs/78 §5z-4 ③（規則のビット 32）: 右クリックの透明の間に E を使うと透明が解ける = 削れて逃げている間（HP < 45%）は E を控えて隠れ続ける。
			//    寄りの透明（削れていない）で敵が 13 m の内 = E を不意打ちの始めに使う（解ける → 下で右クリックを離す → 撃てる）
			//    🔴 監査（net_audit_sfx2_rule3）: 控える枝は else-if の鎖の外 = 控えている間も後ろの F（ミラージュ = 逃げにいちばん効く）を評価する
			else if (Me.CdE <= 0.f && NNear13 >= 1 && !bKeepHid) { if (Press(M.PE, M) && Me.bAltOn) { ++M.NPulseFromCloak; if ((W.Bits5t & 32) != 0) { M.AltDropT = 0.6f; } } }
			// F ミラージュ: 味方 2 機が 28 m の内に居て、敵が見えている（🔴 §5t の作り替え = 本体の分身 6 体 + 透明 = 撃ち合いの中で削れたとき・内部・敵 2 機が近い）
			else if (Me.Ult >= 100.f && (((W.Bits5t & 10) == 10) ? (Tg && TgDist <= 40.f && (HpK < 0.75f || bZone || NNear16 >= 2)) : (NAllyNear >= 2 && V.Foes.Num() > 0))) { Press(M.PF, M); }
			// 🔴 §5t: 右クリック = 透明（削れて逃げる・遠くの的へ寄る）。寄る間は撃たない（撃つと解ける）
			if (bAltB)
			{
				// 🔴 on2: 前の決まりでは 1 回も入らなかった（逃げる =「3 秒以内に撃たれた」と規則の「撃たれて 3 秒は入れない」が両立しない /
				//    寄る = 的は武器の届く 45 m の内からしか選ばれない）→ 逃げる = 削れた（3 秒の待ちは規則が止める）/ 寄る = 撃てる的が無く、見えている敵が 30〜90 m
				float NearFoe = 1e9f;
				for (const FFoe& F : V.Foes) { if (F.bLos) { NearFoe = FMath::Min(NearFoe, Dist(F.Pos, Me.Pos)); } }
				const bool bEscape = HpK < 0.45f;
				const bool bSneak = !Tg && NearFoe >= 30.f && NearFoe <= 90.f && !Me.bInOwnBase;
				M.bHoldAlt = (bEscape || bSneak) && Me.AltLockIn <= 0.f && Me.EN > (M.bHoldAlt ? 3.f : 30.f);
				if (M.AltDropT > 0.f) { M.AltDropT -= Dt; M.bHoldAlt = false; }   // 🔴 §5z-4 ③: 透明から E を使った = 右クリックを離す（規則は「離して押し直すまで入らない」= 押したままだと二度と入らない）
				if (M.bHoldAlt) { bOutNoFire = true; }   // 透明の間は撃たない（撃つと解ける）
			}
			break;
		}
		}
	}
}

// 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 F・docs/100 §15 の 9）: bot の買い方と使い方の最小形。読むのは自分の残高・ポーチ・枠・シールドの余地だけ。乱数を引かない
//    買う = 専用アイテム（残高が届いた時）とコンデンサ（シールドに 1 ゲージの余地 + 残高）を、番を交互に。番の品が「今 買えない」なら番を渡す・両方 買えなければ何もしない。
//    同じ専用アイテムがポーチに在る間は、その品を「今 買えない」に数える（bot だけの控え目 = 働かない品でポーチを埋めない）。
//    置く = ポーチのいちばん左の V の品の条件（パネル = 前の Q の置く条件 / ビーコン = 見えている敵が 20 m の内 / センサー = コアの中心から 20〜60 m・味方のセンサーが場に無い）
namespace
{
	void Store(const FView& V, FBrainMem& M, float Dt, FCmd& Out)
	{
		const FSelf& Me = V.Me;
		const FWorldV& W = V.W;
		M.RdmT = FMath::Max(0.f, M.RdmT - Dt); M.RdmVT = FMath::Max(0.f, M.RdmVT - Dt);
		if ((W.BitsRi & 48) != 48 || !W.bInPlay || Me.bFroze) { return; }
		int32 NP = 0;
		for (int32 i = 0; i < 3; ++i) { if (Me.StPouch[i] != 0) { ++NP; } }
		if (M.RdmT <= 0.f)
		{
			if (M.BuyPend != 0) { if (Me.StBal < M.BuyBal0) { M.BuyTurn = 1 - (M.BuyPend - 1); } M.BuyPend = 0; }   // 残高が減った = 買えた = 番を渡す
			const uint8 Sr = Me.StSlot[2];
			const Rdm::FItem* Tr = (Sr >= 1 && Sr <= 64) ? Rdm::Find(int32(Sr) - 1) : nullptr;
			if (Tr && (Tr->Flags & Rdm::FRole) == 0) { Tr = nullptr; }
			bool bHave = false;
			for (int32 i = 0; i < 3; ++i) { if (Sr != 0 && Me.StPouch[i] == Sr) { bHave = true; } }
			const bool bRoleBlk = !Tr || (Tr->Use != Rdm::UseNow && (NP >= Rdm::PouchMax || bHave)) || ((Tr->Flags & Rdm::FNoBuyDead) != 0 && Me.bDown);
			const Rdm::FItem* Tc = ((W.BitsRi & 8) != 0 && Me.StSlot[0] == 1) ? Rdm::Find(0) : nullptr;
			const bool bCondBlk = !Tc || NP >= Rdm::PouchMax || Me.ShRoom < Tc->P[0];   // 余地がコンデンサの足す量（品の表）より小さい
			if (!(bRoleBlk && bCondBlk))
			{
				if (M.BuyTurn == 0 && bRoleBlk) { M.BuyTurn = 1; }
				else if (M.BuyTurn == 1 && bCondBlk) { M.BuyTurn = 0; }
				const Rdm::FItem* Tb = (M.BuyTurn == 0) ? Tr : Tc;
				if (Tb && Me.StBal >= Rdm::Price(*Tb, Me.StSet)) { Out.BuyItem = Tb->Id; M.BuyPend = M.BuyTurn + 1; M.BuyBal0 = Me.StBal; M.RdmT = 0.5f; }
			}
		}
		if (Me.bDown || Me.bAir || Me.bDropping || Me.bStunned || M.RdmVT > 0.f) { return; }
		for (int32 i = 0; i < 3; ++i)
		{
			const Rdm::FItem* Tv = (Me.StPouch[i] != 0) ? Rdm::Find(int32(Me.StPouch[i]) - 1) : nullptr;
			if (!Tv || Tv->Use != Rdm::UseV) { continue; }
			bool bOk = false;
			if (Tv->Id == 5) { bOk = !Me.bInOwnBase && ((W.BitsTune & 128) != 0 || Me.Pos.Size() > W.ZoneRM + 6.f) && Dist(Me.Pos, W.BaseMine) >= 30.f && Dist(Me.Pos, W.BaseMine) <= 140.f; }
			else if (Tv->Id == 7) { for (const FFoe& F : V.Foes) { if (F.bLos && Dist(F.Pos, Me.Pos) <= 20.f) { bOk = true; break; } } }
			else if (Tv->Id == 6)
			{
				bOk = Me.Pos.Size() >= 20.f && Me.Pos.Size() <= 60.f;
				for (const FFieldV& Zn : W.Zones) { if (Zn.Kind == 10 && Zn.bMine) { bOk = false; } }
			}
			if ((Tv->Id == 6 || Tv->Id == 7) && Me.bCloak) { bOk = false; }   // 🔴 RI1 段 5b A-5: 透明の間は置けない = 押さない（退けた合図を無駄に鳴らさない）
			if (bOk) { Out.bUseV = true; M.RdmVT = 1.5f; }
			break;   // V はいちばん左の V の品を使う = 見るのもその 1 つ
		}
	}
}

FParams XGearCCBot::MakeParams(int32 Level, float GapK)
{
	FParams P;
	P.Level = FMath::Clamp(Level, 0, 2);
	// 🔴 段 8（Ric 2026-11-22）: 段の幅 = 普通（段 1）の値 +（表の値 − 普通の値）× GapK。普通は GapK に依らない
	const float K = FMath::Clamp(GapK, 0.f, 1.f);
	auto Mix = [&](const float* T) { return T[1] + (T[P.Level] - T[1]) * K; };
	P.ReactSec = Mix(Bot::ReactSec);
	P.AimRateDps = Mix(Bot::AimRateDps);
	P.AimNoiseDeg = Mix(Bot::AimNoiseDeg);
	P.LeadK = Mix(Bot::LeadK);
	return P;
}

void XGearCCBot::Think(const FView& V, const FNav* Nav, const FParams& P, FBrainMem& M, float Dt, FCmd& Out)
{
	Out = FCmd();
	const FSelf& Me = V.Me;
	const FWorldV& W = V.W;
	M.Clock += Dt;
	Store(V, M, Dt, Out);   // 🔴 RI1 段 5a: 買う・置く（倒れている間も買える品は買う = 人と同じ）
	if (!M.bInit)
	{
		M.bInit = true;
		for (int32 o = 0; o < ONum; ++o) { M.W[o] = 1.f + M.Rng.FRandRange(-Bot::PersonaK, Bot::PersonaK); }
		M.DecideT = M.Rng.FRandRange(0.f, 0.5f);
		M.RoleSeen = Me.Role;
	}
	if (M.RoleSeen != Me.Role)
	{
		// ロールが変わった = 役ごとの覚えを戻す（押しかけの技・狙いの借り）
		M.RoleSeen = Me.Role;
		M.bHoldQ = false; M.bHoldE = false; M.WallPhase = 0; M.RayPhase = 0; M.StunHoldT = 0.f; M.PQ = M.PE = M.PF = M.PAlt = 0.f; M.bHoldAlt = false; M.AltPhase = 0; M.AltDropT = 0.f;
		M.RiHealPhase = 0; M.RiHealId = -1; M.RiHealT = 0.f;   // 🔴 RI1 段 2
	}
	if (!M.bAimInit) { M.bAimInit = true; M.AimYawDeg = Me.YawDeg; M.AimPitchDeg = 0.f; }
	Out.AimYawDeg = M.AimYawDeg;
	Out.AimPitchDeg = M.AimPitchDeg;
	if (Me.bDown || Me.bFroze || !W.bInPlay)
	{
		// 倒れている・秒読み・終了: 何も押さない。復帰したら道を取り直す
		if (Me.bDown)
		{
			M.bWasDead = true;
			// ロールの乗り換え（docs/89 §10.1-7）: 復帰の待ちの間だけ・余っているロールへ・1 試合に 1 回・負けていて、前の乗り換えから 3 回倒された
			// 🔴 RI1 段 5b A-7（docs/100 §20 の ⑤・設計の監査 F6 b）: 口 32（専用アイテム）が入 = 試合中のロールの乗り換えは閉じている = 依頼を出さない。口 0 = 前のまま
			if ((W.BitsRi & 32) == 0 && W.bInPlay && M.SwapDeaths > 0 && !M.bSwapped && Me.RespawnIn > 1.f && (W.ScoreFoe - W.ScoreMine) >= M.SwapDeficit && (Me.NDeaths - M.DeathsAtSwap) >= M.SwapDeaths)
			{
				bool bUsed[5] = { false, false, false, false, false };
				bUsed[FMath::Clamp(Me.Role, 0, 4)] = true;
				for (const FAlly& A : V.Allies) { bUsed[FMath::Clamp(A.Role, 0, 4)] = true; }
				for (int32 r = 0; r < 5; ++r) { if (!bUsed[r]) { Out.WantRole = r; M.bSwapped = true; M.DeathsAtSwap = Me.NDeaths; break; } }
			}
		}
		Out.bBrake = true;
		M.TargetId = -1; M.TargetSeenT = 0.f; M.StuckT = 0.f; M.ReverseT = 0.f;
		M.bHoldQ = false; M.bHoldE = false; M.WallPhase = 0; M.RayPhase = 0; M.StunHoldT = 0.f; M.bHoldAlt = false; M.AltPhase = 0; M.AltDropT = 0.f;
		return;
	}
	if (M.bWasDead) { M.bWasDead = false; M.bHasGoal = false; M.bRetreating = false; M.Objective = -1; M.OrbitIdx = -1; M.AimYawDeg = Me.YawDeg; M.AimPitchDeg = 0.f; M.DecideT = 0.f; }
	M.AliveSec += Dt;

	// ---- 目的 ----
	M.DecideT -= Dt;
	if (M.DecideT <= 0.f && !(Me.bOnLeaf && M.Path.Num() > 0))   // 葉の上では目的を変えない（引き返せない一方通行）
	{
		M.DecideT = Bot::DecideSec;
		const int32 NewObj = Decide(V, M);
		const bool bSameTrip = (NewObj == M.Objective) || (NewObj == OHold && M.Objective == OCore) || (NewObj == OCore && M.Objective == OHold);
		if (!bSameTrip) { M.bHasGoal = false; M.OrbitIdx = -1; }
		M.Objective = NewObj;
	}
	if (M.Objective >= 0 && M.Objective < ONum) { M.ObjSec[M.Objective] += Dt; }

	// ---- 的（先に選ぶ = 巡回の向きとスキルが使う）----
	const FWeapon& Wp = WeaponRow(Me.Role, V.W.BitsTune);   // 🔴 docs/78 §5z-15: 行はビットで選ぶ（0 = 前の表）
	const FFoe* Tg = Me.bInOwnBase ? nullptr : PickTarget(V, P, M, Wp.RangeM, Dt);
	if (Me.bInOwnBase) { M.TargetId = -1; M.TargetSeenT = 0.f; }
	const float TgDist = Tg ? Dist(Tg->Pos, Me.Pos) : 1e9f;

	// ---- 行き先 ----
	const bool bZone = InZone(V);
	const bool bBridgeOpen = (W.BridgeDownIn >= 0.f && W.BridgeDownIn <= 0.01f);
	FVector2D Goal = FVector2D::ZeroVector;
	float GoalZ = 0.f;
	bool bLocal = false;      // 道を使わず、その場の動き（巡回）
	bool bHold = false;       // 着いた = わざと止まる（動けないに数えない）
	FVector2D LocalTo = Me.Pos;
	const int32 Own = OwnSubIdx(W), Foe = 1 - Own;
	// 交戦の間合い: ジャマー（散弾 25 m）とアサルトは寄る・オペレーターとサポートは離れる
	int32 Prefer = !Tg ? 0 : ((Me.Role == 4 || Me.Role == 0) ? ((TgDist > 18.f) ? -1 : 0) : ((Me.Role == 3 || Me.Role == 2) ? ((TgDist < 30.f) ? 1 : 0) : 0));
	if (Tg && Me.Role == 1 && (V.W.BitsTune & 65) == 65 && TgDist > Tune::BotSgCloseM) { Prefer = -1; }   // 🔴 docs/78 §5z-15: 重散弾のディフェンダーは寄る（bot が使うビット 64）
	const FVector2D PrefRef = Tg ? Tg->Pos : Me.Pos;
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
			Goal = PatrolGoal(Nav->SubRing[Si], M.OrbitIdx, M.PatrolSlot, Me.Pos, 0, Me.Pos, bNew);   // 段 8: 向きの番号は回す役が入れる（既定 = チームの中の並びの偶奇・xgear.CCBotPatrolDir）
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
			Goal = PatrolGoal(bIn ? Nav->CoreRingIn : Nav->CoreRingOut, M.OrbitIdx, M.PatrolSlot, Me.Pos, Prefer, PrefRef, bNew);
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
		M.NoPathT = FMath::Max(0.f, M.NoPathT - Dt);
		const bool bGoalMoved = !M.bHasGoal || Dist(Goal, M.Goal) > 8.f;
		const bool bNeedBridge = (M.Objective == OBridge);
		if (Nav && M.NoPathT <= 0.f && (bGoalMoved || M.RepathT <= 0.f || bNeedBridge != M.bPathBridge) && !Me.bOnLeaf && Me.Z < 12.f)
		{
			TArray<FVector2D> NewPath;
			float Len = 0.f;
			// 🔴 RI1 段 1d: 壁が生えている間は、割れた節の隙間も使う探し（前の形 = ビット 64）
			const bool bGapPath = (W.Bits5t & 64) == 0 && W.Walls.Num() > 0 && !(bNeedBridge && bBridgeOpen);
			if (bGapPath ? Nav->PathGaps(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, W.Walls, Me.HalfWidM, NewPath, Len, W.BaseFoe, BaseZoneRM + 5.f)
			             : Nav->Path(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, bNeedBridge && bBridgeOpen, W.Walls, NewPath, Len, W.BaseFoe, BaseZoneRM + 5.f))
			{
				M.Path = MoveTemp(NewPath);
				M.PathSeg = 0;
				M.Goal = Goal; M.GoalZ = GoalZ; M.bHasGoal = true; M.bPathBridge = bNeedBridge;
			}
			else { ++M.NoPathN; M.bHasGoal = false; M.Path.Reset(); M.NoPathT = 0.5f; }   // 道が無い（壁でふさがれた）= 0.5 秒おいて取り直す
			// 取り直す間隔: 壁が生えている・味方を追っている = 短く
			M.RepathT = (W.Walls.Num() > 0 || M.Objective == OEscort) ? 1.0f : 4.0f;
		}
		bool bEnd = false;
		const float Look = FMath::Clamp(Me.SpeedMps * 0.55f, 6.f, 14.f);
		// 🔴 RI1 段 1d: 壁の隙間の前では狙いを近くに（角を切って節の端へ当たらない）
		bool bNearGap = false;
		if (Nav && (W.Bits5t & 64) == 0) { for (const FNav::FGap& Gp : Nav->Gaps) { if (Gp.WidthM > 0.f && Dist(Me.Pos, Gp.C) < 9.f) { bNearGap = true; break; } } }
		FVector2D To = (M.Path.Num() > 0) ? PathTarget(M.Path, M.PathSeg, Me.Pos, bNearGap ? 4.f : Look, bEnd, LeftM) : Goal;
		if (bEnd && !Me.bOnLeaf) { To = Goal; }
		DriveTo(Me, To, Out, Err);
		M.LastTo = To;
		Out.bBoost = !bEnd && LeftM > 35.f && FMath::Abs(Err) < 12.f && (Me.bMeterFree || Me.BoostMeter > 0.35f) && !Me.bStunned;   // 🔴 tune9 段 1: 型 1 の地上は残量を見ない
		// 壁でふさがれて道が無い = 壁へ突っ込まず、止まって待つ（壁は 8 秒で崩れる・アサルトとディフェンダーは下で壁を撃つ）
		if (M.Path.Num() == 0 && W.Walls.Num() > 0 && !Me.bOnLeaf) { Out.Throttle = 0.f; Out.Steer = 0.f; Out.bBrake = true; Out.bBoost = false; bHold = true; M.BlockedSec += Dt; }
	}

	// 🔴 docs/78 §5z-17 段 4（bot が使うビット 64 かつ 128）: 写しの区画（全員に配られた物）だけを読む
	if ((W.BitsTune & 192) == 192 && !Me.bStunned && !Me.bDropping && !Me.bAir)
	{
		// 敵の衛星攻撃の予告の輪（区画 4・相手の物・着弾まで 2.2 秒の内）の中に居る = 輪の外へ（重なっていれば合わせた向き）
		FVector2D Push = FVector2D::ZeroVector;
		for (const FFieldV& Zn : W.Zones)
		{
			if (Zn.Kind != 4 || Zn.bMine || Zn.EndIn > 2.2f) { continue; }
			const FVector2D Dz = Me.Pos - Zn.Pos;
			const float Dl = float(Dz.Size());
			if (Dl < Zn.R + 2.f) { Push += ((Dl > 0.3f) ? Dz / Dl : FVector2D(FMath::Cos(FMath::DegreesToRadians(Me.YawDeg)), FMath::Sin(FMath::DegreesToRadians(Me.YawDeg)))) * (Zn.R + 2.f - Dl); }
		}
		if (!Push.IsNearlyZero())
		{
			float ErrD = 0.f;
			DriveTo(Me, Me.Pos + Push.GetSafeNormal() * 12.f, Out, ErrD);
			Out.bBrake = false; Out.bBoost = (Me.bMeterFree || Me.BoostMeter > 0.2f) && FMath::Abs(ErrD) < 40.f;   // 🔴 tune9 段 1: 型 1 の地上は残量を見ない
			bHold = false; ++M.DodgeN;
		}
		else if (!bHold && Out.Throttle > 0.5f)
		{
			// 味方の加速パネル（区画 7）が行く向きの前 14 m の内・左右 5 m の内に在る = 踏んで行く（少し寄るだけ = 道を外れない）
			const FVector2D Fw(FMath::Cos(FMath::DegreesToRadians(Me.YawDeg)), FMath::Sin(FMath::DegreesToRadians(Me.YawDeg)));
			for (const FFieldV& Zn : W.Zones)
			{
				if (Zn.Kind != 7 || !Zn.bMine) { continue; }
				const FVector2D Dz = Zn.Pos - Me.Pos;
				const float Al = float(FVector2D::DotProduct(Dz, Fw)), Sd = FMath::Abs(float(FVector2D::CrossProduct(Fw, Dz)));
				if (Al < 3.f || Al > 14.f || Sd > 5.f || Sd < 1.f) { continue; }
				float ErrP = 0.f;
				DriveTo(Me, Zn.Pos, Out, ErrP);
				++M.PanelStepN;
				break;
			}
		}
	}
	if (Me.bK1Guide && !bHold && !Me.bStunned && !Me.bDropping && !Me.bAir) { K1Guide(Me, M, Dt, bLocal ? LocalTo : M.LastTo, Out); }   // 🔴 tune9 段 2: 型 1 の跳ね返りの後の舵（型 0 は通らない）
	// ---- 動けない: 進みたいのに 2 秒 1 m/s 未満 = 1 秒 後退して舵を逆へ → 道を取り直す ----
	if (M.ReverseT > 0.f)
	{
		M.ReverseT -= Dt;
		Out.Throttle = -1.f;
		Out.Steer = -Out.Steer;
		Out.bBoost = false;
		if (M.ReverseT <= 0.f) { M.bHasGoal = false; }
	}
	else if (Me.SpeedMps < 1.f && !Me.bStunned && !Me.bDropping && !bHold)
	{
		M.StuckT += Dt;
		// 計器: 壁（敵のスキル）が 15 m の内に生えている間の足止めは、別に数える（スキルが効いている = 麻痺と同じ扱い）
		bool bWallNear = false;
		for (const FWallSeg& X : W.Walls) { if (Dist((X.A + X.B) * 0.5f, Me.Pos) <= 15.f) { bWallNear = true; break; } }
		(bWallNear ? M.BlockedSec : M.IdleSec) += Dt;
		if (M.StuckT >= Bot::StuckSec) { M.StuckT = 0.f; M.ReverseT = Bot::ReverseSec; ++M.StuckN; M.LastStuckXY = Me.Pos; }
	}
	else { M.StuckT = 0.f; }

	// ---- スキル（役ごとの決まり）----
	bool bAimOver = false, bNoFire = false;
	float OverYaw = 0.f, OverPitch = 0.f;
	const float AimOff0 = Tg ? FMath::Abs(NormDeg(YawOf(Tg->Pos - Me.Pos) - M.AimYawDeg)) : 180.f;
	Skills(V, P, M, Dt, Tg, TgDist, AimOff0, bZone, bAimOver, OverYaw, OverPitch, bNoFire);
	Out.bQ = M.bHoldQ || M.PQ > 0.f;
	Out.bE = M.bHoldE || M.PE > 0.f;
	Out.bF = M.PF > 0.f;
	Out.bAlt = M.PAlt > 0.f || M.bHoldAlt;   // 🔴 §5t: 押し続ける技

	// ---- 狙う・撃つ ----
	const float StepA = P.AimRateDps * Dt;
	if (bAimOver)
	{
		// 技が狙いを借りている（壁の置き場・レイの先）
		M.AimYawDeg = NormDeg(M.AimYawDeg + FMath::Clamp(NormDeg(OverYaw - M.AimYawDeg), -StepA, StepA));
		M.AimPitchDeg += FMath::Clamp(OverPitch - M.AimPitchDeg, -StepA, StepA);
	}
	else if (!Tg)
	{
		// 的が無い: 行く先の 28 m の内に敵の壁が生えていれば、撃って割る（アサルト・ディフェンダー）。無ければ狙いを進む向きへ戻す
		const FWallSeg* Wl = nullptr;
		if (Me.Role == 0 || Me.Role == 1)
		{
			const FVector2D Fwd(FMath::Cos(FMath::DegreesToRadians(Me.YawDeg)), FMath::Sin(FMath::DegreesToRadians(Me.YawDeg)));
			for (const FWallSeg& X : W.Walls)
			{
				const FVector2D To = (X.A + X.B) * 0.5f - Me.Pos;
				if (!X.bMine && To.Size() <= 28.f && To.Size() >= 4.f && FVector2D::DotProduct(To.GetSafeNormal(), Fwd) > 0.75f) { Wl = &X; break; }
			}
		}
		if (Wl)
		{
			const FVector2D To = (Wl->A + Wl->B) * 0.5f - Me.Pos;
			const float WantYaw = YawOf(To);
			M.AimYawDeg = NormDeg(M.AimYawDeg + FMath::Clamp(NormDeg(WantYaw - M.AimYawDeg), -StepA, StepA));
			M.AimPitchDeg += FMath::Clamp(2.f - M.AimPitchDeg, -StepA, StepA);
			Out.bFire = FMath::Abs(NormDeg(WantYaw - M.AimYawDeg)) < 4.f && !bNoFire;
		}
		else
		{
			M.AimYawDeg = NormDeg(M.AimYawDeg + FMath::Clamp(NormDeg(Me.YawDeg - M.AimYawDeg), -StepA, StepA));
			M.AimPitchDeg = FMath::FInterpConstantTo(M.AimPitchDeg, 0.f, Dt, P.AimRateDps);
		}
	}
	else
	{
		// 狙いの揺れ = ゆっくり動くずれ（強さで大きさが変わる）
		const float Tau = 0.6f;
		if ((V.W.Bits5t & 9) == 9 && Me.Role == 0 && Me.bAltOn && TgDist > 20.f)
		{
			// 🔴 §5t: スコープの bot の代わりの作り = 揺れ × ScopeBotNoiseK（乱数を引く数は同じ 2 つ）。🔴 /fp:fast = 前の式（下）には掛け算を足さない（ビット 0 で前と同じ結果）
			const float Na = P.AimNoiseDeg * V.W.ScopeNoiseK;
			M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + Na * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
			M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * Na * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		}
		else
		{
		M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		}
		// 偏差: 見えている速度 × 弾が届くまでの秒
		const float Tof = TgDist / FMath::Max(Wp.SpeedMps, 1.f);
		const FVector2D Lead = Tg->Pos + Tg->Vel * (Tof * P.LeadK);
		const FVector2D D2 = Lead - Me.Pos;
		const float WantYaw = YawOf(D2) + M.NoiseYaw;
		const float WantPitch = FMath::RadiansToDegrees(FMath::Atan2(Tg->Z - Me.Z, FMath::Max(float(D2.Size()), 1.f))) + M.NoisePitch;
		M.AimYawDeg = NormDeg(M.AimYawDeg + FMath::Clamp(NormDeg(WantYaw - M.AimYawDeg), -StepA, StepA));
		M.AimPitchDeg += FMath::Clamp(WantPitch - M.AimPitchDeg, -StepA, StepA);
		// 反応の遅れが過ぎていて、狙いが的に乗っている間だけ撃つ
		const float Off = FMath::Abs(NormDeg(YawOf(D2) - M.AimYawDeg));
		const float Tol = FMath::Max(2.5f, FMath::RadiansToDegrees(FMath::Atan2(2.2f, FMath::Max(TgDist, 1.f))) + P.AimNoiseDeg);
		Out.bFire = (M.TargetSeenT >= P.ReactSec) && (Off <= Tol) && !bNoFire;
	}
	Out.AimYawDeg = M.AimYawDeg;
	Out.AimPitchDeg = M.AimPitchDeg;
}
