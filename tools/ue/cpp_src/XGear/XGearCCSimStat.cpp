#include "XGearCCSimStat.h"
#include "Engine/World.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "HAL/PlatformProcess.h"
#include "Misc/App.h"

static int32 GXGearCCSimCost = 0;
static FAutoConsoleVariableRef CVarXGearCCSimCost(TEXT("xgear.CCSimCost"), GXGearCCSimCost,
	TEXT("CC 計器（完成フェーズ 段 1）: 1 = 運動の 1 刻みの重さを測り、5 秒ごとに [CC-SIMCOST]（刻みの数・平均と最大 µs・1 秒あたりの合計 ms）。既定 0 = 測らない"));
static int32 GXGearCCStateTest = 0;
static FAutoConsoleVariableRef CVarXGearCCStateTest(TEXT("xgear.CCStateTest"), GXGearCCStateTest,
	TEXT("CC 自己試験（完成フェーズ 段 1 = 予測の土台）: N ≠ 0 = 全機体が毎フレーム、状態を控える → N 刻み踏む → 状態を戻す → 同じ入力でもう一度踏む → 2 回の結果を比べる → 元へ戻す。5 秒ごとに [CC-STATE]。負の数 = 陰性対照（2 回目の前に舵の利きを狂わせる = 不一致が出るはず）。既定 0"));
static int32 GXGearCCScript = 0;
static FAutoConsoleVariableRef CVarXGearCCScript(TEXT("xgear.CCScript"), GXGearCCScript,
	TEXT("CC 台本（完成フェーズ 段 1 = 早回しでも同じ結果）: 1 = 機体 1 機の入力を刻みの番号だけで決め、600 刻みごとに [CC-SCRIPT]（位置・向き）。既定 0"), ECVF_Cheat);   // 🔴 tune9 段 1（監査 s1b L6 の残り）: 診断の台本 = チートの口（出荷の版では置けない）

namespace
{
	uint64 GCycles = 0, GMaxCycles = 0;
	int64 GSteps = 0;
	double GWinT0 = -1.0;
	int64 GTestN = 0, GTestEq = 0, GTestNe = 0;
	FString GTestWhy;
	float GTestMaxPos = 0.f, GTestMaxYaw = 0.f;
	double GTestT0 = -1.0;
}

bool XGearCCSimStat::CostOn() { return GXGearCCSimCost != 0; }
int32 XGearCCSimStat::StateTestSteps() { return FMath::Clamp(FMath::Abs(GXGearCCStateTest), 0, 120); }
bool XGearCCSimStat::StateTestNeg() { return GXGearCCStateTest < 0; }
int32 XGearCCSimStat::ScriptMode() { return GXGearCCScript; }
static int32 GXGearCCNetAuto = 0;
static FAutoConsoleVariableRef CVarXGearCCNetAuto(TEXT("xgear.CCNetAuto"), GXGearCCNetAuto,
	TEXT("CC 網の試し（完成フェーズ 段 2・T2）: N > 0 = クライアントの自機が盤面の周回の道 N 本目を自動で追う（サーバーにも同じ値 = 入ってきた機体を道の始めに置く）。既定 0"));
int32 XGearCCSimStat::NetAutoLoop() { return GXGearCCNetAuto; }
static float GXGearCCNetAutoPlaceSec = 0.f;
static FAutoConsoleVariableRef CVarXGearCCNetAutoPlaceSec(TEXT("xgear.CCNetAutoPlaceSec"), GXGearCCNetAutoPlaceSec,
	TEXT("CC 網の試し（監査 6）: N > 0 = サーバーが N 秒ごとに、人の機体（倒れていない）をその場に置き直す = クライアントの跳び（SnapToNet）を起こす。既定 0"));
float XGearCCSimStat::NetAutoPlaceSec() { return GXGearCCNetAutoPlaceSec; }
static int32 GXGearCCNetAutoFire = 0;
static FAutoConsoleVariableRef CVarXGearCCNetAutoFire(TEXT("xgear.CCNetAutoFire"), GXGearCCNetAutoFire,
	TEXT("CC 網の試し（完成フェーズ 段 3・T3）: 1 = 手元の自機が、射程の内のいちばん近い敵を自動で狙って撃つ。既定 0"));
