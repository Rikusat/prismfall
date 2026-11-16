# -*- coding: utf-8 -*-
# C-4H p04: XGearCCGameMode = 挙動の組・エイムの組の真実源 / 確認部屋のキー 7 8 9 0 / リグ（段 1〜5・10・12・13 の直し + 段 14 = エイム）
from patchlib import rd, wr, rep

# ================================================================ header
s, crlf, P = rd("XGearCCGameMode.h")
if '#include "XGearCCTuning.h"' not in s:
    s = rep(s, '#include "XGearCCGameMode.generated.h"', '#include "XGearCCTuning.h"\n#include "XGearCCGameMode.generated.h"', name="h0")
s = rep(s, '''	float RoleOmega0(int32 RoleIdx) const;
''', '''	float RoleOmega0(int32 RoleIdx) const;
	// 🔴 C-4H（Ric 2026-11-16・docs/84）: 挙動の組・エイムの組（xgear.CCRide / CCHand / CCAim）。0 = C-4H の前
	int32 HandIdx() const;
	int32 AimIdx() const;
	const XGearCC::FHandSet& Hand() const;
	const XGearCC::FAimSet& Aim() const;
	int32 AimSensStep() const;
	float AimSensDeg() const;         // マウスの 1 カウントあたりの角 °（組の値 × 感度の段。xgear.CCAimSens で直に上書き）
	float AimTauSec() const;          // 照準の追従の時定数 s
	void FillMove(int32 RoleIdx, class UXGearCCMovement* M) const;   // 役割と挙動の組から決まる数を全部 M へ書く
	static bool RigBoostOn();         // xgear.CCRigBoost（リグの機体がブーストを使う）
''', name="h1")
s = rep(s, '''	float LastMobK = -99.f;
	bool bKeyLatch[10] = { false };
''', '''	float LastMobK = -99.f;
	bool bKeyLatch[16] = { false };
	FString LastRideKey;              // 🔴 C-4H: 挙動の組・エイムの組を最後に印字した値
	void LogHandTable(const TCHAR* Why);
	UPROPERTY(Transient) TObjectPtr<class UXGearCCMovement> ScratchMove;   // 表の印字用（式を 1 か所から読むための置き場。どの機体にも付いていない）
	bool RigWantBoost(const TArray<FVector2D>& Pts, int32 Seg, bool bLoop, AXGearCCPawn* P, float ErrDeg) const;
	float RigLookScale(const AXGearCCPawn* P) const;
	// ---- エイムのリグ（段 14）----
	void TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0);
	int32 AimStep = 0, AimOk = 0, AimNg = 0;
	float AimT = 0.f;
	double AimInj = 0.0, AimIn0 = 0.0;
	float AimA0 = 0.f, AimA1 = 0.f, AimMaxAbs = 0.f, AimLastFastT = 0.f, AimPrevRel = 0.f, AimHull0 = 0.f, AimView0 = 0.f, AimHullAcc = 0.f, AimViewAcc = 0.f, AimPrevHull = 0.f, AimPrevView = 0.f;
	FString AimBad;
	void AimInject(const FKey& Axis, double Counts, float Dt);
''', name="h2")
s = rep(s, '''	int32 KeyEdges[10] = { 0 };''', '''	int32 KeyEdges[16] = { 0 };''', name="h3")
wr(P, s, crlf)

# ================================================================ cpp
s, crlf, P = rd("XGearCCGameMode.cpp")

