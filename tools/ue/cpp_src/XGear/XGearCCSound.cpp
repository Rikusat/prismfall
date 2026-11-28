// XGearCCSound — CORE CONQUEST の音。設計 = XGearCCSound.h の頭・報告 = tools/look/beta/REPORT_beta_sfx.md。
#include "XGearCCSound.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "XGearCCMovement.h"
#include "XGearCCGameState.h"
#include "XGearCCSkyFlow.h"
#include "XGearCCFlow.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "HAL/FileManager.h"
#include "Misc/DateTime.h"
#include "Sound/SoundBase.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundConcurrency.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundMix.h"
#include "Components/AudioComponent.h"
#include "AudioMixerBlueprintLibrary.h"
#include "AudioDeviceManager.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Math/RandomStream.h"
#include "InputCoreTypes.h"

static int32 GXGearCCSoundTest = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundTest(TEXT("xgear.CCSoundTest"), GXGearCCSoundTest,
	TEXT("CC: 1 = 名前の表を 0.8 秒ずつ順に鳴らして、鳴らした数と生成の最大振幅を [CC-SOUND] に書く（音が本当に出たかの試し・口 xgear.CCSfxSet の音で）。既定 0"));
static int32 GXGearCCSoundLog = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundLog(TEXT("xgear.CCSoundLog"), GXGearCCSoundLog,
	TEXT("CC: 1 = 鳴らすたびに [CC-SOUND-EV] の行を書く（時刻・名前・音量・ピッチ・距離 = 試合の重なりを混ぜ直す材料）。既定 0 = 試合の終わりにまとめて"));
static int32 GXGearCCSfxSet = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxSet(TEXT("xgear.CCSfxSet"), GXGearCCSfxSet,
	TEXT("β 音の作り直し（Ric 2026-11-28）: 1 = 新しい音（Lumina SFX の WAV・既定）/ 0 = 前の音（段 6 の合成 33 個・前の版と同じ鳴り方）"));
static int32 GXGearCCSfxPan = 0;
static FAutoConsoleVariableRef CVarXGearCCSfxPan(TEXT("xgear.CCSfxPan"), GXGearCCSfxPan,
	TEXT("β 音: 1 = 位置のある音を左右に振る（試し）/ 0 = 振らない（既定 = docs/29 S1「音で位置を特定させない」・距離で小さくするだけ）"));
static int32 GXGearCCSfxMaxVoices = 24;
static FAutoConsoleVariableRef CVarXGearCCSfxMaxVoices(TEXT("xgear.CCSfxMaxVoices"), GXGearCCSfxMaxVoices,
	TEXT("β 音: 同時に鳴らす数の上限（越えたら いつもの音〔大事さ 3 以上〕を落とす・大事な音は落とさない）。既定 24"));
static int32 GXGearCCSfxAmb = 1;
static FAutoConsoleVariableRef CVarXGearCCSfxAmb(TEXT("xgear.CCSfxAmb"), GXGearCCSfxAmb,
	TEXT("β 音: 1 = 環境（朝・昼・夕焼け・夜のループ）と灯のループを鳴らす（既定）/ 0 = 鳴らさない"));
static float GXGearCCSfxGain = 1.f;
static FAutoConsoleVariableRef CVarXGearCCSfxGain(TEXT("xgear.CCSfxGain"), GXGearCCSfxGain,
	TEXT("β 音: 新しい音の全体の倍率（既定 1.0・前の音には掛からない）"));
static int32 GXGearCCSfxRec = 0;
static FAutoConsoleVariableRef CVarXGearCCSfxRec(TEXT("xgear.CCSfxRec"), GXGearCCSfxRec,
	TEXT("β 音の確かめ: N > 0 = 試合が始まったら出口の音を N 秒録る（Saved/XGearAuto/sfx_rec_<時刻>.wav・試合が終わったら 3 秒後に止める）。既定 0"));
static int32 GXGearCCSoundAB = 0;
static FAutoConsoleVariableRef CVarXGearCCSoundAB(TEXT("xgear.CCSoundAB"), GXGearCCSoundAB,
	TEXT("β 音の聴き比べ: 1 = 聴く順に 前の音 → 新しい音 を続けて全部 / 2 = 1 組ずつ（PageDown 次・PageUp 前・End もう一度・Home 最初）/ 0 = 切（既定）。間は試合の音を止める"));
static int32 GXGearCCSfxABSec = 0;
static FAutoConsoleVariableRef CVarXGearCCSfxABSec(TEXT("xgear.CCSfxABSec"), GXGearCCSfxABSec,
	TEXT("β 音の重さの確かめ: N > 0 = 試合の時計で N 秒ごとに xgear.CCSfxSet を 前 ↔ 新 と入れ替える（同じランの A-B-A・[CC-SOUND-PERF] に入れ替えた時刻）。既定 0"));
static float GXGearCCSfxImpFloor = 0.8f;   // 第 4 ラウンドの批評 A（遠い奥の手が自機の技より +0.5〜+1.7 LU しか残らない）で 0.7 → 0.8 /   // 第 2 ラウンドの批評 A（遠い奥の手が単独でも埋もれた = 音量 0.31〜0.32）で 0.4 → 0.5・第 3 ラウンドの批評 A（遠いレイがいつもの音より −2.5 LU）で 0.7
static FAutoConsoleVariableRef CVarXGearCCSfxImpFloor(TEXT("xgear.CCSfxImpFloor"), GXGearCCSfxImpFloor,
	TEXT("β 音（第 1 ラウンドの批評 A の指摘）: 大事な音（敵の奥の手ほか）の距離の掛けの下限 = 遠 m の内ならこの値より小さくしない（0 = 下限なし = 前の作り）。既定 0.8（第 2 ラウンドで 0.4 → 0.5・第 3 ラウンドで 0.7・第 4 ラウンドで 0.8）"));
