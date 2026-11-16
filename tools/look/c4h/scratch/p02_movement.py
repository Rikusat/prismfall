# -*- coding: utf-8 -*-
# C-4H p02: XGearCCMovement = 挙動の組（舵の利きの式・ブースト）。組 0（bLegacy）= 前の式そのもの
from patchlib import rd, wr, rep

# ---------------------------------------------------------------- header
s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, '''	bool bBrake = false;

	// 計器（読むだけ）
''', '''	bool bBrake = false;
	bool bBoost = false;           // 🔴 C-4H: ブーストの入力（Shift・リグ）

	// 🔴 C-4H（Ric 2026-11-16・docs/84）: 挙動の組から決まる数（機体が ApplyRole で書く。初期値 = 組 0 = C-4H の前）
	bool bLegacy = true;           // 組 0 = 前の式そのもの（StopK・ブースト・ブレーキ旋回・戻りの率を使わない）
	float BrakeAccMps2 = 6.f, CoastAccMps2 = 2.f, OverBleedMps2 = 6.f, RevRatioK = 0.35f;
	float RudderVRefMps = 3.f, StopK = 0.f, RudderKVK = 0.45f, RudderLagS = 0.25f, GripK = 3.f, BrakeTurnK = 1.f;
	float BoostVMaxMps = 10.f, BoostAccK = 1.f, BoostTurnK = 1.f;
	float BoostSec = 0.f, BoostRegenSec = 1.f, BoostRegenDelay = 0.f, BoostMinStart = 1.f;
	bool bBoostInfinite = false;   // 計測リグ: 計器を減らさない（xgear.CCBoostInf）

	// 計器（読むだけ）
	bool bBoosting = false;        // いまブーストが効いている
	float BoostMeter = 1.f;        // ブーストの計器 0〜1
	float BoostIdleT = 0.f;        // ブーストを切ってからの秒（回復の待ち）
	bool bBoostLock = false;       // 空にした = Shift を離すまで再点火しない
	int32 BoostStarts = 0;         // 点火した回数（累計）
	float BoostUsedSec = 0.f;      // ブーストが効いていた秒（累計）
	float EnvMps = 0.f;            // 合計の速さの頭打ち（最高速 〜 ブーストの最高速。ブーストの後は OverBleed で最高速へ戻る）
	float DesignYawRateDeg(float SpeedMps, bool bBrakeHeld = false) const;   // 舵いっぱいの舵の利き °/s（式・動きもこの関数を使う）
	float BoostFrac() const;       // 0〜1 = 最高速を超えた分 ÷（ブーストの最高速 − 最高速）
	bool HasBoost() const { return !bLegacy && BoostSec > 0.f && BoostVMaxMps > VMaxMps + 0.01f; }
''', name="h1")
s = rep(s, '''	float FallVz = 0.f;            // 床が無いときの落下の速さ cm/s
''', '''	float FallVz = 0.f;            // 床が無いときの落下の速さ cm/s
	float Grip() const;
	float Lag() const;
	float KV() const;
	float VRef() const;
''', name="h2")
wr(P, s, crlf)

# ---------------------------------------------------------------- cpp
s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''static float CCGrip() { return GXGearCCGrip >= 0.f ? GXGearCCGrip : GripPerSec; }
static float CCLag() { return GXGearCCRudderLag >= 0.f ? FMath::Max(GXGearCCRudderLag, 0.01f) : RudderLagSec; }
static float CCKV() { return GXGearCCRudderKV >= 0.f ? GXGearCCRudderKV : RudderKV; }
static float CCVRef() { return GXGearCCRudderVRef >= 0.f ? GXGearCCRudderVRef : RudderVRef; }
''', '''// 🔴 C-4H: 既定は「挙動の組」の値（機体が書いた数）。cvar（0 以上）はその上書き = 確認部屋のノブ
float UXGearCCMovement::Grip() const { return GXGearCCGrip >= 0.f ? GXGearCCGrip : GripK; }
float UXGearCCMovement::Lag() const { return GXGearCCRudderLag >= 0.f ? FMath::Max(GXGearCCRudderLag, 0.01f) : FMath::Max(RudderLagS, 0.01f); }
float UXGearCCMovement::KV() const { return GXGearCCRudderKV >= 0.f ? GXGearCCRudderKV : RudderKVK; }
float UXGearCCMovement::VRef() const { return GXGearCCRudderVRef >= 0.f ? GXGearCCRudderVRef : RudderVRefMps; }

