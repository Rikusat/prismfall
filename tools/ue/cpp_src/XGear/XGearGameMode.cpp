#include "XGearGameMode.h"

#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "XGearPawn.h"

// A-3 無人スモーク: >0 で N 実秒後に自動終了（-game -nullrhi -unattended 用）
static float GXGearSmokeSec = 0.f;
static FAutoConsoleVariableRef CVarXGearSmokeSec(
	TEXT("xgear.SmokeSec"), GXGearSmokeSec,
	TEXT(">0 = unattended smoke: log [SMOKE] end and quit after N real seconds (A-3)"));

AXGearGameMode::AXGearGameMode()
{
	DefaultPawnClass = AXGearPawn::StaticClass();
	// §4-17 の教訓: GameModeBase は既定で Tick しない。スモーク計時のため基底で有効化する
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

void AXGearGameMode::BeginPlay()
{
	Super::BeginPlay();
	// 武装は Tick 側（遅延）: -game では -ExecCmds が BeginPlay より後に評価されるため、
	// ここで GXGearSmokeSec を読むと 0 のまま武装されない（2026-08-15 実測 = スモークが終了せず）。
}

void AXGearGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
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
	if (FPlatformTime::Seconds() - SmokeStartReal >= GXGearSmokeSec)
	{
		bSmokeDone = true;
		OnSmokeEnd();   // VS/F1: 最終サマリを吐いてから落ちる
		extern int32 GXGearNaNResetCount;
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
	return GetWorld()->SpawnActor<APawn>(GetDefaultPawnClassForController(NewPlayer),
	                                     SpawnTransform, SpawnInfo);
}
