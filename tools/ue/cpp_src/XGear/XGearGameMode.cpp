#include "XGearGameMode.h"


#include "Engine/World.h"
#include "GameFramework/InputSettings.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"             // v26: -nullrhi の判定（[PERF] の偽陽性是正）
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"                // FScreenshotRequest（不具合14 自動スクリーンショット）
#include "XGearAudio.h"                  // v26 音（docs/29 §7 の検証行）
#include "XGearTurfBall.h"                // v27 打ち上げ球（docs/31 §8 の検証行）
#include "XGearHUD.h"
#include "XGearPawn.h"

// A-3 無人スモーク: >0 で N 実秒後に自動終了（-game -nullrhi -unattended 用）
static float GXGearSmokeSec = 0.f;
static FAutoConsoleVariableRef CVarXGearSmokeSec(
	TEXT("xgear.SmokeSec"), GXGearSmokeSec,
	TEXT(">0 = unattended smoke: log [SMOKE] end and quit after N real seconds (A-3)"));

// 不具合14: 実レンダリングの無人ラン中に指定秒でスクリーンショットを撮る（CC の実光学自己検証）。
// 値は "8;20;35" のようにセミコロン区切りの実秒（-ExecCmds はカンマで分割されるため , は使えない）。
// 保存先 = <Project>/Saved/Screenshots/XGearAuto/。-nullrhi では絵が出ないので実 RHI で使うこと。
FString GXGearShotSec;
static FAutoConsoleVariableRef CVarXGearShotSec(
	TEXT("xgear.ShotSec"), GXGearShotSec,
	TEXT("semicolon-separated real seconds to auto-screenshot (lookdev self-verify; needs real RHI)"));

// v8（docs/21）: 動画準拠ビジュアルのマスターゲート + デバッグ HUD トグル
static int32 GXGearVisualV8 = -1;
static FAutoConsoleVariableRef CVarXGearVisualV8(
	TEXT("xgear.VisualV8"), GXGearVisualV8,
	TEXT("target-video look: -1=auto(F1/Handling only), 0=off, 1=on (docs/21)"));
static int32 GXGearDebugHud = 0;
static FAutoConsoleVariableRef CVarXGearDebugHud(
	TEXT("xgear.DebugHud"), GXGearDebugHud,
	TEXT("1 = legacy debug HUD while VisualV8 (also F1 key toggle)"));

bool AXGearGameMode::VisualV8Enabled(const UWorld* World)
{
	if (GXGearVisualV8 == 0)
	{
		return false;
	}
	if (GXGearVisualV8 == 1)
	{
		return true;
	}
	if (!World)
	{
		return false;
	}
	const FString Map = World->GetMapName();
	return Map.Contains(TEXT("XGear_F1")) || Map.Contains(TEXT("XGear_Handling"))
		|| Map.Contains(TEXT("XGear_F2"));   // F-2 サーキット（docs/25）
}

bool AXGearGameMode::DebugHudEnabled()
{
	return GXGearDebugHud != 0;
}

void AXGearGameMode::ToggleDebugHud()
{
	GXGearDebugHud = GXGearDebugHud ? 0 : 1;
}