static float GXGearCCSfxHitMerge = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCSfxHitMerge(TEXT("xgear.CCSfxHitMerge"), GXGearCCSfxHitMerge,
	TEXT("β 音（敵対役・批評 A の指摘 = 同じ原因の音を 2 つ鳴らさない）: 近い敵の奥の手（位置のある大事な音・距離の掛け ≥ 0.9）が鳴ってから この秒の間は、自分の被弾の音を鳴らさない（奥の手の音が当たったことを言う）。0 = 切（前の作り）。既定 0.5"));
static float GXGearCCSfxBoostGap = 1.2f;
static FAutoConsoleVariableRef CVarXGearCCSfxBoostGap(TEXT("xgear.CCSfxBoostGap"), GXGearCCSfxBoostGap,
	TEXT("β 音（敵対役の指摘 = ブーストが 0.61 秒ごとに 28 回）: ブーストの音を鳴らしてから この秒の間は、もう一度鳴らさない。0 = 前の作り（0.5 秒の止まりのたび）。既定 1.2"));
static float GXGearCCSfxCapTickRise = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCSfxCapTickRise(TEXT("xgear.CCSfxCapTickRise"), GXGearCCSfxCapTickRise,
	TEXT("β 音（敵対役の指摘 = 10% ごとに同じ高さ = 進みが耳で読めない）: 制圧の刻みを 10% ごとに この半音ずつ上げる（100% で 9 段）。0 = 同じ高さ（前の作り）。既定 0.5"));
float XGearCCSound::CapTickRise() { return GXGearCCSfxCapTickRise; }
float XGearCCSound::BoostGap() { return GXGearCCSfxBoostGap; }
static float GXGearCCSfxDuck = 0.4f;
static FAutoConsoleVariableRef CVarXGearCCSfxDuck(TEXT("xgear.CCSfxDuck"), GXGearCCSfxDuck,
	TEXT("β 音（C7 = 大事な音が埋もれない）: 大事な音（自分の被弾・敵の奥の手・倒された・拠点を取られた）が鳴った間、ほか全部の組をこの倍率に（1 = 下げない = 前の作り）。既定 0.4"));
static float GXGearCCSfxDuckSec = 0.5f;
static FAutoConsoleVariableRef CVarXGearCCSfxDuckSec(TEXT("xgear.CCSfxDuckSec"), GXGearCCSfxDuckSec,
	TEXT("β 音: 下げる長さ 秒（大事な音が鳴った瞬間から・戻りは 0.25 秒）。既定 0.5"));
static float GXGearCCSfxDuckMin = 0.4f;
static FAutoConsoleVariableRef CVarXGearCCSfxDuckMin(TEXT("xgear.CCSfxDuckMin"), GXGearCCSfxDuckMin,
	TEXT("β 音: 遠い大事な音では下げない = 鳴らす大きさ（距離の掛け込み）÷ 設定の音量 がこれより小さい時は下げない。既定 0.4"));
static FString GXGearCCSfxP;
static FAutoConsoleVariableRef CVarXGearCCSfxP(TEXT("xgear.CCSfxP"), GXGearCCSfxP,
	TEXT("β 音の上書き（ビルドなしで合わせ直す・VFX ができた後の「音と見た目を合わせる回」用）: \"名前.head=0.05,名前.vol=0.8,名前.near=8,名前.far=60\"（head 秒 = 出来事から鳴らし始めるまで）"));

namespace
{
	// ════ 前の音 = 段 6 の仮の音（コードの合成）。🔴 名前の表（XGearCCSoundGen.h の前の 33 個）と同じ並び = 変えない ════
	// Wave: 0 正弦 / 1 三角 / 2 やわらかい矩形 / 3 のこぎり。NoteSec > 0 = 3 音の並び（半音 N0〜N2）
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
	static_assert(UE_ARRAY_COUNT(GR) == XGearCCSound::OldCount, "前の合成の表と名前の表の前の数が違う");

	// ════ 名前の表（生成物 XGearCCSoundGen.h）════
	struct FSnd
	{
		const TCHAR* Name; const TCHAR* Label; uint8 Cat; uint8 Pri; uint8 bLoop;
		float HeadSec, NearM, FarM, PitchPct, VolDb; uint8 MaxConc; float LenSec; int16 OldIdx; float OldGain;
		uint8 bImp;   // 大事な音（基準 C7 の 9 つ = 設計の根の important）= 下げない組・ダッキングを掛ける側・距離の下限。🔴 大事さ Pri は声の数と聴く順だけ
	};
	const FSnd GT[] = {
#define XGEAR_CC_SND_ROW(E, N, L, C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im) { TEXT(N), TEXT(L), C, P, Lp, H, Nm, Fm, Pp, Vd, Mc, Ls, Oi, Og, Im },
		XGEAR_CC_SOUND_LIST(XGEAR_CC_SND_ROW)
#undef XGEAR_CC_SND_ROW
	};
	constexpr int32 NSnd = int32(XGearCCSound::EId::Count);
	static_assert(UE_ARRAY_COUNT(GT) == NSnd, "名前の表と列挙の数が違う");
	const XGearCCSound::EId GListen[] = {
#define XGEAR_CC_SND_LISTEN(E) XGearCCSound::EId::E,
		XGEAR_CC_SOUND_LISTEN(XGEAR_CC_SND_LISTEN)
#undef XGEAR_CC_SND_LISTEN
	};

	TWeakObjectPtr<UXGearCCSfxSynth> GSink;
	TWeakObjectPtr<AXGearCCPawn> GMe;
	int32 GCount[NSnd] = {};
	int32 GCountAsset[NSnd] = {};
	int32 GCountOld[XGearCCSound::OldCount] = {};
	int32 GDucks = 0;
	int32 GNoSink = 0, GOtherShots = 0, GServer = 0, GMissingPlays = 0, GDropped = 0, GCulled = 0, GDelayed = 0, GABMuted = 0, GOldNone = 0, GMaxVoices = 0, GLoopStarts = 0;
	double GLastPlay[NSnd];
	double GLastOwn[NSnd];
	bool bGInit = false;
	FRandomStream GRng(0x5F3759DF);   // 🔴 試合の乱数（FMath::Rand）と別 = 同じ種の試合の一致を崩さない
	struct FDelayed { int32 Id; float Gain; bool bPos; FVector Pos; float StartSec; double Due; float PitchMul = 1.f; };
	TArray<FDelayed> GDelayedQ;
	struct FActive { int32 Id; double End; uint8 Pri; };
	TArray<FActive> GActive;
	float GLoopCur[NSnd] = {};
	float GLoopWant[NSnd] = {};
	double GDuckUntil = -1.0;
	// 上書き（xgear.CCSfxP）
	FString GPKey;
	TMap<FString, float> GP;
	// 録音
	int32 GRecState = 0;   // 0 = まだ / 1 = 録っている / 2 = 済み
	double GRecStart = 0.0, GRecStopAt = -1.0;
	// 聴き比べ
	int32 GABIdx = -1, GABPhase = 0, GABMode = 0;
	double GABNext = 0.0;

