# -*- coding: utf-8 -*-
"""p282: /fp:fast の下で「ビット 0 = b272 と同じ」を守る = 前の式の形を変えない（掛け算を足さない）・新しい計算は呼ばれたときだけ走る別の関数へ。
   ① bot の狙いの揺れ: 前の式そのまま（P.AimNoiseDeg）→ スコープの時だけ別の式
   ② 運動の速さの倍率: 前の式そのまま → 道の上の時だけ後から掛ける
   ③ 進む壁の押し出し: StepOnce の外の FORCENOINLINE の関数へ（NWave > 0 の時だけ呼ぶ）。もう一度回しても同じ"""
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


patch("XGearCCBotBrain.cpp", [(
'''		const float NoiseK = ((V.W.Bits5t & 9) == 9 && Me.Role == 0 && Me.bAltOn && TgDist > 20.f) ? Alt::ScopeBotNoiseK : 1.f;   // 🔴 §5t: スコープの bot の代わりの作り（乱数を引く数は変えない）
		M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + P.AimNoiseDeg * NoiseK * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * P.AimNoiseDeg * NoiseK * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;''',
'''		if ((V.W.Bits5t & 9) == 9 && Me.Role == 0 && Me.bAltOn && TgDist > 20.f)
		{
			// 🔴 §5t: スコープの bot の代わりの作り = 揺れ × ScopeBotNoiseK（乱数を引く数は同じ 2 つ）。🔴 /fp:fast = 前の式（下）には掛け算を足さない（ビット 0 で前と同じ結果）
			const float Na = P.AimNoiseDeg * Alt::ScopeBotNoiseK;
			M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + Na * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
			M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * Na * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		}
		else
		{
		M.NoiseYaw += (-M.NoiseYaw / Tau) * Dt + P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		M.NoisePitch += (-M.NoisePitch / Tau) * Dt + 0.5f * P.AimNoiseDeg * FMath::Sqrt(2.f * Dt / Tau) * M.Rng.FRandRange(-1.f, 1.f) * 1.7f;
		}'''
)])

patch("XGearCCMovement.cpp", [(
'''	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f) * (bFlying ? XGearCC::Skill::FlySpeedK : 1.f) * RoadKStep;''',
'''	SpeedKStep = SpeedK * (bInSlowField ? XGearCC::Skill::AnchorSlowK : 1.f) * (bFlying ? XGearCC::Skill::FlySpeedK : 1.f);
	if (RoadKStep != 1.f) { SpeedKStep *= RoadKStep; }   // 🔴 /fp:fast = 前の式に掛け算を足さない（道の上の時だけ）'''
), (
'''	// 🔴 docs/78 §5t: 進む壁 = 厚み（+ 自分の半径）の中に入った分を押し出す（前の側 = 進む向き・後ろの側 = 逆）。壁の進みはこの刻みの時刻へ戻して読む（WaveStepBack）
	if (NWave > 0 && !bFrozen)
	{
		const float Ts = (FixedDt > 0.f) ? FixedDt : Dt;
		for (int32 i = 0; i < NWave; ++i)
		{
			const float Dj = FMath::Max(0.f, WaveDistCm[i] - WaveSpeedCms[i] * Ts * float(WaveStepBack));
			const FVector2D C = WaveOrgCm[i] + WaveDirW[i] * Dj;
			const FVector2D Rel = FVector2D(Cur.X + Delta.X, Cur.Y + Delta.Y) - C;   // この刻みで動いた後の所で見る
			const float Along = float(FVector2D::DotProduct(Rel, WaveDirW[i]));
			const float Lat = float(FVector2D::DotProduct(Rel, FVector2D(-WaveDirW[i].Y, WaveDirW[i].X)));
			const float Zr = float(Cur.Z) - WaveZCm[i];
			if (FMath::Abs(Lat) > WaveHalfSpanCm[i] + PushRCm || Zr < -150.f || Zr > WaveTopCm[i]) { continue; }
			const float Need = WaveHalfThickCm[i] + PushRCm + 2.f - FMath::Abs(Along);
			if (Need <= 0.f) { continue; }
			const float Sg = (Along >= 0.f) ? 1.f : -1.f;   // 真ん中の面より前 = 前へ・後ろ = 後ろへ（後ろから追い越さない）
			Delta.X += WaveDirW[i].X * Need * Sg;
			Delta.Y += WaveDirW[i].Y * Need * Sg;
			++WavePushSteps;
		}
	}''',
'''	// 🔴 docs/78 §5t: 進む壁 = 厚み（+ 自分の半径）の中に入った分を押し出す。🔴 /fp:fast = StepOnce の式の並びを変えない = 呼ばれたときだけ走る別の関数（WavePush）
	if (NWave > 0 && !bFrozen) { WavePush(FVector(Cur), Delta, Dt); }'''
), (
'''void UXGearCCMovement::StepOnce(float Dt)
{''',
'''// 🔴 docs/78 §5t: 進む壁の押し出し（StepOnce の中から NWave > 0 の時だけ呼ぶ）。壁の進みはこの刻みの時刻へ戻して読む（WaveStepBack）
FORCENOINLINE void UXGearCCMovement::WavePush(const FVector& Cur, FVector& Delta, float Dt)
{
	const float Ts = (FixedDt > 0.f) ? FixedDt : Dt;
	for (int32 i = 0; i < NWave; ++i)
	{
		const float Dj = FMath::Max(0.f, WaveDistCm[i] - WaveSpeedCms[i] * Ts * float(WaveStepBack));
		const FVector2D C = WaveOrgCm[i] + WaveDirW[i] * Dj;
		const FVector2D Rel = FVector2D(Cur.X + Delta.X, Cur.Y + Delta.Y) - C;   // この刻みで動いた後の所で見る
		const float Along = float(FVector2D::DotProduct(Rel, WaveDirW[i]));
		const float Lat = float(FVector2D::DotProduct(Rel, FVector2D(-WaveDirW[i].Y, WaveDirW[i].X)));
		const float Zr = float(Cur.Z) - WaveZCm[i];
		if (FMath::Abs(Lat) > WaveHalfSpanCm[i] + PushRCm || Zr < -150.f || Zr > WaveTopCm[i]) { continue; }
		const float Need = WaveHalfThickCm[i] + PushRCm + 2.f - FMath::Abs(Along);
		if (Need <= 0.f) { continue; }
		const float Sg = (Along >= 0.f) ? 1.f : -1.f;   // 真ん中の面より前 = 前へ・後ろ = 後ろへ（後ろから追い越さない）
		Delta.X += WaveDirW[i].X * Need * Sg;
		Delta.Y += WaveDirW[i].Y * Need * Sg;
		++WavePushSteps;
	}
}

void UXGearCCMovement::StepOnce(float Dt)
{'''
)])

patch("XGearCCMovement.h", [(
'''	void StepOnce(float Dt);       // 1 刻みぶん進める（TickComponent が長いフレームを割って呼ぶ）''',
'''	void StepOnce(float Dt);       // 1 刻みぶん進める（TickComponent が長いフレームを割って呼ぶ）
	void WavePush(const FVector& Cur, FVector& Delta, float Dt);   // 🔴 docs/78 §5t: 進む壁の押し出し（StepOnce の外 = /fp:fast で前の式の並びを変えない）'''
)])
print("p282 ok")