# ---- A. cvar + 真実源 ----
s = rep(s, '''float AXGearCCGameMode::RoleVMax(int32 RoleIdx) const { return (GXGearCCVMax > 0.f ? GXGearCCVMax : VMax100) * MobilityEff(RoleIdx); }
float AXGearCCGameMode::RoleAcc(int32 RoleIdx) const { return (GXGearCCAcc > 0.f ? GXGearCCAcc : Acc100) * MobilityEff(RoleIdx); }
float AXGearCCGameMode::RoleOmega0(int32 RoleIdx) const { return (GXGearCCOmega0 > 0.f ? GXGearCCOmega0 : Omega0Deg100) * MobilityEff(RoleIdx); }
''', '''// ════ 🔴 C-4H（Ric 2026-11-16・docs/78 §5d・設計 = docs/84）: 挙動の組・エイムの組 ════
//   組 0 = C-4H の前（同じビルドの中の「前」= 陰性対照）。既定 = XGearCCTuning の HandDefault / AimDefault（CC の推し）。
static int32 GXGearCCRide = -1;
static FAutoConsoleVariableRef CVarXGearCCRide(TEXT("xgear.CCRide"), GXGearCCRide,
	TEXT("CC C-4H: 乗り比べの組（挙動 + エイム）。-1 = 既定（推し = 2）/ 0 = C-4H の前 / 1 おだやか / 2 機敏 / 3 鋭い。確認部屋のキー 7"));
static int32 GXGearCCHand = -1;
static FAutoConsoleVariableRef CVarXGearCCHand(TEXT("xgear.CCHand"), GXGearCCHand,
	TEXT("CC C-4H: 挙動の組だけを選ぶ（-1 = xgear.CCRide に従う / 0〜3）。確認部屋のキー 8"));
static int32 GXGearCCAim = -1;
static FAutoConsoleVariableRef CVarXGearCCAim(TEXT("xgear.CCAim"), GXGearCCAim,
	TEXT("CC C-4H: エイムの組だけを選ぶ（-1 = xgear.CCRide に従う / 0 無し / 1 船首基準 / 2 保持 / 3 照準へ舵）。確認部屋のキー 9"));
static int32 GXGearCCAimSensStep = -1;
static FAutoConsoleVariableRef CVarXGearCCAimSensStep(TEXT("xgear.CCAimSensStep"), GXGearCCAimSensStep,
	TEXT("CC C-4H: エイムの感度の段（-1 = 既定 2 = ×1.0 / 0〜4 = ×0.6・0.8・1.0・1.25・1.6）。確認部屋のキー 0"));
static float GXGearCCAimSens = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAimSens(TEXT("xgear.CCAimSens"), GXGearCCAimSens,
	TEXT("CC C-4H: エイムの感度を直に °/カウント で（-1 = 組の値 × 感度の段）"));
static float GXGearCCAimTau = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAimTau(TEXT("xgear.CCAimTau"), GXGearCCAimTau,
	TEXT("CC C-4H: 照準の追従の時定数 s（-1 = 組の値 / 0 = 遅れなし）"));
static int32 GXGearCCBoostInf = 0;
static FAutoConsoleVariableRef CVarXGearCCBoostInf(TEXT("xgear.CCBoostInf"), GXGearCCBoostInf,
	TEXT("CC C-4H 計測: 1 = ブーストの計器を減らさない（旋回半径・最高速のリグが自分で入れる）。既定 0"));
static int32 GXGearCCRigBoost = 0;
static FAutoConsoleVariableRef CVarXGearCCRigBoost(TEXT("xgear.CCRigBoost"), GXGearCCRigBoost,
	TEXT("CC C-4H 計測: 1 = 経路・周回・縁のリグの機体がブーストを使う（方針 = 向きのずれ 8° 以内・この先 2 秒ぶんの道がまっすぐ）。既定 0"));
bool AXGearCCGameMode::RigBoostOn() { return GXGearCCRigBoost != 0; }

int32 AXGearCCGameMode::HandIdx() const
{
	const int32 V = (GXGearCCHand >= 0) ? GXGearCCHand : ((GXGearCCRide >= 0) ? GXGearCCRide : HandDefault);
	return FMath::Clamp(V, 0, HandSetCount() - 1);
}
int32 AXGearCCGameMode::AimIdx() const
{
	const int32 V = (GXGearCCAim >= 0) ? GXGearCCAim : ((GXGearCCRide >= 0) ? GXGearCCRide : AimDefault);
	return FMath::Clamp(V, 0, AimSetCount() - 1);
}
const FHandSet& AXGearCCGameMode::Hand() const { return HandSets[HandIdx()]; }
const FAimSet& AXGearCCGameMode::Aim() const { return AimSets[AimIdx()]; }
int32 AXGearCCGameMode::AimSensStep() const
{
	return FMath::Clamp(GXGearCCAimSensStep < 0 ? AimSensStepDefault : GXGearCCAimSensStep, 0, int32(UE_ARRAY_COUNT(AimSensSteps)) - 1);
}
float AXGearCCGameMode::AimSensDeg() const
{
	return (GXGearCCAimSens > 0.f) ? GXGearCCAimSens : Aim().SensDeg * AimSensSteps[AimSensStep()];
}
float AXGearCCGameMode::AimTauSec() const { return (GXGearCCAimTau >= 0.f) ? GXGearCCAimTau : Aim().FollowTau; }

float AXGearCCGameMode::RoleVMax(int32 RoleIdx) const { return (GXGearCCVMax > 0.f ? GXGearCCVMax : Hand().VMax100) * MobilityEff(RoleIdx); }
float AXGearCCGameMode::RoleAcc(int32 RoleIdx) const { return (GXGearCCAcc > 0.f ? GXGearCCAcc : Hand().Acc100) * MobilityEff(RoleIdx); }
float AXGearCCGameMode::RoleOmega0(int32 RoleIdx) const
{
	const float RoleK = (HandIdx() == 0) ? 1.f : HandRoles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].OmegaK;
	return (GXGearCCOmega0 > 0.f ? GXGearCCOmega0 : Hand().Omega0Deg100) * MobilityEff(RoleIdx) * RoleK;
}

void AXGearCCGameMode::FillMove(int32 RoleIdx, UXGearCCMovement* M) const
{
	if (!M) { return; }
	const int32 R = FMath::Clamp(RoleIdx, 0, RoleCount() - 1);
	const FHandSet& H = Hand();
	const bool bLeg = (HandIdx() == 0);
	M->bLegacy = bLeg;
	M->VMaxMps = RoleVMax(R);
	M->AccMps2 = RoleAcc(R);
	M->Omega0Deg = RoleOmega0(R);
	M->BrakeAccMps2 = H.BrakeAcc;
	M->CoastAccMps2 = H.CoastAcc;
	M->OverBleedMps2 = H.OverBleed;
	M->RevRatioK = H.RevRatio;
	M->RudderVRefMps = H.RudderVRef;
	M->StopK = H.StopK;
	M->RudderKVK = H.RudderKV;
	M->RudderLagS = H.RudderLagSec;
	M->GripK = H.GripPerSec;
	M->BrakeTurnK = H.BrakeTurnK;
	M->BoostVMaxMps = M->VMaxMps * H.BoostVK;
	M->BoostAccK = H.BoostAccK;
	M->BoostTurnK = H.BoostTurnK;
	M->BoostSec = bLeg ? 0.f : H.BoostSec * HandRoles[R].BoostSecK;
	M->BoostRegenSec = bLeg ? 1.f : H.BoostRegenSec * HandRoles[R].BoostRegenK;
	M->BoostRegenDelay = H.BoostRegenDelay;
	M->BoostMinStart = H.BoostMinStart;
	M->bBoostInfinite = (GXGearCCBoostInf != 0);
}

void AXGearCCGameMode::LogHandTable(const TCHAR* Why)
{
	if (!ScratchMove) { ScratchMove = NewObject<UXGearCCMovement>(this); }
	const FHandSet& H = Hand();
	UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] %s ｜ 挙動の組 %d「%s」・エイムの組 %d「%s」（xgear.CCRide %d / CCHand %d / CCAim %d）｜ 加速 %.1f・ブレーキ %.1f・惰行 %.1f・戻り %.1f m/s² ｜ アイドリング前進 × %.2f ｜ 舵の遅れ %.2fs・グリップ %.1f /s・止まったままの利き × %.2f・ブレーキ旋回 × %.2f"),
	       Why, HandIdx(), H.Name, AimIdx(), Aim().Name, GXGearCCRide, GXGearCCHand, GXGearCCAim,
	       H.Acc100, H.BrakeAcc, H.CoastAcc, H.OverBleed, H.IdleFwdK, H.RudderLagSec, H.GripPerSec, H.StopK, H.BrakeTurnK);
	for (int32 R = 0; R < RoleCount(); ++R)
	{
		FillMove(R, ScratchMove);
		const UXGearCCMovement* M = ScratchMove;
		const float VI = H.IdleFwdK * M->VMaxMps, VC = M->VMaxMps, VB = M->BoostVMaxMps;
		auto Rad = [&](float V) { return V / FMath::Max(FMath::DegreesToRadians(M->DesignYawRateDeg(V)), 1e-4f); };
		UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] 役割 %s ｜ 最高速 %.2f（ブースト %.2f）m/s・加速 %.2f m/s² ｜ 舵いっぱいの舵の利き: 停止 %.1f / アイドリング前進 %.1f / 最高速 %.1f / ブースト %.1f °/s ｜ 旋回半径（式）: アイドリング前進（%.2f m/s）%.2f / 最高速 %.2f / ブースト %.2f m ｜ ブースト %.2f 秒・回復 %.2f 秒（待ち %.1f 秒）"),
		       Roles[R].Key, VC, M->HasBoost() ? VB : VC, M->AccMps2, M->DesignYawRateDeg(0.f), M->DesignYawRateDeg(VI), M->DesignYawRateDeg(VC),
		       M->HasBoost() ? M->DesignYawRateDeg(VB) : M->DesignYawRateDeg(VC), VI, Rad(VI), Rad(VC), M->HasBoost() ? Rad(VB) : Rad(VC),
		       M->BoostSec, M->HasBoost() ? M->BoostRegenSec : 0.f, M->BoostRegenDelay);
	}
	const FAimSet& A = Aim();
	UE_LOG(LogTemp, Warning, TEXT("[CC-HAND] エイム「%s」Mode %d ｜ 感度 %.4f °/カウント（組 %.3f × 段 %d = ×%.2f）・上下 × %.2f ｜ 追従 %.3f s ｜ 左右の限り ±%.0f°・上 %+.0f°・下 −%.0f° ｜ 付き直す角 %.1f°・止まる秒 %.1f ｜ 舵いっぱいの角 %.0f°"),
	       A.Name, A.Mode, AimSensDeg(), A.SensDeg, AimSensStep(), AimSensSteps[AimSensStep()], A.PitchK, AimTauSec(), A.YawLimitDeg, A.PitchUpDeg, A.PitchDownDeg,
	       A.RelockDeg, A.RelockIdleSec, A.SteerDeg);
}
''', name="A")

