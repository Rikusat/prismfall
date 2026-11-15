#include "XGearVSGameMode.h"
#include "XGearGTProbe.h"

#include "Engine/Engine.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "XGearBotBrain.h"
#include "XGearPawn.h"
#include "XGearTuning.h"

using namespace XGearTuning;

extern int32 GXGearNaNResetCount;

// 不具合16 の検証ノブ: >0 = セッション制限秒を上書き（終了画面を待たずに出す）。0 = モード既定
static float GXGearSessionSecOverride = 0.f;
static FAutoConsoleVariableRef CVarXGearSessionSec(
	TEXT("xgear.SessionSec"), GXGearSessionSecOverride,
	TEXT(">0 = override session limit seconds (end-screen verification knob; 0 = mode default)"));

AXGearVSGameMode::AXGearVSGameMode()
{
	PrimaryActorTick.bCanEverTick = true;          // §4-17: GameModeBase は既定 Tick なし（不具合5の教訓）
	PrimaryActorTick.bStartWithTickEnabled = true;
}

AXGearVSGameMode* AXGearVSGameMode::Get(UWorld* World)
{
	return World ? Cast<AXGearVSGameMode>(World->GetAuthGameMode()) : nullptr;
}

float AXGearVSGameMode::SessionLimitSec() const
{
	return VSSessionSec;
}

int32 AXGearVSGameMode::ChaserCount() const
{
	return VSChaserCount;
}

void AXGearVSGameMode::BeginPlay()
{
	Super::BeginPlay();
	UE_LOG(LogTemp, Warning, TEXT("=== XGearVSGameMode ACTIVE === map=%s session=%.0fs"),
	       *GetWorld()->GetMapName(), VSSessionSec);
	NextSummaryT = VSSummaryIntervalSec;

	// v5.3（第2回対応・圧の設計）: 追尾機を C++ 側でスポーン（BotBrain 追跡モードの流用。
	// レベルスクリプト側でのコンポーネント付与は Python から不可能なためここで行う）
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	for (int32 i = 0; i < ChaserCount(); ++i)
	{
		const float Ang = PI * (0.25f + i);   // プレイヤー初期位置（南）から離れた方位に分散
		const FVector Loc = FVector(FMath::Cos(Ang), FMath::Sin(Ang), 0.f) * 45.f * M2CM
			+ FVector(0.f, 0.f, 120.f);
		AXGearPawn* Chaser = GetWorld()->SpawnActor<AXGearPawn>(AXGearPawn::StaticClass(), Loc,
		                                                        FRotator::ZeroRotator, SP);
		if (!Chaser)
		{
			continue;
		}
		Chaser->Cruise = VSChaserCruise;      // プレイヤー既定 0.70 より高い勢いで居座る
		UXGearBotBrain* Brain = NewObject<UXGearBotBrain>(Chaser, TEXT("ChaserBrain"));
		Brain->bChasePlayer = true;
		Brain->RegisterComponent();
		Brain->InitBot(i, 777, FVector::ZeroVector, 60.f);
	}
	UE_LOG(LogTemp, Warning, TEXT("[VS] 追尾機 %d 体スポーン（Cruise %.2f / BotBrain 追跡モード）"),
	       ChaserCount(), VSChaserCruise);
}

float AXGearVSGameMode::SessionRemaining() const
{
	// 不具合16: 制限は SessionLimitSec()（派生の実効値）から取る。無制限 = -1（HUD は「無制限」表示）
	const float Limit = GXGearSessionSecOverride > 0.f ? GXGearSessionSecOverride : SessionLimitSec();
	return Limit <= 0.f ? -1.f : FMath::Max(0.f, Limit - SessionT);
}

void AXGearVSGameMode::RecordEvent(const FString& Event)
{
	int32& N = Counts.FindOrAdd(Event);
	++N;
	UE_LOG(LogTemp, Log, TEXT("[LOOP] t=%.1f event=%s n=%d"), SessionT, *Event, N);
}

void AXGearVSGameMode::RecordVulnEnd(bool bExecuted, float DurationSec)
{
	const FString Event = bExecuted ? TEXT("EXECUTION") : TEXT("VULN_EXIT");
	int32& N = Counts.FindOrAdd(Event);
	++N;
	(bExecuted ? ExecDurations : EscapeDurations).Add(DurationSec);
	// 🔴 dur 必須（Ric 追加要求）: 成功率だけでなく分布を見る（L-7）
	UE_LOG(LogTemp, Log, TEXT("[LOOP] t=%.1f event=%s n=%d dur=%.1f"), SessionT, *Event, N, DurationSec);
}