AXGearGameMode::AXGearGameMode()
{
	DefaultPawnClass = AXGearPawn::StaticClass();
	HUDClass = AXGearHUD::StaticClass();   // v8 G-6/G-8（VisualV8 off のマップでは何も描かない = 不変）
	// §4-17 の教訓: GameModeBase は既定で Tick しない。スモーク計時のため基底で有効化する
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

// v13: 描画品質の切替（0 = 軽量 = 既定 / 1 = 従来ルック）。実測は PROGRESS v13
int32 GXGearHighQuality = 0;
static FAutoConsoleVariableRef CVarXGearHighQuality(
	TEXT("xgear.HighQuality"), GXGearHighQuality,
	TEXT("v13 描画品質: 0 = VSM/Lumen off（既定・76fps）/ 1 = 従来ルック（54fps）"), ECVF_Default);


void AXGearGameMode::BeginPlay()
{
	Super::BeginPlay();

	// 🔴 v13 タスク2（60fps）: 律速の実測 = **描画スレッド 19.8ms / GPU 18.0ms**（[PERF2]）。
	//    影の縮小は無効（19.9 → 19.8ms）だったが、**VSM + Lumen を切ると 18.7 → 13.1ms（54 → 76fps）**。
	//    この世界は「暗いステージ × 発光体が主役」で間接光の寄与が小さいため、
	//    既定を軽い側に置き、従来ルックは `xgear.HighQuality 1` で戻せるようにする。
	{
		extern int32 GXGearHighQuality;
		static const TCHAR* Off[] = {
			TEXT("r.Shadow.Virtual.Enable 0"),
			TEXT("r.Lumen.DiffuseIndirect.Allow 0"),
			TEXT("r.Lumen.Reflections.Allow 0"),
		};
		if (GXGearHighQuality == 0)
		{
			for (const TCHAR* C : Off)
			{
				GEngine->Exec(GetWorld(), C);
			}
			UE_LOG(LogTemp, Warning,
			       TEXT("[PERF] 軽量描画を適用（VSM/Lumen off）— 戻すなら xgear.HighQuality 1"));
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[PERF] 高品質描画（VSM/Lumen on）= xgear.HighQuality 1"));
		}
	}
	// 武装は Tick 側（遅延）: -game では -ExecCmds が BeginPlay より後に評価されるため、
	// ここで GXGearSmokeSec を読むと 0 のまま武装されない（2026-08-15 実測 = スモークが終了せず）。

	// 不具合14: F2 でゲーム内コンソール（-game でも明るさ等の cvar を触れるように。
	// JIS キーボードは既定キー ` が物理的に無い）。非 Shipping ビルドのみ有効な機能で、
	// InputSettings の CDO に足すだけ — 保存はしないので恒久設定は汚さない。
	if (UInputSettings* IS = UInputSettings::GetInputSettings())
	{
		IS->ConsoleKeys.AddUnique(EKeys::F2);
	}
}

void AXGearGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// ---- 不具合14: 自動スクリーンショット（実 RHI の無人ラン用） ----
	if (!GXGearShotSec.IsEmpty())
	{
		if (ShotStartReal < 0.0)
		{
			ShotStartReal = FPlatformTime::Seconds();
			TArray<FString> Parts;
			const FString Clean = GXGearShotSec.Replace(TEXT("\""), TEXT("")).Replace(TEXT("'"), TEXT(""));
			Clean.ParseIntoArray(Parts, TEXT(";"), true);
			for (const FString& P : Parts)
			{
				ShotTimes.Add(FCString::Atof(*P));
			}
			ShotTimes.Sort();
			UE_LOG(LogTemp, Warning, TEXT("[SHOT] armed %d 枚 (%s) → Saved/Screenshots/XGearAuto/"),
			       ShotTimes.Num(), *GXGearShotSec);
		}
		const double El = FPlatformTime::Seconds() - ShotStartReal;
		while (NextShotIdx < ShotTimes.Num() && El >= ShotTimes[NextShotIdx])
		{
			const FString File = FPaths::ProjectSavedDir()
				/ FString::Printf(TEXT("Screenshots/XGearAuto/shot_%02d_t%04.1f.png"),
				                  ShotCount++, ShotTimes[NextShotIdx]);
			FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
			UE_LOG(LogTemp, Warning, TEXT("[SHOT] t=%.1fs → %s"), ShotTimes[NextShotIdx], *File);
			++NextShotIdx;
		}
	}

	if (GXGearSmokeSec <= 0.f || bSmokeDone)
	{
		return;
	}
	if (SmokeStartReal < 0.0)
	{
		SmokeStartReal = FPlatformTime::Seconds();   // cvar が見えた最初の Tick で武装
		UE_LOG(LogTemp, Warning, TEXT("[SMOKE] start sec=%.0f map=%s（実秒計時 / 終了時に自動 exit）"),
		       GXGearSmokeSec, *GetWorld()->GetMapName());
	}
	FrameAccumSec += DeltaSeconds;
	++FrameCount;
	// 🔴 v13 タスク2: **CPU/GPU 律速の切り分け**（v11.1 で「推測で対策しない」と保留した実測）。
	//    ゲームスレッド / 描画スレッド / GPU の 3 本を積んで、最後に平均を出す。
	//    これが無いと「Nanite 化を検討」のような当て推量しか書けない。
	PerfGameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
	PerfRenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
	PerfGpuMs += FPlatformTime::ToMilliseconds(GGPUFrameTime);
	if (FPlatformTime::Seconds() - SmokeStartReal >= GXGearSmokeSec)
	{
		bSmokeDone = true;
		OnSmokeEnd();   // VS/F1: 最終サマリを吐いてから落ちる
		XGearAudio::LogVerification((float)GXGearSmokeSec);   // v26 音（docs/29 §7）
		XGearTurf::LogVerification((float)GXGearSmokeSec);   // v27 打ち上げ球（docs/31 §8）
		extern int32 GXGearNaNResetCount;
		if (FrameCount > 0)
		{
			const double AvgMs = FrameAccumSec / FrameCount * 1000.0;
			// 🔴 v26: **`-nullrhi` のランは何も描画していない**ので、frame 時間は性能の指標ではない。
			//    それでも「✅ 60fps」と書いていた（実測 4.3ms = 233fps で合格判定 = 偽陽性）。
			//    測れないときは**合否を出さない**（docs/13 §12.1 ②・v16 の「計測不能(—)」と同じ思想）。
			//    合否を出さないのは後退ではない。**嘘の合格を出さないことが前進である。**
			const bool bNoRHI = FParse::Param(FCommandLine::Get(), TEXT("nullrhi"));
			UE_LOG(LogTemp, Warning, TEXT("[PERF] avg frame %.1fms（%.0f fps 相当 / %lld フレーム）%s"),
			       AvgMs, 1000.0 / FMath::Max(AvgMs, 0.01), FrameCount,
			       bNoRHI ? TEXT("— 判定なし（-nullrhi = 描画していない。性能は実 RHI ランでのみ判る）")
			              : (AvgMs <= 16.7 ? TEXT("✅ 60fps") : TEXT("⚠ 60fps 未達")));
			const double G = PerfGameMs / FrameCount, R = PerfRenderMs / FrameCount,
			             U = PerfGpuMs / FrameCount;
			const double MaxT = FMath::Max3(G, R, U);
			UE_LOG(LogTemp, Warning,
			       TEXT("[PERF2] game %.1fms / render %.1fms / GPU %.1fms → **%s 律速**"
			            "（目標 16.7ms）"),
			       G, R, U,
			       MaxT == U ? TEXT("GPU") : (MaxT == R ? TEXT("描画スレッド") : TEXT("ゲームスレッド")));
		}
		UE_LOG(LogTemp, Warning, TEXT("[SMOKE] NaNResets: %d（0 が条件）"), GXGearNaNResetCount);
		UE_LOG(LogTemp, Warning, TEXT("[SMOKE] end t=%.0fs map=%s — RequestExit"),
		       GXGearSmokeSec, *GetWorld()->GetMapName());
		GLog->Flush();
		FPlatformMisc::RequestExit(false);
	}
}

APawn* AXGearGameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer,
                                                                  const FTransform& SpawnTransform)
{
	FActorSpawnParameters SpawnInfo;
	SpawnInfo.Instigator = GetInstigator();
	SpawnInfo.ObjectFlags |= RF_Transient;
	SpawnInfo.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	APawn* P = GetWorld()->SpawnActor<APawn>(GetDefaultPawnClassForController(NewPlayer),
	                                         SpawnTransform, SpawnInfo);
	// v9.1 不具合18: PlayerStart の Z が地形とズレていても、スポーン時の接地トレースで必ず地上へ
	if (AXGearPawn* G = Cast<AXGearPawn>(P))
	{
		G->SnapToGroundTop(TEXT("spawn"));
	}
	return P;
}