bool XGearCCSimStat::NetAutoFire() { return GXGearCCNetAutoFire != 0; }
int32 XGearCCSimStat::NetAutoFireMode() { return GXGearCCNetAutoFire; }
static int32 GXGearCCNetAutoSkill = 0;
static FAutoConsoleVariableRef CVarXGearCCNetAutoSkill(TEXT("xgear.CCNetAutoSkill"), GXGearCCNetAutoSkill,   // 6 = §5t（右クリック 2 秒・Q・もう一度 Q・F の 12 秒の周期 = 監査 β §5t 破-3）
	TEXT("CC 網の試し（完成フェーズ 段 4）: 1 = 手元の自機が、試合の時計の 12 秒の周期で Q（0.5〜2.5 秒）・F（10.0〜10.3 秒）・E（11.0〜11.8 秒）を押す。既定 0"));
bool XGearCCSimStat::NetAutoSkill() { return GXGearCCNetAutoSkill == 1; }
int32 XGearCCSimStat::NetAutoSkillMode() { return GXGearCCNetAutoSkill; }
static int32 GXGearCCSkillProbe = 0;
static FAutoConsoleVariableRef CVarXGearCCSkillProbe(TEXT("xgear.CCSkillProbe"), GXGearCCSkillProbe,
	TEXT("CC 網の試し（完成フェーズ 段 4）: 1 = 手元の自機が 4 Hz で [CC-SKILLV]（速さ・ヨー・状態・EN・奥の手・戻し・上り下りのバイト）を出す。既定 0"));
bool XGearCCSimStat::SkillProbe() { return GXGearCCSkillProbe != 0; }
// 🔴 tune9 段 2（網の監査 s2 の判断できない 1・2 = 形 A の証拠）: 台本 42 = 落とし口の縁・43 = 巡回する分身。刻みの番号だけで決まる（時刻・乱数を読まない）
static FString GXGearCCScript42P = TEXT("300,60,1.0");
static FAutoConsoleVariableRef CVarXGearCCScript42P(TEXT("xgear.CCScript42P"), GXGearCCScript42P, TEXT("CC tune9 段 2 の台本 42（落とし口の縁）: 真っ直ぐの刻み,舵の刻み,舵の強さ（既定 300,60,1.0）= 場面の頭から 120 + 1 つ目の刻みで、2 つ目の刻みの間だけ舵"), ECVF_Cheat);
void XGearCCSimStat::ScriptSeqInput(int32 Mode, int64 R, float& Thr, float& Steer, bool& bBoost, bool& bBrake, bool& bSkillQ)
{
	Thr = 0.f; Steer = 0.f; bBoost = false; bBrake = true; bSkillQ = false;
	if (Mode == 42)
	{
		TArray<FString> Ps; GXGearCCScript42P.ParseIntoArray(Ps, TEXT(","), true);
		const int64 P0 = Ps.IsValidIndex(0) ? FCString::Atoi64(*Ps[0]) : 300, P1 = Ps.IsValidIndex(1) ? FCString::Atoi64(*Ps[1]) : 60;
		const float P2 = Ps.IsValidIndex(2) ? FCString::Atof(*Ps[2]) : 1.f;
		static const float Sg[4] = { -1.f, 1.f, -1.f, 1.f };   // 落とし口 SE#0・SE#1・NE#0・NE#1 の側（内向きに見て 左 = −・右 = +）
		if (R < 3600 || R >= 3600 + 960 * 8) { return; }
		const int64 K = (R - 3600) / 960, O = (R - 3600) % 960;
		if (O < 120 || O >= 840) { return; }
		bBrake = false;
		if ((K % 2) == 1) { bBoost = true; } else { Thr = 1.f; }
		if (O >= 120 + P0 && O < 120 + P0 + P1) { Steer = P2 * Sg[FMath::Clamp(int32(K / 2), 0, 3)]; }
		return;
	}
	if (Mode == 43)
	{
		if ((R >= 600 && R < 630) || (R >= 2040 && R < 2070)) { bSkillQ = true; }   // 影分身（再使用 12 秒 = 2 回目は 1440 刻み後）
		if (R >= 600 && R < 960) { bBrake = false; }                         // 手を離す = 牛歩
		else if (R >= 2040 && R < 2400) { bBrake = false; bBoost = true; }  // Space
		else if (R >= 2400 && R < 2760) { bBrake = false; Thr = -1.f; }     // S
		return;   // ほか（960〜1319 = Ctrl を含む）= ブレーキ
	}
}
static float GXGearCCLeadK = 1.f;
static FAutoConsoleVariableRef CVarXGearCCLeadK(TEXT("xgear.CCLeadK"), GXGearCCLeadK,
	TEXT("CC 網（完成フェーズ 段 4）: クライアントの自機が、時刻で入り切りする物（壁の当たり・区画の終わり）を早める先行分 = 控えの数 × 刻み × この数。既定 1.0"));