	void InitOnce()
	{
		if (bGInit) { return; }
		bGInit = true;
		for (int32 i = 0; i < NSnd; ++i) { GLastPlay[i] = -99.0; GLastOwn[i] = -99.0; }
		int32 Bad = 0;
		for (int32 i = 0; i < XGearCCSound::OldCount; ++i) { if (FCString::Strcmp(GR[i].Name, GT[i].Name) != 0) { ++Bad; } }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 名前の表 %d 個（前の 33 個の並びの食い違い %d %s）・聴く順 %d 個"), NSnd, Bad, Bad == 0 ? TEXT("✅") : TEXT("🔴"), int32(UE_ARRAY_COUNT(GListen)));
	}

	void ParseP()
	{
		if (GXGearCCSfxP == GPKey) { return; }
		GPKey = GXGearCCSfxP;
		GP.Reset();
		TArray<FString> Parts;
		GXGearCCSfxP.ParseIntoArray(Parts, TEXT(","), true);
		for (const FString& Pt : Parts)
		{
			FString K, V;
			if (Pt.Split(TEXT("="), &K, &V)) { GP.Add(K.TrimStartAndEnd().ToLower(), FCString::Atof(*V)); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 上書き xgear.CCSfxP = \"%s\"（%d 個）"), *GPKey, GP.Num());
	}
	float PV(int32 i, const TCHAR* Field, float Def)
	{
		if (GP.Num() == 0) { return Def; }
		const float* V = GP.Find(FString::Printf(TEXT("%s.%s"), GT[i].Name, Field));
		return V ? *V : Def;
	}

	bool IsServer(const UWorld* W) { return W && W->GetNetMode() == NM_DedicatedServer; }

