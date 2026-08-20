// XGearAudio.cpp — v26 音の第1段（docs/29 §4 / 裁定 S1〜S3）
#include "XGearAudio.h"

#include "HAL/IConsoleManager.h"
#include "XGearTuning.h"

using namespace XGearTuning;

// ---- CVar（本プロジェクトの流儀 = FAutoConsoleVariableRef）----------------------------
int32 GXGearAudio = 1;
static FAutoConsoleVariableRef CVarXGearAudio(
	TEXT("xgear.Audio"), GXGearAudio,
	TEXT("v26 音のマスタースイッチ（1=ON 既定 / 0=完全に鳴らさない）"), ECVF_Default);

float GXGearAudioGain = 1.f;
static FAutoConsoleVariableRef CVarXGearAudioGain(
	TEXT("xgear.AudioGain"), GXGearAudioGain,
	TEXT("v26 音量の一括倍率（既定 1.0）"), ECVF_Default);

// 🔴 陰性対照（docs/13 §12.1 ①）。**リグ専用・既定 0**。
//    1 にすると「消灯中でも鳴らす / 予告中でも鳴らす」= 検証が 🔴 を出せることを証明する。
//    ⚠ 死んだ cvar を足さない規約に従い、これは `xgear_audio_check.py` が実際に使う。
int32 GXGearAudioForceLeak = 0;
static FAutoConsoleVariableRef CVarXGearAudioForceLeak(
	TEXT("xgear.AudioForceLeak"), GXGearAudioForceLeak,
	TEXT("v26 陰性対照: 1 = 消灯・予告の抑止を無効化して漏らす（検証が落ちることの証明用）"),
	ECVF_Cheat);

namespace XGearAudio
{
FXGearAudioStats& Stats()
{
	static FXGearAudioStats S;
	return S;
}

void NotePulseActive(bool bOn)
{
	static int32 Active = 0;
	Active = FMath::Max(0, Active + (bOn ? 1 : -1));
	Stats().MaxConcurrentPulse = FMath::Max(Stats().MaxConcurrentPulse, Active);
}

bool Gate(EXGearSfx Kind, bool bSelfEmittedWhileStealth, bool bWindupSilence)
{
	if (!GXGearAudio)
	{
		return false;
	}
	FXGearAudioStats& S = Stats();
	const bool bLeak = (GXGearAudioForceLeak != 0);
	const bool bStealth = bSelfEmittedWhileStealth;

	// 🔴 消灯（A-1）: **自機が消えているのに、自機の音で位置が割れたら取引が壊れる**（§7）。
	//    ⚠ これは「**自機が出す音**」の話。Guardian → 自分への脈動は消灯中も鳴り続ける
	//      （§4a）。**主体が違うので §4a と §7 は矛盾していない**（docs/29 §7 注記）。
	if (bStealth && !bLeak)
	{
		++S.SuppressedByStealth;
		return false;
	}
	// 🔴 予告の静寂: windup 中は**音を止めることが予告そのもの**（§4c の核）。
	if (bWindupSilence && !bLeak)
	{
		++S.SuppressedByWindup;
		return false;
	}
	++S.Emitted[(int32)Kind];
	if (bStealth)
	{
		++S.EmittedWhileStealth;
	}
	if (bWindupSilence)
	{
		++S.EmittedWhileWindup;
	}
	return true;
}

float LevelFromDistance(float DistM, float AggroRM, float AttackRM)
{
	// docs/29 §4a: **線形**（「あと何秒で届くか」が音量で読めるべき）。
	// AttackRM 以内は 1.0 で飽和、AggroRM 以遠は 0。
	if (AggroRM <= AttackRM)
	{
		return DistM <= AttackRM ? 1.f : 0.f;
	}
	const float T = (AggroRM - DistM) / (AggroRM - AttackRM);
	return FMath::Clamp(T, 0.f, 1.f);
}

void LogVerification(float SessionSec)
{
	const FXGearAudioStats& S = Stats();
	const int32 Pulse = S.Emitted[(int32)EXGearSfx::GuardianPulse];
	const int32 Step = S.Emitted[(int32)EXGearSfx::GuardianStep];

	UE_LOG(LogTemp, Warning, TEXT("===== [AUDIO] v26 検証（docs/29 §7）t=%.0fs ====="), SessionSec);
	UE_LOG(LogTemp, Warning,
	       TEXT("[AUDIO] 発音 脈動=%d 足音=%d / 抑止 消灯=%d 予告=%d"),
	       Pulse, Step, S.SuppressedByStealth, S.SuppressedByWindup);
	// 🔴 「0 件」を主張する検査は、**分母（抑止した回数）も一緒に出す**。
	//    抑止 0・発音 0 は「守れた」ではなく「一度も出番が無かった」であって意味が違う。
	UE_LOG(LogTemp, Warning,
	       TEXT("[AUDIO] 消灯中の発音 %d 件（抑止 %d 件）%s"),
	       S.EmittedWhileStealth, S.SuppressedByStealth,
	       S.EmittedWhileStealth == 0
	           ? (S.SuppressedByStealth > 0 ? TEXT("✅ 守れた（抑止の実績あり）")
	                                        : TEXT("— 判定不能: 消灯の出番が無かった"))
	           : TEXT("🔴 A-1 の取引が壊れている"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[AUDIO] 予告(windup)中の発音 %d 件（抑止 %d 件）%s"),
	       S.EmittedWhileWindup, S.SuppressedByWindup,
	       S.EmittedWhileWindup == 0
	           ? (S.SuppressedByWindup > 0 ? TEXT("✅ 静寂が成立")
	                                       : TEXT("— 判定不能: 振りかぶりが無かった"))
	           : TEXT("🔴 静寂の予告が破れている"));
	UE_LOG(LogTemp, Warning,
	       TEXT("[AUDIO] 同時に脈動した Guardian の最大数 %d %s"),
	       S.MaxConcurrentPulse,
	       S.MaxConcurrentPulse <= 1 ? TEXT("✅ Target 限定（≤1）")
	                                 : TEXT("🔴 複数が同時に鳴っている = 情報にならない"));
	// 距離減衰の**形**を出す（docs/29 §7「減衰しているではなく形を見る」）
	FString Curve;
	for (int32 D = 0; D <= 50; D += 5)
	{
		Curve += FString::Printf(TEXT("%d:%.2f "), D,
		                         LevelFromDistance((float)D, WardenAggroRangeM, WardenAttackRangeM));
	}
	UE_LOG(LogTemp, Warning, TEXT("[AUDIO] 距離[m]:音量 %s（線形 = 等間隔で等差）"), *Curve);
	UE_LOG(LogTemp, Warning, TEXT("===== [AUDIO] END ====="));
}
}   // namespace XGearAudio

// =====================================================================================
// UXGearPulseSynth — 波形素材ゼロの手続き型音源
// =====================================================================================
UXGearPulseSynth::UXGearPulseSynth(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	NumChannels = 1;                 // モノ = 定位はアッテネーションに任せる（§4a 弱い定位）
	PrimaryComponentTick.bCanEverTick = false;
	bAutoActivate = false;
}

bool UXGearPulseSynth::Init(int32& SampleRate)
{
	NumChannels = 1;
	SR = SampleRate > 0 ? SampleRate : 48000;
	return true;
}

void UXGearPulseSynth::SetPulse(float InLevel, float InPulseHz, float InToneHz,
                                bool bInLocked, bool bInSilent)
{
	Level.store(FMath::Clamp(InLevel, 0.f, 1.f), std::memory_order_relaxed);
	PulseHz.store(FMath::Clamp(InPulseHz, 0.05f, 12.f), std::memory_order_relaxed);
	ToneHz.store(FMath::Clamp(InToneHz, 20.f, 400.f), std::memory_order_relaxed);
	bLocked.store(bInLocked, std::memory_order_relaxed);
	bSilent.store(bInSilent, std::memory_order_relaxed);
}

void UXGearPulseSynth::TriggerThump(float InLevel, float InToneHz)
{
	ThumpTone.store(FMath::Clamp(InToneHz, 20.f, 200.f), std::memory_order_relaxed);
	ThumpLevel.store(FMath::Clamp(InLevel, 0.f, 1.f), std::memory_order_relaxed);
}

int32 UXGearPulseSynth::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	const float Gain = FMath::Clamp(GXGearAudioGain, 0.f, 4.f);
	const float TgtLevel = bSilent.load(std::memory_order_relaxed)
	                           ? 0.f
	                           : Level.load(std::memory_order_relaxed);
	const float Ph = PulseHz.load(std::memory_order_relaxed);
	const float Tone = ToneHz.load(std::memory_order_relaxed);
	const bool bLock = bLocked.load(std::memory_order_relaxed);