# ---- B. Tick: 組が変わったら表を印字 ----
s = rep(s, '''	// 乗り味のノブ（xgear.CCVMax / CCAcc / CCOmega0）はすぐ効かせる: 上限を毎フレーム配り直す（3 つの代入 × 機体の数）
''', '''	// 🔴 C-4H: 挙動の組・エイムの組が変わったら表を 1 回印字する（配るのは下の毎フレームの ApplyRole）
	{
		const FString RideKey = FString::Printf(TEXT("%d|%d|%.5f|%.4f|%.3f|%.3f|%.3f|%.3f"), HandIdx(), AimIdx(), AimSensDeg(), AimTauSec(),
		                                        GXGearCCVMax, GXGearCCAcc, GXGearCCOmega0, GXGearCCMobK);
		if (RideKey != LastRideKey)
		{
			const bool bFirst = LastRideKey.IsEmpty();
			LastRideKey = RideKey;
			LogHandTable(bFirst ? TEXT("起動") : TEXT("切り替え"));
		}
	}
	// 乗り味のノブ（xgear.CCVMax / CCAcc / CCOmega0）はすぐ効かせる: 上限を毎フレーム配り直す（3 つの代入 × 機体の数）
''', name="B")

# ---- C. 確認部屋のキー 7 8 9 0 ----
s = rep(s, '''	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R };
	for (int32 i = 0; i < UE_ARRAY_COUNT(Keys); ++i)
	{
		const bool bDown = PC->IsInputKeyDown(Keys[i]);
		const bool bEdge = bDown && !bKeyLatch[i];
		bKeyLatch[i] = bDown;
		if (!bEdge) { continue; }
		++KeyEdges[i];
		if (i <= 2)
''', '''	// 🔴 C-4H: 7 = 乗り比べの組（挙動 + エイム）/ 8 = 挙動の組だけ / 9 = エイムの組だけ / 0 = エイムの感度の段
	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R,
	                             EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero };
	for (int32 i = 0; i < UE_ARRAY_COUNT(Keys); ++i)
	{
		const bool bDown = PC->IsInputKeyDown(Keys[i]);
		const bool bEdge = bDown && !bKeyLatch[i];
		bKeyLatch[i] = bDown;
		if (!bEdge) { continue; }
		++KeyEdges[i];
		if (i >= 7)
		{
			if (i == 7)
			{
				// 合成の組を 1 → 2 → 3 → 0 → 1 と回す。個別の上書き（8・9）は外す
				const int32 Cur = (GXGearCCRide >= 0) ? GXGearCCRide : HandDefault;
				GXGearCCRide = (Cur + 1) % HandSetCount();
				GXGearCCHand = -1; GXGearCCAim = -1;
			}
			else if (i == 8) { GXGearCCHand = (HandIdx() + 1) % HandSetCount(); }
			else if (i == 9) { GXGearCCAim = (AimIdx() + 1) % AimSetCount(); }
			else { GXGearCCAimSensStep = (AimSensStep() + 1) % int32(UE_ARRAY_COUNT(AimSensSteps)); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] %s → 挙動の組 %d「%s」/ エイムの組 %d「%s」/ 感度の段 %d（%.4f °/カウント）"),
			       *Keys[i].ToString(), HandIdx(), Hand().Name, AimIdx(), Aim().Name, AimSensStep(), AimSensDeg());
			continue;
		}
		if (i <= 2)
''', name="C")

# ---- D1. 段 1: アイドリング前進の割合は組から ----
s = rep(s, '''			P->SetDrive(IdleFwdK, 0.f, false);
			RigMaxW = FMath::Max(RigMaxW, FMath::Abs(P->Move->YawRateDeg));
''', '''			P->SetDrive(Hand().IdleFwdK, 0.f, false);
			RigMaxW = FMath::Max(RigMaxW, FMath::Abs(P->Move->YawRateDeg));
''', name="D1")

# ---- D2. 段 2: 停止時の舵 = 設計の値を並べる ----
s = rep(s, '''				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 停止時の舵 %.1fs 舵いっぱい・ブレーキ: 向きの変化 %.3f° ｜ 舵の利きの最大 %.3f°/s ｜ 動いた距離 %.2fm ｜ 速さ %.2f m/s"),
				       RigT, FRotator::NormalizeAxis(P->MapYawDeg() - RigYaw0), RigMaxW, FVector2D::Distance(RigP0, Pos), P->SpeedMps());
''', '''				// 🔴 C-4H: 設計 = 止まったままの舵の利き（組 0 = 0 = 曲がれない）× 秒（舵の遅れのぶんを引く）。向きの変化が 180° を超えると折り返して読めない = 3 秒で 180° 未満の組だけ式と比べる
				const float W0 = P->Move->DesignYawRateDeg(0.f, true);
				const float LagS = FMath::Max(P->Move->RudderLagS, 0.01f);
				const float DesignDeg = W0 * (RigT - LagS * (1.f - FMath::Exp(-RigT / LagS)));
				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 停止時の舵 %.1fs 舵いっぱい・ブレーキ: 向きの変化 %.3f° ｜ 舵の利きの最大 %.3f°/s ｜ 動いた距離 %.2fm ｜ 速さ %.2f m/s ｜ 設計: 止まったままの舵の利き %.3f°/s → 向きの変化 %.3f°（挙動の組 %d）"),
				       RigT, RigYawAcc, RigMaxW, FVector2D::Distance(RigP0, Pos), P->SpeedMps(), W0, DesignDeg, HandIdx());
''', name="D2a")
s = rep(s, '''			P->SetDrive(0.f, 1.f, true);   // 止まったまま舵いっぱい
			RigMaxW = FMath::Max(RigMaxW, FMath::Abs(P->Move->YawRateDeg));
''', '''			P->SetDrive(0.f, 1.f, true);   // 止まったまま舵いっぱい
			RigMaxW = FMath::Max(RigMaxW, FMath::Abs(P->Move->YawRateDeg));
			RigYawAcc += FRotator::NormalizeAxis(P->MapYawDeg() - RigPrevYaw);   // 🔴 C-4H: 向きの変化は刻みごとに足す（180° を超えても読める）
			RigPrevYaw = P->MapYawDeg();
''', name="D2b")
s = rep(s, '''			if (RigT >= 1.f) { RigYaw0 = P->MapYawDeg(); RigP0 = Pos; RigPhase = 2; RigT = 0.f; RigMaxW = 0.f; }
''', '''			if (RigT >= 1.f) { RigYaw0 = P->MapYawDeg(); RigPrevYaw = RigYaw0; RigYawAcc = 0.f; RigP0 = Pos; RigPhase = 2; RigT = 0.f; RigMaxW = 0.f; }
''', name="D2c")

