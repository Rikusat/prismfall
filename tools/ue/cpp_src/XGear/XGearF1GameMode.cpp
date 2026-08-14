#include "XGearF1GameMode.h"

#include "Engine/World.h"
#include "XGearBotBrain.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

void AXGearF1GameMode::BeginPlay()
{
	Super::BeginPlay();   // VS の ACTIVE バナー + 追尾機 0 体（ChaserCount override）

	UE_LOG(LogTemp, Warning, TEXT("=== XGearF1GameMode ACTIVE === roamBots=%d（セッション無制限）"),
	       F1RoamBotCount);

	// ソロモード機体（暫定解釈 = フィールド生息の AI 機体群 / docs 矛盾時は [F]揺らぎ 報告済み）
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	for (int32 i = 0; i < F1RoamBotCount; ++i)
	{
		const float Ang = 2.f * PI * i / FMath::Max(1, F1RoamBotCount) + 0.5f;
		const FVector Loc = FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f)
			* F1RoamRadiusM * 0.6f * M2CM + FVector(0.f, 0.f, 150.f);
		AXGearPawn* Bot = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(), Loc,
		                                                     FRotator::ZeroRotator, SP);
		if (!Bot)
		{
			continue;
		}
		UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Bot, TEXT("RoamBrain"));
		Brain->bChasePlayer = false;   // 徘徊のみ（追尾圧は Guardian の役割）
		Brain->RegisterComponent();
		Brain->InitBot(i, 4242, FVector::ZeroVector, F1RoamRadiusM);
	}
}
