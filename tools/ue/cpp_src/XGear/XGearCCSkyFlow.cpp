// XGearCCSkyFlow — 試合の空の流れ（朝 → 昼 → 夕焼け → 夜）の口と時刻の式。設計 = XGearCCSkyFlow.h の頭。部品へ配る所 = AXGearCCBoardView::ApplySkyFlow。
#include "XGearCCSkyFlow.h"
#include "XGearLookLB.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"

static int32 GXGearCCSkyFlow = 1;
static FAutoConsoleVariableRef CVarXGearCCSkyFlow(TEXT("xgear.CCSkyFlow"), GXGearCCSkyFlow,
	TEXT("CC 空の流れ（docs/80 §13.23）: 1 = 試合の時計で 朝 → 昼 → 夕焼け → 夜（既定）/ 0 = 機能ごと切る = 前の既定（昼 → 夜・2:40 から暗くなり 5:00 で夜）。見えだけ・盤面 B だけ"));
static float GXGearCCSkyT = -1.f;
static FAutoConsoleVariableRef CVarXGearCCSkyT(TEXT("xgear.CCSkyT"), GXGearCCSkyT,
	TEXT("CC 空の流れの時刻を固定する口（部屋で見る・撮る）: -1 = 試合の時計に従う（既定）/ 0 以上 = 8:00 の試合の秒に固定（0 = 朝・90 = 昼・180 = 夕焼け・300 以上 = 夜・途中の値 = その途中）。"
	     "xgear.CCNightT（前の仕組みで固定）・xgear.CCMorning 1・xgear.CCNight 0 が入っている間は効かない"));
static float GXGearCCSkyRate = 0.f;
static FAutoConsoleVariableRef CVarXGearCCSkyRate(TEXT("xgear.CCSkyRate"), GXGearCCSkyRate,
	TEXT("CC 空の流れの早回し（確かめ用）: xgear.CCSkyT で固定した時刻を、1 秒あたりこの秒だけ進める（0 = 進めない = 既定）。例 xgear.CCSkyT 0 + xgear.CCSkyRate 10 = 30 秒で朝から夜まで"));
static float GXGearCCSkyJump = 0.f;
static FAutoConsoleVariableRef CVarXGearCCSkyJump(TEXT("xgear.CCSkyJump"), GXGearCCSkyJump,
	TEXT("CC 空の流れの陰性対照（測る用）: 流れの時刻が 150 秒を越えた所で、露出をこの段だけ跳ばす（0 = 無し = 既定）= 滑らかさの計器が、わざと跳ばした版で落ちることを確かめる"));

static int32 GXGearCCSkyCloud = 1;
static FAutoConsoleVariableRef CVarXGearCCSkyCloud(TEXT("xgear.CCSkyCloud"), GXGearCCSkyCloud,
	TEXT("CC 空に貼る軽い雲（docs/80 §13.23・材 M_CC_SkyCloud）: 1 = 出す（既定・流れの中だけ = 朝は白い雲・夕焼けは金から橙の雲・昼と夜は量 0）/ 0 = 出さない。"
	     "立体の雲（VolumetricCloud・GPU +3.7 ms）と並べて比べる = xgear.CCSkyCloud 0 + xgear.CCKitAtmos 3。量と色 = xgear.LBParam SfCloud*"));

static int32 GXGearCCSkyHold = 0;
static FAutoConsoleVariableRef CVarXGearCCSkyHold(TEXT("xgear.CCSkyHold"), GXGearCCSkyHold,
	TEXT("CC 空の流れの測る口（重さの名指し用・既定 0）: ビットの和 = その部品への書き込みを止める。1 太陽の向き / 2 太陽の強さと色 / 4 空の光 / 8 霧 / 16 大気 / 32 露出 / 64 材の値（MPC）/ 128 軽い雲"));

namespace
{
	// 早回しの起点（xgear.CCSkyT か xgear.CCSkyRate が変わった時の、世界の時刻）
	float GLastT = -999.f, GLastRate = -999.f;
	double GRateT0 = 0.0;
	TWeakObjectPtr<const UWorld> GRateWorld;
}