# ---- D3. 段 3: 旋回半径（役割 × 速さの点 3 つ）。場所 = 拠点の出撃面（広い平らな面）----
i0 = s.index("	case 3:   // 旋回半径（役割ごと）")
i1 = s.index("	case 4:   // 最高速（役割ごと）")
i2 = s.index("	case 5:   // 経路の到達時間")
NEW3 = '''	case 3:   // 旋回半径（役割 × 速さの点 3 つ = アイドリング前進・最高速・ブースト）
	{
		// 🔴 C-4H: 前は「コアの炉座を回る半径 約 11m の円」1 点（最高速）だけだった。小回りの組は円が小さく炉座に掛かる・ブーストの円は広場の遮蔽に掛かる
		//    → 場所を自機の拠点の出撃面（盤面 A = 36 × 68m の平らな面・中心 = 拠点の標）へ移し、速さの点を 3 つにした。
		//    11.6m は最高速の 1 点の数で、狭い所で効くのはアイドリング前進の半径（Ric の指摘の「機敏さ」はここにも出る）
		const int32 NMode = 3;
		const int32 Role = RigSub / NMode, Mode = RigSub % NMode;
		static const TCHAR* ModeName[3] = { TEXT("アイドリング前進"), TEXT("最高速"), TEXT("ブースト") };
		FVector2D Ctr(S0.P.X + 2.f, 0.f);
		for (const FXGearCCSite& St : Sites) { if (St.Kind == TEXT("base") && St.Team == PlayerTeam) { Ctr = St.P; break; } }
		if (RigPhase == 0)
		{
			if (Role >= RoleCount()) { GXGearCCBoostInf = 0; P->ApplyRole(0); RigNext(); break; }
			GXGearCCBoostInf = (Mode == 2) ? 1 : 0;
			P->ApplyRole(Role);
			if (Mode == 2 && !P->Move->HasBoost()) { ++RigSub; break; }   // 組 0 = ブースト無し
			RigVT = (Mode == 0) ? Hand().IdleFwdK * P->Move->VMaxMps : ((Mode == 1) ? P->Move->VMaxMps : P->Move->BoostVMaxMps);
			RigWT = P->Move->DesignYawRateDeg(RigVT);
			const float Rd = RigVT / FMath::Max(FMath::DegreesToRadians(RigWT), 1e-3f);
			const float Acc = P->Move->AccMps2 * ((Mode == 2) ? P->Move->BoostAccK : 1.f);
			const float D = FMath::Min(RigVT * RigVT / (2.f * FMath::Max(Acc, 0.1f)) + 2.f, 30.f);
			// 北へ走り出し、左へ切る = 円の中心が出撃面の中心（西）に来る
			P->PlaceAt(FVector2D(Ctr.X + Rd, Ctr.Y - D), 90.f);
			RigWall0 = P->Move->WallHits;
			RigPhase = 1; RigT = 0.f;
		}
		else if (RigPhase == 1)
		{
			const float Thr = (Mode == 0) ? Hand().IdleFwdK : 1.f;
			P->SetDrive(Thr, 0.f, false, Mode == 2);
			if (P->Move->FwdSpeedMps >= 0.985f * RigVT || RigT >= 6.f)
			{
				RigPhase = 2; RigT = 0.f; RigLogT = 0.f; RigAccV = RigAccVT = RigAccW = 0.f; RigAccN = 0;
			}
		}
		else
		{
			const float Thr = (Mode == 0) ? Hand().IdleFwdK : 1.f;
			P->SetDrive(Thr, -1.f, false, Mode == 2);
			const float Dur = FMath::Min(1.3f * 360.f / FMath::Max(RigWT, 1.f), 14.f);
			RigLogT += Dt;
			if (RigLogT >= 0.1f)
			{
				RigLogT = 0.f;
				UE_LOG(LogTemp, Log, TEXT("[CC-RIG] 旋回の点 role=%s mode=%d t=%.2f x=%.3f y=%.3f yaw=%.2f v=%.3f w=%.3f"),
				       Roles[Role].Key, Mode, RigT, Pos.X, Pos.Y, P->MapYawDeg(), P->SpeedMps(), P->Move->YawRateDeg);
			}
			if (RigT >= 0.4f * Dur)
			{
				RigAccV += P->Move->FwdSpeedMps; RigAccVT += P->SpeedMps(); RigAccW += FMath::Abs(P->Move->YawRateDeg); ++RigAccN;
			}
			if (RigT >= Dur)
			{
				// 半径は「合計の速さ ÷ 舵の利き」= 軌跡の半径（横すべりを含む）。設計 = 横すべりなしの閉じた式（その速さ ÷ その速さでの舵の利き）
				const float V = RigAccVT / FMath::Max(RigAccN, 1), Wd = RigAccW / FMath::Max(RigAccN, 1);
				const float VFw = RigAccV / FMath::Max(RigAccN, 1);
				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 旋回 role=%s 点=%s 定常（後ろ 6 割の平均）: 前後の速さ %.3f m/s・舵の利き %.3f°/s → 半径 v/ω = %.2f m ｜ 180° に %.2fs")
				       TEXT(" ｜ 設計: 速さ %.2f m/s・舵の利き %.2f°/s・半径 %.2f m ｜ 横すべり %.2f m/s ｜ 壁 %d 回 ｜ 合計の速さ %.3f m/s ｜ 挙動の組 %d"),
				       Roles[Role].Key, ModeName[Mode], VFw, Wd, V / FMath::Max(FMath::DegreesToRadians(Wd), 1e-3f), 180.f / FMath::Max(Wd, 1e-3f),
				       RigVT, RigWT, RigVT / FMath::Max(FMath::DegreesToRadians(RigWT), 1e-3f), P->Move->SideSpeedMps,
				       P->Move->WallHits - RigWall0, V, HandIdx());
				++RigSub; RigPhase = 0; RigT = 0.f;
			}
		}
		break;
	}

	case 4:   // 最高速（役割 × 2 = 最高速・ブースト）: 裏道を北へまっすぐ
	{
		const float Sx = (S0.P.X <= 0.f) ? 1.f : -1.f;
		const int32 Role = RigSub / 2, Mode = RigSub % 2;
		if (RigPhase == 0)
		{
			if (Role >= RoleCount()) { GXGearCCBoostInf = 0; P->ApplyRole(0); RigNext(); break; }
			GXGearCCBoostInf = (Mode == 1) ? 1 : 0;
			P->ApplyRole(Role);
			if (Mode == 1 && !P->Move->HasBoost()) { ++RigSub; break; }
			RigVT = (Mode == 0) ? P->Move->VMaxMps : P->Move->BoostVMaxMps;
			P->PlaceAt(FVector2D(S0.P.X + Sx * 33.f, -66.f), 90.f);
			RigP0 = P->MapXY(); RigPrevP = RigP0; RigPrevT = 0.f; RigVMaxSeen = 0.f; RigT95 = -1.f;
			RigWall0 = P->Move->WallHits;
			RigPhase = 1; RigT = 0.f; RigLogT = 0.f;
		}
		else if (RigPhase == 1)
		{
			P->SetDrive(1.f, 0.f, false, Mode == 1);
			RigLogT += Dt;
			if (RigLogT >= 0.5f)
			{
				const float V = FVector2D::Distance(RigPrevP, Pos) / RigLogT;   // 0.5 秒で実際に動いた距離から
				RigVMaxSeen = FMath::Max(RigVMaxSeen, V);
				RigPrevP = Pos; RigLogT = 0.f;
			}
			if (RigT95 < 0.f && P->Move->FwdSpeedMps >= 0.95f * RigVT) { RigT95 = RigT; }
			// 🔴 C-4H: 裏道は 140m（y −74〜74）。前は 8 秒（12.5 m/s で 100m）。速い組は 8 秒で壁に届く = 110m ぶんの秒で止める（組 0 は 8 秒のまま）
			const float Dur = P->Move->bLegacy ? 8.f : FMath::Min(8.f, 110.f / FMath::Max(RigVT, 1.f));
			if (RigT >= Dur)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[CC-RIG] 最高速 role=%s 点=%s 機動 %.0f%% → 実効 %.3f ｜ 設計 %.3f m/s ｜ 実測 %.3f m/s（0.5 秒の移動距離の最大）｜ 95%% に %.2fs ｜ 走った距離 %.1fm ｜ 壁 %d 回 ｜ 挙動の組 %d"),
				       Roles[Role].Key, Mode == 0 ? TEXT("最高速") : TEXT("ブースト"), Roles[Role].Mob * 100.f, MobilityEff(Role), RigVT, RigVMaxSeen, RigT95,
				       FVector2D::Distance(RigP0, Pos), P->Move->WallHits - RigWall0, HandIdx());
				RigPhase = 2; RigT = 0.f;
			}
		}
		else
		{
			P->SetDrive(0.f, 0.f, true);
			if (RigT >= 2.0f)
			{
				++RigSub; RigPhase = 0; RigT = 0.f;
			}
		}
		break;
	}

'''
s = s[:i0] + NEW3 + s[i2:]

