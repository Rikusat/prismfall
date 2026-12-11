// XGearCCDark — 終盤の暗闇と地平線の稲光の口・時刻の式・稲光の予定・音へ渡す口。設計 = XGearCCDark.h の頭。部品へ配る所 = AXGearCCBoardView::ApplyDark / TickDark。
#include "XGearCCDark.h"
#include "XGearLookLB.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

static int32 GXGearCCDark = 1;
static FAutoConsoleVariableRef CVarXGearCCDark(TEXT("xgear.CCDark"), GXGearCCDark,
	TEXT("CC 終盤の暗闇（Ric 2026-12-11・docs/80 §13.24）: 1 = 既定 = 残り 1:40 頃から 10 秒で空を落とし、残り 1:30 に真っ暗（月と星は無し・地平線の赤と青の稲光だけ）/ 0 = 前（今の夜と星明かりのまま）。見えだけ・盤面 B だけ"));
static int32 GXGearCCDarkLevel = 1;
static FAutoConsoleVariableRef CVarXGearCCDarkLevel(TEXT("xgear.CCDarkLevel"), GXGearCCDarkLevel,
	TEXT("CC 終盤の暗闇の暗さ 3 段（Ric が乗って決める）: 0 = もっと暗い / 1 = 既定（床と壁の輪郭が、稲光の無い間もかろうじて読める）/ 2 = 少し明るい。細かい値 = xgear.LBParam DkSkyK / DkGemK / DkLampK / DkFogK / DkCSeaK / DkEmisK"));
static int32 GXGearCCDarkNow = 0;
static FAutoConsoleVariableRef CVarXGearCCDarkNow(TEXT("xgear.CCDarkNow"), GXGearCCDarkNow,
	TEXT("CC 終盤の暗闇を確認部屋ですぐ見る口: 0 = 切（既定）/ 1 = 今から 4 秒後に暗くなり始める（入りの稲光 → 10 秒で真っ暗 → そのまま続く）/ 2 = すぐ真っ暗。"
	     "xgear.CCNightT・xgear.CCMorning 1・xgear.CCNight 0・xgear.CCSkyT（時刻の固定）が入っている間は効かない"));
static int32 GXGearCCDarkLamp = 1;
static FAutoConsoleVariableRef CVarXGearCCDarkLamp(TEXT("xgear.CCDarkLamp"), GXGearCCDarkLamp,
	TEXT("CC 終盤の暗闇の間のランタン（琥珀の灯 58 個）: 1 = 弱めて灯す（既定）/ 0 = 消す / 2 = 夜のまま。Ric が目で決める"));
static int32 GXGearCCDarkBolt = 1;
static FAutoConsoleVariableRef CVarXGearCCDarkBolt(TEXT("xgear.CCDarkBolt"), GXGearCCDarkBolt,
	TEXT("CC 終盤の暗闇の稲光: 1 = 出す（既定・地平線の彼方で青と赤の稲妻が交わる・2 秒以上の間をあけて）/ 0 = 出さない"));
static int32 GXGearCCDarkRigFast = 0;
static FAutoConsoleVariableRef CVarXGearCCDarkRigFast(TEXT("xgear.CCDarkRigFast"), GXGearCCDarkRigFast,
	TEXT("CC 稲光の陰性対照（測る用・既定 0）: 1 = わざと 1 秒に 4 回より速く光らせる = 点滅の計器がこの版で落ちることを確かめる。製品では使わない"));

namespace
{
	int32 GLastNow = 0;
	double GNowT0 = 0.0;
	TWeakObjectPtr<const UWorld> GNowWorld;
	XGearCCDark::FHeard GHeard;
	bool bHeard = false;
	int32 GHeardN = 0;

	// 整数の混ぜ（FMath の乱数を使わない）→ 0〜1
	float H01(uint32 K, uint32 Salt)
	{
		uint32 X = K * 0x9E3779B1u + Salt * 0x85EBCA6Bu + 0x7F4A7C15u;
		X ^= X >> 16; X *= 0x7FEB352Du; X ^= X >> 15; X *= 0x846CA68Bu; X ^= X >> 16;
		return float(X & 0xFFFFFFu) / float(0x1000000);
	}
}

bool XGearCCDark::On() { return GXGearCCDark != 0; }
int32 XGearCCDark::Level() { return FMath::Clamp(GXGearCCDarkLevel, 0, 2); }
int32 XGearCCDark::LampMode() { return FMath::Clamp(GXGearCCDarkLamp, 0, 2); }
bool XGearCCDark::BoltOn() { return GXGearCCDarkBolt != 0; }
bool XGearCCDark::RigFast() { return GXGearCCDarkRigFast != 0; }

float XGearCCDark::StartTEff() { return FMath::Max(301.f, XGearLookLB::P(TEXT("DkStartT"), StartT)); }