float UXGearCCMovement::BoostFrac() const
{
	if (!HasBoost()) { return 0.f; }
	return FMath::Clamp((FMath::Abs(FwdSpeedMps) - VMaxMps) / FMath::Max(BoostVMaxMps - VMaxMps, 0.1f), 0.f, 1.f);
}

float UXGearCCMovement::DesignYawRateDeg(float SpeedMps, bool bBrakeHeld) const
{
	// 舵いっぱい（舵 = 1）の舵の利き °/s。🔴 動き（StepOnce）もリグの「設計」もこの 1 か所を使う
	const float Spd = FMath::Abs(SpeedMps);
	const float VR = VRef();
	float Auth;
	if (bLegacy)
	{
		// 組 0 = C-4H の前の式そのもの
		Auth = (VR > 0.f ? FMath::Min(1.f, Spd / VR) : 1.f) * (1.f - KV() * FMath::Min(1.f, Spd / FMath::Max(VMaxMps, 0.1f)));
	}
	else
	{
		const float Low = (VR > 0.f) ? (StopK + (1.f - StopK) * FMath::Min(1.f, Spd / VR)) : 1.f;
		const float Hi = 1.f - KV() * FMath::Min(1.f, Spd / FMath::Max(VMaxMps, 0.1f));
		float Bst = 1.f;
		if (Spd > VMaxMps && BoostVMaxMps > VMaxMps + 0.01f)
		{
			Bst = FMath::Lerp(1.f, BoostTurnK, FMath::Clamp((Spd - VMaxMps) / (BoostVMaxMps - VMaxMps), 0.f, 1.f));
		}
		const float Brk = (bBrakeHeld && BrakeTurnK > 1.f) ? BrakeTurnK : 1.f;
		Auth = Low * Hi * Bst * Brk;
	}
	return Omega0Deg * Auth;
}
''', name="c1")
s = rep(s, '''	Steer = 0.f;
	bBrake = false;
	FallVz = 0.f;''', '''	Steer = 0.f;
	bBrake = false;
	bBoost = false;        // 🔴 C-4H: 置き直し = ブーストも切り、計器を満に戻す（リグの出発の条件を揃える）
	bBoosting = false;
	bBoostLock = false;
	BoostMeter = 1.f;
	BoostIdleT = 0.f;
	EnvMps = VMaxMps;
	FallVz = 0.f;''', name="c2")
s = rep(s, '''	const float T = FMath::Clamp(Throttle, -1.f, 1.f);
	float Target = (T >= 0.f) ? T * VMaxMps : T * VMaxMps * RevRatio;
	float Rate;
	if (bBrake)
	{
		Target = 0.f;
		Rate = BrakeAcc;
	}
	else if (FMath::IsNearlyZero(T))
	{
		Rate = CoastAcc;
	}
	else if (FMath::Abs(Target) > FMath::Abs(VF) && (Target * VF >= 0.f))
	{
		Rate = AccMps2;                     // 同じ向きへ速くする
	}
	else
	{
		Rate = BrakeAcc;                    // 逆向きへ入れた・目標より速い = 止める側
	}
	VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);

	// ---- 横すべり ----
	VR *= FMath::Exp(-CCGrip() * Dt);
	// 合計の速さ（前後 + 横）を最高速で頭打ちにする。横すべりのぶん前後が落ちる = 曲がると少し遅くなる。
	// これが無いと、舵いっぱいの旋回で合計の速さが最高速を 6% 超えた（計測で見つけた = 旋回の点の円の当てはめ ≠ v/ω）
	if (VF > 0.f && VF * VF + VR * VR > VMaxMps * VMaxMps)
	{
		VF = FMath::Sqrt(FMath::Max(0.f, VMaxMps * VMaxMps - VR * VR));
	}

	// ---- 舵 ----
	const float Spd = FMath::Abs(VF);
	const float Auth = (CCVRef() > 0.f ? FMath::Min(1.f, Spd / CCVRef()) : 1.f)
		* (1.f - CCKV() * FMath::Min(1.f, Spd / FMath::Max(VMaxMps, 0.1f)));
	const float WCmd = FMath::Clamp(Steer, -1.f, 1.f) * Omega0Deg * Auth * (VF >= 0.f ? 1.f : -1.f);
	YawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / CCLag()));