bool XGearCCSkyFlow::On() { return GXGearCCSkyFlow != 0; }
float XGearCCSkyFlow::JumpEV() { return GXGearCCSkyJump; }
bool XGearCCSkyFlow::CloudOn() { return GXGearCCSkyCloud != 0; }
bool XGearCCSkyFlow::Held(int32 Bit) { return (GXGearCCSkyHold & Bit) != 0; }

float XGearCCSkyFlow::FixedT(const UWorld* W)
{
	if (GXGearCCSkyT < 0.f) { return -1.f; }
	const double Now = W ? W->GetTimeSeconds() : 0.0;
	if (GLastT != GXGearCCSkyT || GLastRate != GXGearCCSkyRate || GRateWorld.Get() != W)
	{
		GLastT = GXGearCCSkyT; GLastRate = GXGearCCSkyRate; GRateWorld = W; GRateT0 = Now;
	}
	return GXGearCCSkyT + FMath::Max(0.f, GXGearCCSkyRate) * float(FMath::Max(0.0, Now - GRateT0));
}

void XGearCCSkyFlow::Weights(float T, float OutW[4])
{
	const float TD = FMath::Max(1.f, XGearLookLB::P(TEXT("SfDayT"), DayT));
	const float TS = FMath::Max(TD + 1.f, XGearLookLB::P(TEXT("SfSunsetT"), SunsetT));
	const float TN = FMath::Max(TS + 1.f, XGearLookLB::P(TEXT("SfNightT"), NightT));
	OutW[0] = OutW[1] = OutW[2] = OutW[3] = 0.f;
	if (T <= 0.f) { OutW[0] = 1.f; }
	else if (T < TD) { const float U = T / TD; OutW[0] = 1.f - U; OutW[1] = U; }
	else if (T < TS) { const float U = (T - TD) / (TS - TD); OutW[1] = 1.f - U; OutW[2] = U; }
	else if (T < TN)
	{
		// 夕焼け → 夜: 始めをゆるく（強さを対数で混ぜると、夕焼けの直後の 15 秒が一番速く見えた = 実走 sky_lapse1 の 1 秒差 1.2〜1.7）。止めない = 始めの速さは 0.4 倍・終わりは 1 倍（2 回目の実速の測り = 始め半分・終わり 1.5 倍では終わりが 1.65）
		const float U0 = (T - TS) / (TN - TS);
		//   3 次の曲線 = 始めの速さ E0・終わりの速さ E1（直線の速さを 1 として）: U = E0·u + (3 − 2·E0 − E1)·u² + (E0 + E1 − 2)·u³
		const float E0 = FMath::Clamp(XGearLookLB::P(TEXT("SfNightEase0"), NightEase0), 0.1f, 1.5f), E1 = FMath::Clamp(XGearLookLB::P(TEXT("SfNightEase1"), NightEase1), 0.1f, 1.5f);
		const float U = E0 * U0 + (3.f - 2.f * E0 - E1) * U0 * U0 + (E0 + E1 - 2.f) * U0 * U0 * U0;
		OutW[2] = 1.f - U; OutW[3] = U;
	}
	else { OutW[3] = 1.f; }
}

FString XGearCCSkyFlow::Describe()
{
	return FString::Printf(TEXT("xgear.CCSkyFlow %d・xgear.CCSkyT %.1f・xgear.CCSkyRate %.2f・xgear.CCSkyJump %.2f・xgear.CCSkyCloud %d ｜ キー 朝 0・昼 %.0f・夕焼け %.0f・夜 %.0f 秒"),
	                       GXGearCCSkyFlow, GXGearCCSkyT, GXGearCCSkyRate, GXGearCCSkyJump, GXGearCCSkyCloud,
	                       XGearLookLB::P(TEXT("SfDayT"), DayT), XGearLookLB::P(TEXT("SfSunsetT"), SunsetT), XGearLookLB::P(TEXT("SfNightT"), NightT));
}

int32 XGearCCSkyFlow::CvarKey()
{
	return GetTypeHash(FString::Printf(TEXT("%d|%.3f|%.3f|%.3f|%d|%d"), GXGearCCSkyFlow, GXGearCCSkyT, GXGearCCSkyRate, GXGearCCSkyJump, GXGearCCSkyCloud, GXGearCCSkyHold));
}