float XGearCCSimStat::LeadK() { return GXGearCCLeadK; }
static int32 GXGearCCNetNoSkillCmp = 0;
static FAutoConsoleVariableRef CVarXGearCCNetNoSkillCmp(TEXT("xgear.CCNetNoSkillCmp"), GXGearCCNetNoSkillCmp,
	TEXT("CC 網の試し（完成フェーズ 段 4・陰性対照）: 1 = 自機の照合で、スキルの欄（麻痺・速さの倍率・ブースト不可）を比べない。既定 0"));
bool XGearCCSimStat::NoSkillCmp() { return GXGearCCNetNoSkillCmp != 0; }
static int32 GXGearCCSmooth = 0;
static FAutoConsoleVariableRef CVarXGearCCSmooth(TEXT("xgear.CCSmooth"), GXGearCCSmooth,
	TEXT("CC 計器（完成フェーズ 段 2）: 1 = 自機の見えの位置が 1 フレームに動いた距離と「運動の速さ × フレームの時間」の差を 5 秒ごとに [CC-SMOOTH]。既定 0"));
bool XGearCCSimStat::SmoothOn() { return GXGearCCSmooth != 0; }

XGearCCSimStat::FStepScope::FStepScope()
{
	if (GXGearCCSimCost != 0) { T0 = FPlatformTime::Cycles64(); }
}

XGearCCSimStat::FStepScope::~FStepScope()
{
	if (T0 != 0)
	{
		const uint64 D = FPlatformTime::Cycles64() - T0;
		GCycles += D;
		GMaxCycles = FMath::Max(GMaxCycles, D);
		++GSteps;
	}
}

void XGearCCSimStat::NoteStateTest(bool bEqual, const FString& Why, float PosErrCm, float YawErrDeg)
{
	++GTestN;
	GTestMaxPos = FMath::Max(GTestMaxPos, PosErrCm);
	GTestMaxYaw = FMath::Max(GTestMaxYaw, YawErrDeg);
	if (bEqual) { ++GTestEq; }
	else
	{
		++GTestNe;
		if (GTestWhy.IsEmpty()) { GTestWhy = Why; }
	}
}

void XGearCCSimStat::NoteScript(const FString& Who, int64 RelStep, const FVector& PosCm, float YawDeg, float SpeedMps)
{
	UE_LOG(LogTemp, Warning, TEXT("[CC-SCRIPT] %s ｜ 刻み %lld ｜ 位置 (%.3f, %.3f, %.3f) cm ｜ 向き %.4f° ｜ 速さ %.4f m/s"),
	       *Who, RelStep, PosCm.X, PosCm.Y, PosCm.Z, YawDeg, SpeedMps);
}

void XGearCCSimStat::Report(UWorld* W)
{
	const double Now = FPlatformTime::Seconds();
	if (GXGearCCSimCost != 0)
	{
		if (GWinT0 < 0.0) { GWinT0 = Now; GCycles = 0; GMaxCycles = 0; GSteps = 0; }
		else if (Now - GWinT0 >= 5.0)
		{
			const double Win = Now - GWinT0;
			const double SecPerCycle = FPlatformTime::GetSecondsPerCycle64();
			const double AvgUs = (GSteps > 0) ? double(GCycles) * SecPerCycle * 1e6 / double(GSteps) : 0.0;
			const double MaxUs = double(GMaxCycles) * SecPerCycle * 1e6;
			const double MsPerSec = double(GCycles) * SecPerCycle * 1e3 / Win;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SIMCOST] 窓 %.1f 秒（実時間）｜ 刻み %lld（%.0f /s）｜ 1 刻み 平均 %.1f µs・最大 %.1f µs ｜ 運動の合計 %.2f ms/s（1 コアの %.2f%%）｜ 時間の倍率 %.2f"),
			       Win, GSteps, double(GSteps) / Win, AvgUs, MaxUs, MsPerSec, MsPerSec / 10.0, W ? W->GetWorldSettings()->GetEffectiveTimeDilation() : 1.f);
			GWinT0 = Now; GCycles = 0; GMaxCycles = 0; GSteps = 0;
		}
	}
	else { GWinT0 = -1.0; }
	if (GXGearCCStateTest != 0)
	{
		if (GTestT0 < 0.0) { GTestT0 = Now; }
		else if (Now - GTestT0 >= 5.0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-STATE] 自己試験（状態を戻して %d 刻み踏み直す%s）｜ 累計 試し %lld・一致 %lld・不一致 %lld ｜ 2 回の差の最大: 位置 %.3e cm・向き %.3e°（許す幅 0.01 cm・0.001°）%s%s"),
			       StateTestSteps(), StateTestNeg() ? TEXT("・陰性対照 = 欄を 1 つ狂わせた") : TEXT(""), GTestN, GTestEq, GTestNe, GTestMaxPos, GTestMaxYaw, GTestNe > 0 ? TEXT(" ｜ 🔴 最初の不一致: ") : TEXT(""), *GTestWhy);
			GTestT0 = Now;
		}
	}
}

