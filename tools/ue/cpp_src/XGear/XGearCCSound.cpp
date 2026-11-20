// XGearCCSound — CORE CONQUEST の仮の音。設計 = XGearCCSound.h の頭。
#include "XGearCCSound.h"
#include "XGearCCCfg.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Sound/SoundBase.h"
#include "HAL/IConsoleManager.h"

static int32 GXGearCCSoundTest = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundTest(TEXT("xgear.CCSoundTest"), GXGearCCSoundTest,
	TEXT("CC 段 6: 1 = 仮の音 33 を 0.8 秒ずつ順に鳴らして、鳴らした数と生成の最大振幅を [CC-SOUND] に書く（音が本当に出たかの試し）。既定 0"));
static int32 GXGearCCSoundLog = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundLog(TEXT("xgear.CCSoundLog"), GXGearCCSoundLog,
	TEXT("CC 段 6: 1 = 鳴らすたびに [CC-SOUND] の行を書く（既定 0 = 試合の終わりにまとめて）"));

namespace
{
	// 🔴 名前の表（EId と同じ並び）。Wave: 0 正弦 / 1 三角 / 2 やわらかい矩形 / 3 のこぎり。NoteSec > 0 = 3 音の並び（半音 N0〜N2）
	struct FRecipe
	{
		const TCHAR* Name; const TCHAR* Label; uint8 Cat; uint8 Wave;
		float F0, F1, Dur, Atk, Noise, Gain;
		int8 N0, N1, N2; float NoteSec;
	};
	const FRecipe GR[] = {
		{ TEXT("shot_assault"),  TEXT("主射撃（アサルト）"),       0, 3,  520.f,  260.f, 0.07f, 0.002f, 0.25f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("shot_defender"), TEXT("主射撃（ディフェンダー）"), 0, 2,  220.f,  140.f, 0.11f, 0.003f, 0.20f, 0.35f, 0, 0, 0, 0.f },
		{ TEXT("shot_support"),  TEXT("主射撃（サポート）"),       0, 0,  880.f,  660.f, 0.06f, 0.002f, 0.05f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("shot_operator"), TEXT("主射撃（オペレーター）"),   0, 1,  700.f, 1100.f, 0.08f, 0.002f, 0.10f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("shot_jammer"),   TEXT("主射撃（ジャマー）"),       0, 3,  400.f,  300.f, 0.06f, 0.002f, 0.40f, 0.28f, 0, 0, 0, 0.f },
		{ TEXT("hit_dealt"),     TEXT("当てた"),                   0, 0, 1400.f, 1500.f, 0.05f, 0.001f, 0.00f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("hit_taken"),     TEXT("当てられた"),               0, 2,  160.f,   90.f, 0.12f, 0.002f, 0.50f, 0.45f, 0, 0, 0, 0.f },
		{ TEXT("kill"),          TEXT("撃破"),                     1, 1,  660.f,  660.f, 0.30f, 0.003f, 0.00f, 0.40f, 0, 7, 12, 0.07f },
		{ TEXT("killed"),        TEXT("倒された"),                 1, 2,  330.f,  330.f, 0.60f, 0.003f, 0.10f, 0.40f, 0, -5, -12, 0.15f },
		{ TEXT("crystal_grow"),  TEXT("壁 / 天蓋 生える"),          0, 1,  300.f,  900.f, 0.35f, 0.020f, 0.15f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("crystal_break"), TEXT("壁 / 天蓋 割れる"),          0, 0, 2400.f, 1200.f, 0.25f, 0.001f, 0.70f, 0.40f, 0, 0, 0, 0.f },
		{ TEXT("beam_repair"),   TEXT("ビーム（リペア）"),          0, 0,  520.f,  780.f, 0.40f, 0.050f, 0.05f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("beam_stun"),     TEXT("ビーム（スタン）"),          0, 3,  180.f,  240.f, 0.40f, 0.020f, 0.20f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("stunned"),       TEXT("麻痺"),                     0, 2,   90.f,   70.f, 0.50f, 0.005f, 0.30f, 0.40f, 0, 0, 0, 0.f },
		{ TEXT("scan"),          TEXT("スキャン"),                 0, 0,  600.f, 2000.f, 0.50f, 0.020f, 0.00f, 0.25f, 0, 0, 0, 0.f },
		{ TEXT("drone"),         TEXT("ドローン"),                 0, 3,  140.f,  180.f, 0.45f, 0.030f, 0.10f, 0.28f, 0, 0, 0, 0.f },
		{ TEXT("decoy_out"),     TEXT("分身 出る"),                0, 1,  500.f,  350.f, 0.20f, 0.010f, 0.30f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("decoy_pop"),     TEXT("分身 割れる"),              0, 0, 1800.f,  900.f, 0.12f, 0.001f, 0.60f, 0.35f, 0, 0, 0, 0.f },
		{ TEXT("sealed"),        TEXT("封印"),                     0, 2,  250.f,  250.f, 0.35f, 0.003f, 0.10f, 0.35f, 0, -1, -1, 0.12f },
		{ TEXT("rush"),          TEXT("突進"),                     0, 3,  120.f,   60.f, 0.30f, 0.010f, 0.60f, 0.40f, 0, 0, 0, 0.f },
		{ TEXT("impact"),        TEXT("衝撃"),                     0, 2,   80.f,   40.f, 0.35f, 0.002f, 0.50f, 0.55f, 0, 0, 0, 0.f },
		{ TEXT("ray_warn"),      TEXT("レイ 前触れ"),              0, 0,  300.f, 1200.f, 1.50f, 1.200f, 0.05f, 0.30f, 0, 0, 0, 0.f },
		{ TEXT("ray_land"),      TEXT("レイ 着弾"),                0, 2,   60.f,   30.f, 0.60f, 0.002f, 0.70f, 0.60f, 0, 0, 0, 0.f },
		{ TEXT("boost"),         TEXT("ブースト"),                 0, 3,   90.f,  160.f, 0.35f, 0.020f, 0.50f, 0.28f, 0, 0, 0, 0.f },
		{ TEXT("cap_tick"),      TEXT("制圧 進む"),                1, 0,  880.f,  880.f, 0.05f, 0.002f, 0.00f, 0.22f, 0, 0, 0, 0.f },
		{ TEXT("cap_taken"),     TEXT("制圧 取った"),              1, 1,  523.f,  523.f, 0.40f, 0.003f, 0.00f, 0.40f, 0, 4, 7, 0.09f },
		{ TEXT("cap_lost"),      TEXT("制圧 取られた"),            1, 1,  523.f,  523.f, 0.40f, 0.003f, 0.00f, 0.40f, 7, 4, 0, 0.09f },
		{ TEXT("endgame_warn"),  TEXT("終盤の予告"),               1, 2,  440.f,  440.f, 0.70f, 0.003f, 0.00f, 0.35f, 0, 0, 0, 0.20f },
		{ TEXT("bridge"),        TEXT("橋"),                       1, 3,   70.f,   35.f, 1.20f, 0.050f, 0.60f, 0.50f, 0, 0, 0, 0.f },
		{ TEXT("countdown"),     TEXT("秒読み"),                   1, 0,  660.f,  660.f, 0.12f, 0.002f, 0.00f, 0.35f, 0, 0, 0, 0.f },
		{ TEXT("win"),           TEXT("勝ち"),                     1, 1,  523.f,  523.f, 0.80f, 0.003f, 0.00f, 0.45f, 0, 4, 7, 0.14f },
		{ TEXT("lose"),          TEXT("負け"),                     1, 1,  392.f,  392.f, 0.90f, 0.003f, 0.00f, 0.45f, 0, -3, -7, 0.20f },
		{ TEXT("confirm"),       TEXT("画面の決定"),               0, 0,  990.f, 1320.f, 0.07f, 0.002f, 0.00f, 0.30f, 0, 0, 0, 0.f },
	};
	static_assert(UE_ARRAY_COUNT(GR) == int32(XGearCCSound::EId::Count), "名前の表と EId の数が違う");

