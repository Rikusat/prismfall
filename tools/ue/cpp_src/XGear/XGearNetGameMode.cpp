#include "XGearNetGameMode.h"

#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "XGearBotBrain.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

static int32 GXGearNumBots = 40;
static FAutoConsoleVariableRef CVarXGearNumBots(
	TEXT("xgear.NumBots"), GXGearNumBots,
	TEXT("Number of wandering bots to spawn (default 40; change requires PIE restart)"));

static int32 GXGearBotSeed = 1234;
static FAutoConsoleVariableRef CVarXGearBotSeed(
	TEXT("xgear.BotSeed"), GXGearBotSeed,
	TEXT("Deterministic seed for bot behavior (A/B comparison across sync modes)"));

static float GXGearBotArenaRadiusM = 25.f;
static FAutoConsoleVariableRef CVarXGearBotArenaRadiusM(
	TEXT("xgear.BotArenaRadiusM"), GXGearBotArenaRadiusM,
	TEXT("Wander arena radius in meters (default 25)"));

void AXGearNetGameMode::BeginPlay()
{
	Super::BeginPlay();

	if (!HasAuthority())
	{
		return;
	}

	const FVector Center(0.f, 0.f, 0.f);
	const int32 N = FMath::Clamp(GXGearNumBots, 1, 200);
	const float RingCm = GXGearBotArenaRadiusM * M2CM * 0.6f;   // 初期配置はアリーナ内側のリング

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;

	int32 Spawned = 0;
	for (int32 i = 0; i < N; ++i)
	{
		const float Ang = 2.f * PI * i / N;
		const FVector Loc = Center + FVector(FMath::Cos(Ang) * RingCm, FMath::Sin(Ang) * RingCm, 120.f);
		AXGearPawn* Bot = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(), Loc,
		                                                     FRotator(0.f, FMath::RadiansToDegrees(Ang), 0.f), Params);
		if (!Bot)
		{
			continue;
		}
		Bot->ConfigureAsBot();   // v3: bot 同士の物理押し合いを廃止（NaN 源 + PlayerStart 封鎖の遮断）
		UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Bot, TEXT("BotBrain"));
		Brain->RegisterComponent();
		Brain->InitBot(i, GXGearBotSeed, Center, GXGearBotArenaRadiusM);
		++Spawned;
	}
	UE_LOG(LogTemp, Log, TEXT("XGearNetGameMode: spawned %d/%d bots (seed=%d, arenaR=%.0fm)"),
	       Spawned, N, GXGearBotSeed, GXGearBotArenaRadiusM);
}