float XGearCCDark::NowT(const UWorld* W)
{
	if (GXGearCCDarkNow == 0) { GLastNow = 0; return -1.f; }
	const double Now = W ? W->GetTimeSeconds() : 0.0;
	if (GLastNow != GXGearCCDarkNow || GNowWorld.Get() != W) { GLastNow = GXGearCCDarkNow; GNowWorld = W; GNowT0 = Now; }
	const float S0 = StartTEff();
	const float Full = FMath::Max(S0 + 1.f, XGearLookLB::P(TEXT("DkFullT"), FullT));
	// 1 = 4 秒前から始めて実時間で進む / 2 = 真っ暗の 1 秒後から
	return ((GXGearCCDarkNow == 1) ? (S0 - 4.f) : (Full + 1.f)) + float(FMath::Max(0.0, Now - GNowT0));
}

float XGearCCDark::Weight(float T)
{
	if (GXGearCCDark == 0) { return 0.f; }
	const float S0 = StartTEff();
	const float Full = FMath::Max(S0 + 1.f, XGearLookLB::P(TEXT("DkFullT"), FullT));
	// 入りはゆるく・終わりもゆるく（目が慣れる前に真っ暗へ跳ばない）
	return FMath::SmoothStep(S0, Full, T);
}

float XGearCCDark::LevelVal(const TCHAR* Name)
{
	// 暗さ 3 段の表（0 もっと暗い / 1 既定 / 2 少し明るい）。どれも「夜の値に掛ける倍率」
	struct FRow { const TCHAR* N; float V[3]; };
	static const FRow Rows[] = {
		{ TEXT("KeyLux"), { 0.09f,  0.20f,  0.40f  } },   // 真上からの弱い埋めの光 lx（色なし・夜の鍵の光 = 2 lx）= 床と壁の輪郭が読める量
		{ TEXT("SkyK"),   { 0.60f,  1.00f,  1.00f  } },   // 空の光（空の写し = 空を黒くした分だけ自分で暗くなる = ここは掛けない）
		{ TEXT("GemK"),   { 0.07f,  0.12f,  0.20f  } },   // 結晶が自分で光る量（夜の値に掛ける）
		{ TEXT("LampK"),  { 0.22f,  0.38f,  0.55f  } },   // ランタン（弱めて灯す時）
		{ TEXT("FogK"),   { 0.025f, 0.045f, 0.080f } },   // 霧の色
		{ TEXT("CSeaK"),  { 0.030f, 0.055f, 0.100f } },   // 雲海の色
		{ TEXT("EmisK"),  { 0.80f,  0.90f,  1.00f  } },   // 発光の線・輪・印
		{ TEXT("GradK"),  { 0.000f, 0.012f, 0.030f } },   // 空の層の色（夜の藍 → ほぼ黒）
		{ TEXT("LumK"),   { 0.006f, 0.012f, 0.025f } },   // 大気の空の明るさ（見える空と、空の写しの両方）
		{ TEXT("SunK"),   { 0.000f, 0.000f, 0.000f } },   // 鍵の光（月は無い）
		{ TEXT("RootLK"), { 0.15f,  0.25f,  0.40f  } },   // 結晶の根の灯（コアの結晶を足元から照らす）
		{ TEXT("CoreLK"), { 0.25f,  0.32f,  0.45f  } },   // コアの染める灯（暗闇の中は周りが暗い = 同じ強さだと床と機体が持ち主の色に染まり切る）
	};
	const int32 L = Level();
	for (const FRow& R : Rows)
	{
		if (FCString::Stricmp(R.N, Name) == 0)
		{
			const float Ov = XGearLookLB::P(*(FString(TEXT("Dk")) + Name), -1.f);
			return (Ov >= 0.f) ? Ov : R.V[L];
		}
	}
	return 1.f;
}

