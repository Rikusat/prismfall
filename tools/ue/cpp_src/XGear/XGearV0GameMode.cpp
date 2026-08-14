#include "XGearV0GameMode.h"

#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearShowcaseActor.h"

static int32 GXGearV0Phase = 2;   // 既定 = Phase 2（整列検品）
static FAutoConsoleVariableRef CVarXGearV0Phase(
	TEXT("xgear.V0Phase"), GXGearV0Phase,
	TEXT("V-0 phase: 2=inspection grid, 3=patrol rings (also toggled by P key)"));

void AXGearV0GameMode::BeginPlay()
{
	Super::BeginPlay();
	// 検収点: この行が Output Log に出ていなければ V-0 は起動していない
	// （Showcase アクタ側の番人ログが実際の GameMode 名を出す）
	UE_LOG(LogTemp, Warning, TEXT("=== XGearV0GameMode ACTIVE === map=%s netmode=%d"),
	       *GetWorld()->GetMapName(), static_cast<int32>(GetWorld()->GetNetMode()));
}

void AXGearV0GameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// P キーでもトグル（Ric 要件: コンソールまたはキー1つ）
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (PC->WasInputKeyJustPressed(EKeys::P))
		{
			GXGearV0Phase = (GXGearV0Phase == 2) ? 3 : 2;
		}
	}

	const int32 Phase = FMath::Clamp(GXGearV0Phase, 2, 3);
	if (Phase != AppliedPhase)
	{
		ApplyPhase(Phase);
		AppliedPhase = Phase;
	}
}

void AXGearV0GameMode::ApplyPhase(int32 Phase)
{
	int32 NumGrid = 0, NumPatrol = 0;
	for (TActorIterator<AXGearShowcaseActor> It(GetWorld()); It; ++It)
	{
		const bool bActive = (Phase == 3) == It->bPatrol;   // Phase2=検品セット / Phase3=巡回セット
		It->SetActorHiddenInGame(!bActive);
		It->SetActorEnableCollision(bActive);
		It->SetActorTickEnabled(bActive && It->bPatrol);
		(It->bPatrol ? NumPatrol : NumGrid)++;
	}
	UE_LOG(LogTemp, Warning, TEXT("XGearV0: Phase %d 適用 (検品 %d 体 / 巡回 %d 体)"),
	       Phase, NumGrid, NumPatrol);
}