# ---- D5. 段 5: 到達の行にブーストの数を足す ----
s = rep(s, '''				RigDrop0 = P->Move->DropCount;
				P->PlaceAt(R.Pts[0], FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)));
''', '''				RigDrop0 = P->Move->DropCount;
				P->PlaceAt(R.Pts[0], FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)));
				RigBoostN0 = P->Move->BoostStarts; RigBoostS0 = P->Move->BoostUsedSec;
''', name="D5a")
s = rep(s, '''					UE_LOG(LogTemp, Warning,
					       TEXT("[CC-RIG] 到達 route=%s team=%s: %s %.2fs ｜ 道のり %.1fm ｜ 平均 %.2f m/s ｜ 壁 %d 回 ｜ 役割 %s（最高速 %.2f m/s）"),
					       *R.Name, R.Team == 0 ? TEXT("A") : TEXT("B"), bIn ? TEXT("✅") : TEXT("🔴 未達"), RigT, RigDist,
					       RigDist / FMath::Max(RigT, 0.01f), P->Move->WallHits - RigWall0, Roles[P->RoleIdx].Key, P->Move->VMaxMps);
''', '''					UE_LOG(LogTemp, Warning,
					       TEXT("[CC-RIG] 到達 route=%s team=%s: %s %.2fs ｜ 道のり %.1fm ｜ 平均 %.2f m/s ｜ 壁 %d 回 ｜ 役割 %s（最高速 %.2f m/s）｜ 挙動の組 %d・ブースト %s: 点火 %d 回・%.1f 秒"),
					       *R.Name, R.Team == 0 ? TEXT("A") : TEXT("B"), bIn ? TEXT("✅") : TEXT("🔴 未達"), RigT, RigDist,
					       RigDist / FMath::Max(RigT, 0.01f), P->Move->WallHits - RigWall0, Roles[P->RoleIdx].Key, P->Move->VMaxMps,
					       HandIdx(), RigBoostOn() ? TEXT("使う") : TEXT("使わない"), P->Move->BoostStarts - RigBoostN0, P->Move->BoostUsedSec - RigBoostS0);
''', name="D5b")

# ---- 段の表: 14 = エイム・盤面 A の全段（9）に足す ----
s = rep(s, '''			if (GXGearCCRig == 9) { RigQueue = { 6, 1, 2, 3, 4, 5, 7 }; }''',
           '''			if (GXGearCCRig == 9) { RigQueue = { 6, 1, 2, 3, 4, 5, 7, 14 }; }   // 🔴 C-4H: 14 = エイム（合成のマウス入力）''', name="Q")
s = rep(s, '''	case 12:  // 🔴 C-2P: 外環の縁の止まり方（壁は無いが落ちない）
		TickEdgeRig(Dt);
		break;
''', '''	case 12:  // 🔴 C-2P: 外環の縁の止まり方（壁は無いが落ちない）
		TickEdgeRig(Dt);
		break;

	case 14:  // 🔴 C-4H: エイム（合成のマウス入力を PlayerController の入力の口へ）
		TickAimRig(Dt, P, S0);
		break;
''', name="Q2")