	void LoadAll(UXGearCCSfxSynth* S)
	{
		if (!S || S->bLoaded) { return; }
		S->bLoaded = true;
		const double T0 = FPlatformTime::Seconds();
		const uint64 Mem0 = FPlatformMemory::GetStats().UsedPhysical;
		S->Waves.SetNum(NSnd);
		S->Concs.SetNum(NSnd);
		S->Loops.SetNum(NSnd);
		FString Miss;
		for (int32 i = 0; i < NSnd; ++i)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/CC/%s"), GT[i].Name);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GT[i].Name)) : nullptr;
			S->Waves[i] = Wv;
			if (Wv) { ++S->NumLoaded; } else { ++S->NumMissing; Miss += FString::Printf(TEXT(" %s"), GT[i].Name); }
			USoundConcurrency* C = NewObject<USoundConcurrency>(S);
			C->Concurrency.MaxCount = FMath::Max(1, int32(GT[i].MaxConc));
			C->Concurrency.bLimitToOwner = false;
			C->Concurrency.ResolutionRule = EMaxConcurrentResolutionRule::StopOldest;
			C->Concurrency.VoiceStealReleaseTime = 0.03f;   // 止めるときに 30 ms で消す（プチ音を作らない）
			// 🔴 UE 5.7 では VolumeScale が非公開（書く口が無い）= 重なりの大きさは自前で持つ（40 ms の内の重なり × 0.6・音量の揺らし）
			S->Concs[i] = C;
		}
		// 🔴 C7: 音の組 2 つ + 下げる SoundMix（資産は作らない = 手元の物・ループも「ほか全部」）
		S->ClassImp = NewObject<USoundClass>(S, TEXT("CCSfxImportant"));
		S->ClassRest = NewObject<USoundClass>(S, TEXT("CCSfxRest"));
		// 🔴 実行時に作った音の組はオーディオ装置に登録されない（登録は資産を読んだ時の PostLoad の中だけ）= 登録しないと SoundMix の下げが効かない
		//    （m3 の試合で、混ぜ直しの再現 80% ↔ 録音 40% の食い違いで見つけた。消す時は USoundClass::BeginDestroy が外す）
		if (FAudioDeviceManager* ADM = GEngine ? GEngine->GetAudioDeviceManager() : nullptr) { ADM->RegisterSoundClass(S->ClassImp); ADM->RegisterSoundClass(S->ClassRest); }
		USoundMix* Mx = NewObject<USoundMix>(S, TEXT("CCSfxDuck"));
		FSoundClassAdjuster Adj;
		Adj.SoundClassObject = S->ClassRest;
		Adj.VolumeAdjuster = FMath::Clamp(GXGearCCSfxDuck, 0.f, 1.f);
		Mx->SoundClassEffects.Add(Adj);
		Mx->FadeInTime = 0.02f;
		Mx->FadeOutTime = 0.25f;
		Mx->Duration = -1.f;   // 外すのは Tick（大事な音が続けば延ばす）
		S->DuckMix = Mx;
		for (int32 i = 0; i < NSnd; ++i) { if (S->Waves[i]) { S->Waves[i]->SoundClassObject = GT[i].bImp ? S->ClassImp.Get() : S->ClassRest.Get(); } }
		USoundAttenuation* A = NewObject<USoundAttenuation>(S);
		A->Attenuation.bAttenuate = true;
		A->Attenuation.bSpatialize = true;
		A->Attenuation.DistanceAlgorithm = EAttenuationDistanceModel::Linear;
		A->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
		S->PanAtt = A;
		S->LoadMs = (FPlatformTime::Seconds() - T0) * 1000.0;
		int64 ResBytes = 0;
		// 🔴 GetResourceSizeBytes を呼ばない（エディタの版では圧縮済みのデータを一斉に取りに行き、手元の控え〔DDC〕が間に合わない音でその場の作り直しが走って
		//    BulkData の取り合いで落ちた = 盤面 B のゲート〔2026-11-28 12:32〕の `Assertion failed: IsUnlocked()`・直前の行 = "fly_down doesn't have compressed data"）
		//    → 資産のファイルの大きさの和（BulkData に触らない）。出荷の版では pak の中なので 0 になる（数は開発の版の目安）
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (!S->Waves[i]) { continue; }
			FString Fn;
			if (FPackageName::TryConvertLongPackageNameToFilename(FString::Printf(TEXT("/Game/XGear/Audio/CC/%s"), GT[i].Name), Fn, FPackageName::GetAssetPackageExtension()))
			{
				const int64 Sz = IFileManager::Get().FileSize(*Fn);
				if (Sz > 0) { ResBytes += Sz; }
			}
		}
		const int64 MemD = int64(FPlatformMemory::GetStats().UsedPhysical) - int64(Mem0);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-PERF] 新しい音の資産のメモリ = 資産のファイルの大きさの和 %.2f MB（%d 個）・読む前後の物理メモリの差 %+.2f MB・読んだ %.1f ms"),
		       double(ResBytes) / 1048576.0, S->NumLoaded, double(MemD) / 1048576.0, (FPlatformTime::Seconds() - T0) * 1000.0);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] 新しい音の資産を読んだ: %d / %d（無い %d%s）・%.1f ms"), S->NumLoaded, NSnd, S->NumMissing,
		       S->NumMissing > 0 ? *FString::Printf(TEXT(" 🔴%s"), *Miss.Left(400)) : TEXT(""), S->LoadMs);
	}

	int32 ActiveVoices(double Now)
	{
		for (int32 k = GActive.Num() - 1; k >= 0; --k) { if (GActive[k].End <= Now) { GActive.RemoveAtSwap(k); } }
		return GActive.Num();
	}

	/** 新しい音をいま鳴らす（頭の遅らせは呼ぶ側で済んでいる）。返り = 鳴らしたか */
	double GLastNearUlt = -99.0;   // 近い敵の奥の手が鳴った時刻（同じ原因の被弾を鳴らさない）
	int32 GMerged = 0;
	bool PlayNewNow(UWorld* W, UXGearCCSfxSynth* S, int32 i, float Gain, const FVector* At, float StartSec, const TCHAR* Why, float PitchMul = 1.f)
	{
		USoundWave* Wv = (S && S->Waves.IsValidIndex(i)) ? S->Waves[i].Get() : nullptr;
		if (!Wv)
		{
			++GMissingPlays;
			if (i < XGearCCSound::OldCount && S) { S->Trigger(uint8(i), Gain * XGearCCCfg::Volume(GR[i].Cat)); }   // 資産が無い = 前の合成で鳴らす（無音にしない）
			return false;
		}
		const double Now = W->GetTimeSeconds();
		const FSnd& T = GT[i];
		float Dg = 1.f, DistM = -1.f;
		const float Near = PV(i, TEXT("near"), T.NearM), Far = PV(i, TEXT("far"), T.FarM);
		if (At && Far > 0.f)
		{
			const FVector L = XGearCCSound::ListenerPos(W, GMe.Get());
			DistM = float(FVector::Dist(*At, L)) / 100.f;
			Dg = FMath::Clamp((Far - DistM) / FMath::Max(0.1f, Far - Near), 0.f, 1.f);
			if (T.bImp && DistM < Far && GXGearCCSfxImpFloor > 0.f) { Dg = FMath::Max(Dg, FMath::Clamp(GXGearCCSfxImpFloor, 0.f, 1.f)); }   // 大事な音は遠 m の内なら下限まで（敵の奥の手が遠くで消えない）
			if (Dg < 0.02f) { ++GCulled; return false; }
		}
		if (i == int32(XGearCCSound::EId::HitTaken) && GXGearCCSfxHitMerge > 0.f && Now - GLastNearUlt < GXGearCCSfxHitMerge) { ++GMerged; return false; }   // 同じ原因 = 奥の手の音が当たったことを言っている
		const int32 NAct = ActiveVoices(Now);
		if (NAct >= GXGearCCSfxMaxVoices && T.Pri >= 3) { ++GDropped; return false; }
		const float Pitch = (1.f + GRng.FRandRange(-T.PitchPct, T.PitchPct) / 100.f) * FMath::Clamp(PitchMul, 0.25f, 4.f);
		float Vj = FMath::Pow(10.f, GRng.FRandRange(-T.VolDb, 0.f) / 20.f);
		if (Now - GLastPlay[i] < 0.04) { Vj *= 0.6f; }   // 40 ms 以内の重なり = 下げる（同じ音の連打で大きさが跳ねない）
		const float Vol = FMath::Max(0.f, Gain) * XGearCCCfg::Volume(T.Cat) * Vj * PV(i, TEXT("vol"), 1.f) * FMath::Max(0.f, GXGearCCSfxGain);
		USoundConcurrency* C = S->Concs.IsValidIndex(i) ? S->Concs[i].Get() : nullptr;
		if (GXGearCCSfxPan != 0 && At && Far > 0.f && S->PanAtt)
		{
			S->PanAtt->Attenuation.AttenuationShapeExtents = FVector(Near * 100.f, 0.f, 0.f);
			S->PanAtt->Attenuation.FalloffDistance = FMath::Max(100.f, (Far - Near) * 100.f);
			UGameplayStatics::PlaySoundAtLocation(W, Wv, *At, FRotator::ZeroRotator, Vol, Pitch, StartSec, S->PanAtt, C);
		}
		else
		{
			UGameplayStatics::PlaySound2D(W, Wv, Vol * Dg, Pitch, StartSec, C, nullptr, T.Pri == 4);
		}
		GActive.Add({ i, Now + FMath::Max(0.05, (double(Wv->Duration) - StartSec) / FMath::Max(0.5f, Pitch)), T.Pri });
		GMaxVoices = FMath::Max(GMaxVoices, GActive.Num());
		GLastPlay[i] = Now;
		if (T.bImp && At && Dg >= 0.9f && i != int32(XGearCCSound::EId::HitTaken) && i != int32(XGearCCSound::EId::RayWarn)) { GLastNearUlt = Now; }   // 位置のある大事な音 = 他の機体の奥の手（自分の奥の手は 2D で鳴らす）
		++GCount[i];
		++GCountAsset[i];
		// 🔴 C7: 大事な音（近い物）= ほか全部の組を下げる（SoundMix・鳴っている途中の音にも効く）。お手本の「山の前後で下地が沈む」と同じ向き
		if (T.bImp && GXGearCCSfxDuck < 0.999f && S->DuckMix && (Vol * Dg) >= GXGearCCSfxDuckMin * XGearCCCfg::Volume(T.Cat))
		{
			GDuckUntil = FMath::Max(GDuckUntil, Now + FMath::Max(0.05f, GXGearCCSfxDuckSec));
			if (!S->bDuckPushed)
			{
				if (S->DuckMix->SoundClassEffects.Num() > 0) { S->DuckMix->SoundClassEffects[0].VolumeAdjuster = FMath::Clamp(GXGearCCSfxDuck, 0.f, 1.f); }
				UGameplayStatics::PushSoundMixModifier(W, S->DuckMix);
				S->bDuckPushed = true;
				++GDucks;
			}
		}
		if (GXGearCCSoundLog != 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 距離の掛け=%.3f ピッチ=%.3f 距離=%.1f 始め=%.3f 声=%d 新 %s"),
			       Now, T.Name, Vol * Dg, Dg, Pitch, DistM, StartSec, GActive.Num(), Why);
		}
		return true;
	}

	void PlayOldNow(UXGearCCSfxSynth* S, int32 OldIdx, float Gain, const TCHAR* Why)
	{
		++GCountOld[OldIdx];
		const float Vol = Gain * XGearCCCfg::Volume(GR[OldIdx].Cat);
		if (GXGearCCSoundLog != 0)
		{
			const UWorld* W = S ? S->GetWorld() : nullptr;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-EV] t=%.3f %s 音量=%.3f 前 %s"), W ? W->GetTimeSeconds() : -1.0, GR[OldIdx].Name, Vol, Why);
		}
		if (S) { S->Trigger(uint8(OldIdx), Vol); }
		else { ++GNoSink; }
	}
}