bool XGearCCDark::StrikeAt(float Tau, FStrike& Out, float& Env, int32& Pulse)
{
	Env = 0.f;
	Pulse = 0;
	if (Tau < 0.f) { return false; }
	const bool bFast = RigFast();
	// 稲光の間 = 平均 Period 秒・揺れ ± Jit × Period（となりの稲光との間は Period × (1 − 2 Jit) 以上 = 既定 2.4 秒以上）
	const float Period = bFast ? 0.5f : FMath::Max(3.f, XGearLookLB::P(TEXT("DkPeriod"), 6.0f));
	const float Jit = bFast ? 0.f : FMath::Clamp(XGearLookLB::P(TEXT("DkJitter"), 0.30f), 0.f, 0.33f);
	const int32 K0 = FMath::Max(0, FMath::FloorToInt(Tau / Period));
	for (int32 K = K0 + 1; K >= FMath::Max(0, K0 - 1); --K)   // 揺れで前へ寄った次の稲光も見る
	{
		FStrike S;
		S.Index = K;
		S.bEntry = (K == 0);
		const float J = S.bEntry ? 0.f : (H01(uint32(K), 11u) * 2.f - 1.f) * Jit * Period;
		S.Tau0 = float(K) * Period + J;
		const float Dt = Tau - S.Tau0;
		if (Dt < 0.f || Dt > 1.6f) { continue; }
		// 方角: 8 つの向き + 揺れ（反対側にも同じ稲光 = どちらの拠点の側から見ても同じ）。入りの合図 = 東西（陣営の鏡映の軸の上）
		S.AzDeg = S.bEntry ? 0.f : (float((K * 3) % 8) * 45.f + (H01(uint32(K), 37u) * 2.f - 1.f) * 14.f);   // 🔴 向きは 3 つ飛ばしで順に回す（混ぜた数で選ぶと最初の数回が同じ向きに偏った = 実走 match_dk_blue: 145°・134°・144°）
		S.Strength = S.bEntry ? 1.f : (0.55f + 0.45f * H01(uint32(K), 41u));
		S.Seed = H01(uint32(K), 53u) * 97.f;
		S.Pulses = (S.bEntry || H01(uint32(K), 67u) > 0.45f) ? 2 : 1;
		// 🔴 山と山の間 0.46 秒以上（1 秒に 3 回を超えない）。陰性対照だけ 0.12 秒
		S.Gap = bFast ? 0.12f : (0.46f + 0.22f * H01(uint32(K), 71u));
		float E = 0.f;
		int32 Pn = 0;
		for (int32 p = 0; p < S.Pulses; ++p)
		{
			const float D = Dt - float(p) * S.Gap;
			if (D < 0.f) { continue; }
			const float Atk = bFast ? 0.02f : 0.06f;                       // 立ち上がり（ゆるく入る）
			const float Tail = (p == 0) ? 0.20f : 0.30f;                    // 消えの尾
			const float Amp = (p == 0) ? 1.f : 0.62f;
			const float Up = FMath::SmoothStep(0.f, Atk, D);
			const float Dn = (D <= Atk) ? 1.f : FMath::Exp(-(D - Atk) / Tail) * (1.f - FMath::SmoothStep(0.8f, 1.2f, D));   // 尾の終わりは 0 へ寄せる（硬く切れない）
			const float V = Amp * Up * Dn;
			if (V >= E) { E = V; Pn = p; }
		}
		if (E <= 0.0005f) { continue; }
		Out = S;
		Env = FMath::Clamp(E * S.Strength, 0.f, 1.f);
		Pulse = Pn;
		return true;
	}
	return false;
}

void XGearCCDark::NoteStrike(const UWorld* W, const FStrike& S, int32 Pulse, float SkyT)
{
	GHeard.WorldTime = W ? W->GetTimeSeconds() : 0.0;
	GHeard.SkyT = SkyT;
	GHeard.AzDeg = S.AzDeg;
	GHeard.Strength = S.Strength;
	GHeard.Index = S.Index;
	GHeard.Pulse = Pulse;
	GHeard.bEntry = S.bEntry;
	bHeard = true;
	++GHeardN;
	// 🔴 雷の音はまだ鳴らさない（新しく作る物 = Ric の音の段）。ここが音へ渡す口 = 起きた時・方角（反対側にも同じ光）・強さ・入りの合図か
	UE_LOG(LogTemp, Log, TEXT("[CC-THUNDER] 稲光 %d（山 %d / %d）%s: 世界の時刻 %.2f 秒・空の流れの時刻 %.1f 秒 ｜ 方角 %.0f° と %.0f°（設計の座標・0 = 東・90 = 北）・強さ %.2f ｜ 音は鳴らしていない（渡す口だけ）"),
	       S.Index, Pulse + 1, S.Pulses, S.bEntry ? TEXT("= 暗闇へ入る合図") : TEXT(""), GHeard.WorldTime, SkyT, S.AzDeg, FMath::Fmod(S.AzDeg + 180.f, 360.f), S.Strength);
}

bool XGearCCDark::LastStrike(FHeard& Out)
{
	if (!bHeard) { return false; }
	Out = GHeard;
	return true;
}

int32 XGearCCDark::StrikeCount() { return GHeardN; }

static float GXGearCCDarkShown = 0.f;
void XGearCCDark::SetShown(float W) { GXGearCCDarkShown = FMath::Clamp(W, 0.f, 1.f); }
float XGearCCDark::Shown() { return GXGearCCDarkShown; }
void XGearCCDark::ResetWorld()
{
	GXGearCCDarkShown = 0.f;
	bHeard = false;
	GHeardN = 0;
	GHeard = FHeard();
}

FString XGearCCDark::Describe()
{
	return FString::Printf(TEXT("xgear.CCDark %d・xgear.CCDarkLevel %d・xgear.CCDarkNow %d・xgear.CCDarkLamp %d・xgear.CCDarkBolt %d・xgear.CCDarkRigFast %d ｜ 暗くなり始め %.0f 秒・真っ暗 %.0f 秒（8:00 の試合の秒）"),
	                       GXGearCCDark, GXGearCCDarkLevel, GXGearCCDarkNow, GXGearCCDarkLamp, GXGearCCDarkBolt, GXGearCCDarkRigFast,
	                       StartTEff(), FMath::Max(StartTEff() + 1.f, XGearLookLB::P(TEXT("DkFullT"), FullT)));
}

int32 XGearCCDark::CvarKey()
{
	return GetTypeHash(FString::Printf(TEXT("%d|%d|%d|%d|%d|%d"), GXGearCCDark, GXGearCCDarkLevel, GXGearCCDarkNow, GXGearCCDarkLamp, GXGearCCDarkBolt, GXGearCCDarkRigFast));
}