# ---- RigFollow: 先読みを速さに合わせる + ブースト ----
s = rep(s, '''	float Left = RouteLookM();   // C-2N-B: 新盤面（param builder kit）は 6m = 遮蔽の角を切らない（盤面 A は 9m のまま = ゲートの比べを変えない）
''', '''	float Left = RouteLookM() * RigLookScale(P);   // C-2N-B: 新盤面（param builder kit）は 6m = 遮蔽の角を切らない（盤面 A は 9m のまま = ゲートの比べを変えない）。🔴 C-4H: 速い組は速さに比例して伸ばす
''', name="F1")
s = rep(s, '''	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	P->SetDrive(Thr, Steer, false);
	if (bRouteArriveEnd && R.Pts.Num() > 0)
''', '''	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	P->SetDrive(Thr, Steer, false, RigWantBoost(R.Pts, RigSeg, false, P, Err));
	if (bRouteArriveEnd && R.Pts.Num() > 0)
''', name="F2")
s = rep(s, '''float AXGearCCGameMode::RouteLookM() const
{''', '''// 🔴 C-4H: リグの先読み。前の挙動（組 0）は固定の距離（盤面 A 9m・新盤面 6m = 最高速 11〜12.5 m/s で 0.5〜0.8 秒ぶん）。
//    速い組は同じ「秒ぶん」になるよう速さに比例して伸ばす（伸ばさないと、先読みが 0.3 秒ぶんになり舵が振れる）。組 0 は 1 倍 = 前の数を変えない
float AXGearCCGameMode::RigLookScale(const AXGearCCPawn* P) const
{
	if (!P || !P->Move || P->Move->bLegacy) { return 1.f; }
	return FMath::Clamp(P->SpeedMps() / 11.f, 1.f, 2.2f);
}

// 🔴 C-4H: リグのブーストの方針（xgear.CCRigBoost 1）= 人が直線で押すのと同じ形。
//    押す = 向きのずれ 8° 以内 かつ この先（2 秒ぶん・最低 25m）の道の点が機首から 10° 以内。道の終わりがその内に来たら押さない
bool AXGearCCGameMode::RigWantBoost(const TArray<FVector2D>& Pts, int32 Seg, bool bLoop, AXGearCCPawn* P, float ErrDeg) const
{
	if (GXGearCCRigBoost == 0 || !P || !P->Move || !P->Move->HasBoost() || Pts.Num() < 2 || FMath::Abs(ErrDeg) > 8.f) { return false; }
	const int32 N = Pts.Num();
	const FVector2D Pos = P->MapXY();
	float Left = FMath::Max(25.f, 2.f * P->SpeedMps());
	int32 Sg = FMath::Clamp(Seg, 0, N - 1);
	const FVector2D A = Pts[Sg], B = Pts[bLoop ? (Sg + 1) % N : FMath::Min(Sg + 1, N - 1)];
	const FVector2D AB = B - A;
	const float T = FMath::Clamp(FVector2D::DotProduct(Pos - A, AB) / FMath::Max(AB.SizeSquared(), 1e-4f), 0.f, 1.f);
	FVector2D Cur = A + AB * T;
	const float YawNow = P->MapYawDeg();
	for (int32 Guard = 0; Left > 0.f && Guard < N + 1; ++Guard)
	{
		const int32 Nx = bLoop ? (Sg + 1) % N : Sg + 1;
		if (Nx >= N) { return false; }                   // 道の終わりがこの先に来る
		const FVector2D E = Pts[Nx];
		const float D = FVector2D::Distance(Cur, E);
		const FVector2D Chk = (D >= Left) ? Cur + (E - Cur).GetSafeNormal() * Left : E;
		const FVector2D To = Chk - Pos;
		if (To.SizeSquared() > 9.f)
		{
			const float Want = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
			if (FMath::Abs(FRotator::NormalizeAxis(Want - YawNow)) > 10.f) { return false; }   // 途中の折れ点が機首から外れる = まっすぐでない
		}
		if (D >= Left) { break; }
		Left -= D;
		Cur = E;
		Sg = Nx;
	}
	return true;
}

float AXGearCCGameMode::RouteLookM() const
{''', name="F3")
# LoopFollow
s = rep(s, '''	float Left = LookM > 0.f ? LookM : RigLookaheadM;
	int32 S = Seg;
''', '''	float Left = (LookM > 0.f ? LookM : RigLookaheadM) * RigLookScale(P);   // 🔴 C-4H: 速い組は速さに比例
	int32 S = Seg;
''', name="L1")
s = rep(s, '''	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	P->SetDrive(Thr, Steer, false);
	return true;
''', '''	const float Thr = FMath::Clamp(1.f - FMath::Abs(Err) / RigSlowDeg, RigMinThrottle, 1.f);
	P->SetDrive(Thr, Steer, false, RigWantBoost(L.Pts, Seg, true, P, Err));
	return true;
''', name="L2")
# 縁の試験: ブースト
s = rep(s, '''		FE& X = E[k];
		P->SetDrive(1.f, 0.f, false);
''', '''		FE& X = E[k];
		P->SetDrive(1.f, 0.f, false, GXGearCCRigBoost != 0);   // 🔴 C-4H: xgear.CCRigBoost 1 = ブーストの速さで縁へ（計器は xgear.CCBoostInf 1 で減らさない）
''', name="E1")
s = rep(s, '''		UE_LOG(LogTemp, Warning, TEXT("[CC-EDGE] 総括 機体 %d・縁に届いた %d ｜ 落下 %d 回 ｜ 当たった後 1 秒の内の速さの保ち方の最小 %.0f%% %s"),
		       SlopePawns.Num(), NHit, NFall, NHit > 0 ? WorstKeep * 100.f : -1.f, NFall == 0 ? TEXT("✅ 落下 0") : TEXT("🔴 落ちた"));
''', '''		UE_LOG(LogTemp, Warning, TEXT("[CC-EDGE] 総括 機体 %d・縁に届いた %d ｜ 落下 %d 回 ｜ 当たった後 1 秒の内の速さの保ち方の最小 %.0f%% %s ｜ 挙動の組 %d・ブースト %d（計器を減らさない %d）"),
		       SlopePawns.Num(), NHit, NFall, NHit > 0 ? WorstKeep * 100.f : -1.f, NFall == 0 ? TEXT("✅ 落下 0") : TEXT("🔴 落ちた"), HandIdx(), GXGearCCRigBoost, GXGearCCBoostInf);
''', name="E2")
# 坂の周回: 総括の行の形は変えない（ゲートが読む）。ブーストの数は別の行
s = rep(s, '''		if (RigStep == 13)
		{
			if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge")))
			{
				CvBr->SetWithCurrentPriority(SlopeBridgeWas);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 2 回目 終わり''', '''		{
			// 🔴 C-4H: ブーストの数（総括の行の形は変えない = ゲートが読む）
			int32 BN = 0; float BS = 0.f, VTop = 0.f;
			for (AXGearCCPawn* P2 : SlopePawns) { if (P2) { BN += P2->Move->BoostStarts; BS += P2->Move->BoostUsedSec; VTop = FMath::Max(VTop, P2->Move->BoostVMaxMps); } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-BOOST] 坂の周回（段 %d）: 挙動の組 %d・リグのブースト %s ｜ 点火 %d 回・計 %.1f 秒（全機・起動からの累計）｜ ブーストの最高速の最大 %.2f m/s"),
			       RigStep, HandIdx(), GXGearCCRigBoost != 0 ? TEXT("使う") : TEXT("使わない"), BN, BS, VTop);
		}
		if (RigStep == 13)
		{
			if (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCBridge")))
			{
				CvBr->SetWithCurrentPriority(SlopeBridgeWas);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 2 回目 終わり''', name="S1")

