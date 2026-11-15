#include "XGearV0GameMode.h"
#include "XGearGTProbe.h"

#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "XGearShowcaseActor.h"

static int32 GXGearV0Phase = 2;   // 既定 = Phase 2（整列検品）
static FAutoConsoleVariableRef CVarXGearV0Phase(
	TEXT("xgear.V0Phase"), GXGearV0Phase,
	TEXT("V-0 phase: 2=inspection grid, 3=patrol rings (also toggled by P key)"));

AXGearV0GameMode::AXGearV0GameMode()
{
	// 🔴 不具合5の根本原因: AGameModeBase は既定で Tick しない。
	// v4.1 までは Tick override だけがあり有効化を忘れていたため、CVar 監視・P キー・
	// ApplyPhase のすべてが一度も実行されなかった（「Phase N 適用」ログの不在が証拠）。
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
}

void AXGearV0GameMode::BeginPlay()
{
	Super::BeginPlay();
	UE_LOG(LogTemp, Warning, TEXT("=== XGearV0GameMode ACTIVE === map=%s netmode=%d"),
	       *GetWorld()->GetMapName(), static_cast<int32>(GetWorld()->GetNetMode()));
	// 初期 Phase は Tick を待たず即時適用（Tick 系の障害と初期状態を分離して切り分けられるように）
	ApplyPhase(FMath::Clamp(GXGearV0Phase, 2, 3), TEXT("BeginPlay(初期適用)"));
	AppliedPhase = FMath::Clamp(GXGearV0Phase, 2, 3);
}

void AXGearV0GameMode::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("V0GameMode.Tick");
	Super::Tick(DeltaSeconds);

	if (!bHeartbeatLogged)
	{
		bHeartbeatLogged = true;
		// 検収点: この行が出ていなければ Tick が回っておらず、P キー/CVar 切替は機能しない
		UE_LOG(LogTemp, Warning, TEXT("XGearV0: Tick 稼働確認（P キー / xgear.V0Phase の監視が有効）"));
	}

	// P キーでもトグル（Ric 要件: コンソールまたはキー1つ。両経路とも GXGearV0Phase に合流し、
	// 下の単一の比較で ApplyPhase される — 経路差はソース表示だけ）
	bool bFromKey = false;
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (PC->WasInputKeyJustPressed(EKeys::P))
		{
			GXGearV0Phase = (GXGearV0Phase == 2) ? 3 : 2;
			bFromKey = true;
			UE_LOG(LogTemp, Warning, TEXT("XGearV0: P キー受信 → Phase %d 要求"), GXGearV0Phase);
		}
	}

	const int32 Phase = FMath::Clamp(GXGearV0Phase, 2, 3);
	if (Phase != AppliedPhase)
	{
		UE_LOG(LogTemp, Warning, TEXT("XGearV0: 切替要求検知 %d → %d（経路=%s）"),
		       AppliedPhase, Phase, bFromKey ? TEXT("P キー") : TEXT("コンソール xgear.V0Phase"));
		ApplyPhase(Phase, bFromKey ? TEXT("Pキー") : TEXT("コンソール"));
		AppliedPhase = Phase;
	}
}

void AXGearV0GameMode::ApplyPhase(int32 Phase, const TCHAR* Source)
{
	int32 NumGrid = 0, NumPatrol = 0, NumShown = 0, NumHidden = 0, NumMismatch = 0;
	for (TActorIterator<AXGearShowcaseActor> It(GetWorld()); It; ++It)
	{
		const bool bActive = (Phase == 3) == It->bPatrol;   // Phase2=検品セット / Phase3=巡回セット
		It->SetActorHiddenInGame(!bActive);
		It->SetActorEnableCollision(bActive);
		It->SetActorTickEnabled(bActive && It->bPatrol);
		(It->bPatrol ? NumPatrol : NumGrid)++;
		// 設定の読み戻し検証（自己申告でなく実測 — 機械判定用）
		if (It->IsHidden() == bActive)
		{
			NumMismatch++;
		}
		(bActive ? NumShown : NumHidden)++;
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("XGearV0: Phase %d 適用 (経路=%s) | 対象: 検品 %d / 巡回 %d | 表示 %d / 非表示 %d | 読み戻し不一致 %d"),
	       Phase, Source, NumGrid, NumPatrol, NumShown, NumHidden, NumMismatch);
	if (NumPatrol == 0)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("🔴 XGearV0: 巡回アクタが 0 体 — 04_build_v0_field.py の配置ログ（巡回 spawn 数）を確認"));
	}
	if (NumMismatch > 0)
	{
		UE_LOG(LogTemp, Error, TEXT("🔴 XGearV0: 表示状態の読み戻し不一致 %d 件"), NumMismatch);
	}
}