''', '''	float T = FMath::Clamp(Throttle, -1.f, 1.f);
	// ---- 🔴 C-4H: ブースト（Shift）。計器が残っている間だけ効く・空にしたら離すまで再点火しない・点火には BoostMinStart 以上が要る ----
	{
		const bool bWant = bBoost && !bBrake && HasBoost();
		if (!bBoost) { bBoostLock = false; }
		const bool bWas = bBoosting;
		if (bWant && !bBoostLock && (bBoosting || BoostMeter >= BoostMinStart || bBoostInfinite))
		{
			bBoosting = true;
			BoostIdleT = 0.f;
			BoostUsedSec += Dt;
			if (!bBoostInfinite)
			{
				BoostMeter -= Dt / FMath::Max(BoostSec, 0.05f);
				if (BoostMeter <= 0.f) { BoostMeter = 0.f; bBoosting = false; bBoostLock = true; }
			}
		}
		else
		{
			bBoosting = false;
			BoostIdleT += Dt;
			if (BoostIdleT >= BoostRegenDelay) { BoostMeter = FMath::Min(1.f, BoostMeter + Dt / FMath::Max(BoostRegenSec, 0.05f)); }
		}
		if (bBoosting && !bWas) { ++BoostStarts; }
		if (bBoosting) { T = 1.f; }   // ブースト = 前へ全開
	}
	const float VTop = bBoosting ? BoostVMaxMps : VMaxMps;
	float Target = (T >= 0.f) ? T * VTop : T * VMaxMps * RevRatioK;
	float Rate;
	if (bBrake)
	{
		Target = 0.f;
		Rate = BrakeAccMps2;
	}
	else if (FMath::IsNearlyZero(T))
	{
		Rate = CoastAccMps2;
	}
	else if (FMath::Abs(Target) > FMath::Abs(VF) && (Target * VF >= 0.f))
	{
		Rate = bBoosting ? AccMps2 * BoostAccK : AccMps2;   // 同じ向きへ速くする
	}
	else if (!bLegacy && T > 0.f && VF > 0.f)
	{
		Rate = OverBleedMps2;               // 🔴 C-4H: 前へ押したまま目標より速い（ブーストの後・スロットルを戻した）= ゆるく戻る
	}
	else
	{
		Rate = BrakeAccMps2;                // 逆向きへ入れた・目標より速い = 止める側
	}
	VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);

	// ---- 横すべり ----
	VR *= FMath::Exp(-Grip() * Dt);
	// 合計の速さ（前後 + 横）を最高速で頭打ちにする。横すべりのぶん前後が落ちる = 曲がると少し遅くなる。
	// これが無いと、舵いっぱいの旋回で合計の速さが最高速を 6% 超えた（計測で見つけた = 旋回の点の円の当てはめ ≠ v/ω）
	// 🔴 C-4H: 頭打ち = EnvMps（ブースト中 = ブーストの最高速・切った後は OverBleed で最高速へ戻る）。組 0 は最高速のまま
	if (bLegacy) { EnvMps = VMaxMps; }
	else if (bBoosting) { EnvMps = BoostVMaxMps; }
	else { EnvMps = FMath::Max(VMaxMps, FMath::FInterpConstantTo(FMath::Max(EnvMps, VMaxMps), VMaxMps, Dt, OverBleedMps2)); }
	if (VF > 0.f && VF * VF + VR * VR > EnvMps * EnvMps)
	{
		VF = FMath::Sqrt(FMath::Max(0.f, EnvMps * EnvMps - VR * VR));
	}

	// ---- 舵 ----
	const float WFull = DesignYawRateDeg(VF, bBrake);
	const float WCmd = FMath::Clamp(Steer, -1.f, 1.f) * WFull * ((VF >= (bLegacy ? 0.f : -0.2f)) ? 1.f : -1.f);
	YawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / Lag()));
''', name="c3")
wr(P, s, crlf)
print("ok")