# ---- エイムのリグ（段 14）: 実キーの経路のリグの前に置く ----
ANCH = "void AXGearCCGameMode::TickKeyRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)\n"
assert s.count(ANCH) == 1
AIMRIG = '''// ════ 🔴 C-4H: エイムのリグ（段 14）════
//   合成のマウス入力（カウント）を PlayerController の入力の口（InputKey の軸）へ入れる = 製品の経路（PlayerInput → GetInputMouseDelta → 機体の TickAim → カメラ）をそのまま通す。
//   機体は bRigDriven を外す。測る物 = ① 中立（入力なし = 照準 0）② 入れたカウント = 機体が受け取ったカウント ③ 角 = カウント × 感度
//   ④ 視点が定まる（入力を止めた後の行き過ぎ・止まるまでの秒）⑤ 船体を回したときの視点（組ごとの決まり）⑥ 上下と限り ⑦ 中クリックで船首へ ⑧ 保持 = 付き直し
void AXGearCCGameMode::AimInject(const FKey& Axis, double Counts, float Dt)
{
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		PC->InputKey(FInputKeyParams(Axis, Counts, Dt, 1));
	}
}

void AXGearCCGameMode::TickAimRig(float Dt, AXGearCCPawn* P, const FXGearCCSpawn& S0)
{
	const FAimSet& A = Aim();
	auto Row = [&](bool bOk, const FString& Msg)
	{
		if (bOk) { ++AimOk; } else { ++AimNg; AimBad += Msg.Left(40) + TEXT(" / "); }
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] %s %s"), bOk ? TEXT("✅") : TEXT("🔴"), *Msg);
	};
	auto Next = [&]() { ++AimStep; AimT = 0.f; AimInj = 0.0; AimIn0 = P->AimInX; AimMaxAbs = 0.f; AimLastFastT = 0.f; AimPrevRel = P->ViewYawRelDeg(); };
	if (RigPhase == 0)
	{
		P->ApplyRole(0);
		P->PlaceAt(S0.P, S0.YawDeg);
		P->bRigDriven = false;
		AimStep = 0; AimOk = 0; AimNg = 0; AimT = 0.f; AimBad.Reset();
		RigPhase = 1;
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 開始 エイムの組 %d「%s」Mode %d・感度 %.4f °/カウント・追従 %.3f s ｜ 挙動の組 %d ｜ 入力 = 合成のマウスの軸（PlayerController::InputKey）"),
		       AimIdx(), A.Name, A.Mode, AimSensDeg(), AimTauSec(), HandIdx());
		if (A.Mode == 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 判定 ✅ エイム 0 / 0 段（エイムの組 0 = 無し = 測る物が無い）"));
			P->bRigDriven = true;
			RigNext();
		}
		return;
	}
	AimT += Dt;
	const float Rel = P->ViewYawRelDeg();
	const float RateDps = FMath::Abs(FRotator::NormalizeAxis(Rel - AimPrevRel)) / FMath::Max(Dt, 1e-4f);
	AimPrevRel = Rel;
	const float Sens = AimSensDeg();
	const float Tau = AimTauSec();
	switch (AimStep)
	{
	case 0:   // 中立: 入力なし 1.2 秒（ブレーキを押して止まっている）
		KeyInject(EKeys::SpaceBar, true);
		if (AimT >= 1.2f)
		{
			Row(FMath::Abs(Rel) <= 0.01f && FMath::Abs(P->AimPitchDeg) <= 0.01f && FMath::Abs(P->AimInX) + FMath::Abs(P->AimInY) <= 0.5,
			    FString::Printf(TEXT("中立（入力なし 1.2 秒）: カメラ − 船首 %+.3f°・照準の上下 %+.3f°・受け取ったカウント x %.2f y %.2f（0 が条件 = 無人ランに実マウスが混ざっていない）"),
			                    Rel, P->AimPitchDeg, P->AimInX, P->AimInY));
			Next();
		}
		break;
	case 1:   // 右へ 600 カウント/秒 × 0.5 秒
		KeyInject(EKeys::SpaceBar, true);
		if (AimT <= 0.5f) { const double C = 600.0 * Dt; AimInject(EKeys::MouseX, C, Dt); AimInj += C; }
		else { AimA0 = float(AimInj); AimA1 = float(P->AimInX - AimIn0); ++AimStep; AimT = 0.f; AimMaxAbs = FMath::Abs(Rel); AimLastFastT = 0.f; }
		break;
	case 2:   // 止めて 1.5 秒: 行き過ぎ・止まるまで
		KeyInject(EKeys::SpaceBar, true);
		AimMaxAbs = FMath::Max(AimMaxAbs, FMath::Abs(Rel));
		if (RateDps >= 1.f) { AimLastFastT = AimT; }
		if (AimT >= 1.5f)
		{
			const float Got = float(P->AimInX - AimIn0);
			const float Exp = FMath::Clamp(AimA0 * Sens, -A.YawLimitDeg, A.YawLimitDeg);
			Row(FMath::Abs(Got - AimA0) <= FMath::Max(1.0f, 0.02f * AimA0),
			    FString::Printf(TEXT("カウント: 入れた %.1f → 機体が受け取った %.1f（差 2%% 以内が条件 = 軸の感度と画角の倍率の割り戻しが合っている）"), AimA0, Got));
			Row(FMath::Abs(Rel - Exp) <= FMath::Max(0.3f, 0.02f * FMath::Abs(Exp)),
			    FString::Printf(TEXT("左右の角: カメラ − 船首 %+.3f°（式 = カウント × 感度 = %+.3f°）"), Rel, Exp));
			Row(AimMaxAbs - FMath::Abs(Rel) <= 0.3f && AimLastFastT <= 4.f * Tau + 0.15f,
			    FString::Printf(TEXT("視点が定まる: 入力を止めた後の行き過ぎ %.3f°（0.3° 以内）・1 °/s 未満になるまで %.2f 秒（追従の時定数 %.3f s × 4 + 0.15 = %.2f 秒以内）"),
			                    AimMaxAbs - FMath::Abs(Rel), AimLastFastT, Tau, 4.f * Tau + 0.15f));
			AimHullAcc = 0.f; AimViewAcc = 0.f; AimPrevHull = P->GetActorRotation().Yaw; AimPrevView = P->ViewYawW; AimA0 = Rel;
			Next();
		}
		break;
	case 3:   // 船体を回す（W + D・0.7 秒）: 視点が世界に対して動いた量と、船体が回った量
	{
		KeyInject(EKeys::SpaceBar, false);
		KeyInject(EKeys::W, true); KeyInject(EKeys::D, true);
		const float H = P->GetActorRotation().Yaw;
		AimHullAcc += FRotator::NormalizeAxis(H - AimPrevHull); AimPrevHull = H;
		AimViewAcc += FRotator::NormalizeAxis(P->ViewYawW - AimPrevView); AimPrevView = P->ViewYawW;
		if (AimT >= 0.7f)
		{
			KeyInject(EKeys::W, false); KeyInject(EKeys::D, false);
			bool bOk; FString Rule;
			if (A.Mode == 2) { bOk = FMath::Abs(AimViewAcc) <= 1.0f && FMath::Abs(AimHullAcc) >= 10.f; Rule = TEXT("保持 = 船体が 10° 以上 回っても視点は 1° 以内"); }
			else { bOk = AimViewAcc * AimHullAcc > 0.f && FMath::Abs(AimViewAcc) >= 0.5f * FMath::Abs(AimHullAcc) && FMath::Abs(AimHullAcc) >= 10.f; Rule = TEXT("船首基準・照準へ舵（A / D の間）= 視点は船体と同じ向きへ、船体の半分以上 回る"); }
			Row(bOk, FString::Printf(TEXT("船体を回す（W + D 0.7 秒）: 船体 %+.2f°・視点（世界）%+.2f°・カメラ − 船首 %+.2f° → %+.2f° ｜ 決まり: %s"), AimHullAcc, AimViewAcc, AimA0, Rel, *Rule));
			Next();
		}
		break;
	}
	case 4:   // 止める 1.0 秒 → 上へ 600 カウント/秒 × 0.4 秒 → 0.8 秒待つ
		KeyInject(EKeys::SpaceBar, true);
		if (AimT < 1.0f) { AimA0 = P->ViewPitch; AimInj = 0.0; }
		else if (AimT <= 1.4f) { const double C = 600.0 * Dt; AimInject(EKeys::MouseY, C, Dt); AimInj += C; }
		else if (AimT >= 2.2f)
		{
			const float Exp = float(AimInj) * Sens * A.PitchK;
			Row(FMath::Abs((P->ViewPitch - AimA0) - Exp) <= FMath::Max(0.3f, 0.02f * Exp),
			    FString::Printf(TEXT("上下の角: ピッチ %+.3f° → %+.3f°（差 %+.3f°・式 = カウント %.1f × 感度 × 上下の比 %.2f = %+.3f°）"), AimA0, P->ViewPitch, P->ViewPitch - AimA0, AimInj, A.PitchK, Exp));
			Next();
		}
		break;
	case 5:   // 限り: 上へ大きく → 0.7 秒 → 下へ大きく → 0.7 秒
		KeyInject(EKeys::SpaceBar, true);
		if (AimT <= 0.4f) { AimInject(EKeys::MouseY, 20000.0 * Dt, Dt); }
		else if (AimT <= 1.1f) { AimA0 = P->ViewPitch; }
		else if (AimT <= 1.5f) { AimInject(EKeys::MouseY, -40000.0 * Dt, Dt); }
		else if (AimT >= 2.2f)
		{
			Row(FMath::Abs(AimA0 - A.PitchUpDeg) <= 0.3f && FMath::Abs(P->ViewPitch + A.PitchDownDeg) <= 0.3f,
			    FString::Printf(TEXT("上下の限り: 上 %+.2f°（決まり %+.0f°）・下 %+.2f°（決まり −%.0f°）"), AimA0, A.PitchUpDeg, P->ViewPitch, A.PitchDownDeg));
			Next();
		}
		break;
	case 6:   // 中クリック → 1.0 秒で船首・基底へ
		KeyInject(EKeys::SpaceBar, true);
		KeyInject(EKeys::MiddleMouseButton, AimT <= 0.2f);
		if (AimT >= 1.2f)
		{
			Row(FMath::Abs(Rel) <= 0.3f && FMath::Abs(P->AimPitchDeg) <= 0.01f && P->AimRecenters >= 1,
			    FString::Printf(TEXT("中クリック: カメラ − 船首 %+.3f°・照準の上下 %+.3f°（どちらも 0 へ）・中クリックを数えた %d 回"), Rel, P->AimPitchDeg, P->AimRecenters));
			Next();
		}
		break;
	case 7:   // 保持だけ: 小さく動かす（付き直す角の半分）→ 外れる → 止めて RelockIdleSec + 0.5 秒 → 付き直す
		KeyInject(EKeys::SpaceBar, true);
		if (A.Mode != 2) { Next(); break; }
		if (AimT <= 0.2f) { const double C = (0.5 * A.RelockDeg / FMath::Max(Sens, 1e-4f)) / 0.2 * Dt; AimInject(EKeys::MouseX, C, Dt); }
		else if (AimT <= 0.3f) { AimA0 = P->bAimNoseLock ? 1.f : 0.f; }
		else if (AimT >= 0.3f + A.RelockIdleSec + 0.5f)
		{
			Row(AimA0 < 0.5f && P->bAimNoseLock && FMath::Abs(Rel) <= A.RelockDeg,
			    FString::Printf(TEXT("保持の付き直し: 動かした直後 = 船首に付く %d（0 が条件）→ 止めて %.1f 秒後 = %d（1 が条件）・角は持ったまま %+.2f°（跳ばない）"),
			                    int32(AimA0), A.RelockIdleSec + 0.5f, P->bAimNoseLock ? 1 : 0, Rel));
			Next();
		}
		break;
	default:
		KeyInject(EKeys::SpaceBar, false);
		UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 判定 %s エイム %d / %d 段 ｜ 組 %d「%s」%s"),
		       AimNg == 0 ? TEXT("✅") : TEXT("🔴"), AimOk, AimOk + AimNg, AimIdx(), A.Name, AimNg == 0 ? TEXT("") : *(TEXT("｜ 🔴 ") + AimBad));
		P->bRigDriven = true;
		P->PlaceAt(S0.P, S0.YawDeg);
		RigNext();
		break;
	}
}

'''
s = s.replace(ANCH, AIMRIG + ANCH)
wr(P, s, crlf)

# header: リグの変数
s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	int32 RigAccN = 0;
''', '''	int32 RigAccN = 0;
	float RigVT = 0.f, RigWT = 0.f, RigYawAcc = 0.f;      // 🔴 C-4H: 段 3・4 の狙う速さと舵の利き・段 2 の向きの変化の積み上げ
	int32 RigBoostN0 = 0; float RigBoostS0 = 0.f;         // 段 5: 経路の始めのブーストの数
''', name="h4")
wr(P, s, crlf)
print("ok")