static FString DurListText(const TArray<float>& In)
{
	if (In.Num() == 0)
	{
		return TEXT("(なし)");
	}
	TArray<float> S = In;
	S.Sort();
	FString All;
	for (float V : S)
	{
		All += FString::Printf(TEXT("%.1f "), V);
	}
	return FString::Printf(TEXT("中央値 %.1f / 最小 %.1f / 最大 %.1f | 全値: %s"),
	                       S[S.Num() / 2], S[0], S.Last(), *All);
}

void AXGearVSGameMode::LogSummary(bool bFinal)
{
	const int32 Exec = Counts.FindRef(TEXT("EXECUTION"));
	const int32 Escape = Counts.FindRef(TEXT("VULN_EXIT"));
	const int32 Vuln = Counts.FindRef(TEXT("VULN_ENTER"));
	const int32 Clash = Counts.FindRef(TEXT("CLASH"));
	const float EscRate = (Exec + Escape) > 0 ? float(Escape) / float(Exec + Escape) : -1.f;

	UE_LOG(LogTemp, Warning, TEXT("===== [LOOP] %sサマリ t=%.0fs ====="),
	       bFinal ? TEXT("最終") : TEXT("中間"), SessionT);
	UE_LOG(LogTemp, Warning, TEXT("L-1 執行ループ: %d 回（計画帯 2〜4 / 5分）"), Exec);
	UE_LOG(LogTemp, Warning, TEXT("L-2 VULNERABLE 突入: %d 回（帯 4〜8）"), Vuln);
	UE_LOG(LogTemp, Warning, TEXT("L-6 逃走成功率: %s（帯 40〜60%%） 逃走 %d / 執行 %d"),
	       EscRate < 0 ? TEXT("N/A") : *FString::Printf(TEXT("%.0f%%"), EscRate * 100.f), Escape, Exec);
	UE_LOG(LogTemp, Warning, TEXT("L-7 継続時間分布 [逃走] %s"), *DurListText(EscapeDurations));
	UE_LOG(LogTemp, Warning, TEXT("L-7 継続時間分布 [執行] %s"), *DurListText(ExecDurations));
	UE_LOG(LogTemp, Warning, TEXT("L-3 クラッシュ: %d 回（帯 15〜30） / クリスタル %d / シャード回収 %d"),
	       Clash, Counts.FindRef(TEXT("CRYSTAL")), Counts.FindRef(TEXT("DROP_PICKUP")));
	UE_LOG(LogTemp, Warning, TEXT("L-4 NaNResets: %d（0 が条件 — 積分運動によりゲート実効）"), GXGearNaNResetCount);

	if (bFinal)
	{
		if (Exec < 2 || Exec > 4)
		{
			UE_LOG(LogTemp, Error,
			       TEXT("🔴 裁定1: L-1 が帯外（%d 回）→ 面白さの判定は行わない。テンポ調整（ダミー数/密度・回復量）を先に行い再測"), Exec);
		}
		if (EscRate >= 0.f && (EscRate < 0.40f || EscRate > 0.60f))
		{
			UE_LOG(LogTemp, Error,
			       TEXT("🔴 裁定3: L-6 が帯外（%.0f%%）→ 面白さ判定より先に WardenChaseMps（現 %.1f m/s）を調整"),
			       EscRate * 100.f, WardenChaseMps);
		}
		// 🔴 L-8（Ric 追加要求）: 逃走系所見の恒常但し書き
		UE_LOG(LogTemp, Warning,
		       TEXT("⚠ L-8: 逃走に関する所見（L-2/L-6/L-7）はすべて「地形圧（slope_accel）の不在に起因する可能性がある」"
		            "但し書きつきで記録すること（docs/15 §1.1 L-8 / F-0 は平地）"));
		// 🔴 蟲毒原理（CLAUDE.md §2.0 / Ric 2026-08-16）: 主観判定の質の区分
		UE_LOG(LogTemp, Warning,
		       TEXT("🧪 主観判定（帯内の場合のみ）: 「もう1回」の質はどちらか — a)楽しかったから / "
		            "b)悔しい・怖かった・次はやれるから。蟲毒原理が求めるのは b（docs/15 §1.3）"));
		UE_LOG(LogTemp, Warning, TEXT("⚠ このサマリ全体（=====〜ここまで）を丸ごと CC へ貼り付けてください"));
	}
}

void AXGearVSGameMode::OnSmokeEnd()
{
	if (!bFinalized)
	{
		bFinalized = true;
		LogSummary(true);
	}
}