const TCHAR* XGearCCSound::Name(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].Name; }
const TCHAR* XGearCCSound::Label(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].Label; }
int32 XGearCCSound::Category(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].Cat; }
bool XGearCCSound::IsLoop(EId Id) { return GT[FMath::Clamp(int32(Id), 0, NSnd - 1)].bLoop != 0; }
bool XGearCCSound::IsNew() { return GXGearCCSfxSet != 0; }
bool XGearCCSound::TestOn() { return GXGearCCSoundTest != 0; }
void XGearCCSound::NoteOtherShot() { ++GOtherShots; }
bool XGearCCSound::LogOn() { return GXGearCCSoundLog != 0; }
bool XGearCCSound::ABOn() { return GXGearCCSoundAB != 0; }
void XGearCCSound::NoteOwn(EId Id) { const UXGearCCSfxSynth* S = GSink.Get(); const UWorld* W = S ? S->GetWorld() : nullptr; GLastOwn[FMath::Clamp(int32(Id), 0, NSnd - 1)] = W ? W->GetTimeSeconds() : 0.0; }
void XGearCCSound::SetLoopWant(EId Id, float V) { GLoopWant[FMath::Clamp(int32(Id), 0, NSnd - 1)] = FMath::Clamp(V, 0.f, 1.f); }
float XGearCCSound::SinceOwn(EId Id) { const UXGearCCSfxSynth* S = GSink.Get(); const UWorld* W = S ? S->GetWorld() : nullptr; return W ? float(W->GetTimeSeconds() - GLastOwn[FMath::Clamp(int32(Id), 0, NSnd - 1)]) : 99.f; }

void XGearCCSound::SetSink(UXGearCCSfxSynth* S)
{
	InitOnce();
	GSink = S;
	GDelayedQ.Reset();
	GActive.Reset();
	for (int32 i = 0; i < NSnd; ++i) { GLoopCur[i] = 0.f; GLoopWant[i] = 0.f; }
	GRecState = 0; GRecStopAt = -1.0;
	ResetWorld();
}

void XGearCCSound::Play(EId Id, float Gain, const FVector* At, FOld Old, float StartSec, float PitchMul)
{
	InitOnce();
	const int32 i = int32(Id);
	if (i < 0 || i >= NSnd) { return; }
	UXGearCCSfxSynth* S = GSink.Get();
	UWorld* W = S ? S->GetWorld() : nullptr;
	if (IsServer(W)) { ++GServer; return; }   // 🔴 描かないサーバーでは鳴らさない
	if (GXGearCCSoundAB != 0) { ++GABMuted; return; }   // 聴き比べの間は試合の音を止める
	if (!IsNew())
	{
		// 前の音 = 前の版と同じ鳴り方（前に鳴っていた所だけ・前の音を前の倍率で）
		int32 Oi = -1; float Og = 1.f;
		if (Old.Id == -2) { Oi = GT[i].OldIdx; Og = (i < OldCount) ? 1.f : GT[i].OldGain; }
		else if (Old.Id >= 0) { Oi = Old.Id; Og = Old.Gain; }
		if (Oi < 0 || Oi >= OldCount) { ++GOldNone; return; }
		PlayOldNow(S, Oi, Gain * Og, GT[i].Name);
		return;
	}
	if (!S || !W) { ++GNoSink; return; }
	if (GT[i].bLoop) { return; }   // ループは一発の口で鳴らさない（TickLoops が持つ）
	ParseP();
	LoadAll(S);
	const float Head = PV(i, TEXT("head"), GT[i].HeadSec);
	if (Head > 0.0005f)
	{
		FDelayed D; D.Id = i; D.Gain = Gain; D.bPos = (At != nullptr); D.Pos = At ? *At : FVector::ZeroVector; D.StartSec = StartSec; D.Due = W->GetTimeSeconds() + Head; D.PitchMul = PitchMul;
		GDelayedQ.Add(D);
		++GDelayed;
		return;
	}
	PlayNewNow(W, S, i, Gain, At, StartSec, TEXT(""), PitchMul);
}