	TWeakObjectPtr<UXGearCCSfxSynth> GSink;
	int32 GCount[int32(XGearCCSound::EId::Count)] = {};
	int32 GAsset = 0, GNoSink = 0, GOtherShots = 0;
	bool GSlotChecked[int32(XGearCCSound::EId::Count)] = {};
	TWeakObjectPtr<USoundBase> GSlot[int32(XGearCCSound::EId::Count)];

	USoundBase* SlotAsset(int32 i)
	{
		if (!GSlotChecked[i])
		{
			GSlotChecked[i] = true;
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC/%s"), GR[i].Name);
			if (FPackageName::DoesPackageExist(Pkg))
			{
				GSlot[i] = LoadObject<USoundBase>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GR[i].Name));
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 差し替え %s → %s（%s）"), GR[i].Name, *Pkg, GSlot[i].IsValid() ? TEXT("読めた") : TEXT("🔴 読めない = 合成で鳴らす"));
			}
		}
		return GSlot[i].Get();
	}
}

const TCHAR* XGearCCSound::Name(EId Id) { return GR[FMath::Clamp(int32(Id), 0, int32(EId::Count) - 1)].Name; }
const TCHAR* XGearCCSound::Label(EId Id) { return GR[FMath::Clamp(int32(Id), 0, int32(EId::Count) - 1)].Label; }
int32 XGearCCSound::Category(EId Id) { return GR[FMath::Clamp(int32(Id), 0, int32(EId::Count) - 1)].Cat; }
void XGearCCSound::SetSink(UXGearCCSfxSynth* S) { GSink = S; }
bool XGearCCSound::TestOn() { return GXGearCCSoundTest != 0; }
void XGearCCSound::NoteOtherShot() { ++GOtherShots; }
bool XGearCCSound::LogOn() { return GXGearCCSoundLog != 0; }