void AXGearVSGameMode::Tick(float DeltaSeconds)
{
	XGEAR_GT_SCOPE("VSGameMode.Tick");
	Super::Tick(DeltaSeconds);
	if (bFinalized)
	{
		if (bSessionEnded)
		{
			TickSessionEnd(DeltaSeconds);   // 不具合16: サマリ表示 + Enter/Esc 待ち
		}
		return;
	}
	// 🔴 v54 §1: シェルが MATCH に入るまでは時計を進めない（docs/53 §1）。
	//   ここを止めるだけで、幕・湧き・王の刻など**時刻から導かれるもの全部**が一緒に待つ。
	//   経済も判定も生態も 1 行も触らずに「試合はまだ始まっていない」を表現できる（§0a）。
	if (IsSessionHeld())
	{
		return;
	}
	SessionT += DeltaSeconds;
	const float Limit = GXGearSessionSecOverride > 0.f ? GXGearSessionSecOverride : SessionLimitSec();
	if (SessionT >= NextSummaryT && (Limit <= 0.f || SessionT < Limit))
	{
		LogSummary(false);
		NextSummaryT += VSSummaryIntervalSec;
	}
	if (Limit > 0.f && SessionT >= Limit)
	{
		bFinalized = true;
		LogSummary(true);
		// 不具合16: SESSION 0s の放置をやめ、終了画面へ。無人ラン（xgear.SmokeSec）はキー入力が
		// 来ないだけで害はなく、SmokeSec の実秒計時が必ずプロセスを閉じる（基底 Tick は動き続ける）
		EnterSessionEnd();
	}
}

void AXGearVSGameMode::AppendScreenSummary(TArray<FString>& Out) const
{
	Out.Add(FString::Printf(TEXT("執行された: %d 回 / 逃走成功: %d 回 / VULNERABLE 突入: %d 回"),
	                        CountOf(TEXT("EXECUTION")), CountOf(TEXT("VULN_EXIT")), CountOf(TEXT("VULN_ENTER"))));
	Out.Add(FString::Printf(TEXT("クラッシュ: %d 回 / クリスタル: %d / シャード回収: %d"),
	                        CountOf(TEXT("CLASH")), CountOf(TEXT("CRYSTAL")), CountOf(TEXT("DROP_PICKUP"))));
}

void AXGearVSGameMode::EnterSessionEnd()
{
	bSessionEnded = true;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (AXGearPawn* P = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr)
	{
		P->bSessionFrozen = true;   // 入力だけ止める（世界は生かす = 背景で徘徊が続く画になる）
	}
	// 🔴 v54 §1: シェルが有効なら**旧終了画面ではなく RESULT 画面**へ遷移する（docs/53 §3e）。
	//   シェル無効（xgear.Shell 0）なら従来どおり Enter/Esc の終了画面（v7.1 不具合16）。
	//   分岐はここ 1 箇所 = 「暗黙のフラグで遷移しない」（§1）を守る。
	if (NotifySessionEndToShell())
	{
		UE_LOG(LogTemp, Warning, TEXT("[SESSION] end → シェルの RESULT へ（v54）"));
		return;
	}
	UE_LOG(LogTemp, Warning, TEXT("[SESSION] end → 終了画面（Enter=再スタート / Esc=終了）"));
}

void AXGearVSGameMode::TickSessionEnd(float /*Dt*/)
{
	XGEAR_GT_SCOPE("VSGameMode.TickSessionEnd");
	if (bShellOwnsEnd)
	{
		return;   // v54: RESULT 画面がシェル側にあるので旧終了画面は何もしない
	}
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC)
	{
		return;
	}
	if (GEngine)
	{
		AXGearPawn* P = Cast<AXGearPawn>(PC->GetPawn());
		TArray<FString> Lines;
		Lines.Add(TEXT("================ SESSION END ================"));
		if (P)
		{
			Lines.Add(FString::Printf(TEXT("SCORE %.0f"), P->Score));
		}
		AppendScreenSummary(Lines);
		Lines.Add(TEXT("[Enter] もう1回   /   [Esc] 終了"));
		for (int32 i = 0; i < Lines.Num(); ++i)
		{
			GEngine->AddOnScreenDebugMessage(3000 + i, 1.f, i == 0 ? FColor::Yellow : FColor::White, Lines[i]);
		}
	}
	if (PC->WasInputKeyJustPressed(EKeys::Enter))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SESSION] restart（Enter）"));
		// PIE ではパッケージ名に UEDPIE 接頭辞が付くため剥がしてから開き直す（-game では素通り）
		UGameplayStatics::OpenLevel(this, FName(*UWorld::RemovePIEPrefix(GetWorld()->GetOutermost()->GetName())));
	}
	else if (PC->WasInputKeyJustPressed(EKeys::Escape))
	{
		UE_LOG(LogTemp, Warning, TEXT("[SESSION] quit（Esc）"));
		PC->ConsoleCommand(TEXT("quit"));
	}
}