FVector XGearCCSound::ListenerPos(UWorld* W, const AXGearCCPawn* Me)
{
	if (Me && !Me->bDead) { return Me->GetActorLocation(); }
	if (APlayerController* PC = W ? W->GetFirstPlayerController() : nullptr)
	{
		if (PC->PlayerCameraManager) { return PC->PlayerCameraManager->GetCameraLocation(); }
	}
	return FVector::ZeroVector;
}

namespace
{
	float SkyT(UWorld* W)
	{
		const float F = XGearCCSkyFlow::FixedT(W);
		if (F >= 0.f) { return F; }
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		if (!GS) { return 90.f; }
		if (GS->Phase == EXGearCCPhase::PreMatch || GS->MatchStartTime < 0.f) { return 0.f; }   // 出撃の秒読み = 朝
		return GS->Elapsed() * 300.f / FMath::Max(1.f, GS->EndgameAtSec);
	}

	void TickLoops(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me, float Dt, bool bOn)
	{
		using XGearCCSound::EId;
		// 欲しい大きさ（0〜1）= 環境は空の流れの重み・飛行は自機が飛んでいる間・灯は世界の出来事が書く
		float Wt[4] = { 0.f, 0.f, 0.f, 0.f };
		if (bOn && GXGearCCSfxAmb != 0) { XGearCCSkyFlow::Weights(SkyT(W), Wt); }
		GLoopWant[int32(EId::AmbMorning)] = Wt[0];
		GLoopWant[int32(EId::AmbDay)] = Wt[1];
		GLoopWant[int32(EId::AmbSunset)] = Wt[2];
		GLoopWant[int32(EId::AmbNight)] = Wt[3];
		GLoopWant[int32(EId::FlyLoop)] = (bOn && Me && Me->Move && Me->Move->bFlying && !Me->bDead) ? 1.f : 0.f;
		if (!bOn || GXGearCCSfxAmb == 0) { GLoopWant[int32(EId::LanternLoop)] = 0.f; }
		const double Now = W->GetTimeSeconds();
		const float Duck = 1.f;   // 🔴 下げるのは SoundMix（ループも「ほか全部」の組）= ここでは掛けない（2 重にしない）
		for (int32 i = 0; i < NSnd; ++i)
		{
			if (!GT[i].bLoop) { continue; }
			const float Want = FMath::Clamp(GLoopWant[i], 0.f, 1.f);
			GLoopCur[i] += (Want - GLoopCur[i]) * FMath::Min(1.f, Dt / 0.4f);   // 0.4 秒でなめらかに（重ね替えで跳ばない）
			UAudioComponent* C = S->Loops.IsValidIndex(i) ? S->Loops[i].Get() : nullptr;
			if (GLoopCur[i] > 0.002f)
			{
				USoundWave* Wv = S->Waves.IsValidIndex(i) ? S->Waves[i].Get() : nullptr;
				if (!C && Wv)
				{
					C = UGameplayStatics::CreateSound2D(W, Wv, 0.0001f, 1.f, 0.f, nullptr, false, false);
					if (C) { S->Loops[i] = C; }
				}
				if (C)
				{
					if (!C->IsPlaying()) { C->Play(GRng.FRandRange(0.f, FMath::Max(0.f, Wv ? Wv->Duration - 0.1f : 0.f))); ++GLoopStarts; ++GCount[i]; }
					C->SetVolumeMultiplier(GLoopCur[i] * XGearCCCfg::Volume(GT[i].Cat) * Duck * PV(i, TEXT("vol"), 1.f) * FMath::Max(0.f, GXGearCCSfxGain));
				}
			}
			else if (C && C->IsPlaying() && Want <= 0.f)
			{
				C->Stop();
			}
		}
	}

	void StopLoops(UXGearCCSfxSynth* S)
	{
		if (!S) { return; }
		for (int32 i = 0; i < S->Loops.Num(); ++i)
		{
			if (UAudioComponent* C = S->Loops[i].Get()) { if (C->IsPlaying()) { C->Stop(); } }
			if (i < NSnd) { GLoopCur[i] = 0.f; }
		}
	}