// ════ 🔴 段 5: 無人の試合の歩調と種 ════
static float GXGearCCPace = 0.f;
static FAutoConsoleVariableRef CVarXGearCCPace(TEXT("xgear.CCPace"), GXGearCCPace,
	TEXT("CC 無人の試合の歩調（エンジンの固定の刻み -UseFixedTimeStep のときだけ効く）: 0 = 歩調なし（回せるだけ速く・既定）/ N = 実時間の N 倍になるように眠る。計算は変えない = 結果は同じはず"));
float XGearCCSimStat::PaceK() { return GXGearCCPace; }
void XGearCCSimStat::Pace()
{
	if (GXGearCCPace <= 0.f || !FApp::UseFixedTimeStep()) { return; }
	static double T0 = 0.0;
	static int64 N = 0;
	const double NowS = FPlatformTime::Seconds();
	if (N == 0) { T0 = NowS; }
	++N;
	const double Want = T0 + double(N) * FApp::GetFixedDeltaTime() / double(GXGearCCPace);
	if (Want > NowS) { FPlatformProcess::Sleep(float(FMath::Min(Want - NowS, 0.25))); }
}
static int32 GXGearCCBotCost = 0;
static FAutoConsoleVariableRef CVarXGearCCBotCost(TEXT("xgear.CCBotCost"), GXGearCCBotCost,
	TEXT("CC 計器: 1 = bot を回す重さと規則の回りの重さを 10 秒ごとに [CC-BOTCOST] に出す（1 回 = エンジンの 1 フレーム）。既定 0"));
static uint64 GBotCyc[2] = { 0, 0 }, GBotMax[2] = { 0, 0 };
static int64 GBotN[2] = { 0, 0 };
static double GBotT0 = -1.0;
XGearCCSimStat::FBotScope::FBotScope(int32 InKind) : Kind(InKind) { if (GXGearCCBotCost != 0) { T0 = FPlatformTime::Cycles64(); } }
XGearCCSimStat::FBotScope::~FBotScope()
{
	if (GXGearCCBotCost == 0 || T0 == 0) { return; }
	const uint64 D = FPlatformTime::Cycles64() - T0;
	GBotCyc[Kind] += D; GBotMax[Kind] = FMath::Max(GBotMax[Kind], D); ++GBotN[Kind];
	const double NowS = FPlatformTime::Seconds();
	if (GBotT0 < 0.0) { GBotT0 = NowS; }
	if (Kind == 1 && NowS - GBotT0 >= 10.0)
	{
		const double Us = FPlatformTime::GetSecondsPerCycle64() * 1e6;
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOTCOST] 窓 %.1f 秒（実時間）｜ bot（目 + 頭 + 入力）: 1 回 平均 %.0f µs・最大 %.0f µs（%lld 回）｜ 規則の回り: 1 回 平均 %.0f µs・最大 %.0f µs（%lld 回）"),
		       NowS - GBotT0, GBotN[0] > 0 ? double(GBotCyc[0]) * Us / double(GBotN[0]) : 0.0, double(GBotMax[0]) * Us, GBotN[0],
		       GBotN[1] > 0 ? double(GBotCyc[1]) * Us / double(GBotN[1]) : 0.0, double(GBotMax[1]) * Us, GBotN[1]);
		GBotT0 = NowS; GBotCyc[0] = GBotCyc[1] = 0; GBotMax[0] = GBotMax[1] = 0; GBotN[0] = GBotN[1] = 0;
	}
}
int32 XGearCCSimStat::EntropySeed() { return int32(FPlatformTime::Cycles64() % 1000000ull); }