void XGearCCSound::Play(EId Id, float Gain)
{
	const int32 i = int32(Id);
	if (i < 0 || i >= int32(EId::Count)) { return; }
	++GCount[i];
	const float Vol = Gain * XGearCCCfg::Volume(GR[i].Cat);
	if (GXGearCCSoundLog != 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s（%s）音量 %.2f"), GR[i].Name, GR[i].Label, Vol); }
	UXGearCCSfxSynth* S = GSink.Get();
	if (USoundBase* Snd = SlotAsset(i))
	{
		if (S && S->GetWorld()) { UGameplayStatics::PlaySound2D(S->GetWorld(), Snd, Vol); ++GAsset; return; }
	}
	if (S) { S->Trigger(uint8(i), Vol); }
	else { ++GNoSink; }
}

void XGearCCSound::LogCounts(const TCHAR* Why)
{
	int32 Tot = 0, Kinds = 0, Gen = 0;
	FString Rows, Peaks;
	UXGearCCSfxSynth* S = GSink.Get();
	for (int32 i = 0; i < int32(EId::Count); ++i)
	{
		Tot += GCount[i];
		if (GCount[i] > 0) { ++Kinds; Rows += FString::Printf(TEXT(" %s=%d"), GR[i].Name, GCount[i]); }
		const float Pk = S ? S->PeakOf(uint8(i)) : 0.f;
		if (Pk > 0.001f) { ++Gen; }
		if (GCount[i] > 0) { Peaks += FString::Printf(TEXT(" %s=%.3f"), GR[i].Name, Pk); }
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 鳴らした 合計 %d（種類 %d / %d）・波形を生成した種類 %d・差し替えで鳴らした %d・受け口なし %d・他の機体の弾（鳴らさない）%d ｜%s"),
	       Why, Tot, Kinds, int32(EId::Count), Gen, GAsset, GNoSink, GOtherShots, *Rows);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 生成の最大振幅（声ごと・音量込み）｜%s"), Why, *Peaks);
}

// ════ 合成 ════
UXGearCCSfxSynth::UXGearCCSfxSynth(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	NumChannels = 1;
	PrimaryComponentTick.bCanEverTick = false;
	bAutoActivate = false;
	for (int32 i = 0; i < 64; ++i) { Peak[i].store(0.f); }
}

bool UXGearCCSfxSynth::Init(int32& SampleRate)
{
	NumChannels = 1;
	SR = SampleRate > 0 ? SampleRate : 48000;
	return true;
}

void UXGearCCSfxSynth::Trigger(uint8 Id, float Gain)
{
	FReq R;
	R.Id = Id;
	R.Gain = Gain;
	Pending.Enqueue(R);
}

int32 UXGearCCSfxSynth::OnGenerateAudio(float* OutAudio, int32 NumSamples)
{
	FReq R;
	while (Pending.Dequeue(R))
	{
		if (R.Id >= UE_ARRAY_COUNT(GR)) { continue; }
		int32 Slot = 0;
		double Oldest = -1.0;
		for (int32 v = 0; v < UE_ARRAY_COUNT(Voices); ++v)
		{
			if (Voices[v].Id < 0) { Slot = v; Oldest = -2.0; break; }
			if (Voices[v].T > Oldest) { Oldest = Voices[v].T; Slot = v; }   // 空きが無ければ一番古い声を奪う
		}
		FVoice& V = Voices[Slot];
		V.Id = R.Id;
		V.Gain = R.Gain;
		V.T = 0.0;
		V.OscPh = 0.0;
		V.Lp = 0.f;
		V.Rng = 22222u + uint32(R.Id) * 7919u + uint32(Slot) * 104729u;
	}
	for (int32 n = 0; n < NumSamples; ++n) { OutAudio[n] = 0.f; }
	const double Dt = 1.0 / double(SR);
	for (FVoice& V : Voices)
	{
		if (V.Id < 0) { continue; }
		const FRecipe& Rc = GR[V.Id];
		float PeakV = 0.f;
		for (int32 n = 0; n < NumSamples; ++n)
		{
			const double t = V.T;
			if (t >= Rc.Dur) { V.Id = -1; break; }
			double F, Env;
			if (Rc.NoteSec > 0.f)
			{
				const int32 Ni = FMath::Min(int32(t / Rc.NoteSec), 2);
				const int8 Ns[3] = { Rc.N0, Rc.N1, Rc.N2 };
				F = Rc.F0 * FMath::Pow(2.0, double(Ns[Ni]) / 12.0);
				const double Tn = t - double(Ni) * Rc.NoteSec;
				const double Span = (Ni < 2) ? double(Rc.NoteSec) : FMath::Max(0.05, double(Rc.Dur) - 2.0 * Rc.NoteSec);
				Env = FMath::Min(1.0, Tn / 0.004) * FMath::Exp(-4.0 * Tn / Span);
			}
			else
			{
				F = Rc.F0 * FMath::Pow(double(Rc.F1) / double(Rc.F0), t / Rc.Dur);
				Env = (t < Rc.Atk) ? t / Rc.Atk : FMath::Exp(-4.0 * (t - Rc.Atk) / FMath::Max(0.01, double(Rc.Dur - Rc.Atk)));
			}
			V.OscPh += F * Dt;
			V.OscPh -= FMath::FloorToDouble(V.OscPh);
			const float Ph = float(V.OscPh);
			float Osc;
			switch (Rc.Wave)
			{
			case 1: Osc = 1.f - 4.f * FMath::Abs(Ph - 0.5f); break;
			case 2: Osc = 0.8f * FMath::Tanh(3.f * FMath::Sin(2.f * PI * Ph)); break;
			case 3: Osc = 2.f * Ph - 1.f; break;
			default: Osc = FMath::Sin(2.f * PI * Ph); break;
			}
			V.Rng ^= V.Rng << 13; V.Rng ^= V.Rng >> 17; V.Rng ^= V.Rng << 5;
			const float Nz = float(V.Rng) / 4294967295.f * 2.f - 1.f;
			V.Lp += 0.25f * (Nz - V.Lp);
			const float Smp = V.Gain * Rc.Gain * float(Env) * ((1.f - Rc.Noise) * Osc + Rc.Noise * 2.f * V.Lp);
			OutAudio[n] += Smp;
			PeakV = FMath::Max(PeakV, FMath::Abs(Smp));
			V.T += Dt;
		}
		const int32 Pi = Rc.Name ? int32(&Rc - GR) : 0;
		if (Pi >= 0 && Pi < 64 && PeakV > Peak[Pi].load()) { Peak[Pi].store(PeakV); }   // 書くのはオーディオスレッドだけ
	}
	for (int32 n = 0; n < NumSamples; ++n) { OutAudio[n] = FMath::Tanh(OutAudio[n]); }   // 重なっても割れない
	return NumSamples;
}