	void TickRec(UWorld* W)
	{
		if (GXGearCCSfxRec <= 0 || GRecState == 2) { return; }
		const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
		const double Now = W->GetTimeSeconds();
		if (GRecState == 0 && ((GS && GS->Phase == EXGearCCPhase::Playing) || GXGearCCSoundAB != 0))   // 聴き比べ = 始まりを待たずに録る
		{
			UAudioMixerBlueprintLibrary::StartRecordingOutput(W, float(GXGearCCSfxRec));
			GRecState = 1; GRecStart = Now; GRecStopAt = Now + GXGearCCSfxRec;
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-REC] 録り始め t=%.3f（%d 秒まで・試合の時計 %.1f 秒）"), Now, GXGearCCSfxRec, GS ? GS->Elapsed() : -1.f);
		}
		if (GRecState == 1)
		{
			if (GS && GS->Phase == EXGearCCPhase::Ended && GRecStopAt > Now + 3.0) { GRecStopAt = Now + 3.0; }
			if (Now >= GRecStopAt)
			{
				const FString Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("XGearAuto"));
				const FString Nm = FString::Printf(TEXT("sfx_rec_%s"), *FDateTime::Now().ToString(TEXT("%Y%m%d_%H%M%S")));
				UAudioMixerBlueprintLibrary::StopRecordingOutput(W, EAudioRecordingExportType::WavFile, Nm, Dir);
				GRecState = 2;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-REC] 録り終わり t=%.3f（%.1f 秒）→ %s/%s.wav"), Now, Now - GRecStart, *Dir, *Nm);
			}
		}
	}

	void TickAB(UWorld* W, UXGearCCSfxSynth* S)
	{
		const int32 N = int32(UE_ARRAY_COUNT(GListen));
		if (GXGearCCSoundAB == 0)
		{
			if (GABMode != 0) { GABMode = 0; GABIdx = -1; StopLoops(S); UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] 聴き比べを止めた")); }
			return;
		}
		const double Now = W->GetTimeSeconds();
		if (GABMode != GXGearCCSoundAB) { GABMode = GXGearCCSoundAB; GABIdx = 0; GABPhase = 0; GABNext = Now + 0.6; StopLoops(S); UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] 聴き比べ（%s）・%d 個"), GABMode == 1 ? TEXT("全部を続けて") : TEXT("1 組ずつ = PageDown 次・PageUp 前・End もう一度・Home 最初"), N); }
		if (APlayerController* PC = W->GetFirstPlayerController(); PC && GABMode == 2)
		{
			int32 Go = -999;
			if (PC->WasInputKeyJustPressed(EKeys::PageDown)) { Go = FMath::Min(N - 1, GABIdx + 1); }
			else if (PC->WasInputKeyJustPressed(EKeys::PageUp)) { Go = FMath::Max(0, GABIdx - 1); }
			else if (PC->WasInputKeyJustPressed(EKeys::End)) { Go = GABIdx; }
			else if (PC->WasInputKeyJustPressed(EKeys::Home)) { Go = 0; }
			if (Go != -999) { GABIdx = Go; GABPhase = 0; GABNext = Now; StopLoops(S); }
		}
		if (GABIdx < 0 || GABIdx >= N || Now < GABNext) { return; }
		const int32 i = int32(GListen[GABIdx]);
		const FSnd& T = GT[i];
		auto Caption = [&](const FString& Msg, float Sec)
		{
			if (GEngine) { GEngine->AddOnScreenDebugMessage(int32(0x5FA0), Sec, FColor(255, 220, 120), Msg, true, FVector2D(1.6f, 1.6f)); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-AB] %s"), *Msg);
		};
		const float NewLen = (S->Waves.IsValidIndex(i) && S->Waves[i]) ? (T.bLoop ? 3.f : S->Waves[i]->Duration) : 0.5f;
		if (GABPhase == 0)
		{
			const int32 Oi = T.OldIdx;
			if (Oi >= 0 && Oi < XGearCCSound::OldCount)
			{
				Caption(FString::Printf(TEXT("聴き比べ %d / %d  %s（%s）  ▶ 前の音%s"), GABIdx + 1, N, T.Name, T.Label, (Oi != i) ? *FString::Printf(TEXT("（前は %s × %.1f を鳴らしていた）"), GR[Oi].Name, T.OldGain) : TEXT("")), GR[Oi].Dur + 1.2f);
				S->Trigger(uint8(Oi), ((Oi == i) ? 1.f : T.OldGain) * XGearCCCfg::Volume(GR[Oi].Cat));
				GABNext = Now + GR[Oi].Dur + 0.5;
			}
			else
			{
				Caption(FString::Printf(TEXT("聴き比べ %d / %d  %s（%s）  ▶ 前の音 = 無し（前は鳴っていなかった）"), GABIdx + 1, N, T.Name, T.Label), 1.2f);
				GABNext = Now + 0.7;
			}
			GABPhase = 1;
		}
		else if (GABPhase == 1)
		{
			Caption(FString::Printf(TEXT("聴き比べ %d / %d  %s（%s）  ▶ 新しい音"), GABIdx + 1, N, T.Name, T.Label), NewLen + 1.0f);
			if (T.bLoop)
			{
				GLoopWant[i] = 1.f; GLoopCur[i] = 1.f;
				USoundWave* Wv = S->Waves.IsValidIndex(i) ? S->Waves[i].Get() : nullptr;
				UAudioComponent* C = S->Loops.IsValidIndex(i) ? S->Loops[i].Get() : nullptr;
				if (!C && Wv) { C = UGameplayStatics::CreateSound2D(W, Wv, 1.f, 1.f, 0.f, nullptr, false, false); if (C) { S->Loops[i] = C; } }
				if (C) { C->SetVolumeMultiplier(XGearCCCfg::Volume(T.Cat)); C->Play(0.f); }
			}
			else if (USoundWave* Wv = S->Waves.IsValidIndex(i) ? S->Waves[i].Get() : nullptr)
			{
				UGameplayStatics::PlaySound2D(W, Wv, XGearCCCfg::Volume(T.Cat), 1.f, 0.f, nullptr, nullptr, true);
			}
			GABNext = Now + NewLen + 0.9;
			GABPhase = 2;
		}
		else
		{
			if (T.bLoop) { GLoopWant[i] = 0.f; StopLoops(S); }
			GABPhase = 0;
			if (GABMode == 1) { ++GABIdx; if (GABIdx >= N) { Caption(TEXT("聴き比べ おわり（xgear.CCSoundAB 0 で止める）"), 4.f); GABIdx = N; } }
			else { GABNext = Now + 1e9; }   // 1 組ずつ = キーを待つ
		}
	}
}