	// 一発もの（足音）の取り出し
	const float NewThump = ThumpLevel.exchange(0.f, std::memory_order_relaxed);
	if (NewThump > 0.f)
	{
		ThumpEnv = NewThump;
		ThumpPhase = 0.0;
		ThumpF = ThumpTone.load(std::memory_order_relaxed);
	}

	const double dt = 1.0 / (double)SR;
	// 音量の急変を避ける（100ms 程度で追従）
	const float SmoothA = 1.f - FMath::Exp(-(float)(NumSamples * dt) / 0.10f);

	for (int32 i = 0; i < NumSamples; ++i)
	{
		Smoothed += (TgtLevel - Smoothed) * SmoothA / FMath::Max(1, NumSamples);

		// ---- 脈動 ----
		float S = 0.f;
		if (Smoothed > 1e-4f)
		{
			if (bLock)
			{
				// 凝視 = **一定の高さに張り付く**（脈動をやめて持続音になる / §4c）
				Env = 1.f;
			}
			else
			{
				PulsePhase += Ph * dt;
				if (PulsePhase >= 1.0)
				{
					PulsePhase -= 1.0;
					Env = 1.f;                    // 打点
				}
				Env *= FMath::Exp(-(float)dt * 6.0f);   // 減衰（機械の駆動音らしい短さ）
			}
			Phase += (double)Tone * dt;
			if (Phase >= 1.0)
			{
				Phase -= 1.0;
			}
			// 基音 + 2 倍音（金属質の芯。心音にしないための倍音 = §4a）
			const float Fund = FMath::Sin((float)(2.0 * PI * Phase));
			const float Harm = 0.25f * FMath::Sin((float)(4.0 * PI * Phase));
			S = (Fund + Harm) * Env * Smoothed;
		}

		// ---- 足音（一発）----
		if (ThumpEnv > 1e-4f)
		{
			ThumpPhase += (double)ThumpF * dt;
			if (ThumpPhase >= 1.0)
			{
				ThumpPhase -= 1.0;
			}
			S += FMath::Sin((float)(2.0 * PI * ThumpPhase)) * ThumpEnv;
			ThumpEnv *= FMath::Exp(-(float)dt * 9.0f);
		}

		// 低域主体にする 1 次ローパス（docs/29 §2b「地面越しの低域」）
		Lp += (S - Lp) * 0.35f;
		OutAudio[i] = FMath::Clamp(Lp * 0.55f * Gain, -1.f, 1.f);
	}
	return NumSamples;
}
