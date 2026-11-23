# -*- coding: utf-8 -*-
"""p279: docs/78 §5t bot = 目（透明の敵は見えない・自分の右クリックの状態・規則のビット）と頭（新しい技を使う決まり）。
   🔴 ビット 8（xgear.CC5t）が無ければ前の頭のまま（乱数を引く数も変えない = 同じ種の試合が前と同じ）。py -3 -X utf8 p279_bots_alt.py"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")


def patch(name, pairs):
    p = os.path.join(SRC, name)
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        if s.count(new) == 1 and s.count(old) == 0:
            continue
        assert s.count(old) == 1, (name, s.count(old), old[:100])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


patch("XGearCCBot.h", [(
'''		float FlyEn = 100.f;
		int32 NDeaths = 0;                       // この試合で倒された数（持ち主の成績）''',
'''		float FlyEn = 100.f;
		int32 NDeaths = 0;                       // この試合で倒された数（持ち主の成績）
		// 🔴 docs/78 §5t（持ち主の HUD に出ている物）: 右クリックの技が効いている・透明になれない残り秒・自分の進む壁が進んでいる・道の再使用の残り秒
		bool bAltOn = false, bWaveMoving = false;
		float AltLockIn = 0.f, RoadReadyIn = 0.f;'''
), (
'''		float ScoreMine = 0.f, ScoreFoe = 0.f, Target = 600.f;''',
'''		float ScoreMine = 0.f, ScoreFoe = 0.f, Target = 600.f;
		uint8 Bits5t = 0;                       // 🔴 docs/78 §5t: 規則のビット（全員に配られた GameState::Rule5t）'''
), (
'''		bool bWallVert = false, bWallAlt = false;''',
'''		bool bWallVert = false, bWallAlt = false;
		bool bHoldAlt = false;                  // 🔴 §5t: 右クリックを押し続ける（スコープ・バリア・透明）
		int32 AltPhase = 0;                     // 🔴 §5t: サポートの道 = 1 向けている
		float AltT = 0.f, AltCdT = 0.f, AltYaw = 0.f;'''
)])

patch("XGearCCBotEye.cpp", [(
'''	Out.bBeamOn = Me->Sk.BeamAlly.IsValid() || Me->Sk.BeamFoe.IsValid();''',
'''	Out.bBeamOn = Me->Sk.BeamAlly.IsValid() || Me->Sk.BeamFoe.IsValid();
	// 🔴 docs/78 §5t: 自分の右クリックの技（持ち主の HUD の物 = NetSkill.AltOn・AltLockUntil・AltReady と同じ値）
	Out.bAltOn = Me->Sk.bAltOn;
	Out.AltLockIn = FMath::Max(0.f, Me->Sk.CloakLockUntil - C.Now);
	Out.RoadReadyIn = FMath::Max(0.f, Me->Sk.RoadReadyAt - C.Now);
	if (const AXGearCCWall* Ww = Me->Sk.WaveWall.Get()) { Out.bWaveMoving = Ww->bWave && Ww->WaveStopCm < 0.f; }'''
), (
'''	Out.ScoreMine = GS->Score(Team);''',
'''	Out.ScoreMine = GS->Score(Team);
	Out.Bits5t = GS->Rule5t;   // 🔴 docs/78 §5t（全員に配られた規則のビット）'''
), (
'''		const AXGearCCWall* Wl = *It;
		if (Wl->EndTime <= C.Now || Wl->Mask == 0) { continue; }''',
'''		const AXGearCCWall* Wl = *It;
		if (Wl->EndTime <= C.Now || Wl->Mask == 0) { continue; }
		if (Wl->bWave && Wl->WaveStopCm < 0.f) { continue; }   // 🔴 §5t: 進んでいる壁はまだ壁でない（道の網の辺にしない）'''
), (
'''		const bool bMarked = Ts && Ts->IsMarked(Foe, C.Now);
		const bool bSpotted = Ts && Ts->Spotted.ContainsByPredicate([Foe](const TObjectPtr<AXGearCCPawn>& X) { return X.Get() == Foe; });''',
'''		const bool bMarked = Ts && Ts->IsMarked(Foe, C.Now);
		const bool bSpotted = Ts && Ts->Spotted.ContainsByPredicate([Foe](const TObjectPtr<AXGearCCPawn>& X) { return X.Get() == Foe; });
		// 🔴 docs/78 §5t: 透明の敵（全員に配られた欄 AltBits）= 見えない。味方の印（スキャン）か、ぶつかる距離だけ（人の画面と同じ）
		if ((Foe->AltBits & 1) != 0 && !bMarked && Dist > Alt::CloakRevealM) { continue; }'''
)])

patch("XGearCCBotBrain.cpp", [(
'''		if (P.Level >= 2 && !M.bIgnoreRolled && M.TargetSeenT >= 2.f && Best->FireAgo >= 2.f)''',
'''		if (P.Level >= 2 && !M.bIgnoreRolled && M.TargetSeenT >= 2.f && Best->FireAgo >= 2.f && (V.W.Bits5t & 2) == 0)   // 🔴 §5t: 分身も撃つ = 「撃たない = 分身」の読みは外れる（使わない）'''
), (
'''		if (Me.bSilence || Me.bStunned) { M.bHoldQ = false; M.bHoldE = false; M.StunHoldT = 0.f; M.WallPhase = 0; M.RayPhase = 0; return; }''',
'''		M.AltCdT = FMath::Max(0.f, M.AltCdT - Dt);
		if (Me.bSilence || Me.bStunned) { M.bHoldQ = false; M.bHoldE = false; M.StunHoldT = 0.f; M.WallPhase = 0; M.RayPhase = 0; M.bHoldAlt = false; M.AltPhase = 0; return; }
		const bool bAltB = (W.Bits5t & 9) == 9;   // 🔴 §5t: 右クリックの技が在る + bot が使う'''
), (
'''			else if (Me.Ult >= 100.f && (NNear13 >= 2 || (NNear13 >= 1 && bZone && (W.bContested || W.CoreOwn != 1)))) { Press(M.PF, M); }
			break;
		}''',
'''			else if (Me.Ult >= 100.f && (NNear13 >= 2 || (NNear13 >= 1 && bZone && (W.bContested || W.CoreOwn != 1)))) { Press(M.PF, M); }
			// 🔴 §5t: 右クリック = スコープ（22〜100 m の的に狙いが乗っている間。bot の効き = 狙いの揺れ × ScopeBotNoiseK・射程は変わらない）
			if (bAltB) { M.bHoldAlt = Tg && TgDist >= 22.f && TgDist <= 100.f && AimOffDeg < 12.f && Me.EN > (M.bHoldAlt ? 2.f : 20.f) && !Me.bSlow; }
			break;
		}'''
), (
'''			// Q 結晶の壁: 寄って来る敵の前に横 / 逃げる敵の先に縦。押している間 = 下見・離すと生える
			if (M.WallPhase == 0 && Me.Charges > 0 && M.WallCdT <= 0.f && M.GapT <= 0.f && !Me.bInOwnBase)''',
'''			// 🔴 §5t: 右クリック = バリア（撃たれ始め・まわりに敵 2 機）= 照準の向き（的へ向いている）の前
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
			if (M.WallPhase == 0 && Me.Charges > 0 && M.WallCdT <= 0.f && M.GapT <= 0.f && !Me.bInOwnBase)'''
), (
'''				// Q リペアビーム: 押している間 繋がったまま（狙いは敵へ向けてよい）
				if (bNeed && Me.EN > (M.bHoldQ ? 2.f : 25.f)) { M.bHoldQ = true; } else { M.bHoldQ = false; }
			}
			break;
		}''',
'''				// Q リペアビーム: 押している間 繋がったまま（狙いは敵へ向けてよい）
				if (bNeed && Me.EN > (M.bHoldQ ? 2.f : 25.f)) { M.bHoldQ = true; } else { M.bHoldQ = false; }
			}
			// 🔴 §5t: 右クリック = マジックディメンション（追い風の道）。退いていて追われている = 追ってくる敵へ（敵は減速）/ 目的へ向かう途中で味方が近い = 進む先へ（味方は加速）
			if (bAltB && M.AltPhase == 0 && M.AltCdT <= 0.f && Me.RoadReadyIn <= 0.f && Me.EN >= 60.f && !M.bHoldQ && !M.bHoldE && M.StunHoldT <= 0.f && M.GapT <= 0.f)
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
		}'''
), (
'''			// F ミラージュ: 味方 2 機が 28 m の内に居て、敵が見えている
			else if (Me.Ult >= 100.f && NAllyNear >= 2 && V.Foes.Num() > 0) { Press(M.PF, M); }''',
'''			// F ミラージュ: 味方 2 機が 28 m の内に居て、敵が見えている（🔴 §5t の作り替え = 本体の分身 6 体 + 透明 = 撃ち合いの中で削れたとき・内部・敵 2 機が近い）
			else if (Me.Ult >= 100.f && (((W.Bits5t & 10) == 10) ? (Tg && TgDist <= 40.f && (HpK < 0.75f || bZone || NNear16 >= 2)) : (NAllyNear >= 2 && V.Foes.Num() > 0))) { Press(M.PF, M); }
			// 🔴 §5t: 右クリック = 透明（削れて逃げる・遠くの的へ寄る）。寄る間は撃たない（撃つと解ける）
			if (bAltB)
			{
				const bool bEscape = HpK < 0.5f && Me.HurtAgo < 3.f;
				const bool bSneak = Tg && TgDist > 18.f && TgDist < 75.f && !Me.bInOwnBase;
				M.bHoldAlt = (bEscape || bSneak) && Me.AltLockIn <= 0.f && Me.EN > (M.bHoldAlt ? 3.f : 30.f);
				if (M.bHoldAlt && !bEscape) { bOutNoFire = true; }
			}'''
), (
'''	Out.bAlt = M.PAlt > 0.f;''',
'''	Out.bAlt = M.PAlt > 0.f || M.bHoldAlt;   // 🔴 §5t: 押し続ける技'''
), (
'''		M.bHoldQ = false; M.bHoldE = false; M.WallPhase = 0; M.RayPhase = 0; M.StunHoldT = 0.f; M.PQ = M.PE = M.PF = M.PAlt = 0.f;''',
'''		M.bHoldQ = false; M.bHoldE = false; M.WallPhase = 0; M.RayPhase = 0; M.StunHoldT = 0.f; M.PQ = M.PE = M.PF = M.PAlt = 0.f; M.bHoldAlt = false; M.AltPhase = 0;'''
), (
'''		M.bHoldQ = false; M.bHoldE = false; M.WallPhase = 0; M.RayPhase = 0; M.StunHoldT = 0.f;
		return;''',
'''		M.bHoldQ = false; M.bHoldE = false; M.WallPhase = 0; M.RayPhase = 0; M.StunHoldT = 0.f; M.bHoldAlt = false; M.AltPhase = 0;
		return;'''
), (
'''		const float Tau = 0.6f;
		M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;''',
'''		const float Tau = 0.6f;
		const float NoiseK = ((V.W.Bits5t & 9) == 9 && Me.Role == 0 && Me.bAltOn && TgDist > 20.f) ? Alt::ScopeBotNoiseK : 1.f;   // 🔴 §5t: スコープの bot の代わりの作り（乱数を引く数は変えない）
		M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + P.AimNoiseDeg * NoiseK * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * P.AimNoiseDeg * NoiseK * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;'''
)])

# the eye needs the wall header (already) and Alt (XGearCCTuning.h = included)
print("p279 ok")