void XGearCCSound::Tick(UWorld* W, AXGearCCPawn* Me, float Dt)
{
	InitOnce();
	UXGearCCSfxSynth* S = GSink.Get();
	if (!W || !S || IsServer(W)) { return; }
	GMe = Me;
	if (GXGearCCSfxABSec > 0)
	{
		// 重さの A-B-A（同じランの中）: 試合の時計で N 秒ごとに前 ↔ 新
		static int32 PrevSet = -1, BaseSet = -1;
		const AXGearCCGameState* GSab = AXGearCCGameState::Get(W);
		if (GSab && GSab->MatchStartTime >= 0.f)
		{
			if (BaseSet < 0) { BaseSet = GXGearCCSfxSet != 0 ? 1 : 0; }
			const int32 Ph = FMath::FloorToInt(GSab->Elapsed() / float(GXGearCCSfxABSec)) % 2;
			GXGearCCSfxSet = (Ph == 0) ? BaseSet : 1 - BaseSet;
			if (GXGearCCSfxSet != PrevSet)
			{
				PrevSet = GXGearCCSfxSet;
				UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-PERF] 試合の時計 %.1f 秒・世界の時刻 %.3f → xgear.CCSfxSet %d（%s）"), GSab->Elapsed(), W->GetTimeSeconds(), GXGearCCSfxSet, GXGearCCSfxSet ? TEXT("新") : TEXT("前"));
			}
		}
	}
	if (!IsNew())
	{
		StopLoops(S);
		GDelayedQ.Reset();
		return;
	}
	ParseP();
	LoadAll(S);
	TickRec(W);
	TickAB(W, S);
	if (GXGearCCSoundAB != 0) { return; }
	const double Now = W->GetTimeSeconds();
	if (S->bDuckPushed && Now >= GDuckUntil && S->DuckMix) { UGameplayStatics::PopSoundMixModifier(W, S->DuckMix); S->bDuckPushed = false; }   // 大事な音の窓が終わった = 戻す（0.25 秒）
	for (int32 k = 0; k < GDelayedQ.Num();)
	{
		if (GDelayedQ[k].Due <= Now)
		{
			const FDelayed D = GDelayedQ[k];
			GDelayedQ.RemoveAt(k);
			PlayNewNow(W, S, D.Id, D.Gain, D.bPos ? &D.Pos : nullptr, D.StartSec, TEXT("（頭を遅らせた）"), D.PitchMul);
		}
		else { ++k; }
	}
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const bool bWorld = Me != nullptr && !XGearCCFlow::IsMenu();
	if (bWorld) { TickWorld(W, Me, float(Now)); }
	TickLoops(W, S, Me, Dt, bWorld && (!GS || GS->Phase != EXGearCCPhase::Ended));
}

void XGearCCSound::LogCounts(const TCHAR* Why)
{
	int32 Tot = 0, Kinds = 0, TotOld = 0, KindsOld = 0;
	FString Rows, RowsOld, Peaks;
	UXGearCCSfxSynth* S = GSink.Get();
	for (int32 i = 0; i < NSnd; ++i)
	{
		Tot += GCount[i];
		if (GCount[i] > 0) { ++Kinds; Rows += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCount[i]); }
	}
	for (int32 i = 0; i < OldCount; ++i)
	{
		TotOld += GCountOld[i];
		if (GCountOld[i] > 0) { ++KindsOld; RowsOld += FString::Printf(TEXT(" %s=%d"), GR[i].Name, GCountOld[i]); }
		const float Pk = S ? S->PeakOf(uint8(i)) : 0.f;
		if (GCountOld[i] > 0) { Peaks += FString::Printf(TEXT(" %s=%.3f"), GR[i].Name, Pk); }
	}
	// 前の書式の行（段 6 の確かめの道具 tools/net/xgear_sound_check.py が読む = 書式を変えない）: 前の音 = 前と同じ中身 / 新しい音 = 一発の音の数
	{
		int32 CTot = 0, CKinds = 0, CAll = 0, CGen = 0, CAsset = 0;
		FString CRows;
		if (IsNew())
		{
			for (int32 i = 0; i < NSnd; ++i)
			{
				if (GT[i].bLoop) { continue; }
				++CAll; CTot += GCount[i]; CAsset += GCountAsset[i];
				if (GCount[i] > 0) { ++CKinds; CRows += FString::Printf(TEXT(" %s=%d"), GT[i].Name, GCount[i]); }
				if (GCountAsset[i] > 0) { ++CGen; }
			}
		}
		else
		{
			CAll = OldCount; CTot = TotOld; CKinds = KindsOld; CRows = RowsOld;
			for (int32 i = 0; i < OldCount; ++i) { if (S && S->PeakOf(uint8(i)) > 0.001f) { ++CGen; } }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 鳴らした 合計 %d（種類 %d / %d）・波形を生成した種類 %d・差し替えで鳴らした %d・受け口なし %d・他の機体の弾（鳴らさない）%d ｜%s"),
		       Why, CTot, CKinds, CAll, CGen, CAsset, GNoSink, GOtherShots, *CRows);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 口 xgear.CCSfxSet %d（%s）・新しい音 鳴らした 合計 %d（種類 %d / %d）・前の音 鳴らした 合計 %d（種類 %d / %d）・資産 %d / %d（無い %d・無くて前の合成で鳴らした %d）・読んだ %.1f ms ｜ 同時の最大 %d（上限 %d）・上限で落とした %d・遠くて鳴らさない %d・頭を遅らせた %d・ループを始めた %d ｜ 前の版で鳴っていなかった（口 0）%d・聴き比べの間に止めた %d・受け口なし %d・描かないサーバー %d・他の機体の弾（鳴らさない）%d"),
	       Why, GXGearCCSfxSet, IsNew() ? TEXT("新") : TEXT("前"), Tot, Kinds, NSnd, TotOld, KindsOld, OldCount,
	       S ? S->NumLoaded : 0, NSnd, S ? S->NumMissing : 0, GMissingPlays, S ? S->LoadMs : 0.0,
	       GMaxVoices, GXGearCCSfxMaxVoices, GDropped, GCulled, GDelayed, GLoopStarts, GOldNone, GABMuted, GNoSink, GServer, GOtherShots);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 大事な音で ほか全部を下げた %d 回（xgear.CCSfxDuck %.2f × %.2f 秒・音量 ≥ %.2f）"), Why, GDucks, GXGearCCSfxDuck, GXGearCCSfxDuckSec, GXGearCCSfxDuckMin);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 同じ原因で鳴らさなかった被弾 %d 回（近い敵の奥の手から xgear.CCSfxHitMerge %.2f 秒の内）"), Why, GMerged, GXGearCCSfxHitMerge);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 新しい音ごと｜%s"), Why, *Rows);
	UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND] %s: 前の音ごと｜%s ｜ 前の合成の最大振幅｜%s"), Why, *RowsOld, *Peaks);
}

// ════ 前の音 = 手続き型の合成（段 6 のまま）════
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
